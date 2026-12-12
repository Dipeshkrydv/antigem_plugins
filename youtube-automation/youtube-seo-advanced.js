/**
 * Advanced YouTube Recommender SEO, Real-Time YouTube Suggest Keyword Engine,
 * Live YouTube Competitor & Channel Gap Analyzer, Viral Browse/Search Title Matrix,
 * 60s Hook + Last-30s CTR Retention Blueprint & Key Moments JSON-LD Generator (v3.2.0)
 *
 * Loaded via importScripts("youtube-seo-advanced.js") inside worker.js.
 */
(function (global) {
  "use strict";

  const SURFACE_OBJECTIVES = {
    browse: { primary_objective: "Session watch time + return rate", dominant_signal: "CTR-on-impression, disbelief/curiosity gap, persona match, freshness" },
    suggested: { primary_objective: "Next-video watch time", dominant_signal: "Topical adjacency, session continuation, co-view graph" },
    search: { primary_objective: "Query satisfaction", dominant_signal: "Exact real-time query/entity match, APV for query, click depth" },
    shorts: { primary_objective: "Swipe-through rate + watch loops", dominant_signal: "Hook <1s, loopability, visual proof frame 1" },
    mixed: { primary_objective: "Browse CTR + Search relevance", dominant_signal: "Mobile-safe Browse title (<60 chars) + Search-rich natural prose description & real-time tags" }
  };

  const NICHE_BENCHMARKS = {
    tech_ai: { niche: "Tech & AI", browse_ctr: "4-8%", apv_long_form: "40-50%", like_view_ratio: "3-5%", excellent_apv: ">=55%", intro_030_target: ">=70%" },
    finance_business: { niche: "Finance / Business", browse_ctr: "5-9%", apv_long_form: "45-55%", like_view_ratio: "3-5%", excellent_apv: ">=55%", intro_030_target: ">=70%" },
    motivation_mindset: { niche: "Education / Mindset", browse_ctr: "4-7%", apv_long_form: "40-50%", like_view_ratio: "4-6%", excellent_apv: ">=55%", intro_030_target: ">=70%" },
    fitness_health: { niche: "Education / How-to", browse_ctr: "4-7%", apv_long_form: "40-50%", like_view_ratio: "4-6%", excellent_apv: ">=55%", intro_030_target: ">=70%" },
    story_explainer: { niche: "Documentary / Story", browse_ctr: "6-12%", apv_long_form: "50-65%", like_view_ratio: "5-8%", excellent_apv: ">=60%", intro_030_target: ">=75%" }
  };

  const SUGGEST_ENDPOINT = "https://suggestqueries.google.com/complete/search";
  const DEFAULT_AZ_PREFIXES = ["a", "b", "c", "f", "h", "i", "m", "p", "t", "2"];

  const STOP_WORDS = new Set([
    "the", "and", "for", "with", "that", "this", "from", "your", "have", "will", "into",
    "about", "more", "some", "very", "just", "like", "what", "when", "where", "which",
    "using", "make", "making", "video", "videos", "youtube", "complete", "full", "guide",
    "tutorial", "step", "how", "can", "are", "you", "our", "all", "one", "two", "new",
    "best", "top", "really", "actually", "today", "here", "there", "their", "they", "them"
  ]);

  function parseTimestampSec(ts) {
    const parts = String(ts || "0:00").trim().split(":").map((n) => Number(n) || 0);
    if (parts.length === 3) return parts[0] * 3600 + parts[1] * 60 + parts[2];
    if (parts.length === 2) return parts[0] * 60 + parts[1];
    return parts[0] || 0;
  }

  function isoDuration(seconds) {
    const total = Math.max(0, Math.round(Number(seconds) || 0));
    const h = Math.floor(total / 3600);
    const m = Math.floor((total % 3600) / 60);
    const s = total % 60;
    return `PT${h ? `${h}H` : ""}${m ? `${m}M` : ""}${s || (!h && !m) ? `${s}S` : ""}`;
  }

  function parseCompactNumber(raw) {
    if (typeof raw === "number" && Number.isFinite(raw)) return Math.round(raw);
    const s = String(raw || "").replace(/,/g, "").trim();
    const m = s.match(/(\d+(?:\.\d+)?)\s*([KMB])?/i);
    if (!m) return null;
    const val = parseFloat(m[1]);
    if (!Number.isFinite(val)) return null;
    const unit = (m[2] || "").toUpperCase();
    if (unit === "B") return Math.round(val * 1e9);
    if (unit === "M") return Math.round(val * 1e6);
    if (unit === "K") return Math.round(val * 1e3);
    return Math.round(val);
  }

  function formatCompactViews(n) {
    if (!Number.isFinite(n) || n <= 0) return "";
    if (n >= 1e6) return `${(n / 1e6).toFixed(n >= 1e7 ? 0 : 1)}M`;
    if (n >= 1e3) return `${(n / 1e3).toFixed(n >= 1e5 ? 0 : 1)}K`;
    return String(n);
  }

  function toTitlePhrase(s) {
    const small = new Set(["to", "in", "on", "of", "for", "and", "the", "a", "an", "at", "by", "vs", "or", "with"]);
    const keepUpper = new Set(["ai", "seo", "mcp", "3d", "2d", "hd", "4k", "pc", "ui", "ux", "tts", "apk", "llm", "gpu", "cpu", "ram", "bgm", "ctr", "api", "zip", "pdf"]);
    return String(s || "")
      .trim()
      .replace(/\s+/g, " ")
      .split(" ")
      .map((word, idx) => {
        const bare = word.toLowerCase().replace(/[^a-z0-9]/g, "");
        if (keepUpper.has(bare)) return word.toUpperCase();
        if (idx > 0 && small.has(bare)) return word.toLowerCase();
        if (/^[A-Z0-9$₹#]/.test(word)) return word;
        return word.charAt(0).toUpperCase() + word.slice(1);
      })
      .join(" ");
  }

  const TRAILING_SMALL_RX = /\s+(on|in|for|with|and|the|of|to|a|an|at|by|vs|or|using|from)$/i;

  function stripTrailingSmall(s) {
    let out = String(s || "").trim();
    for (let i = 0; i < 3 && TRAILING_SMALL_RX.test(out); i++) out = out.replace(TRAILING_SMALL_RX, "").trim();
    return out;
  }

  const SUGGEST_CACHE = new Map();
  const COMP_CACHE = new Map();
  const RESEARCH_CACHE_TTL_MS = 10 * 60 * 1000;

  function compactSubject(raw, maxLen = 34) {
    const cleaned = String(raw || "")
      .replace(/https?:\/\/\S+/g, " ")
      .replace(/[^\w\s\u0900-\u097F$₹+-]/g, " ")
      .replace(/\s+/g, " ")
      .trim();
    const base = stripTrailingSmall(cleaned || String(raw || "Video Topic").trim());
    if (base.length <= maxLen) return toTitlePhrase(base);
    const cut = base.slice(0, maxLen).replace(/\s+\S*$/, "").trim() || base.slice(0, maxLen).trim();
    return toTitlePhrase(stripTrailingSmall(cut));
  }

  function fitTitleClean(raw, maxLen = 60) {
    let s = String(raw || "").replace(/\s+/g, " ").trim();
    if (s.length <= maxLen) return s;
    const hasShorts = /\s#Shorts$/i.test(s);
    const suffix = hasShorts ? " #Shorts" : "";
    const core = hasShorts ? s.replace(/\s#Shorts$/i, "").trim() : s;
    const budget = Math.max(18, maxLen - suffix.length);
    let cut = core.slice(0, budget);
    if (core.length > budget && /\s/.test(cut)) {
      cut = cut.replace(/\s+\S*$/, "").trim();
    }
    cut = cut.replace(/[\s:|,\-–—(]+$/g, "").trim();
    if ((cut.match(/\(/g) || []).length > (cut.match(/\)/g) || []).length) {
      cut = cut.replace(/\([^)]*$/, "").trim();
    }
    cut = stripTrailingSmall(cut).replace(/[\s:|,\-–—]+$/g, "").trim();
    return `${cut}${suffix}`.trim();
  }

  function hasDevanagari(text = "") {
    return /[\u0900-\u097F]/.test(String(text || ""));
  }

  function hasPersoArabic(text = "") {
    return /[\u0600-\u06FF]/.test(String(text || ""));
  }

  function detectHindiContext(text = "", lang = "") {
    const l = String(lang || "").toLowerCase();
    if (/^(hi|hindi|hinglish)/.test(l)) return true;
    const s = String(text || "");
    if (hasDevanagari(s)) return true;
    return /\b(kaise|banaye|banaen|bina|kya|hai|hain|mein|aapko|karo|seekhe|kahani|kismat|zindagi|hindi|hinglish)\b/i.test(s);
  }

  function extractCoreSeeds(topic, transcriptText = "", language = "") {
    const raw = String(topic || "").trim();
    const isHindi = detectHindiContext(`${raw} ${transcriptText}`, language);
    const seedNoise = new Set([
      ...STOP_WORDS,
      "video", "shorts", "short", "part", "episode", "story", "full"
    ]);
    const words = raw
      .toLowerCase()
      .replace(/[^a-z0-9\u0900-\u097F\s]/g, " ")
      .split(/\s+/)
      .filter((w) => w.length >= 2 && !seedNoise.has(w));

    const seeds = [];
    const addSeed = (s) => {
      const clean = String(s || "").replace(/\s+/g, " ").trim().toLowerCase();
      if (clean.length >= 3 && clean.length <= 48 && !seeds.includes(clean)) seeds.push(clean);
    };

    if (raw.length >= 3 && raw.length <= 44) addSeed(raw);
    const core4 = words.slice(0, 4).join(" ");
    const core3 = words.slice(0, 3).join(" ");
    const core2 = words.slice(0, 2).join(" ");
    if (core4) addSeed(core4);
    if (core3 && core3 !== core4) addSeed(core3);
    if (core2 && core2 !== core3) addSeed(core2);

    if (core2 && isHindi && !/hindi|hinglish|हिंदी/i.test(raw)) {
      addSeed(hasDevanagari(core2) ? core2 : `${core2} hindi`);
    }

    // Extract top domain nouns from transcript if topic was brief
    if (seeds.length < 3 && transcriptText) {
      const tWords = transcriptText
        .toLowerCase()
        .replace(/[^a-z0-9\u0900-\u097F\s]/g, " ")
        .split(/\s+/)
        .filter((w) => w.length >= 3 && !STOP_WORDS.has(w));
      const freq = new Map();
      for (const w of tWords) freq.set(w, (freq.get(w) || 0) + 1);
      const top2 = [...freq.entries()].sort((a, b) => b[1] - a[1]).slice(0, 3).map(([w]) => w);
      if (top2.length >= 2) addSeed(top2.slice(0, 2).join(" "));
    }

    return seeds.slice(0, 6);
  }

  // Regional-language variants that should never leak into tags unless the creator targets that language
  const REGIONAL_LANG_RX = /\b(tamil|telugu|malayalam|kannada|bangla|bengali|nepali|sinhala|marathi|gujarati|punjabi|odia|oriya|assamese|urdu|indonesia|bahasa|espanol|español|spanish|portugues|português|arabic|tagalog|filipino|thai|vietnamese|turkish|russian)\b/i;

  function isForeignRegionalVariant(kw, language = "") {
    const m = String(kw || "").toLowerCase().match(REGIONAL_LANG_RX);
    if (!m) return false;
    const lang = String(language || "").toLowerCase();
    // Allow only when the requested language literally matches the variant (e.g. language "nepali")
    return !(lang && lang.includes(m[1].toLowerCase()));
  }

  function topicTokens(text) {
    return new Set(
      String(text || "")
        .toLowerCase()
        .replace(/[^a-z0-9\u0900-\u097F\s]/g, " ")
        .split(/\s+/)
        .filter((w) => w.length >= 2 && !STOP_WORDS.has(w))
    );
  }

  // Share of a keyword's meaningful words that appear in the main topic (0..1)
  function keywordRelevance(kw, tokens) {
    const words = String(kw || "")
      .toLowerCase()
      .replace(/[^a-z0-9\u0900-\u097F\s]/g, " ")
      .split(/\s+/)
      .filter((w) => w.length >= 2 && !STOP_WORDS.has(w) && !/^(kaise|banaye|banaen|free|2025|2026|hindi|tutorial)$/.test(w));
    if (!words.length || !tokens || !tokens.size) return 0;
    const hit = words.filter((w) => tokens.has(w)).length;
    return Number((hit / words.length).toFixed(2));
  }

  function classifyKeywordMeta(kw, meta = {}) {
    const lower = String(kw || "").toLowerCase();
    let intent = "Informational";
    if (/\b(how to|tutorial|step by step|setup|guide|course|for beginners|workflow|automate|kaise banaye|kaise kare)\b/i.test(lower)) intent = "Tutorial";
    else if (/\b(best|vs|review|comparison|worth it|alternative|pricing|top \d+|free|unlimited)\b/i.test(lower)) intent = "Commercial / High Intent";
    else if (/\b(2025|2026|2027|new|update|news|leak|released|latest|breaking)\b/i.test(lower)) intent = "News / Topical";
    else if (/\b(story|storytime|reaction|crazy|fails|experiment|challenge|viral)\b/i.test(lower)) intent = "Entertainment";

    const surface = intent === "Tutorial" || intent === "Commercial / High Intent" || lower.split(/\s+/).length >= 4
      ? "Search"
      : intent === "News / Topical" || intent === "Entertainment"
        ? "Browse"
        : "Suggested";

    const seasonality = /\b(2025|2026|2027|new|update|latest)\b/i.test(lower) ? "Trending" : "Evergreen";
    const rankPos = meta.best_rank || 8;
    const hitCount = meta.hits || 1;
    const wordCount = lower.split(/\s+/).filter(Boolean).length;

    const diffProxy = Math.max(15, Math.min(85, Math.round(78 - Math.min(wordCount, 6) * 9 - (rankPos > 5 ? 5 : 0))));
    const demandScore = Math.max(20, Math.min(98, Math.round(92 - (rankPos - 1) * 7 + Math.min(hitCount, 4) * 4)));
    const freshnessBonus = seasonality === "Trending" ? 10 : 0;
    const oppScore = Math.round(0.35 * demandScore + 0.35 * (100 - diffProxy) + 0.20 * (surface === "Search" ? 80 : 72) + freshnessBonus);

    return {
      keyword: kw,
      intent,
      surface,
      seasonality,
      suggest_demand_proxy: demandScore >= 75 ? "high" : demandScore >= 50 ? "medium" : "low",
      difficulty_proxy: diffProxy,
      opportunity_score: Math.min(100, oppScore),
      suggest_rank: rankPos,
      prefix_hits: hitCount
    };
  }

  async function fetchYouTubeSuggest(query, opts = {}) {
    const timeoutMs = Number(opts.timeoutMs) || 4500;
    const hl = String(opts.hl || "en").slice(0, 5);
    const gl = String(opts.gl || "IN").toUpperCase().slice(0, 2);
    const ac = new AbortController();
    const timer = setTimeout(() => ac.abort(), timeoutMs);
    try {
      const url = `${SUGGEST_ENDPOINT}?client=firefox&ds=yt&hl=${encodeURIComponent(hl)}&gl=${encodeURIComponent(gl)}&q=${encodeURIComponent(query)}`;
      const res = await fetch(url, { signal: ac.signal });
      if (!res.ok) return [];
      const data = await res.json();
      return Array.isArray(data && data[1]) ? data[1].map((s) => String(s || "").trim()).filter(Boolean) : [];
    } catch (_) {
      return [];
    } finally {
      clearTimeout(timer);
    }
  }

  function buildTopicClusters(seed, scoredKeywords) {
    const clusters = [
      { bucket: "How-To & Implementation (Search Pillar)", keywords: [] },
      { bucket: "Comparison, Free Tools & High Intent", keywords: [] },
      { bucket: "Trends, Updates & Browse Hooks (Discovery)", keywords: [] },
      { bucket: "Core Concepts & Deep-Dive Satellites", keywords: [] }
    ];
    for (const item of scoredKeywords) {
      if (item.intent === "Tutorial") clusters[0].keywords.push(item.keyword);
      else if (item.intent === "Commercial / High Intent") clusters[1].keywords.push(item.keyword);
      else if (item.seasonality === "Trending" || item.surface === "Browse") clusters[2].keywords.push(item.keyword);
      else clusters[3].keywords.push(item.keyword);
    }
    return clusters
      .filter((c) => c.keywords.length > 0)
      .map((c) => ({
        theme: c.bucket,
        pillar_title_idea: `${seed}: ${c.keywords[0]}`,
        keywords: c.keywords.slice(0, 12)
      }));
  }

  async function ytKeywordResearch(args = {}) {
    const rawSeed = String(args.seed || args.seed_keyword || args.query || args.topic || "").trim();
    if (!rawSeed) throw new Error("Provide a seed keyword or topic for yt_keyword_research.");

    const geo = String(args.geo || args.gl || "IN").toUpperCase().slice(0, 2);
    const lang = String(args.language || args.hl || "en").toLowerCase();
    const hl = /^hi/.test(lang) ? "hi" : "en";
    const expandAz = args.expand_az !== false && args.expand_alphabet !== false;
    const maxPrefixes = Math.max(0, Math.min(26, Number(args.max_prefixes ?? (expandAz ? 6 : 0))));
    const prefixes = Array.isArray(args.prefixes) && args.prefixes.length
      ? args.prefixes.slice(0, 26)
      : (maxPrefixes > 10 ? "abcdefghijklmnopqrstuvwxyz".split("").slice(0, maxPrefixes) : DEFAULT_AZ_PREFIXES.slice(0, maxPrefixes));
    const limit = Math.max(10, Math.min(150, Number(args.limit) || 40));
    const timeoutMs = Math.max(800, Math.min(6000, Number(args.timeout_ms) || 2600));

    const cacheKey = `${rawSeed.toLowerCase()}|${geo}|${hl}|${expandAz ? maxPrefixes : 0}|${limit}`;
    const cached = SUGGEST_CACHE.get(cacheKey);
    if (!args.refresh && cached && (Date.now() - cached.ts) < RESEARCH_CACHE_TTL_MS) {
      return { ...cached.data, cached: true };
    }

    const coreSeeds = Array.isArray(args.extra_seeds) && args.extra_seeds.length
      ? [rawSeed, ...args.extra_seeds].slice(0, 6)
      : extractCoreSeeds(rawSeed, args.transcript || "", lang);
    const primarySeed = coreSeeds[0] || rawSeed;

    const queries = [...new Set([
      rawSeed,
      ...coreSeeds,
      ...(expandAz ? prefixes.map((p) => `${primarySeed} ${p}`) : [])
    ])].slice(0, 14);

    const batches = await Promise.all(queries.map((q) => fetchYouTubeSuggest(q, { hl, gl: geo, timeoutMs })));

    if (hl === "hi") {
      const enBatches = await Promise.all(coreSeeds.slice(0, 2).map((q) => fetchYouTubeSuggest(q, { hl: "en", gl: geo, timeoutMs: Math.min(2200, timeoutMs) })));
      batches.push(...enBatches);
    }

    const kwMap = new Map();
    batches.forEach((list, qIdx) => {
      list.forEach((kw, rankIdx) => {
        const key = kw.toLowerCase();
        const prev = kwMap.get(key);
        const rank = rankIdx + 1;
        const adjusted = qIdx < coreSeeds.length + 1 ? rank : rank + 2;
        if (!prev) {
          kwMap.set(key, { kw, best_rank: adjusted, hits: 1 });
        } else {
          prev.hits += 1;
          prev.best_rank = Math.min(prev.best_rank, adjusted);
        }
      });
    });

    const source = kwMap.size > 0 ? "youtube_suggest_api" : "offline_seed_fallback";
    if (kwMap.size === 0) {
      [primarySeed, `${primarySeed} story`, `${primarySeed} explained`, `${primarySeed} guide`].forEach((kw, idx) =>
        kwMap.set(kw.toLowerCase(), { kw, best_rank: idx + 1, hits: 1 })
      );
    }

    const tokens = topicTokens(rawSeed);
    const scored = [...kwMap.values()]
      .filter((entry) => !isForeignRegionalVariant(entry.kw, lang))
      .map((entry) => {
        const meta = classifyKeywordMeta(entry.kw, entry);
        const relevance = keywordRelevance(entry.kw, tokens);
        return { ...meta, topic_relevance: relevance, rank_score: Math.round(meta.opportunity_score * 0.55 + relevance * 45) };
      })
      .sort((a, b) => b.rank_score - a.rank_score)
      .slice(0, limit);

    const payload = {
      success: true,
      seed: rawSeed,
      expanded_seeds: coreSeeds,
      geo,
      language: hl,
      source,
      note: "Live YouTube Suggest API position/recurrence proxy; refine final titles to match channel voice.",
      total_candidates: kwMap.size,
      keywords: scored,
      topic_clusters: buildTopicClusters(primarySeed, scored),
      surface_reference: SURFACE_OBJECTIVES
    };
    SUGGEST_CACHE.set(cacheKey, { ts: Date.now(), data: payload });
    return payload;
  }

  // =========================================================================
  // Live Public YouTube Competitor & Channel Gap Analyzer (Zero OAuth)
  // =========================================================================

  function extractYtInitialData(html) {
    const src = String(html || "");
    const markers = ["var ytInitialData = ", 'window["ytInitialData"] = ', "ytInitialData = "];
    for (const marker of markers) {
      const idx = src.indexOf(marker);
      if (idx === -1) continue;
      let i = idx + marker.length;
      while (i < src.length && src[i] !== "{") i++;
      if (i >= src.length) continue;
      let depth = 0;
      let inStr = false;
      let esc = false;
      for (let j = i; j < src.length; j++) {
        const ch = src[j];
        if (inStr) {
          if (esc) esc = false;
          else if (ch === "\\") esc = true;
          else if (ch === '"') inStr = false;
        } else {
          if (ch === '"') inStr = true;
          else if (ch === "{") depth++;
          else if (ch === "}") {
            depth--;
            if (depth === 0) {
              try {
                return JSON.parse(src.slice(i, j + 1));
              } catch (_) {
                break;
              }
            }
          }
        }
      }
    }
    return null;
  }

  function readYtText(obj) {
    if (!obj) return "";
    if (typeof obj === "string") return obj;
    if (obj.simpleText) return String(obj.simpleText);
    if (Array.isArray(obj.runs)) return obj.runs.map((r) => r.text || "").join("");
    if (obj.accessibility && obj.accessibility.accessibilityData && obj.accessibility.accessibilityData.label) {
      return String(obj.accessibility.accessibilityData.label);
    }
    return "";
  }

  function collectRenderers(node, out = [], depth = 0) {
    if (!node || typeof node !== "object" || depth > 24) return out;
    if (node.videoRenderer && node.videoRenderer.videoId) {
      const v = node.videoRenderer;
      const title = readYtText(v.title).trim();
      const viewsText = readYtText(v.viewCountText) || readYtText(v.shortViewCountText);
      const durText = readYtText(v.lengthText);
      const pubText = readYtText(v.publishedTimeText);
      const channel = readYtText(v.ownerText) || readYtText(v.longBylineText) || readYtText(v.shortBylineText);
      if (title) {
        out.push({
          video_id: v.videoId,
          title,
          channel: channel.trim(),
          views: parseCompactNumber(viewsText),
          views_text: viewsText.trim(),
          duration: durText.trim(),
          published_time: pubText.trim(),
          is_short: Boolean(v.navigationEndpoint && v.navigationEndpoint.reelWatchEndpoint),
          url: `https://youtu.be/${v.videoId}`
        });
      }
      return out;
    }
    if (node.gridVideoRenderer && node.gridVideoRenderer.videoId) {
      const v = node.gridVideoRenderer;
      const title = readYtText(v.title).trim();
      const viewsText = readYtText(v.viewCountText) || readYtText(v.shortViewCountText);
      if (title) {
        out.push({
          video_id: v.videoId,
          title,
          channel: "",
          views: parseCompactNumber(viewsText),
          views_text: viewsText.trim(),
          duration: readYtText(v.lengthText).trim(),
          published_time: readYtText(v.publishedTimeText).trim(),
          is_short: false,
          url: `https://youtu.be/${v.videoId}`
        });
      }
      return out;
    }
    if (Array.isArray(node)) {
      for (const item of node) collectRenderers(item, out, depth + 1);
    } else {
      for (const key of Object.keys(node)) {
        if (key === "thumbnails" || key === "trackingParams" || key === "clickTrackingParams") continue;
        collectRenderers(node[key], out, depth + 1);
      }
    }
    return out;
  }

  async function fetchYouTubeHtml(url, timeoutMs = 5500) {
    const ac = new AbortController();
    const timer = setTimeout(() => ac.abort(), timeoutMs);
    try {
      const res = await fetch(url, {
        signal: ac.signal,
        headers: {
          "Accept-Language": "en-US,en;q=0.9,hi;q=0.8"
        }
      });
      if (!res.ok) return "";
      return await res.text();
    } catch (_) {
      return "";
    } finally {
      clearTimeout(timer);
    }
  }

  function extractCompetitorNgrams(titles = [], maxTerms = 14) {
    const counts = new Map();
    for (const t of titles) {
      const words = String(t || "")
        .toLowerCase()
        .replace(/[^a-z0-9\u0900-\u097F\s]/g, " ")
        .split(/\s+/)
        .filter((w) => w.length >= 2 && !STOP_WORDS.has(w));
      for (let i = 0; i < words.length; i++) {
        if (words[i].length >= 3) counts.set(words[i], (counts.get(words[i]) || 0) + 1);
        if (i + 1 < words.length) {
          const bi = `${words[i]} ${words[i + 1]}`;
          counts.set(bi, (counts.get(bi) || 0) + 2);
        }
        if (i + 2 < words.length) {
          const tri = `${words[i]} ${words[i + 1]} ${words[i + 2]}`;
          counts.set(tri, (counts.get(tri) || 0) + 2.5);
        }
      }
    }
    return [...counts.entries()]
      .filter(([, score]) => score >= 2)
      .sort((a, b) => b[1] - a[1])
      .map(([k]) => k)
      .slice(0, maxTerms);
  }

  async function fetchPublicChannelAudit(channelRef, timeoutMs = 5500) {
    const raw = String(channelRef || "").trim();
    if (!raw) return null;
    let url = raw;
    if (/^@[A-Za-z0-9._-]+$/.test(raw)) url = `https://www.youtube.com/${raw}/videos`;
    else if (/^UC[A-Za-z0-9_-]{22}$/.test(raw)) url = `https://www.youtube.com/channel/${raw}/videos`;
    else if (!/^https?:\/\//i.test(raw)) url = `https://www.youtube.com/@${raw.replace(/^@/, "")}/videos`;
    else if (!/\/videos\/?$/i.test(raw)) url = `${raw.replace(/\/+$/, "")}/videos`;

    const html = await fetchYouTubeHtml(url, timeoutMs);
    const data = extractYtInitialData(html);
    if (!data) return null;
    const rawVids = collectRenderers(data, []);
    const seen = new Set();
    const vids = [];
    for (const v of rawVids) {
      if (seen.has(v.video_id)) continue;
      seen.add(v.video_id);
      vids.push(v);
      if (vids.length >= 12) break;
    }
    if (!vids.length) return null;

    const sortedByViews = [...vids].sort((a, b) => (b.views || 0) - (a.views || 0));
    const avgTitleLen = Math.round(vids.reduce((a, v) => a + v.title.length, 0) / vids.length);
    const hashtagTitleCount = vids.filter((v) => /#\w+/.test(v.title)).length;
    const truncatedCount = vids.filter((v) => v.title.length > 65).length;
    const notes = [];
    if (truncatedCount > 0) notes.push(`${truncatedCount}/${vids.length} past titles exceed 65 chars (mobile Browse feed truncation). Keep new titles <= 60 chars.`);
    if (hashtagTitleCount > 0) notes.push(`${hashtagTitleCount} past titles put #hashtags inside the title — remove hashtags from titles and keep <= 3 at the bottom of description.`);

    return {
      channel_url: url,
      videos_analyzed: vids.length,
      avg_title_length: avgTitleLen,
      top_performers: sortedByViews.slice(0, 5),
      recent_videos: vids.slice(0, 6),
      watch_next_links: sortedByViews.slice(0, 5).map((v) => ({ title: v.title, url: v.url, views: v.views })),
      past_seo_diagnosis: notes
    };
  }

  async function ytCompetitorAnalysis(args = {}) {
    const query = String(args.query || args.topic || args.seed || args.primary_keyword || "").trim();
    if (!query) throw new Error("Provide a query or topic for yt_competitor_analysis.");
    const geo = String(args.geo || args.gl || "IN").toUpperCase().slice(0, 2);
    const lang = String(args.language || args.hl || "en").toLowerCase();
    const hl = /^hi/.test(lang) ? "hi" : "en";
    const limit = Math.max(5, Math.min(15, Number(args.limit) || 10));
    const chRef = String(args.channel_handle || args.channel_url || "").trim();

    const cacheKey = `${query.toLowerCase()}|${geo}|${hl}|${limit}|${chRef}`;
    const cached = COMP_CACHE.get(cacheKey);
    if (!args.refresh && cached && (Date.now() - cached.ts) < RESEARCH_CACHE_TTL_MS) {
      return { ...cached.data, cached: true };
    }

    const searchUrl = `https://www.youtube.com/results?search_query=${encodeURIComponent(query)}&hl=en&gl=${encodeURIComponent(geo)}`;
    const timeoutMs = Math.max(2000, Math.min(9000, Number(args.timeout_ms) || 5500));
    const [html, channelAudit] = await Promise.all([
      fetchYouTubeHtml(searchUrl, timeoutMs),
      chRef ? fetchPublicChannelAudit(chRef, Math.min(5500, timeoutMs)) : Promise.resolve(null)
    ]);

    const data = extractYtInitialData(html);
    const rawList = data ? collectRenderers(data, []) : [];
    const seen = new Set();
    const competitors = [];
    for (const item of rawList) {
      if (seen.has(item.video_id)) continue;
      seen.add(item.video_id);
      competitors.push(item);
      if (competitors.length >= limit) break;
    }

    const titles = competitors.map((c) => c.title);
    const viewsArr = competitors.map((c) => c.views).filter((n) => typeof n === "number" && n >= 0).sort((a, b) => a - b);
    const medianViews = viewsArr.length ? viewsArr[Math.floor(viewsArr.length / 2)] : null;
    const maxViews = viewsArr.length ? viewsArr[viewsArr.length - 1] : null;
    const avgTitleLen = titles.length ? Math.round(titles.reduce((a, t) => a + t.length, 0) / titles.length) : 0;

    // Universal, niche-neutral packaging pattern audit across actual ranking competitors
    const patternTests = [
      { name: "Question / Curiosity Hook (?)", rx: /\?|\b(why|how|what|kyu|kaise|kya|क्यों|कैसे|क्या)\b/i },
      { name: "Specific Number / Timeframe / Stat", rx: /\b\d+[kKmMbB+%]?\b/ },
      { name: "Bracket / Pipe Context Tag", rx: /[|()[\]]/ },
      { name: "Short Mobile-Safe Title (<=58 chars)", fn: (t) => t.length <= 58 },
      { name: "Emotional / Stakes / Contrast Framing", rx: /\b(mistake|never|truth|secret|lost|saved|warning|stop|real|actually|गलती|सच|क़िस्मत|कहानी)\b/i },
      { name: "Shorts Format", fn: (_t, item) => Boolean(item && item.is_short) }
    ];
    const recurringPatterns = patternTests.map((p) => ({
      pattern: p.name,
      competitor_hits: competitors.filter((c) => (p.fn ? p.fn(c.title, c) : p.rx.test(c.title))).length,
      total: competitors.length
    }));

    const contentGaps = [];
    const questionHits = recurringPatterns.find((p) => p.pattern.includes("Question"))?.competitor_hits || 0;
    const shortTitleHits = recurringPatterns.find((p) => p.pattern.includes("Mobile-Safe"))?.competitor_hits || 0;
    const numberHits = recurringPatterns.find((p) => p.pattern.includes("Number"))?.competitor_hits || 0;
    if (titles.length && avgTitleLen > 62) {
      contentGaps.push(`Top results average ${avgTitleLen} chars (truncated on mobile feeds); keeping your hook <= 58 chars improves full readability.`);
    } else if (titles.length && shortTitleHits <= Math.floor(titles.length * 0.3)) {
      contentGaps.push("Most competitors pack long keyword titles; a tighter curiosity-led title stands out in Browse feeds.");
    }
    if (titles.length && questionHits === 0) {
      contentGaps.push("None of the top results open with an unresolved question or curiosity gap — opportunity for a Browse hook.");
    }
    if (titles.length && numberHits <= 1) {
      contentGaps.push("Few ranking titles anchor on a concrete number, duration, or turning point.");
    }

    const topOutliers = [...competitors].sort((a, b) => (b.views || 0) - (a.views || 0)).slice(0, 5);
    const competitorKeywords = extractCompetitorNgrams(titles, 14);

    const payload = {
      success: true,
      query,
      geo,
      language: hl,
      source: competitors.length ? "youtube_live_search" : "unavailable",
      competitors_found: competitors.length,
      metrics: {
        avg_title_length: avgTitleLen,
        median_views: medianViews,
        max_views: maxViews,
        max_views_formatted: formatCompactViews(maxViews)
      },
      top_outliers: topOutliers,
      competitors,
      recurring_patterns: recurringPatterns,
      competitor_keywords: competitorKeywords,
      content_gaps: contentGaps,
      ...(channelAudit ? { channel_comparison: channelAudit } : {})
    };
    COMP_CACHE.set(cacheKey, { ts: Date.now(), data: payload });
    return payload;
  }

  // =========================================================================
  // Niche-Neutral Packaging Structures (Mobile-Safe <= 60 chars)
  // =========================================================================

  function buildSurfaceTitles({
    topic,
    primaryKeyword = "",
    liveKeywords = [],
    transcriptText = "",
    isShort = false,
    language = ""
  }) {
    const subj = compactSubject(topic || primaryKeyword || "This Moment", isShort ? 34 : 38);
    const fullKw = toTitlePhrase(String(primaryKeyword || liveKeywords[0] || subj).trim());
    const tokens = topicTokens(topic);
    const relevantLive = (liveKeywords || []).filter((k) => keywordRelevance(k, tokens) >= 0.5 && k.length <= 54);
    const isHindi = detectHindiContext(`${topic || ""} ${transcriptText || ""}`, language);
    const hasDeva = hasDevanagari(`${topic || ""} ${transcriptText || ""}`);

    const pairThumb = (title, fallbackHook) => {
      const tWords = new Set(String(title).toLowerCase().replace(/[^a-z0-9\s]/g, "").split(/\s+/).filter((w) => w.length > 2));
      const clean = String(fallbackHook).split(/\s+/).filter((w) => !tWords.has(w.toLowerCase().replace(/[^a-z0-9]/g, "")));
      return (clean.length ? clean.join(" ") : fallbackHook).toUpperCase().slice(0, 18);
    };

    if (isShort) {
      const shorts = isHindi
        ? [
            { id: "A", title: fitTitleClean(hasDeva ? `${subj} — आख़िरी मोड़ मिस न करें #Shorts` : `${subj} — End Miss Mat Karna #Shorts`, 58), surface: "Shorts", hook_type: "Story / Tension", thumb: "" },
            { id: "B", title: fitTitleClean(hasDeva ? `${subj} | वह एक फैसला और सब बदल गया #Shorts` : `${subj}: Ek Faisla Jo Sab Badal De #Shorts`, 58), surface: "Shorts", hook_type: "Payoff Loop", thumb: "" },
            { id: "C", title: fitTitleClean(`${subj} #Shorts`, 58), surface: "Browse", hook_type: "Clean Minimal", thumb: "" }
          ]
        : [
            { id: "A", title: fitTitleClean(`${subj} — Wait for the Twist #Shorts`, 58), surface: "Shorts", hook_type: "Open Loop", thumb: "" },
            { id: "B", title: fitTitleClean(`${subj} (The Turning Point) #Shorts`, 58), surface: "Browse", hook_type: "Curiosity", thumb: "" },
            { id: "C", title: fitTitleClean(`${subj} #Shorts`, 58), surface: "Search", hook_type: "Direct", thumb: "" }
          ];
      return shorts.map((v) => ({
        id: v.id,
        title: v.title,
        surface: v.surface,
        hook_type: v.hook_type,
        complementary_thumb: v.thumb || undefined,
        chars: v.title.length,
        keyword_pos: Math.max(0, v.title.toLowerCase().indexOf(subj.toLowerCase())),
        mobile_safe: v.title.length <= 58
      }));
    }

    const candidates = isHindi
      ? [
          {
            id: "A",
            title: fitTitleClean(hasDeva ? `${subj}: क्या हुआ जब सब कुछ बदल गया?` : `${subj} — Asli Kahani Aur Seekh`, 60),
            surface: "Browse",
            hook_type: "Curiosity / Narrative Hook",
            thumb: "THE TURNING POINT"
          },
          {
            id: "B",
            title: fitTitleClean(hasDeva ? `${subj} की पूरी कहानी (सच्चा सबक)` : `${subj} Explained in Hindi`, 60),
            surface: "Search",
            hook_type: "Search Clarity",
            thumb: "FULL STORY"
          },
          {
            id: "C",
            title: fitTitleClean(relevantLive[0] ? toTitlePhrase(relevantLive[0]) : `${subj}`, 60),
            surface: "Mixed",
            hook_type: "Suggest / Topic Anchor",
            thumb: "WATCH THIS"
          }
        ]
      : [
          {
            id: "A",
            title: fitTitleClean(`Why ${subj} Matters More Than You Think`, 60),
            surface: "Browse",
            hook_type: "Curiosity Gap",
            thumb: "LOOK CLOSER"
          },
          {
            id: "B",
            title: fitTitleClean(fullKw.length <= 56 ? fullKw : `${subj} Explained`, 60),
            surface: "Search",
            hook_type: "Exact Search Match",
            thumb: "KEY LESSON"
          },
          {
            id: "C",
            title: fitTitleClean(relevantLive[0] ? toTitlePhrase(relevantLive[0]) : `The Real Story Behind ${subj}`, 60),
            surface: "Mixed",
            hook_type: "Browse + Search Hybrid",
            thumb: "THE REAL REASON"
          }
        ];

    const seen = new Set();
    return candidates
      .filter((v) => {
        const key = v.title.toLowerCase();
        if (seen.has(key)) return false;
        seen.add(key);
        return true;
      })
      .map((v) => {
        const pos = v.title.toLowerCase().indexOf(subj.toLowerCase());
        return {
          id: v.id,
          title: v.title,
          surface: v.surface,
          hook_type: v.hook_type,
          complementary_thumb: pairThumb(v.title, v.thumb),
          chars: v.title.length,
          keyword_pos: pos >= 0 ? pos : 0,
          mobile_safe: v.title.length <= 60
        };
      });
  }

  function buildHookScript15s({ topic, primaryKeyword = "", isShort = false }) {
    const focus = compactSubject(primaryKeyword || topic || "this story", 32);
    if (isShort) {
      return {
        format: "Shorts <1s Pattern-Interrupt + Loop",
        segments: [
          { time: "0.0-1.5s", visual: `Immediate visual tension around ${focus}`, audio: "Open directly on the conflict/hook — zero intro greeting." },
          { time: "1.5-24s", visual: "Clean visual progression with clear on-screen pacing", audio: "Build stakes cleanly without filler." },
          { time: "24s-end", visual: "Payoff reveal / loop cut", audio: "Deliver the emotional or informational twist cleanly." }
        ]
      };
    }
    return {
      format: "30-Second Retention Hook + End-Screen Bridge",
      anti_fluff_rules: [
        "Open in the first 3 seconds with the core tension or promise — no channel bumper or 'welcome back'.",
        "Match the opening visual and first spoken sentence directly to the title & thumbnail promise.",
        "Bridge smoothly into your next related video during the final 20s instead of saying 'bye'."
      ],
      segments: [
        { time: "0:00-0:05", beat: "Immediate Hook", note: `Confirm the viewer clicked the right video on ${focus}.` },
        { time: "0:05-0:18", beat: "Stakes & Context", note: "Show why this matters or what is at risk." },
        { time: "0:18-0:30", beat: "Watch-Contract", note: "Set up the payoff/resolution coming later in the video." }
      ]
    };
  }

  function buildKeyMomentsSchema({ title, description = "", durationSec = 0, chapters = [], videoUrl = "", channelName = "", thumbnailUrl = "", uploadDate = "" }) {
    const cleanChapters = Array.isArray(chapters) ? chapters.filter((c) => c && c.time && c.title) : [];
    const watchBase = videoUrl || "https://www.youtube.com/watch?v=VIDEO_ID";
    const sep = watchBase.includes("?") ? "&" : "?";
    const clips = cleanChapters.map((c, idx) => {
      const start = parseTimestampSec(c.time);
      const next = cleanChapters[idx + 1] ? parseTimestampSec(cleanChapters[idx + 1].time) : Math.max(start + 15, Math.round(durationSec || start + 60));
      return {
        "@type": "Clip",
        name: c.title,
        startOffset: start,
        endOffset: Math.max(start + 10, next),
        url: `${watchBase}${sep}t=${start}s`
      };
    });

    return {
      "@context": "https://schema.org",
      "@type": "VideoObject",
      name: title || "YouTube Video",
      description: String(description || "").slice(0, 160),
      thumbnailUrl: thumbnailUrl || "https://i.ytimg.com/vi/VIDEO_ID/maxresdefault.jpg",
      uploadDate: uploadDate || new Date().toISOString().slice(0, 10),
      duration: isoDuration(durationSec || (clips.length ? clips[clips.length - 1].endOffset : 180)),
      contentUrl: watchBase,
      publisher: { "@type": "Organization", name: channelName || "YouTube Creator" },
      ...(clips.length >= 3 ? { hasPart: clips } : {}),
      potentialAction: {
        "@type": "SeekToAction",
        target: `${watchBase}${sep}t={seek_to_second_number}`,
        "startOffset-input": "required name=seek_to_second_number"
      }
    };
  }

  function auditSeoAdvanced(args = {}, baseResult = {}) {
    const title = String(args.title || "").trim();
    const desc = String(args.description || "").trim();
    const primaryKw = String(args.primary_keyword || "").trim().toLowerCase();
    const targetSurface = String(args.target_surface || (args.is_short ? "shorts" : "mixed")).toLowerCase();
    const lufs = args.integrated_lufs != null ? Number(args.integrated_lufs) : null;
    const truePeak = args.true_peak_dbtp != null ? Number(args.true_peak_dbtp) : null;

    let score = typeof baseResult.seo_score === "number" ? baseResult.seo_score : 100;
    const penalties = [...(baseResult.penalties || [])];
    const suggestions = [...(baseResult.suggestions || [])];

    if (desc.length > 5000) {
      score -= 12;
      penalties.push(`Description exceeds YouTube's 5,000-character limit (${desc.length} chars) (-12).`);
    }
    if (!args.is_short && /#\w+/.test(title)) {
      score -= 5;
      penalties.push("Avoid #hashtags inside long-form titles; keep <=3 hashtags at the bottom of description (-5).");
    }
    if (title.length > 65 && !args.is_short) {
      suggestions.push(`Title is ${title.length} chars (may truncate on Mobile Browse Feed); aim for <=60 chars.`);
    }
    if (primaryKw) {
      const first40 = title.slice(0, 40).toLowerCase();
      if (!title.toLowerCase().includes(primaryKw)) {
        score -= 10;
        penalties.push(`Primary keyword "${args.primary_keyword}" missing from title (-10).`);
      } else if (targetSurface === "search" && !first40.includes(primaryKw)) {
        score -= 4;
        suggestions.push(`For Search surface, move "${args.primary_keyword}" within the first 40 characters of the title.`);
      }
      const first150 = desc.slice(0, 150).toLowerCase();
      if (desc && !first150.includes(primaryKw)) {
        score -= 5;
        suggestions.push(`Include primary keyword "${args.primary_keyword}" in the above-the-fold first 150 characters of description.`);
      }
    }

    // Detect raw comma-dumped tag spam inside description
    const commaSpamLines = desc.split("\n").filter((ln) => (ln.match(/,/g) || []).length >= 8 && !/^https?:\/\//i.test(ln));
    if (commaSpamLines.length > 0) {
      score -= 8;
      penalties.push("Description contains raw comma-dumped keyword lists (spam risk); weave keywords naturally into sentences (-8).");
    }

    const hashCount = baseResult.hashtag_count ?? (desc.match(/#[\w\u0900-\u097F]+/g) || []).length;
    if (hashCount > 3 && hashCount <= 15) {
      suggestions.push(`Trim hashtags from ${hashCount} to <=3 bottom hashtags (YouTube shows top 3 above title).`);
    }

    if (lufs !== null && Number.isFinite(lufs)) {
      if (lufs < -16) {
        score -= 6;
        penalties.push(`Quiet audio (${lufs.toFixed(1)} LUFS < -16 LUFS) harms viewer retention (-6).`);
        suggestions.push("Normalize dialogue toward YouTube's -14 LUFS target before uploading.");
      } else if (lufs > -11.5) {
        suggestions.push(`Audio is loud (${lufs.toFixed(1)} LUFS); YouTube will turn playback down toward -14 LUFS.`);
      }
    }
    if (truePeak !== null && Number.isFinite(truePeak) && truePeak > -1) {
      score -= 4;
      penalties.push(`True peak ${truePeak.toFixed(2)} dBTP > -1 dBTP risks clipping distortion (-4).`);
    }

    score = Math.max(5, Math.min(100, score));
    const tier = score >= 90 ? "90+ High-CTR & Search Optimized" : score >= 75 ? "75-89 Strong Upload Readiness" : "Needs SEO Fixes";
    const nicheKey = String(args.niche || "tech_ai");
    return {
      ...baseResult,
      success: true,
      seo_score: score,
      tier,
      target_surface: targetSurface,
      surface_strategy: SURFACE_OBJECTIVES[targetSurface] || SURFACE_OBJECTIVES.mixed,
      niche_benchmarks: NICHE_BENCHMARKS[nicheKey] || NICHE_BENCHMARKS.tech_ai,
      penalties,
      suggestions,
      ready: score >= 70
    };
  }

  async function ytSeoOptimize(args = {}) {
    const topic = String(args.topic || args.primary_keyword || "YouTube Creator Guide").trim();
    const primaryKw = String(args.primary_keyword || compactSubject(topic, 34)).trim();
    const targetSurface = String(args.target_surface || (args.is_short ? "shorts" : "mixed")).toLowerCase();
    const isShort = Boolean(args.is_short) || targetSurface === "shorts";
    const chapters = Array.isArray(args.chapters) ? args.chapters : [];
    const geo = String(args.geo || "IN").toUpperCase().slice(0, 2);
    const language = String(args.language || (detectHindiContext(topic) ? "hi" : "en"));

    let liveResearch = null;
    let competitorData = null;
    if (args.live_research !== false) {
      const [kwRes, compRes] = await Promise.all([
        ytKeywordResearch({ seed: primaryKw, topic, geo, language, expand_az: false, limit: 20 }).catch(() => null),
        ytCompetitorAnalysis({
          query: primaryKw,
          geo,
          language,
          limit: 8,
          channel_handle: args.channel_handle || args.channel_url || ""
        }).catch(() => null)
      ]);
      liveResearch = kwRes;
      competitorData = compRes;
    }

    const liveKeywords = [
      ...((liveResearch && liveResearch.keywords) || []).map((k) => k.keyword),
      ...((competitorData && competitorData.competitor_keywords) || [])
    ].filter(Boolean);
    const secondary = Array.isArray(args.secondary_keywords) ? args.secondary_keywords.filter(Boolean) : [];
    const entities = [...new Set([primaryKw, ...secondary, ...liveKeywords])].slice(0, 15);

    const surfaceTitles = buildSurfaceTitles({
      topic,
      primaryKeyword: primaryKw,
      liveKeywords,
      competitorData,
      transcriptText: args.transcript || "",
      isShort,
      language
    });
    const hookScript = buildHookScript15s({ topic, primaryKeyword: primaryKw, isShort, competitorData });
    const keyMomentsSchema = buildKeyMomentsSchema({
      title: surfaceTitles[0].title,
      description: args.description || `${surfaceTitles[0].title} — ${entities.slice(0, 5).join(", ")}.`,
      durationSec: Number(args.duration) || 180,
      chapters,
      videoUrl: args.video_url || "",
      channelName: args.channel_name || ""
    });

    const nicheKey = String(args.niche || "tech_ai");
    return {
      success: true,
      topic,
      primary_keyword: primaryKw,
      target_surface: targetSurface,
      surface_objective: SURFACE_OBJECTIVES[targetSurface] || SURFACE_OBJECTIVES.mixed,
      niche_benchmarks: NICHE_BENCHMARKS[nicheKey] || NICHE_BENCHMARKS.tech_ai,
      live_search_keywords: (liveResearch && liveResearch.keywords ? liveResearch.keywords.slice(0, 15) : []),
      competitor_analysis: competitorData
        ? {
            competitors_found: competitorData.competitors_found,
            metrics: competitorData.metrics,
            top_outliers: competitorData.top_outliers,
            content_gaps: competitorData.content_gaps,
            competitor_keywords: competitorData.competitor_keywords,
            ...(competitorData.channel_comparison ? { channel_comparison: competitorData.channel_comparison } : {})
          }
        : null,
      surface_titles: surfaceTitles,
      hook_script_15s: hookScript,
      entity_checklist: entities.slice(0, 12),
      end_screen_plan: isShort
        ? { cta_comment: `Pin a comment linking ${primaryKw} deep-dive long-form video.` }
        : {
            slots: ["Best related next video (session continuation)", "Topic cluster playlist", "Subscribe", "Channel home"],
            card_timestamps_fallback: ["25%", "55%", "75%"]
          },
      key_moments_json_ld: keyMomentsSchema
    };
  }

  global.YTSeoAdvanced = {
    SURFACE_OBJECTIVES,
    NICHE_BENCHMARKS,
    compactSubject,
    fitTitleClean,
    hasDevanagari,
    hasPersoArabic,
    detectHindiContext,
    extractCoreSeeds,
    parseCompactNumber,
    isForeignRegionalVariant,
    topicTokens,
    keywordRelevance,
    ytKeywordResearch,
    ytCompetitorAnalysis,
    fetchPublicChannelAudit,
    buildSurfaceTitles,
    buildHookScript15s,
    buildKeyMomentsSchema,
    auditSeoAdvanced,
    ytSeoOptimize
  };
})(typeof self !== "undefined" ? self : globalThis);
