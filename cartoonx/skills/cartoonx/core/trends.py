#!/usr/bin/env python3
"""
trends.py — Real-Time Topic & Multi-Platform Trend Search Engine for Video Project Studio.

Pulls live, current trending topics & real-time factual context from:
  - Google Trends Daily RSS (US / IN / GB / global)
  - Google News RSS (niche-targeted & custom query real-time search)
  - Reddit Top/Search RSS
  - Twitter/X Trends (via trends24.in)
  - Wikipedia Search + REST Summary API (factual grounding for user-suggested topics)

Gracefully falls back to niche-curated high-retention evergreen hooks if offline.
"""

from __future__ import annotations

import html
import json
import re
import ssl
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import Any, Dict, List, Optional

UA = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)

NICHE_SEARCH_QUERIES: Dict[str, str] = {
    "mystery_crime": "unsolved mystery documentary case OR forensic breakthrough",
    "scam_fraud": "financial scam exposed OR corporate fraud investigation",
    "history": "historical discovery archaeology OR secret history",
    "science": "scientific breakthrough cosmic anomaly OR human brain discovery",
    "finance": "global economy shift OR market crash wealth strategy",
    "psychology": "dark psychology manipulation behavior OR cognitive bias study",
    "geopolitics": "geopolitics intelligence global conflict shift",
    "tech": "AI breakthrough chip war OR robotics future",
    "self_improvement": "dopamine habits focus productivity neuroscience",
    "pixel_8bit": "retro gaming history OR indie game breakthrough",
    "brand_commercial": "viral marketing campaign OR consumer behavior trend",
    "auto": "viral documentary topic OR global breakthrough news",
}

FALLBACK_TOPICS: Dict[str, List[Dict[str, str]]] = {
    "psychology": [
        {"title": "Why Your Brain Keeps Choosing Instant Dopamine (And How to Reset It in 7 Days)", "source": "Evergreen", "angle": "Brain chemistry + relatable struggle"},
        {"title": "The Hidden Manipulation Tactics Used in Everyday Conversations", "source": "Evergreen", "angle": "Behavioral psychology breakdown"},
        {"title": "Decision Fatigue: Why 35,000 Choices a Day Quietly Ruin Your Focus", "source": "Evergreen", "angle": "Visual test & choice overload"},
    ],
    "mystery_crime": [
        {"title": "The Missing Evidence File That Reopened a 20-Year Cold Case", "source": "Evergreen", "angle": "Forensic timeline reconstruction"},
        {"title": "One Single Pixel Exposed the Perfect Digital Alibi", "source": "Evergreen", "angle": "OSINT & digital trace investigation"},
    ],
    "scam_fraud": [
        {"title": "Inside the $100M Ghost Company Illusion That Fooled Wall Street", "source": "Evergreen", "angle": "Follow-the-money audit trail"},
    ],
    "history": [
        {"title": "The Forgotten Secret Operations That Quietly Changed Modern Maps", "source": "Evergreen", "angle": "Declassified archival timeline"},
    ],
    "science": [
        {"title": "What Scientists Just Found Deep Beneath Earth's Quietest Ocean Trench", "source": "Evergreen", "angle": "Scale reveal & data visualization"},
    ],
    "finance": [
        {"title": "Why 90% of Middle-Class Earners Miss the Silent Compounding Trap", "source": "Evergreen", "angle": "Money flow + real purchasing power"},
    ],
    "geopolitics": [
        {"title": "The Invisible Supply Chain Chokepoint Controlling Global Tech", "source": "Evergreen", "angle": "Map corridors & strategic leverage"},
    ],
    "auto": [
        {"title": "The Psychology Behind Why Smart People Fall for Subtle Traps", "source": "Evergreen", "angle": "Human behavior & visual proof"},
        {"title": "How One Micro-Shift Changes Focus, Energy & Daily Momentum", "source": "Evergreen", "angle": "Science-backed habit mechanics"},
        {"title": "Inside the Biggest Untold Story Dominating Feeds Right Now", "source": "Evergreen", "angle": "Investigative breakdown"},
    ],
}


def _http_get(url: str, timeout: float = 7.0) -> Optional[str]:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    ctx = ssl.create_default_context()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            return resp.read().decode("utf-8", errors="ignore")
    except Exception:
        return None


def _clean_text(raw: str) -> str:
    txt = html.unescape(re.sub(r"<[^>]+>", " ", str(raw or "")))
    return re.sub(r"\s+", " ", txt).strip()


def fetch_google_trends(geo: str = "IN", limit: int = 10) -> List[Dict[str, str]]:
    url = f"https://trends.google.com/trending/rss?geo={urllib.parse.quote(geo.upper())}"
    xml_data = _http_get(url)
    if not xml_data:
        return []
    out: List[Dict[str, str]] = []
    try:
        root = ET.fromstring(xml_data)
        for item in root.findall(".//item")[:limit]:
            title = _clean_text(item.findtext("title") or "")
            if not title:
                continue
            traffic = ""
            for child in item:
                if child.tag.endswith("approx_traffic") and child.text:
                    traffic = child.text.strip()
                elif child.tag.endswith("news_item"):
                    pass
            out.append({
                "title": title,
                "source": f"Google Trends ({geo.upper()})",
                "traffic": traffic or "Trending Now",
                "url": _clean_text(item.findtext("link") or ""),
            })
    except Exception:
        pass
    return out


def fetch_google_news_rss(query: str, lang: str = "en", country: str = "IN", limit: int = 8) -> List[Dict[str, str]]:
    q = urllib.parse.quote(query.strip())
    ceid = f"{country.upper()}:{lang.lower()}"
    url = f"https://news.google.com/rss/search?q={q}&hl={lang.lower()}-{country.upper()}&gl={country.upper()}&ceid={urllib.parse.quote(ceid)}"
    xml_data = _http_get(url)
    if not xml_data:
        return []
    out: List[Dict[str, str]] = []
    try:
        root = ET.fromstring(xml_data)
        for item in root.findall(".//item")[:limit]:
            title = _clean_text(item.findtext("title") or "")
            if not title:
                continue
            pub_date = _clean_text(item.findtext("pubDate") or "")
            desc = _clean_text(item.findtext("description") or "")[:220]
            out.append({
                "title": title,
                "source": "Google News RSS",
                "published": pub_date,
                "summary": desc,
                "url": _clean_text(item.findtext("link") or ""),
            })
    except Exception:
        pass
    return out


def fetch_twitter_trends(region: str = "india", limit: int = 8) -> List[Dict[str, str]]:
    url = f"https://trends24.in/{urllib.parse.quote(region.lower())}/"
    raw = _http_get(url)
    if not raw:
        return []
    out: List[Dict[str, str]] = []
    seen = set()
    for m in re.finditer(r'class=["\']trend-name["\'][^>]*>\s*<a[^>]*>([^<]+)</a>', raw, re.I):
        t = _clean_text(m.group(1))
        if t and t.lower() not in seen:
            seen.add(t.lower())
            out.append({"title": t, "source": f"X / Twitter ({region})", "traffic": "Trending"})
            if len(out) >= limit:
                break
    return out


def fetch_reddit_trends(query: Optional[str] = None, subreddit: str = "popular", limit: int = 6) -> List[Dict[str, str]]:
    if query:
        url = f"https://www.reddit.com/search.rss?q={urllib.parse.quote(query)}&sort=top&t=week"
    else:
        url = f"https://www.reddit.com/r/{urllib.parse.quote(subreddit)}/top/.rss?t=day"
    xml_data = _http_get(url)
    if not xml_data:
        return []
    out: List[Dict[str, str]] = []
    try:
        root = ET.fromstring(xml_data)
        ns = {"atom": "http://www.w3.org/2005/Atom"}
        for entry in root.findall(".//atom:entry", ns)[:limit]:
            title = _clean_text(entry.findtext("atom:title", default="", namespaces=ns))
            if not title:
                continue
            content = _clean_text(entry.findtext("atom:content", default="", namespaces=ns))[:200]
            out.append({
                "title": title,
                "source": f"Reddit ({'Search' if query else 'r/' + subreddit})",
                "summary": content,
            })
    except Exception:
        pass
    return out


def fetch_wikipedia_facts(query: str, limit: int = 3) -> List[Dict[str, str]]:
    s_url = (
        "https://en.wikipedia.org/w/api.php?action=query&list=search&format=json"
        f"&srlimit={limit}&srsearch={urllib.parse.quote(query)}"
    )
    raw = _http_get(s_url)
    if not raw:
        return []
    out: List[Dict[str, str]] = []
    try:
        data = json.loads(raw)
        hits = data.get("query", {}).get("search", [])
        for h in hits[:limit]:
            title = str(h.get("title") or "").strip()
            snippet = _clean_text(h.get("snippet") or "")
            summary_txt = snippet
            if title:
                sum_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{urllib.parse.quote(title.replace(' ', '_'))}"
                s_raw = _http_get(sum_url)
                if s_raw:
                    try:
                        sj = json.loads(s_raw)
                        if sj.get("extract"):
                            summary_txt = str(sj["extract"]).strip()[:420]
                    except Exception:
                        pass
            out.append({
                "title": title,
                "source": "Wikipedia",
                "summary": summary_txt,
            })
    except Exception:
        pass
    return out


def get_trending_topics(niche: str = "auto", geo: str = "IN", limit: int = 8) -> Dict[str, Any]:
    """Fetch live trending topics across Google Trends, Google News, Twitter/X, and Reddit."""
    query = NICHE_SEARCH_QUERIES.get(niche, NICHE_SEARCH_QUERIES["auto"])
    live_items: List[Dict[str, str]] = []
    seen_titles = set()

    def _add(items: List[Dict[str, str]]) -> None:
        for it in items:
            t = it.get("title", "").strip()
            k = t.lower()
            if t and k not in seen_titles:
                seen_titles.add(k)
                live_items.append(it)

    _add(fetch_google_news_rss(query, country=geo, limit=max(4, limit // 2)))
    _add(fetch_google_trends(geo=geo, limit=4))
    _add(fetch_reddit_trends(query=query if niche != "auto" else None, limit=3))
    _add(fetch_twitter_trends(region="india" if geo.upper() == "IN" else "united-states", limit=3))

    if live_items:
        return {
            "ok": True,
            "mode": "realtime",
            "niche": niche,
            "geo": geo,
            "topics": live_items[:limit],
        }

    fb = FALLBACK_TOPICS.get(niche) or FALLBACK_TOPICS["auto"]
    return {
        "ok": True,
        "mode": "offline_curated_fallback",
        "niche": niche,
        "geo": geo,
        "topics": fb[:limit],
    }


def search_topic_realtime(query: str, country: str = "IN", limit: int = 8) -> Dict[str, Any]:
    """Search real-time facts & current headlines for any user-suggested topic."""
    q = str(query or "").strip()
    if not q:
        return get_trending_topics(niche="auto", geo=country, limit=limit)
    news = fetch_google_news_rss(q, country=country, limit=limit)
    wiki = fetch_wikipedia_facts(q, limit=3)
    reddit = fetch_reddit_trends(query=q, limit=3)
    combined = news + wiki + reddit
    return {
        "ok": True,
        "query": q,
        "mode": "realtime" if combined else "no_live_results",
        "news": news,
        "background_facts": wiki,
        "discussions": reddit,
        "total_results": len(combined),
    }


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="Real-time trend & topic search for video-project")
    ap.add_argument("--topic", default="", help="Topic query to search in real time")
    ap.add_argument("--niche", default="auto", help="Niche filter")
    ap.add_argument("--geo", default="IN", help="Country code (IN, US, GB)")
    ap.add_argument("--limit", type=int, default=8)
    ns = ap.parse_args()
    if ns.topic:
        res = search_topic_realtime(ns.topic, country=ns.geo, limit=ns.limit)
    else:
        res = get_trending_topics(niche=ns.niche, geo=ns.geo, limit=ns.limit)
    print(json.dumps(res, ensure_ascii=False, indent=2))
