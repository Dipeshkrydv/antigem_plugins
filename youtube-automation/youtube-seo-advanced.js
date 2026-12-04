/**
 * Advanced YouTube Recommender SEO, First-Party Suggest Keyword Research,
 * Surface Title Matrix, 15s Hook Script & Key Moments JSON-LD Generator (v1.4.0)
 *
 * Adapted from deeployCO/youtube-seo-skills (MIT License).
 * Loaded via importScripts("youtube-seo-advanced.js") inside worker.js.
 */
(function (global) {
  "use strict";

  const SURFACE_OBJECTIVES = {
    browse: { primary_objective: "Session watch time + return rate", dominant_signal: "CTR-on-impression, persona match, freshness" },
    suggested: { primary_objective: "Next-video watch time", dominant_signal: "Topical adjacency, session continuation, co-view graph" },
    search: { primary_objective: "Query satisfaction", dominant_signal: "Keyword/entity match, APV for query, click depth" },
    shorts: { primary_objective: "Swipe-through rate + watch loops", dominant_signal: "Hook <1s, loopability, audio trend" },
    mixed: { primary_objective: "Browse CTR + Search relevance", dominant_signal: "Browse title emotion + Search-rich description & entities" }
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

  function classifyKeywordMeta(kw, meta = {}) {
    const lower = String(kw || "").toLowerCase();
    let intent = "Informational";
    if (/\b(how to|tutorial|step by step|setup|guide|course|for beginners|workflow|automate)\b/i.test(lower)) intent = "Tutorial";
    else if (/\b(best|vs|review|comparison|worth it|alternative|pricing|top \d+)\b/i.test(lower)) intent = "Commercial / Review";
    else if (/\b(2025|2026|2027|new|update|news|leak|released|latest|breaking)\b/i.test(lower)) intent = "News / Topical";
    else if (/\b(story|reaction|crazy|fails|experiment|challenge)\b/i.test(lower)) intent = "Entertainment";

    const surface = intent === "Tutorial" || intent === "Commercial / Review" || lower.split(/\s+/).length >= 4
      ? "Search"
      : intent === "News / Topical" || intent === "Entertainment"
        ? "Browse"
        : "Suggested";

    const seasonality = /\b(2025|2026|2027|new|update|latest)\b/i.test(lower) ? "Trending" : "Evergreen";
    const rankPos = meta.best_rank || 8;
    const hitCount = meta.hits || 1;
    const wordCount = lower.split(/\s+/).filter(Boolean).length;

    // Proxy difficulty (lower for specific long-tail queries, higher for ultra-broad 1-2 word seeds)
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

  async function fetchYouTubeSuggest(query, timeoutMs = 4500) {
    const ac = new AbortController();
    const timer = setTimeout(() => ac.abort(), timeoutMs);
    try {
      const url = `${SUGGEST_ENDPOINT}?client=firefox&ds=yt&q=${encodeURIComponent(query)}`;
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
      { bucket: "Comparison, Tools & Reviews (High Intent)", keywords: [] },
      { bucket: "Trends, Updates & Browse Hooks (Discovery)", keywords: [] },
      { bucket: "Core Concepts & Deep-Dive Satellites", keywords: [] }
    ];
    for (const item of scoredKeywords) {
      if (item.intent === "Tutorial") clusters[0].keywords.push(item.keyword);
      else if (item.intent === "Commercial / Review") clusters[1].keywords.push(item.keyword);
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
    const seed = String(args.seed || args.seed_keyword || args.query || args.topic || "").trim();
    if (!seed) throw new Error("Provide a seed keyword or topic for yt_keyword_research.");

    const expandAz = args.expand_az !== false;
    const maxPrefixes = Math.max(0, Math.min(26, Number(args.max_prefixes ?? 10)));
    const prefixes = Array.isArray(args.prefixes) && args.prefixes.length
      ? args.prefixes.slice(0, 26)
      : (maxPrefixes > 10 ? "abcdefghijklmnopqrstuvwxyz".split("").slice(0, maxPrefixes) : DEFAULT_AZ_PREFIXES.slice(0, maxPrefixes));
    const limit = Math.max(10, Math.min(150, Number(args.limit) || 40));

    const queries = [seed, ...(expandAz ? prefixes.map((p) => `${seed} ${p}`) : [])];
    const batches = await Promise.all(queries.map((q) => fetchYouTubeSuggest(q)));

    const kwMap = new Map();
    batches.forEach((list, qIdx) => {
      list.forEach((kw, rankIdx) => {
        const key = kw.toLowerCase();
        const prev = kwMap.get(key);
        const rank = rankIdx + 1;
        if (!prev) {
          kwMap.set(key, { kw, best_rank: qIdx === 0 ? rank : rank + 2, hits: 1 });
        } else {
          prev.hits += 1;
          prev.best_rank = Math.min(prev.best_rank, qIdx === 0 ? rank : rank + 2);
        }
      });
    });

    const source = kwMap.size > 0 ? "youtube_suggest_api" : "offline_seed_fallback";
    if (kwMap.size === 0) {
      const fallbacks = [
        `${seed}`, `how to ${seed}`, `${seed} tutorial`, `${seed} workflow`,
        `${seed} 2026`, `best ${seed} tools`, `${seed} vs alternatives`, `${seed} for beginners`
      ];
      fallbacks.forEach((kw, idx) => kwMap.set(kw.toLowerCase(), { kw, best_rank: idx + 1, hits: 1 }));
    }

    const scored = [...kwMap.values()]
      .map((entry) => classifyKeywordMeta(entry.kw, entry))
      .sort((a, b) => b.opportunity_score - a.opportunity_score)
      .slice(0, limit);

    return {
      success: true,
      seed,
      source,
      note: "Uses first-party YouTube Suggest API position/recurrence as demand proxy; never fabricates exact monthly volume.",
      total_candidates: kwMap.size,
      keywords: scored,
      topic_clusters: buildTopicClusters(seed, scored),
      surface_reference: SURFACE_OBJECTIVES
    };
  }

  function toTitlePhrase(s) {
    return String(s || "").trim().replace(/\b([a-z])([a-z]*)/g, (_, a, b) => {
      if (["to", "in", "on", "of", "for", "and", "the", "a"].includes(a + b)) return a + b;
      return a.toUpperCase() + b;
    }).replace(/^[a-z]/, (c) => c.toUpperCase());
  }

  function buildSurfaceTitles({ topic, primaryKeyword = "", isShort = false, powerWords = ["Complete"] }) {
    const kw = toTitlePhrase(String(primaryKeyword || topic || "Creator Workflow").trim());
    const tp = toTitlePhrase(String(topic || kw).trim());
    const pw = (powerWords && powerWords[0]) || "Complete";

    if (isShort) {
      const shorts = [
        { id: "A", title: `${kw} in 30 Seconds #Shorts`, surface: "Shorts", hook_type: "Urgency" },
        { id: "B", title: `Stop Doing ${kw} Wrong #Shorts`, surface: "Shorts", hook_type: "Contrarian" },
        { id: "C", title: `The ${kw} Trick Nobody Knows #Shorts`, surface: "Browse", hook_type: "Curiosity" }
      ];
      return shorts.map((v) => ({
        ...v,
        title: v.title.slice(0, 60),
        chars: Math.min(v.title.length, 60),
        keyword_pos: Math.max(0, v.title.toLowerCase().indexOf(kw.toLowerCase())),
        mobile_safe: v.title.length <= 48
      }));
    }

    const candidates = [
      { id: "A", title: `Why ${tp} Works Backwards (${pw})`, surface: "Browse", hook_type: "Curiosity" },
      { id: "B", title: `${kw}: Complete Step-by-Step Guide (2026)`, surface: "Search", hook_type: "Authority" },
      { id: "C", title: `7 ${kw} Mistakes Costing You Views`, surface: "Browse", hook_type: "Number" },
      { id: "D", title: `Stop Doing ${kw} Manually (Do This Instead)`, surface: "Mixed", hook_type: "Contrarian" },
      { id: "E", title: `How to Build ${kw} Fast (Full Breakdown)`, surface: "Search", hook_type: "Benefit" }
    ];

    return candidates.map((v) => {
      const trimmed = v.title.slice(0, 70);
      const pos = trimmed.toLowerCase().indexOf(kw.toLowerCase());
      return {
        ...v,
        title: trimmed,
        chars: trimmed.length,
        keyword_pos: pos >= 0 ? pos : 0,
        mobile_safe: trimmed.length <= 68
      };
    });
  }

  function buildHookScript15s({ topic, primaryKeyword = "", isShort = false }) {
    const focus = String(primaryKeyword || topic || "this system").trim();
    if (isShort) {
      return {
        format: "Shorts <1s Pattern-Interrupt + Loop",
        segments: [
          { time: "0.0-1.0s", visual: "Instant finished result / high-contrast transformation", audio: `"Most people waste hours on ${focus} — watch this."` },
          { time: "1.0-22s", visual: "Fast-paced 1.2s cuts showing the exact 3 steps", audio: "Zero filler steps, visual proof on every beat." },
          { time: "22-30s", visual: "Smooth visual match back to frame 0", audio: `"...and that is why..." (loops seamlessly to 0.0s hook)` }
        ]
      };
    }
    return {
      format: "15-Second Long-Form Retention Hook (0:30 >= 70% Target)",
      anti_fluff_rules: [
        "Never open with 'Hey guys welcome back'",
        "Never open with a long logo bumper",
        "Deliver payoff preview before asking for a subscribe"
      ],
      segments: [
        { time: "0-2s", visual_hook: `Show end result / high-stakes outcome of ${focus} immediately`, audio_hook: `"Here is what actually happens when you fix ${focus}."` },
        { time: "2-6s", beat: "Stake", line: `"Most creators lose half their audience before minute one because they miss this setup."` },
        { time: "6-10s", beat: "Credibility Flash", line: `"After breaking down the real data on ${focus}, three changes stood out immediately."` },
        { time: "10-15s", beat: "Explicit Promise", line: `"In the next few minutes, you'll have the exact step-by-step system ready to copy."` }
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

    const schema = {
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
    return schema;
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

  function ytSeoOptimize(args = {}) {
    const topic = String(args.topic || args.primary_keyword || "YouTube Creator Guide").trim();
    const primaryKw = String(args.primary_keyword || topic).trim();
    const secondary = Array.isArray(args.secondary_keywords) ? args.secondary_keywords.filter(Boolean) : [];
    const entities = Array.isArray(args.entities) && args.entities.length
      ? args.entities.filter(Boolean)
      : [primaryKw, ...secondary].filter(Boolean);
    const targetSurface = String(args.target_surface || (args.is_short ? "shorts" : "mixed")).toLowerCase();
    const isShort = Boolean(args.is_short) || targetSurface === "shorts";
    const chapters = Array.isArray(args.chapters) ? args.chapters : [];

    const surfaceTitles = buildSurfaceTitles({ topic, primaryKeyword: primaryKw, isShort });
    const hookScript = buildHookScript15s({ topic, primaryKeyword: primaryKw, isShort });
    const keyMomentsSchema = buildKeyMomentsSchema({
      title: surfaceTitles[0].title,
      description: args.description || `Complete guide to ${primaryKw}.`,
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
    ytKeywordResearch,
    buildSurfaceTitles,
    buildHookScript15s,
    buildKeyMomentsSchema,
    auditSeoAdvanced,
    ytSeoOptimize
  };
})(typeof self !== "undefined" ? self : globalThis);
