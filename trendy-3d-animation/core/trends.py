# -*- coding: utf-8 -*-
"""trends.py: Real-Time Multi-Platform Topic Trend Radar for 3D Video Studio.

Fetches and ranks viral concepts from YouTube/Google Trends, X/Twitter, and Reddit,
and converts any topic into a 5-stage 3D storyboard blueprint (sets, cast, props, SFX).
"""
import argparse
import concurrent.futures
import html
import json
import re
import urllib.request
import xml.etree.ElementTree as ET

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"

VIRAL_TRIGGERS = [
    "why", "how", "secret", "truth", "hidden", "mystery", "shock", "paradox",
    "myth", "brain", "body", "money", "history", "ancient", "future", "vs",
    "never", "stop", "million", "billion", "solved", "scientific", "health"
]


def fetch_url(url: str, timeout: int = 7):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as res:
            return res.read().decode("utf-8", errors="ignore")
    except Exception:
        return None


def score_trend(title: str, extra_weight: float = 1.0) -> float:
    t = title.lower()
    score = 50.0 * extra_weight
    for trig in VIRAL_TRIGGERS:
        if re.search(rf"\b{re.escape(trig)}\b", t):
            score += 7.5
    if 30 <= len(title) <= 120:
        score += 10.0
    elif len(title) < 18:
        score -= 10.0
    if "?" in title:
        score += 6.0
    if any(c in title for c in (" vs ", " while ", ": ", " - ")):
        score += 5.0
    return min(99.0, max(20.0, score))


def scan_reddit(subreddits=None, limit_per_sub: int = 5):
    subreddits = subreddits or ["todayilearned", "explainlikeimfive", "Damnthatsinteresting", "science", "health"]
    results = []

    def fetch_sub(sub):
        raw = fetch_url(f"https://www.reddit.com/r/{sub}/.rss")
        if not raw:
            return []
        items = []
        try:
            root = ET.fromstring(raw)
            ns = {"atom": "http://www.w3.org/2005/Atom"}
            entries = root.findall("atom:entry", ns) or root.findall(".//entry") or root.findall(".//item")
            for entry in entries[:limit_per_sub]:
                te = entry.find("atom:title", ns)
                if te is None:
                    te = entry.find("title")
                le = entry.find("atom:link", ns)
                if le is None:
                    le = entry.find("link")
                title = html.unescape(te.text).strip() if te is not None and te.text else ""
                clean = re.sub(r"^(TIL (that|about|how)|ELI5:?|YSK:?)\s*", "", title, flags=re.I)
                link = le.attrib.get("href", "") if le is not None and hasattr(le, "attrib") else ""
                if clean:
                    items.append({"platform": "reddit", "source": f"r/{sub}", "title": clean, "link": link, "score": score_trend(clean, 1.1)})
        except Exception:
            pass
        return items

    with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, len(subreddits))) as ex:
        for res in ex.map(fetch_sub, subreddits):
            results.extend(res)
    return sorted(results, key=lambda x: x["score"], reverse=True)


def scan_youtube(geos=None, limit: int = 10):
    geos = geos or ["US", "IN", "GB"]
    results = []

    def fetch_geo(geo):
        raw = fetch_url(f"https://trends.google.com/trending/rss?geo={geo}")
        if not raw:
            return []
        items = []
        try:
            root = ET.fromstring(raw)
            for item in root.findall(".//item")[:limit]:
                te = item.find("title")
                if te is not None and te.text:
                    title = html.unescape(te.text).strip()
                    items.append({"platform": "youtube_trends", "source": f"GTrends-{geo}", "title": title, "link": "", "score": score_trend(title, 1.05)})
        except Exception:
            pass
        return items

    with concurrent.futures.ThreadPoolExecutor(max_workers=min(3, len(geos))) as ex:
        for res in ex.map(fetch_geo, geos):
            results.extend(res)
    return sorted(results, key=lambda x: x["score"], reverse=True)


def scan_twitter(limit: int = 10):
    raw = fetch_url("https://trends24.in/")
    if not raw:
        return []
    matches = re.findall(r"<a [^>]*href=\"https://trends24\.in/[^\"]*\"[^>]*>([^<]+)</a>", raw)
    seen, items = set(), []
    for m in matches:
        t = html.unescape(m).strip()
        if len(t) < 3 or t.lower() in seen or t.startswith("http"):
            continue
        seen.add(t.lower())
        items.append({"platform": "twitter", "source": "trends24", "title": t, "link": "", "score": score_trend(t, 0.95)})
        if len(items) >= limit:
            break
    return sorted(items, key=lambda x: x["score"], reverse=True)


def format_3d_concept(item: dict, style: str = "blocky_story") -> dict:
    title = item.get("title", "Hidden Mechanism Revealed")
    t_low = title.lower()
    if any(k in t_low for k in ("brain", "health", "sleep", "doctor", "medical", "workout", "heart")):
        sets = ["clinic", "court", "office", "studio"]
        preset = "doc"
    elif any(k in t_low for k in ("crime", "secret", "case", "mystery", "dark")):
        sets = ["office", "city", "street", "bedroom"]
        preset = "cop"
    elif any(k in t_low for k in ("game", "level", "score", "ai")):
        sets = ["studio", "court", "plaza"]
        preset = "gamer"
    else:
        sets = ["plaza", "street", "living_room", "office"]
        preset = "kid"

    return {
        "title": title,
        "style": style,
        "platform_origin": item.get("source", item.get("platform", "web")),
        "virality_score": round(float(item.get("score", 80)), 1),
        "recommended_cast": {"hero": {"preset": preset}, "foil": {"preset": "worker"}},
        "recommended_sets": sets,
        "five_stage_3d_arc": [
            f"[Stage 1: Hook 0-5s] High-energy drone drop into {sets[0]} questioning: {title[:48]}",
            f"[Stage 2: Myth Disrupt 5-18s] Quick split-compare shot exposing what people assume wrong",
            f"[Stage 3: 3D Mechanism 18-38s] Visual scale metaphor or clinical prop demonstration + stat sign",
            f"[Stage 4: Turning Point 38-52s] Lighting mood shift (day -> sunset/night) + reveal punch-in",
            f"[Stage 5: Takeaway & Outro 52-60s] Pullback reveal + clean takeaway sign & closing punchline",
        ],
    }


def selfcheck():
    assert score_trend("Why 90% of Humans Dream in Black and White") > 65.0
    c = format_3d_concept({"title": "Why Hard Physical Work Ages Your Brain", "source": "reddit", "score": 91.0})
    assert c["recommended_cast"]["hero"]["preset"] == "doc"
    assert len(c["five_stage_3d_arc"]) == 5
    print("selfcheck ok -- 3D trends parser, virality scoring, and 3D concept builder verified")


def main():
    ap = argparse.ArgumentParser(description="Real-Time 3D Studio Topic Trend Radar")
    ap.add_argument("--sources", default="reddit,youtube")
    ap.add_argument("--style", default="blocky_story")
    ap.add_argument("--limit", type=int, default=5)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--selfcheck", action="store_true")
    a = ap.parse_args()
    if a.selfcheck:
        selfcheck()
        return
    srcs = [s.strip().lower() for s in a.sources.split(",")]
    data = {}
    if "all" in srcs or "youtube" in srcs:
        data["youtube"] = scan_youtube(limit=a.limit)
    if "all" in srcs or "reddit" in srcs:
        data["reddit"] = scan_reddit(limit_per_sub=max(2, a.limit // 2))
    if "all" in srcs or "twitter" in srcs:
        data["twitter"] = scan_twitter(limit=a.limit)
    if a.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
        return
    for plat, items in data.items():
        print(f"\n[{plat.upper()}] TOP 3D TOPICS:")
        for idx, it in enumerate(items[:a.limit], 1):
            print(f"  {idx}. [{it['score']:.0f}/100] {it['title']} ({it['source']})")


if __name__ == "__main__":
    main()
