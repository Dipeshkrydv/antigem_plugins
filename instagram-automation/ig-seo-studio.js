/**
 * Instagram SEO, Cover/Thumbnail Prompt Studio & Meta Policy Compliance Engine (v1.1.0)
 *
 * Loaded by worker.js via importScripts("ig-seo-studio.js").
 * Zero external dependencies — runs natively inside AntiGem WebView Service Worker.
 *
 * Covers:
 * 1. 2025-2026 Instagram Algorithm & Search SEO (Adam Mosseri signals: Watch Time,
 *    Sends per Reach / DM Shares, Likes per Reach, Saves, Search Keyword indexing, Alt Text SEO).
 * 2. Strict Meta Compliance & Anti-Spam Firewall:
 *    - 3-5 niche hashtags (never 30 spam hashtags).
 *    - Banned / broken / spammy hashtag detector & automatic sanitizer.
 *    - Engagement-bait detector (Meta demotes "tag 5 friends to win", "follow for follow", etc.).
 *    - Third-party watermark warning (TikTok / CapCut / SnapTik demotion protection).
 *    - Unclickable raw URL caption warning (suggests Link in Bio / Story Link Sticker).
 * 3. Instagram Cover & Thumbnail Prompt Studio:
 *    - Reel Covers (9:16 1080x1920) with strict center 4:5 (1080x1350) / 3:4 (1080x1440) / 1:1
 *      Profile Grid Safe-Zone Lock so headlines and faces NEVER crop awkwardly on the IG grid.
 *    - Feed Post / Carousel Covers (4:5 1080x1350 highest mobile real estate, 3:4, 1:1).
 *    - Story Covers (9:16 with top 14% handle bar & bottom 20% reply bar kept clear).
 *    - A/B 3-concept generator for contrasting cover hypotheses.
 * 4. Live Keyword Research, Multi-Source Trend Radar, Carousel Blueprint, Profile SEO Audit,
 *    and Meta-Safe Content Calendar Planner.
 */
(function (global) {
  "use strict";

  // Known Instagram broken, spam-flagged, or engagement-pod hashtags to scrub/warn against.
  const IG_BANNED_OR_FLAGGED_HASHTAGS = new Set([
    "like4like", "l4l", "likesforlikes", "likeforlike", "likeforfollow", "l4f",
    "follow4follow", "f4f", "followforfollow", "followme", "followback", "instafollow",
    "tagsforlikes", "tag4like", "tflers", "spam4spam", "s4s", "shoutout4shoutout",
    "gaintrick", "gainpost", "gaintrain", "sdv", "chuvadeseguidores", "autofollow",
    "mustfollow", "alwaysfollowback", "teamfollowback", "ifb", "followall",
    "babe", "beautyblogger", "boho", "brain", "costumes", "curvy", "date", "dating",
    "desk", "direct", "dm", "elevator", "girlsonly", "gloves", "hardworkpaysoff",
    "hotweather", "humpday", "ig", "instamood", "iphonegraphy", "italiano", "kansas",
    "kickoff", "killingit", "kissing", "lean", "master", "mileycyrus", "milf",
    "mirrorphoto", "models", "nasty", "newyearsday", "nudity", "overnight", "parties",
    "petite", "pornfood", "popular", "pushups", "rate", "ravens", "saltwater",
    "samelove", "selfharm", "single", "singlelife", "skateboarding", "skype",
    "snap", "snapchat", "snowstorm", "sopretty", "stranger", "streetphoto",
    "sunbathing", "swole", "shower", "shit", "tagforlikes", "tanlines", "tgif",
    "todayimwearing", "teens", "teen", "thought", "undies", "valentinesday",
    "workflow", "wtf", "xxx", "youngmodel"
  ]);

  const IG_ENGAGEMENT_BAIT_PATTERNS = [
    { re: /\b(tag|mention)\s+(\d+|three|five|ten|your)\s+(friends?|people|buddies)\s+(to\s+win|below|now)/i, label: "Tag-friends giveaway bait" },
    { re: /\b(follow\s*(for|4)\s*follow|like\s*(for|4)\s*like|f4f|l4l|sub\s*4\s*sub)\b/i, label: "Follow/Like-for-Follow spam" },
    { re: /\b(comment|type)\s+['"]?\w+['"]?\s+(10|20|50|100|\d{2,})\s+times/i, label: "Repetitive comment-spam bait" },
    { re: /\b(like|share|repost)\s+(this|now|immediately)\s+(if\s+you\s+agree|or\s+bad\s+luck|to\s+win)/i, label: "Manipulative engagement bait" },
    { re: /\b(dm|message)\s+me\s+(for\s+free\s+money|guaranteed\s+profit|crypto\s+signals|get\s+rich)/i, label: "High-risk financial DM spam pattern" },
    { re: /\b(buy\s+followers|free\s+followers|10k\s+followers\s+fast|instant\s+likes)\b/i, label: "Inauthentic engagement violation" }
  ];

  const IG_VISUAL_ARCHETYPES = {
    editorial_minimal: {
      name: "Editorial Minimalist Magazine",
      spec: "High-fashion editorial magazine art direction on matte off-white or warm charcoal canvas, crisp Swiss typography hierarchy, single bold hero subject with generous negative space, soft architectural window shadows, shot on Leica Q3 28mm f/2"
    },
    cinematic_creator: {
      name: "Cinematic Creator Documentary",
      spec: "High-contrast cinematic documentary frame, Sony A7R V 35mm f/1.4 GM shallow depth of field, warm tungsten key light against deep obsidian slate backdrop, subtle teal/amber rim light, authentic 35mm film grain"
    },
    tactile_workspace: {
      name: "Tactile Studio Desk & Craft",
      spec: "Overhead flat-lay on warm walnut desk with real physical notebooks, brass clips, matte ceramics, espresso cup, directional natural morning sidelight, authentic soft contact shadows, 85mm macro f/2.8"
    },
    bold_typo_poster: {
      name: "Bold Swiss Graphic Poster",
      spec: "High-impact contemporary Swiss graphic poster aesthetic, bold geometric color blocking, ultra-legible heavy grotesque headline typography, subtle tactile risograph paper grain, crisp studio contrast"
    },
    luxury_macro: {
      name: "Luxury Product Macro",
      spec: "100mm f/2.8 studio macro photography on brushed stone or obsidian slate, sculpted softbox specular highlights, micro-texture clarity, museum-grade restraint, ultra-clean focal isolation"
    },
    warm_analog_film: {
      name: "Warm Kodak Portra Analog",
      spec: "Authentic Kodak Portra 400 medium-format film photography, golden-hour natural sunlight, creamy skin tones, subtle halation, organic lifestyle framing, zero artificial CGI sheen"
    },
    infographic_blueprint: {
      name: "Clean Visual Explainer / Blueprint",
      spec: "Modern editorial visual diagram on textured cream cotton paper or deep midnight slate, clean vector-style callout lines, crisp data contrast, tactile studio lighting, zero messy clutter"
    },
    split_comparison: {
      name: "Before / After Split Contrast",
      spec: "Clean 50/50 split-frame visual comparison contrasting muted desaturated problem state on one side with vibrant well-lit solution state on the other, razor-sharp dividing axis"
    },
    surreal_metaphor: {
      name: "Conceptual Editorial Metaphor",
      spec: "Clever Magritte-inspired conceptual photography metaphor representing an abstract idea through real physical everyday objects, dramatic directional studio lighting, clean minimalist background"
    },
    dark_pro_tech: {
      name: "Dark Modern Creator / Tech",
      spec: "Sleek matte dark obsidian and graphite studio environment with subtle warm amber and crisp ice-white rim accents, razor-sharp product/creator focus, zero cheesy neon clichés"
    }
  };

  function normalizeTag(raw) {
    const cleaned = String(raw || "")
      .trim()
      .replace(/^#+/, "")
      .replace(/[^a-zA-Z0-9_\u0900-\u097F\u00C0-\u024F]/g, "");
    return cleaned ? `#${cleaned}` : "";
  }

  function isBannedHashtag(tag) {
    const key = String(tag || "").replace(/^#+/, "").trim().toLowerCase();
    return Boolean(key && IG_BANNED_OR_FLAGGED_HASHTAGS.has(key));
  }

  function sanitizeHashtags(rawList = [], { max = 5 } = {}) {
    const list = Array.isArray(rawList)
      ? rawList
      : String(rawList || "").split(/[\s,]+/);
    const clean = [];
    const removed = [];
    const seen = new Set();
    for (const item of list) {
      const tag = normalizeTag(item);
      if (!tag || tag.length < 3) continue;
      const low = tag.toLowerCase();
      if (seen.has(low)) continue;
      seen.add(low);
      if (isBannedHashtag(tag)) {
        removed.push({ tag, reason: "Flagged/banned or spam-pod Instagram hashtag" });
        continue;
      }
      clean.push(tag);
    }
    const capped = clean.slice(0, Math.max(1, Math.min(10, Number(max) || 5)));
    const trimmed = clean.slice(capped.length);
    return { hashtags: capped, removed_banned: removed, trimmed_excess: trimmed };
  }

  const SHORT_KEEP_TOKENS = new Set(["ai", "ux", "ui", "3d", "vr", "ar", "pr", "hr", "fx", "ml", "ig", "fb", "js", "ts", "ad"]);

  function extractCoreWords(topic) {
    const stop = new Set([
      "the", "and", "for", "with", "that", "this", "from", "your", "about",
      "how", "why", "what", "when", "into", "over", "more", "most", "best",
      "tips", "guide", "post", "instagram", "insta", "many", "long", "should",
      "does", "free", "make", "get", "use", "using", "add", "adding", "find",
      "rank", "ranking", "are", "can", "will", "here", "actually", "works",
      "really", "need", "want", "just", "also", "only", "their", "them",
      "then", "than", "been", "being", "have", "has", "had", "did", "not",
      "but", "all", "any", "our", "out", "off", "new", "now", "way", "one",
      "two", "top", "app", "apps", "people", "complete", "playbook", "views",
      "kaise", "kare", "mein", "aur", "hai", "kya", "for", "2025", "2026"
    ]);
    return String(topic || "")
      .toLowerCase()
      .replace(/[^a-z0-9\s\u0900-\u097F]/g, " ")
      .split(/\s+/)
      .filter((w) => (w.length >= 3 || SHORT_KEEP_TOKENS.has(w)) && !stop.has(w) && !/^\d+$/.test(w));
  }

  function titleToken(w) {
    if (SHORT_KEEP_TOKENS.has(w) || w === "seo" || w === "ugc" || w === "roi" || w === "cta" || w === "b2b") {
      return w.toUpperCase();
    }
    return w.charAt(0).toUpperCase() + w.slice(1);
  }

  function buildTopicHashtags(topic, niche = "", format = "reel", customTags = []) {
    const baseWords = extractCoreWords(topic);
    const nicheWords = extractCoreWords(niche);
    const camel = (arr) => arr.slice(0, 3).map(titleToken).join("");

    const candidates = [...(Array.isArray(customTags) ? customTags : [])];
    if (baseWords.length >= 2) candidates.push(`#${camel(baseWords.slice(0, 3))}`);
    if (baseWords.length >= 2) candidates.push(`#${camel(baseWords.slice(0, 2))}`);
    if (nicheWords.length >= 1) candidates.push(`#${camel(nicheWords.slice(0, 2))}`);
    if (baseWords[0] && nicheWords[0] && baseWords[0] !== nicheWords[0]) {
      candidates.push(`#${camel([nicheWords[0], baseWords[0]])}`);
    }
    if (baseWords[0]) candidates.push(`#${titleToken(baseWords[0])}Tips`);
    if (baseWords[0]) candidates.push(`#${titleToken(baseWords[0])}Strategy`);

    const formatDefaults = {
      reel: ["#ReelsSEO", "#ReelsTips", "#CreatorGrowth", "#ContentStrategy"],
      carousel: ["#CarouselDesign", "#VisualLearning", "#CreatorTips"],
      photo: ["#VisualStorytelling", "#DailyInsights", "#CreatorMindset"],
      story: ["#BehindTheScenes", "#DailyUpdate"]
    };
    for (const d of formatDefaults[format] || formatDefaults.reel) candidates.push(d);

    return sanitizeHashtags(candidates, { max: 5 });
  }

  function getAspectSpec(format = "reel", requestedAspect = "") {
    const f = String(format || "reel").toLowerCase();
    const a = String(requestedAspect || "").trim();
    if (a === "9:16" || f === "reel" || f === "story") {
      return {
        aspect_ratio: "9:16",
        flow_aspect_ratio: "9:16",
        pixel_target: "1080x1920",
        safe_zone_rule:
          f === "story"
            ? "STORY SAFE ZONE: Keep top 14% (260px) clear for username/progress bar and bottom 20% (380px) clear for reply/send bar. Center focal subject and text inside the middle 66% vertical band."
            : "REEL COVER + PROFILE GRID SAFE ZONE: Compose full 9:16 (1080x1920) vertical frame, BUT lock the headline typography, faces, and focal point strictly inside the CENTER 4:5 (1080x1350) and 1:1 (1080x1080) safe box — keeping top 18% and bottom 22% free of text so nothing ever crops on the 3:4 / 1:1 Instagram Profile Grid or behind Reels UI icons."
      };
    }
    if (a === "3:4") {
      return {
        aspect_ratio: "3:4",
        flow_aspect_ratio: "3:4",
        pixel_target: "1080x1440",
        safe_zone_rule:
          "3:4 VERTICAL GRID SAFE ZONE: Keep 10% quiet margin on all four edges so headline and subject sit balanced in Instagram's 3:4 profile grid."
      };
    }
    if (a === "1:1") {
      return {
        aspect_ratio: "1:1",
        flow_aspect_ratio: "1:1",
        pixel_target: "1080x1080",
        safe_zone_rule:
          "1:1 SQUARE SAFE ZONE: Center focal hierarchy with 10% generous edge breathing room and crisp high-contrast legibility on mobile screens."
      };
    }
    // Default feed / carousel = 4:5 (highest mobile feed real estate on Instagram!)
    return {
      aspect_ratio: "4:5",
      flow_aspect_ratio: "3:4", // Google Flow's closest portrait ratio (easily fits IG 4:5/3:4!)
      pixel_target: "1080x1350",
      safe_zone_rule:
        "4:5 PORTRAIT FEED / CAROUSEL SAFE ZONE: Maximize vertical mobile presence while keeping headline and key subject inside the center 1:1 core with 10% side margins so profile-grid thumbnails stay razor-sharp."
    };
  }

  function buildInstagramCoverPrompt(args = {}) {
    const topic = String(args.topic || args.title || "Creator Growth Strategy").trim();
    const format = String(args.format || args.post_type || "reel").toLowerCase();
    const aspectSpec = getAspectSpec(format, args.aspect_ratio || "");
    const rawHook = String(args.title_hook || args.hook || args.title || topic)
      .replace(/#[a-zA-Z\u0900-\u097F][\w\u0900-\u097F]*/g, "")
      .replace(/[^\w\s\u0900-\u097F#!?:'’-]/g, " ")
      .replace(/\s+/g, " ")
      .trim();
    const words = rawHook.split(/\s+/).filter(Boolean);
    const shortHook = (words.slice(0, 4).join(" ") || "STOP DOING THIS").toUpperCase();
    const subline = String(args.subtitle || "").trim() || (words.length > 4 ? words.slice(4, 9).join(" ") : "");
    const archKey = args.archetype && IG_VISUAL_ARCHETYPES[args.archetype]
      ? args.archetype
      : (format === "carousel" ? "editorial_minimal" : format === "photo" ? "warm_analog_film" : "cinematic_creator");
    const arch = IG_VISUAL_ARCHETYPES[archKey];
    const cleanArtwork = Boolean(args.no_text || args.text_mode === "clean_artwork");
    const brandPalette = String(args.brand_palette || "").trim();

    const textBlock = cleanArtwork
      ? "CLEAN VISUAL ONLY: Strictly zero text, zero letters, zero logos, zero watermarks — leave clean open breathing space in the center-upper safe zone."
      : [
          `COVER TYPOGRAPHY (Human Editorial Quality — Mobile Scroll-Stopper):`,
          `Render ONLY 1 bold, ultra-readable headline "${shortHook}" in heavyweight clean sans-serif / editorial display type with strong background contrast (soft directional scrim behind letters so it reads effortlessly at 120px profile-grid thumbnail size).`,
          subline ? `Optional crisp micro-kicker "${subline}" above or below at 35% of headline height — zero crowded badges, zero glowing neon outline clichés, zero AI-slop stickers.` : "Strictly no extra sub-badges, no clutter, no tiny unreadable body text."
        ].join(" ");

    const formatLabel = args.slide_label
      ? String(args.slide_label)
      : format === "reel" ? "Reel Cover" : format === "carousel" ? "Carousel Slide 1 Cover" : format === "story" ? "Story Visual" : "Feed Post";

    const prompt = [
      `Magazine-grade Instagram ${formatLabel} (${aspectSpec.aspect_ratio} aspect ratio, ${aspectSpec.pixel_target}).`,
      `ART DIRECTION (${arch.name}): ${arch.spec}.`,
      `SUBJECT & STORY: Visually compelling, instantly understandable scene depicting "${topic}" with an unmistakable single focal point, rich natural micro-texture, and strong figure-ground separation.`,
      brandPalette ? `COLOR PALETTE: Harmonized restrained palette anchored in ${brandPalette}.` : "",
      textBlock,
      aspectSpec.safe_zone_rule,
      "Zero watermarks, zero TikTok/CapCut/Instagram UI icons, zero distorted hands or gibberish background text."
    ].filter(Boolean).join(" ");

    return {
      success: true,
      format,
      topic,
      title_hook: shortHook,
      subtitle: subline || null,
      archetype: archKey,
      archetype_name: arch.name,
      aspect_ratio: aspectSpec.aspect_ratio,
      flow_aspect_ratio: aspectSpec.flow_aspect_ratio,
      pixel_target: aspectSpec.pixel_target,
      grid_safe_zone: aspectSpec.safe_zone_rule,
      ai_image_model_prompt: prompt,
      recommended_tool: "deepx_ig_generate_cover (built-in DeepX Google Flow Nano Banana 3 -> 2.1 -> Pro -> 2 Lite)",
      available_archetypes: Object.keys(IG_VISUAL_ARCHETYPES)
    };
  }

  function trimWords(str, maxLen = 100) {
    const clean = String(str || "").replace(/\s+/g, " ").trim();
    if (clean.length <= maxLen) return clean;
    const cut = clean.slice(0, maxLen + 1);
    const lastSpace = cut.lastIndexOf(" ");
    return (lastSpace > Math.floor(maxLen * 0.55) ? cut.slice(0, lastSpace) : clean.slice(0, maxLen)).replace(/[,:;–—-]+$/, "").trim();
  }

  function buildInstagramCoverABPrompts(args = {}) {
    const topic = String(args.topic || args.title || "Instagram Growth").trim();
    const format = String(args.format || "reel").toLowerCase();
    const rawWords = String(args.title_hook || topic).replace(/#[\w]+/g, "").trim().split(/\s+/).filter(Boolean);
    const coreWords = extractCoreWords(topic);
    const coreTwo = (coreWords.slice(0, 2).join(" ") || rawWords.slice(0, 2).join(" ") || "THIS").toUpperCase();
    const shortA = (rawWords.slice(0, 3).join(" ") || "THE REAL REASON").toUpperCase();
    const shortB = `${coreTwo} EXPLAINED`.toUpperCase();
    const shortC = `${coreTwo} TRUTH`.toUpperCase();

    const concepts = [
      {
        variant: "A",
        hypothesis: "Cinematic Human / Focal Emotion Hook — stops fast scroll in Reels & Explore",
        ...buildInstagramCoverPrompt({ ...args, topic, format, archetype: "cinematic_creator", title_hook: args.title_hook || shortA })
      },
      {
        variant: "B",
        hypothesis: "Editorial Minimalist Statement — ultra-clean luxury profile grid aesthetic & high saves",
        ...buildInstagramCoverPrompt({ ...args, topic, format, archetype: "editorial_minimal", title_hook: shortB })
      },
      {
        variant: "C",
        hypothesis: "Visual Metaphor / Split Contrast — instant curiosity gap without clickbait",
        ...buildInstagramCoverPrompt({ ...args, topic, format, archetype: "split_comparison", title_hook: shortC })
      }
    ];

    return {
      success: true,
      topic,
      format,
      variants: concepts,
      tip: "Pick the variant that reads cleanest at tiny 110px profile-grid thumbnail size AND fits your Instagram feed aesthetic. Generate with deepx_ig_generate_cover."
    };
  }

  function cleanTopicPhrase(raw) {
    return String(raw || "")
      .trim()
      .replace(/^(show hn|ask hn|tell hn|launch hn|til|eli5|ysk)\s*:\s*/i, "")
      .replace(/\s*\[(video|pdf|audio|image|pics?)\]\s*/gi, " ")
      .replace(/^(how to|why|what is|guide to|tips for|the truth about)\s+/i, "")
      .replace(/\s+/g, " ")
      .trim() || String(raw || "Content Strategy").trim();
  }

  function hashSeed(str) {
    let h = 2166136261;
    const s = String(str || "");
    for (let i = 0; i < s.length; i++) {
      h ^= s.charCodeAt(i);
      h = Math.imul(h, 16777619);
    }
    return Math.abs(h);
  }

  function buildTrendHook(rawTitle, idx = 0) {
    const clean = trimWords(cleanTopicPhrase(rawTitle).replace(/\([^)]{8,}\)/g, "").trim(), 62);
    const templates = [
      { style: "breaking_explainer", text: `Everyone is talking about ${clean} — here is what actually matters in 30 seconds.` },
      { style: "curiosity_gap", text: `Wait until you see what just happened with ${clean} — most people missed this part.` },
      { style: "contrarian", text: `Why ${clean} is blowing up right now (and the hidden takeaway nobody noticed).` },
      { style: "save_breakdown", text: `Save this quick ${clean} breakdown before it hits everyone's feed tomorrow.` },
      { style: "story_open", text: `${clean} just changed the game — here is the simple version you can actually use.` }
    ];
    const pick = templates[idx % templates.length];
    return {
      style: pick.style,
      hook: pick.text.length <= 122 ? pick.text : trimWords(pick.text, 118) + "..."
    };
  }

  function buildHookVariants(topic, primaryKeyword, format = "reel", langMode = "en", preferredStyle = "") {
    const kw = cleanTopicPhrase(primaryKeyword || topic);
    const shortKw = trimWords(kw, 48);
    const hasYear = /\b202\d\b/.test(shortKw);
    const yearSuffix = hasYear ? "" : " in 2026";

    const catalogs = {
      en: [
        { style: "contrarian", trigger: "Pattern-Interrupt Truth", text: `Stop guessing ${shortKw} — the algorithm rewards 1 completely different signal${yearSuffix}.` },
        { style: "mistake_cost", trigger: "Loss Aversion Hook", text: `This quiet ${shortKw} mistake is capping 90% of your Reels reach without a warning.` },
        { style: "curiosity_gap", trigger: "Open-Loop Curiosity", text: `Nobody explains why ${shortKw} suddenly stalls at 200 views — until you check this.` },
        { style: "numbered_blueprint", trigger: "Save-Worthy System", text: format === "carousel" ? `Save this 5-step ${shortKw} blueprint before publishing your next post.` : `The 3-step ${shortKw} formula I wish I had before uploading my last 50 Reels.` },
        { style: "insider_mechanism", trigger: "Search Index Secret", text: `How Instagram Search actually ranks ${shortKw}${yearSuffix} (not hashtags alone).` },
        { style: "transformation", trigger: "Before / After Proof", text: `One small ${shortKw} shift turned flat follower views into non-follower Explore reach.` },
        { style: "story_open", trigger: "Direct Creator Hook", text: `If your ${shortKw} videos get views but zero saves or sends, watch the first 10 seconds.` }
      ],
      hinglish: [
        { style: "contrarian", trigger: "Pattern-Interrupt Truth", text: `${shortKw} me purane tricks band karo — 2026 algorithm ab bilkul alag signal dekhta hai.` },
        { style: "mistake_cost", trigger: "Loss Aversion Hook", text: `Ek chhoti si ${shortKw} galti aapki Reels reach ko 200 views par rok deti hai.` },
        { style: "curiosity_gap", trigger: "Open-Loop Curiosity", text: `${shortKw} par sab baat karte hain, par asli ranking factor koi nahi batata.` },
        { style: "numbered_blueprint", trigger: "Save-Worthy System", text: `Apne next upload se pehle yeh 3-step ${shortKw} blueprint Save kar lo.` },
        { style: "insider_mechanism", trigger: "Search Index Secret", text: `Instagram Search 2026 me ${shortKw} videos ko kaise rank karta hai? Real breakdown.` },
        { style: "transformation", trigger: "Before / After Proof", text: `Sirf ek ${shortKw} tweak se non-follower Explore aur DM Sends 3x badh sakte hain.` },
        { style: "story_open", trigger: "Direct Creator Hook", text: `Agar ${shortKw} Reels par views aate hain par Saves nahi — pehle 10 second zaroor dekho.` }
      ],
      hi: [
        { style: "contrarian", trigger: "Pattern-Interrupt Truth", text: `${shortKw} के पुराने तरीके छोड़ें — 2026 एल्गोरिदम अब एक अलग सिग्नल देखता है।` },
        { style: "mistake_cost", trigger: "Loss Aversion Hook", text: `${shortKw} की यह 1 छोटी गलती आपकी Reel की Reach को 200 व्यूज़ पर रोक देती है।` },
        { style: "curiosity_gap", trigger: "Open-Loop Curiosity", text: `${shortKw} में असली रैंकिंग सीक्रेट कोई नहीं बताता — इसे अभी समझें।` },
        { style: "numbered_blueprint", trigger: "Save-Worthy System", text: `अगली वीडियो अपलोड करने से पहले यह 3-स्टेप ${shortKw} गाइड Save कर लें।` },
        { style: "insider_mechanism", trigger: "Search Index Secret", text: `2026 में Instagram Search ${shortKw} वीडियो को कैसे रैंक करता है? पूरा सच।` },
        { style: "transformation", trigger: "Before / After Proof", text: `सिर्फ एक ${shortKw} बदलाव से आपकी Reel नए दर्शकों तक पहुँच सकती है।` },
        { style: "story_open", trigger: "Direct Creator Hook", text: `अगर ${shortKw} वीडियो पर Saves और Sends नहीं आ रहे, तो पहले 10 सेकंड ज़रूर देखें।` }
      ]
    };

    const list = catalogs[langMode] || catalogs.en;
    const pref = String(preferredStyle || "").toLowerCase();
    const startIdx = pref && list.some((x) => x.style === pref)
      ? list.findIndex((x) => x.style === pref)
      : format === "carousel"
        ? list.findIndex((x) => x.style === "numbered_blueprint")
        : hashSeed(kw) % list.length;

    const ordered = [...list.slice(startIdx), ...list.slice(0, startIdx)];
    return ordered.slice(0, 5).map((item, idx) => {
      const clean = item.text.length <= 122 ? item.text : trimWords(item.text, 118) + "...";
      return {
        rank: idx + 1,
        style: item.style,
        trigger: item.trigger,
        hook: clean,
        chars: clean.length,
        fits_before_more_fold: clean.length <= 125
      };
    });
  }

  function buildTieredHashtags(topic, niche = "", format = "reel", customTags = [], extraKeywords = []) {
    const baseWords = extractCoreWords(topic);
    const nicheWords = extractCoreWords(niche);
    const extraTags = [];
    for (const phrase of extraKeywords.slice(0, 5)) {
      const w = extractCoreWords(phrase);
      if (w.length >= 2) extraTags.push("#" + w.slice(0, 2).map(titleToken).join(""));
    }
    const result = buildTopicHashtags(topic, niche, format, [...(Array.isArray(customTags) ? customTags : []), ...extraTags]);
    const tags = result.hashtags;
    return {
      ...result,
      tiers: {
        core_topic: tags.slice(0, 1),
        niche_mid_volume: tags.slice(1, 3),
        discovery_intent: tags.slice(3, 5)
      },
      entity_tokens: [...new Set([...baseWords, ...nicheWords])].slice(0, 6)
    };
  }

  async function generateInstagramSeo(args = {}) {
    const topic = String(args.topic || "Smart Content Strategy").trim();
    const niche = String(args.niche || args.category || "").trim();
    const format = String(args.format || args.post_type || "reel").toLowerCase();
    const language = String(args.language || "English").trim();
    const langLow = language.toLowerCase();
    const isHindi = /^hi(ndi)?\b|देवनागरी/.test(langLow);
    const isHinglish = /hinglish|hindi\s*\+\s*eng|roman\s*hindi/.test(langLow);
    const langMode = isHindi ? "hi" : isHinglish ? "hinglish" : "en";
    const tone = String(args.tone || "authentic_expert").trim();
    const primaryKeyword = String(args.primary_keyword || topic).trim();
    const cleanKw = cleanTopicPhrase(primaryKeyword);

    // Optional ultra-fast live Google + YouTube Video Search autocomplete enrichment (fail-safe 3.5s)
    let liveVideoQueries = [];
    if (args.live_keywords === true) {
      const region = String(args.region || "US").toUpperCase();
      const shortSeed = extractCoreWords(cleanKw).slice(0, 3).join(" ") || cleanKw;
      const [gTxt, ytTxt] = await Promise.all([
        fetchTextSafe(`https://suggestqueries.google.com/complete/search?client=firefox&hl=en&gl=${encodeURIComponent(region)}&q=${encodeURIComponent(shortSeed + " instagram")}`, 3500),
        fetchTextSafe(`https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&hl=en&gl=${encodeURIComponent(region)}&q=${encodeURIComponent(shortSeed)}`, 3500)
      ]);
      const set = new Set();
      for (const raw of [ytTxt, gTxt]) {
        if (!raw) continue;
        try {
          const parsed = JSON.parse(raw);
          if (Array.isArray(parsed) && Array.isArray(parsed[1])) {
            for (const q of parsed[1].slice(0, 6)) {
              const s = String(q || "").trim();
              if (s && s.length <= 65) set.add(s);
            }
          }
        } catch (_) {}
      }
      liveVideoQueries = [...set].slice(0, 8);
    }

    const hookVariants = buildHookVariants(topic, primaryKeyword, format, langMode, args.hook_style || "");
    const hookCandidate = args.hook ? String(args.hook).trim() : hookVariants[0].hook;
    const hookLine = hookCandidate.length <= 122 ? hookCandidate : trimWords(hookCandidate, 118) + "...";

    const takeaways = Array.isArray(args.key_takeaways) && args.key_takeaways.length
      ? args.key_takeaways.slice(0, 5)
      : isHindi
        ? [
            `पहले 3 सेकंड में "${cleanKw}" बोलें और स्क्रीन के बीच में साफ टेक्स्ट दिखाएं (Instagram Search ASR + OCR इंडेक्सिंग)।`,
            "हर 2–3 सेकंड में विज़ुअल बीट बदलें ताकि औसत वॉच-टाइम और रीप्ले बढ़ें।",
            "आखिर में एक Save करने लायक चेकलिस्ट या फ्रेमवर्क दिखाएं जिसे लोग दोस्तों को Send करें।"
          ]
        : isHinglish
          ? [
              `Pehle 3 seconds me "${cleanKw}" clearly bolo aur center safe-zone me bold text dikhao (IG Search ASR + OCR indexing).`,
              "Har 2-3 seconds me visual change ya proof dikhao taaki Watch Time aur Replays 100%+ jaayein.",
              "End me 1 Save-worthy framework do jise log apne creator doston ko DM me Send karein."
            ]
          : [
              `Speak "${cleanKw}" in the first 3 seconds and mirror it in center-safe on-screen text (Instagram indexes both ASR audio & OCR text).`,
              "Cut or shift visuals every 2–3 seconds to crush 3-second drop-off and lift average Watch Time.",
              "Close with 1 concrete save-worthy step and a seamless loop back to your opening visual."
            ];

    const bodyLines = takeaways.map((pt, i) => `${i + 1}. ${String(pt).trim()}`);
    const sendSaveCta = isHindi
      ? format === "carousel"
        ? "इसे बाद के लिए Save करें और उस दोस्त को Send करें जिसे इसकी ज़रूरत है। कौन-सी स्लाइड सबसे उपयोगी लगी?"
        : "यह Reel उस दोस्त को Send करें जो इस पर काम कर रहा है, और Save कर लें ताकि अगला वीडियो अपलोड करते समय याद रहे। आपकी सबसे बड़ी चुनौती क्या है?"
      : isHinglish
        ? format === "carousel"
          ? "Is carousel ko Save kar lo aur apne teammate ko Send karo. Kaunsi slide sabse useful lagi?"
          : "Yeh Reel us dost ko DM me Send karo jo is par kaam kar raha hai, aur next upload ke liye Save kar lo. Sabse bada challenge kya lagta hai?"
        : format === "carousel"
          ? "Save this breakdown before your next upload, and send it to a teammate who needs it. Which slide clicked most?"
          : "Save this for your next upload and send it to a friend building right now — which step are you fixing first?";

    const tagResult = buildTieredHashtags(topic, niche, format, args.hashtags || [], liveVideoQueries);
    const hashtags = tagResult.hashtags;

    const caption = [
      hookLine,
      "",
      ...bodyLines,
      "",
      sendSaveCta,
      "",
      hashtags.join(" ")
    ].join("\n").slice(0, 2190);

    // Instagram Accessibility Alt Text SEO (indexed by IG Search!)
    const altBase = `${format === "carousel" ? "Visual guide slides" : format === "reel" ? "Vertical 9:16 Reel cover" : "Editorial photo"} showing ${cleanKw}${niche ? ` for ${niche}` : ""}`;
    const altText = trimWords(altBase, 100);

    const coverTitleSeed = args.title_hook || cleanKw.split(/\s+/).slice(0, 4).join(" ").toUpperCase();
    const cover = buildInstagramCoverPrompt({
      topic,
      format,
      title_hook: coverTitleSeed,
      aspect_ratio: args.aspect_ratio || (format === "reel" ? "9:16" : "4:5")
    });

    const firstComment = args.link_cta
      ? `Want the full breakdown? Tap the link in bio or comment "${String(args.link_cta).slice(0, 30)}" and I will point you straight to it.`
      : isHindi
        ? `पिन किया गया सवाल: ${cleanKw} में अभी सबसे ज़्यादा दिक्कत किस स्टेप पर आ रही है? नीचे बताएं, मैं हर कमेंट का जवाब दूँगा।`
        : isHinglish
          ? `Pinned sawal: ${cleanKw} me aapko abhi sabse mushkil step kaunsa lag raha hai? Niche batao, main reply karunga.`
          : `Pinned question: which step of ${cleanKw} is slowing you down right now? Drop it below — replying to everyone in the first hour.`;

    const coreTopics = extractCoreWords(`${cleanKw} ${niche}`).slice(0, 4).map(titleToken);
    const semanticKeywords = [...new Set([
      cleanKw,
      ...liveVideoQueries.slice(0, 5),
      /\b202\d\b/.test(cleanKw) ? `${cleanKw.replace(/\s*\b202\d\b/g, "").trim()} algorithm` : `${cleanKw} 2026`,
      `${cleanKw} tips`,
      niche ? `${cleanKw} ${niche}` : `${cleanKw} strategy`
    ].filter(Boolean))].slice(0, 8);

    const spokenKeywordCues = [
      `[0-3s ASR Lock] Speak "${cleanKw}" clearly in your opening sentence (Instagram auto-transcribes speech directly into Search).`,
      `[10-20s Semantic Echo] Naturally weave "${semanticKeywords[1] || coreTopics[0] || cleanKw}" + "${coreTopics[1] || "Instagram Search"}" mid-clip.`,
      `[28-35s Close Loop] Repeat "${cleanKw}" once in your final takeaway and align auto-captions inside the center 4:5 safe zone.`
    ];
    const onScreenTextHook = trimWords(cover.title_hook, 38);
    const reelTopicTags = [...new Set([niche || cleanKw, ...coreTopics, format === "reel" ? "Video & Reels" : "Visual Guides"].filter(Boolean))].slice(0, 3);

    const reelSeoBlueprint = format === "reel" ? [
      { window: "0.0-1.5s", beat: "Visual Pattern Interrupt + OCR/ASR Hook", action: `Flash bold center-safe text "${onScreenTextHook}" while speaking "${cleanKw}" immediately (no "hey guys" intro).` },
      { window: "1.5-4.5s", beat: "Open-Loop Curiosity Promise", action: `Deliver hook: "${trimWords(hookLine, 95)}" to stop the 3-second swipe-away.` },
      { window: "4.5-24s", beat: "High-Density Value Beats (2-3s visual cuts)", action: `Walk through ${takeaways.length} crisp visual proofs; weave semantic keywords (${semanticKeywords.slice(0, 3).join(", ")}).` },
      { window: "24-34s", beat: "Save-Worthy Visual Summary Frame", action: "Hold a clean 3-line summary visual for 2.5s so viewers pause/screenshot/Save (boosts Watch Time + Saves)." },
      { window: "34-40s", beat: "DM-Send Trigger + Seamless Loop", action: "Say a natural 'Send this to someone working on this' cue and finish on a bridging phrase that loops seamlessly into 0.0s." }
    ] : undefined;

    const storyReshareCopy = isHindi
      ? `नई ${format === "reel" ? "Reel" : "पोस्ट"} लाइव है — ${cleanKw} का पूरा ब्रेकडाउन अभी देखें 👇`
      : isHinglish
        ? `Nayi ${format === "reel" ? "Reel" : "Post"} live hai — ${cleanKw} ka real breakdown dekhna mat bhoolna 👇`
        : `New ${format === "reel" ? "Reel" : "Post"} is live — full ${cleanKw} breakdown (tap to watch) 👇`;

    const audit = auditInstagramCaption({ caption, alt_text: altText, format, primary_keyword: cleanKw });

    return {
      success: true,
      format,
      language,
      tone,
      primary_keyword: primaryKeyword,
      above_fold_hook: hookLine,
      above_fold_chars: hookLine.length,
      hook_variants: hookVariants,
      semantic_keywords: semanticKeywords,
      live_video_queries: liveVideoQueries.length ? liveVideoQueries : undefined,
      on_screen_text_hook: onScreenTextHook,
      spoken_keyword_cues: spokenKeywordCues,
      reel_topic_tags: reelTopicTags,
      reel_seo_blueprint: reelSeoBlueprint,
      watch_time_pacing_tips: format === "reel" ? [
        "0-1.5s: Zero slow intros ('Hey guys'); start mid-motion with bold center-safe OCR text matching your spoken keyword.",
        "2-24s: Change framing, B-roll, or on-screen highlight every 2-3s to maximize average watch percentage.",
        "End: Seamless verbal/visual loop + 2.5s saveable summary frame to drive Replays, Saves, and DM Sends."
      ] : undefined,
      search_entity_map: {
        surface_1_spoken_asr: cleanKw,
        surface_2_on_screen_ocr: onScreenTextHook,
        surface_3_caption_line1: hookLine,
        surface_4_alt_text: altText,
        surface_5_tiered_hashtags: tagResult.tiers
      },
      caption,
      caption_chars: caption.length,
      hashtags,
      hashtag_tiers: tagResult.tiers,
      removed_unsafe_hashtags: tagResult.removed_banned,
      alt_text: altText,
      first_comment_idea: firstComment,
      pinned_comment_strategy: "Post first_comment_idea within 60 seconds of publishing and Pin it to kickstart authentic 2-way comments.",
      story_reshare_copy: storyReshareCopy,
      cover_prompt: cover.ai_image_model_prompt,
      cover_spec: {
        aspect_ratio: cover.aspect_ratio,
        pixel_target: cover.pixel_target,
        grid_safe_zone: cover.grid_safe_zone
      },
      algorithm_checklist: [
        "Above-the-fold hook fits cleanly under 125 chars before '...more' (5 ranked A/B variants included)",
        "All 5 Instagram Search surfaces aligned (Spoken ASR, On-Screen OCR, Caption Line 1, Alt Text, 3-5 Tiered Hashtags)",
        "Zero banned/spam-pod hashtags, zero engagement bait, zero unclickable raw URLs",
        "Engineered for Adam Mosseri's top 2026 signals: Watch Time + Replays, Sends per Reach (DM shares), and Saves",
        "9:16 Profile-Grid-Safe Cover keeps headline & face locked inside center 4:5 / 1:1 band"
      ],
      best_posting_windows: [
        "Morning commute: 08:00–09:30 local audience time",
        "Midday break: 12:00–13:30 local audience time",
        "Evening prime: 18:30–21:00 local audience time"
      ],
      audit_preview: {
        seo_score: audit.seo_score,
        compliance_status: audit.compliance_status,
        distribution_tier: audit.distribution_tier,
        scorecard: audit.scorecard
      }
    };
  }

  function buildAutoFixedCaption(rawCaption, safeTags) {
    let text = String(rawCaption || "").replace(/\r\n/g, "\n").trim();
    if (!text) return "";
    // Replace unclickable raw URLs with clean Link in bio pointer
    text = text.replace(/https?:\/\/\S+|www\.\S+/gi, "Link in bio");
    // Strip all hashtags from body so we can append 3-5 clean ones cleanly at the bottom
    text = text.replace(/#[\w\u0900-\u097F]+/g, "").replace(/[ \t]{2,}/g, " ").trim();
    // Break dense single-line walls of text into crisp mobile paragraphs
    let lines = text.split("\n").map((l) => l.trim()).filter(Boolean);
    if (lines.length === 1 && lines[0].length > 125) {
      const sents = lines[0].split(/(?<=[.!?।])\s+/).filter(Boolean);
      if (sents.length >= 2) {
        lines = [trimWords(sents[0], 120), sents.slice(1).join(" ")];
      } else {
        const cut = trimWords(lines[0], 115);
        const rest = lines[0].slice(cut.length).trim();
        lines = rest ? [cut, rest] : [cut];
      }
    } else if (lines[0] && lines[0].length > 125) {
      const cut = trimWords(lines[0], 118);
      const rest = lines[0].slice(cut.length).trim();
      lines[0] = cut;
      if (rest) lines.splice(1, 0, rest);
    }
    const cleanBody = lines.join("\n\n").trim();
    const tagLine = Array.isArray(safeTags) && safeTags.length ? `\n\n${safeTags.slice(0, 5).join(" ")}` : "";
    return `${cleanBody}${tagLine}`.slice(0, 2200).trim();
  }

  function auditInstagramCaption(args = {}) {
    const caption = typeof args === "string" ? args : String(args.caption || "");
    const altText = typeof args === "object" && args ? String(args.alt_text || "").trim() : "";
    const format = typeof args === "object" && args ? String(args.format || args.post_type || "reel").toLowerCase() : "reel";
    const filenameHint = typeof args === "object" && args ? String(args.media_filename || args.media_path || "") : "";
    const primaryKeyword = typeof args === "object" && args ? String(args.primary_keyword || "").trim() : "";

    const lines = caption.split("\n").map((l) => l.trim()).filter(Boolean);
    const firstLine = lines[0] || "";
    const words = caption.trim().split(/\s+/).filter(Boolean);
    const rawHashtags = caption.match(/#[\w\u0900-\u097F]+/g) || [];
    const urls = caption.match(/https?:\/\/\S+|www\.\S+/gi) || [];
    const mentions = caption.match(/@[a-zA-Z0-9._]+/g) || [];

    let score = 100;
    const dim = {
      hook_stop_power: 100,
      search_index_strength: 100,
      sends_and_saves_magnet: 100,
      hashtag_precision: 100,
      mobile_readability: 100,
      meta_policy_safety: 100
    };
    const penalties = [];
    const warnings = [];
    const suggestions = [];
    let policyRisk = false;

    if (!caption.trim()) {
      score -= 35;
      dim.hook_stop_power = 10;
      dim.search_index_strength = 10;
      penalties.push("Empty caption (-35): Instagram Search indexes caption keywords; blank captions lose Search & Explore discovery.");
    }
    if (caption.length > 2200) {
      score -= 30;
      dim.mobile_readability -= 40;
      penalties.push(`Caption exceeds Instagram's 2,200-character limit (${caption.length} chars) (-30). Trim by ${caption.length - 2200} chars.`);
    }
    if (firstLine.length > 125) {
      score -= 12;
      dim.hook_stop_power -= 30;
      penalties.push(`Line 1 is ${firstLine.length} chars (>125) (-12): Instagram truncates hooks after ~125 chars with '...more'.`);
      suggestions.push("Tighten line 1 to a punchy <=110-char hook containing your main search keyword.");
    } else if (firstLine.length > 0 && firstLine.length < 15) {
      score -= 5;
      dim.hook_stop_power -= 15;
      warnings.push("Line 1 is very short (<15 chars): make sure it carries real curiosity or a search keyword.");
    }
    if (primaryKeyword && firstLine && !firstLine.toLowerCase().includes(primaryKeyword.toLowerCase().split(/\s+/)[0])) {
      dim.search_index_strength -= 15;
      suggestions.push(`Front-load your primary search keyword ("${primaryKeyword}") in Line 1 for stronger Instagram Search ranking.`);
    }

    // Keyword stuffing detector (same >=3-char non-stopword repeated 6+ times)
    const stuffStop = new Set(["the", "and", "for", "you", "are", "not", "can", "all", "one", "our", "how", "why", "this", "that", "with", "your", "from", "have", "will"]);
    const freq = new Map();
    for (const w of words) {
      const lw = w.toLowerCase().replace(/[^a-z0-9\u0900-\u097F]/g, "");
      if (lw.length >= 3 && !stuffStop.has(lw)) freq.set(lw, (freq.get(lw) || 0) + 1);
    }
    const stuffed = [...freq.entries()].filter(([, c]) => c >= 6).map(([w]) => w);
    if (stuffed.length) {
      score -= 10;
      dim.search_index_strength -= 25;
      penalties.push(`Keyword stuffing detected (${stuffed.join(", ")}) (-10): Instagram demotes unnatural keyword repetition.`);
      suggestions.push("Use natural semantic variations instead of repeating the same word 6+ times.");
    }

    // ALL-CAPS shouting guard
    const letters = caption.replace(/[^a-zA-Z]/g, "");
    const upper = caption.replace(/[^A-Z]/g, "");
    if (letters.length > 35 && upper.length / letters.length > 0.65) {
      score -= 6;
      dim.mobile_readability -= 18;
      warnings.push("Caption is mostly ALL CAPS (>65%): reads like spam on mobile — reserve caps for 1-2 emphasis words.");
    }

    // Hashtag discipline (2025-2026 Instagram guidance: 3-5 focused tags)
    const bannedHits = rawHashtags.filter((t) => isBannedHashtag(t));
    if (bannedHits.length) {
      score -= 25;
      dim.hashtag_precision -= 50;
      dim.meta_policy_safety -= 35;
      policyRisk = true;
      penalties.push(`Banned/spam-pod hashtags detected (${bannedHits.join(", ")}) (-25): can suppress Explore & hashtag reach.`);
      suggestions.push("Remove flagged hashtags immediately and use 3-5 niche-relevant keywords.");
    }
    if (rawHashtags.length > 30) {
      score -= 30;
      dim.hashtag_precision = 0;
      dim.meta_policy_safety -= 30;
      policyRisk = true;
      penalties.push(`Over Instagram's hard 30-hashtag limit (${rawHashtags.length}) (-30): Instagram will reject or strip the caption.`);
    } else if (rawHashtags.length > 8) {
      score -= 15;
      dim.hashtag_precision -= 35;
      penalties.push(`Too many hashtags (${rawHashtags.length}) (-15): Meta recommends 3-5 relevant hashtags; >8 looks spammy.`);
      suggestions.push("Cut down to 3-5 laser-focused niche hashtags.");
    } else if (rawHashtags.length === 0 && format !== "story") {
      score -= 8;
      dim.hashtag_precision -= 25;
      warnings.push("No hashtags found (-8): 3-5 relevant niche hashtags help initial topic categorization.");
    }

    // Meta Engagement-Bait & Spam Compliance Firewall
    const baitHits = [];
    for (const pat of IG_ENGAGEMENT_BAIT_PATTERNS) {
      if (pat.re.test(caption)) baitHits.push(pat.label);
    }
    if (baitHits.length) {
      score -= 25;
      dim.meta_policy_safety -= 50;
      policyRisk = true;
      penalties.push(`Meta Policy / Engagement-Bait warning (${baitHits.join("; ")}) (-25): Meta actively demotes engagement bait and can restrict accounts.`);
      suggestions.push("Replace bait with a genuine question or helpful Save/Send prompt.");
    }

    // Unclickable links in IG caption
    if (urls.length > 0) {
      score -= 12;
      dim.mobile_readability -= 20;
      penalties.push(`Raw URL in caption (${urls[0]}) (-12): Instagram captions do NOT make URLs clickable and external URLs hurt conversion.`);
      suggestions.push("Point viewers to 'Link in bio' or use an interactive Story Link Sticker instead.");
    }

    // Mention spam guard
    if (mentions.length > 5) {
      score -= 10;
      dim.meta_policy_safety -= 20;
      warnings.push(`High @mention count (${mentions.length}): unsolicited mass-tagging triggers Instagram spam filters.`);
    }

    // Wall-of-text readability
    if (lines.length === 1 && words.length > 40) {
      score -= 12;
      dim.mobile_readability -= 35;
      penalties.push("Dense wall-of-text (-12): hard to read on mobile.");
      suggestions.push("Break into crisp 1-2 line paragraphs separated by blank lines.");
    }

    // Alt text check (Search SEO)
    if (!altText && format !== "story") {
      score -= 5;
      dim.search_index_strength -= 18;
      suggestions.push("Add Accessibility Alt Text (<=100 chars describing the visual + primary keyword) to boost Instagram Search indexing.");
    } else if (altText.length > 100) {
      dim.search_index_strength -= 8;
      warnings.push(`Alt text is ${altText.length} chars: keep Alt Text crisp and natural (<=100 chars).`);
    }

    // Watermark filename safety check
    if (/(?:^|[^a-z0-9])(tiktok|snaptik|ssstik|savetik|musically|capcut_wm|reelsave)(?:$|[^a-z0-9])/i.test(filenameHint)) {
      score -= 20;
      dim.meta_policy_safety -= 40;
      policyRisk = true;
      penalties.push("Possible third-party watermark source detected in filename (-20): Instagram Reels actively demotes recycled watermarked clips.");
      suggestions.push("Export a clean original master video without TikTok/third-party watermarks.");
    }

    // Conversation / Send-Save signal check
    if (caption.trim() && !/\?|save|send|share|tell me|which|what|batao|bhejo|बताएं|भेजें/i.test(caption)) {
      score -= 4;
      dim.sends_and_saves_magnet -= 25;
      suggestions.push("Add a natural Save/Send cue or genuine question at the end to lift Sends-per-Reach and comments.");
    }

    score = Math.max(5, Math.min(100, score));
    for (const k of Object.keys(dim)) dim[k] = Math.max(0, Math.min(100, dim[k]));

    const safeTagClean = sanitizeHashtags(rawHashtags, { max: 5 });
    const complianceStatus = policyRisk ? "POLICY_RISK" : (penalties.length ? "REVIEW_WARNINGS" : "SAFE");
    const distributionTier = score >= 90
      ? "High Explore & Reels Discovery Potential"
      : score >= 75
        ? "Strong Organic & Search Reach"
        : score >= 55
          ? "Average Follower Reach (optimize hook/tags)"
          : "Low Reach / Risk — Fix penalties before posting";

    const needsAutoFix = penalties.length > 0 || rawHashtags.length > 5 || urls.length > 0 || bannedHits.length > 0;
    const autoFixedCaption = needsAutoFix && caption.trim() ? buildAutoFixedCaption(caption, safeTagClean.hashtags) : null;

    return {
      success: true,
      seo_score: score,
      scorecard: dim,
      compliance_status: complianceStatus,
      meta_policy_safe: !policyRisk,
      distribution_tier: distributionTier,
      char_count: caption.length,
      char_limit: 2200,
      above_fold_chars: firstLine.length,
      word_count: words.length,
      line_count: lines.length,
      hashtag_count: rawHashtags.length,
      hashtags_detected: rawHashtags,
      banned_hashtags_detected: bannedHits,
      safe_hashtags_recommended: safeTagClean.hashtags,
      engagement_bait_detected: baitHits,
      unclickable_urls_detected: urls,
      has_alt_text: Boolean(altText),
      penalties,
      warnings,
      suggestions,
      auto_fixed_caption: autoFixedCaption,
      is_ready_for_publish: !policyRisk && score >= 70
    };
  }

  // ---- Live Network Helpers for Keyword Research & Trend Radar ----
  const decodeXml = (s) =>
    String(s || "")
      .replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, "$1")
      .replace(/&amp;/g, "&")
      .replace(/&lt;/g, "<")
      .replace(/&gt;/g, ">")
      .replace(/&quot;/g, '"')
      .replace(/&#39;|&apos;/g, "'")
      .replace(/&#(\d+);/g, (_, n) => String.fromCharCode(+n))
      .trim();

  async function fetchTextSafe(url, ms = 8000) {
    const ac = new AbortController();
    const timer = setTimeout(() => ac.abort(), ms);
    try {
      const r = await fetch(url, {
        signal: ac.signal,
        headers: {
          "User-Agent": "Mozilla/5.0 (Linux; Android 14) AppleWebKit/537.36 Chrome/124 Mobile Safari/537.36",
          Accept: "*/*"
        }
      });
      return r.ok ? await r.text() : null;
    } catch (_) {
      return null;
    } finally {
      clearTimeout(timer);
    }
  }

  async function keywordResearch(args = {}) {
    const seed = String(args.topic || args.keyword || "").trim();
    if (!seed) {
      return {
        success: false,
        needs_user_input: true,
        action_required: "TOPIC_REQUIRED",
        user_message: "Please tell me your topic or niche so I can research live Instagram search keywords and hashtags."
      };
    }
    const niche = String(args.niche || "").trim();
    const region = String(args.region || "US").toUpperCase();
    const queries = [
      { q: seed, ds: "" },
      { q: `${seed} tips`, ds: "" },
      { q: `${seed} instagram`, ds: "" },
      { q: `how to ${seed}`, ds: "" },
      { q: seed, ds: "yt" },
      { q: `${seed} reels`, ds: "yt" }
    ];

    const suggestionsSet = new Set();
    const videoSuggestionsSet = new Set();
    await Promise.all(
      queries.map(async ({ q, ds }) => {
        const dsParam = ds ? `&ds=${encodeURIComponent(ds)}` : "";
        const txt = await fetchTextSafe(
          `https://suggestqueries.google.com/complete/search?client=firefox${dsParam}&hl=en&gl=${encodeURIComponent(region)}&q=${encodeURIComponent(q)}`,
          6000
        );
        if (!txt) return;
        try {
          const parsed = JSON.parse(txt);
          if (Array.isArray(parsed) && Array.isArray(parsed[1])) {
            for (const item of parsed[1].slice(0, 8)) {
              const clean = String(item || "").trim();
              if (clean && clean.length <= 70) {
                suggestionsSet.add(clean);
                if (ds === "yt") videoSuggestionsSet.add(clean);
              }
            }
          }
        } catch (_) {}
      })
    );

    const liveQueries = [...suggestionsSet].slice(0, 18);
    const videoQueries = [...videoSuggestionsSet].slice(0, 10);
    const seedCore = extractCoreWords(seed);
    const nicheCore = extractCoreWords(niche);
    const derivedTags = [];
    // Anchor first on clean seed + niche compounds, then high-signal live autocomplete words
    if (seedCore.length >= 2) derivedTags.push("#" + seedCore.slice(0, 3).map(titleToken).join(""));
    if (seedCore.length >= 2) derivedTags.push("#" + seedCore.slice(0, 2).map(titleToken).join(""));
    if (nicheCore.length >= 1) derivedTags.push("#" + nicheCore.slice(0, 2).map(titleToken).join(""));
    for (const q of [...videoQueries.slice(0, 4), ...liveQueries.slice(0, 6)]) {
      const words = extractCoreWords(q);
      if (words.length >= 2) {
        const tag = "#" + words.slice(0, 2).map(titleToken).join("");
        derivedTags.push(tag);
      }
    }
    const tagSet = buildTopicHashtags(seed, niche, "reel", derivedTags);
    const nameKeywords = trimWords([seed, niche].filter(Boolean).join(" | "), 64);

    return {
      success: true,
      seed_topic: seed,
      niche: niche || null,
      live_search_phrases: liveQueries,
      video_search_phrases: videoQueries,
      recommended_caption_keywords: liveQueries.slice(0, 6),
      recommended_hashtags_3_to_5: tagSet.hashtags,
      profile_name_seo_example: nameKeywords,
      alt_text_template: trimWords(`Editorial guide on ${seed}: visual steps and practical examples for ${niche || "creators"}.`, 100),
      seo_tip: "Instagram Search indexes your Profile Name (up to 64 chars), Bio, spoken Reel audio, on-screen text, first 125 chars of your Caption, and Accessibility Alt Text."
    };
  }

  const IG_VIRAL_TRIGGERS = [
    "why", "how", "secret", "truth", "hidden", "mistake", "stop", "myth",
    "real reason", "history", "future", "ai", "money", "habit", "mindset",
    "design", "growth", "simple", "fastest", "before", "after", "2026"
  ];

  function scoreIgTrend(title, weight = 1) {
    const t = String(title || "").toLowerCase();
    let s = 52 * weight;
    for (const k of IG_VIRAL_TRIGGERS) {
      if (new RegExp(`\\b${k.replace(/ /g, "\\s")}\\b`).test(t)) s += 7;
    }
    if (title.length >= 25 && title.length <= 105) s += 10;
    if (title.includes("?")) s += 5;
    if (/ vs\.? |: | - /.test(title)) s += 5;
    return Math.round(Math.min(99, Math.max(25, s)) * 10) / 10;
  }

  function reelBlueprintFor(title) {
    const short = String(title || "").slice(0, 60);
    return [
      `[0-2s Visual Hook] Bold center-safe cover text: "Nobody talks about ${short}"`,
      "[2-8s Pattern Interrupt] Show the counter-intuitive truth or before/after visual immediately.",
      "[8-25s Core Value] Deliver 2-3 rapid visual beats with crisp on-screen captions (watch time).",
      "[25-35s Payoff] Summarize the actionable takeaway in one save-worthy frame.",
      "[35-42s Send/Save CTA] 'Send this to someone who needs this today' + open question."
    ];
  }

  async function trendSearch(args = {}) {
    const limit = Math.max(1, Math.min(15, Number(args.limit) || 5));
    const src = String(args.sources || "all").toLowerCase();
    const want = (k) => src === "all" || src.includes(k);
    const kwList = String(args.keywords || "")
      .toLowerCase()
      .split(/[,\s]+/)
      .map((w) => w.trim())
      .filter((w) => w.length >= 2);

    const scanGoogle = async (geos) => {
      const out = [];
      await Promise.all(
        geos.map(async (geo) => {
          const xml = await fetchTextSafe(`https://trends.google.com/trending/rss?geo=${geo}`);
          if (!xml) return;
          for (const item of xml.split("<item>").slice(1, limit + 3)) {
            const title = decodeXml((item.match(/<title>([\s\S]*?)<\/title>/) || [])[1]);
            const traffic = decodeXml((item.match(/<ht:approx_traffic>([\s\S]*?)<\/ht:approx_traffic>/) || [])[1]);
            if (title) {
              out.push({
                platform: "google_trends",
                source: `Google Trends (${geo})`,
                title,
                traffic: traffic || null,
                score: scoreIgTrend(title, 1)
              });
            }
          }
        })
      );
      return out;
    };

    const scanGoogleNews = async (keywords) => {
      const out = [];
      const qStr = keywords.length ? `${keywords.slice(0, 4).join(" OR ")} when:7d` : "instagram reels OR creator economy OR AI video when:7d";
      const xml = await fetchTextSafe(
        `https://news.google.com/rss/search?q=${encodeURIComponent(qStr)}&hl=en-US&gl=US&ceid=US:en`,
        8000
      );
      if (!xml) return out;
      for (const item of xml.split("<item>").slice(1, limit + 5)) {
        const rawTitle = decodeXml((item.match(/<title>([\s\S]*?)<\/title>/) || [])[1]);
        const title = rawTitle.replace(/\s+-\s+[^-]{2,45}$/, "").trim();
        const pub = decodeXml((item.match(/<source[^>]*>([\s\S]*?)<\/source>/) || [])[1]);
        if (title && title.length >= 8) {
          out.push({
            platform: "google_news",
            source: pub ? `Google News (${pub})` : "Google News",
            title,
            score: scoreIgTrend(title, keywords.length ? 1.15 : 1.02)
          });
        }
      }
      return out;
    };

    const scanHackerNews = async (keywords) => {
      const out = [];
      const url = keywords.length
        ? `https://hn.algolia.com/api/v1/search?query=${encodeURIComponent(keywords.slice(0, 3).join(" "))}&tags=story&hitsPerPage=${limit + 3}`
        : `https://hn.algolia.com/api/v1/search?tags=front_page&hitsPerPage=${limit + 3}`;
      const txt = await fetchTextSafe(url, 8000);
      if (!txt) return out;
      try {
        const data = JSON.parse(txt);
        for (const h of (data.hits || []).slice(0, limit + 3)) {
          const title = String(h.title || "").trim();
          if (title && title.length >= 8) {
            out.push({
              platform: "hacker_news",
              source: "Hacker News",
              title,
              upvotes: h.points || null,
              score: scoreIgTrend(title, 1.08)
            });
          }
        }
      } catch (_) {}
      return out;
    };

    const scanReddit = async (subs) => {
      const out = [];
      await Promise.all(
        subs.map(async (sub) => {
          const txt = await fetchTextSafe(`https://www.reddit.com/r/${sub}/hot.json?limit=${limit}`, 5000);
          if (!txt) return;
          try {
            for (const c of JSON.parse(txt).data.children.slice(0, limit)) {
              const raw = c.data.title || "";
              const title = raw.replace(/^(TIL (that|about|how)|ELI5:?|YSK:?)\s*/i, "").trim();
              if (title && !c.data.stickied) {
                out.push({
                  platform: "reddit",
                  source: `r/${sub}`,
                  title,
                  upvotes: c.data.ups,
                  score: scoreIgTrend(title, 1.1)
                });
              }
            }
          } catch (_) {}
        })
      );
      return out;
    };

    const scanX = async (regions) => {
      const out = [];
      await Promise.all(
        regions.map(async (reg) => {
          const html = await fetchTextSafe(`https://trends24.in/${reg}/`);
          if (!html) return;
          const seen = new Set();
          for (const m of html.matchAll(/<a[^>]*class="trend-link"[^>]*>([^<]+)<\/a>|>([^<]{3,80})<\/a><\/li>/g)) {
            const t = decodeXml(m[1] || m[2]);
            if (!t || seen.has(t) || t.startsWith("&")) continue;
            seen.add(t);
            out.push({ platform: "twitter_x", source: `X Trends (${reg})`, title: t, score: scoreIgTrend(t, 1.02) });
            if (seen.size >= limit) break;
          }
        })
      );
      return out;
    };

    const [g, news, hn, r, x] = await Promise.all([
      want("google") || want("youtube") ? scanGoogle(["IN", "US", "GB"]) : [],
      want("news") || want("google") || kwList.length > 0 ? scanGoogleNews(kwList) : [],
      want("hn") || want("tech") || want("reddit") || src === "all" ? scanHackerNews(kwList) : [],
      want("reddit") ? scanReddit(["todayilearned", "Damnthatsinteresting", "science", "technology"]) : [],
      want("x") || want("twitter") ? scanX(["india", "united-states"]) : []
    ]);

    let all = [...news, ...hn, ...r, ...g, ...x];
    if (kwList.length) {
      all = all.map((t) => {
        const low = t.title.toLowerCase();
        const hits = kwList.filter((k) => new RegExp(`\\b${k.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}`, "i").test(low)).length;
        return {
          ...t,
          keyword_matches: hits,
          score: Math.round((t.score + hits * 20) * 10) / 10
        };
      });
    }
    const seen = new Set();
    const ranked = all
      .sort((a, b) => b.score - a.score)
      .filter((t) => {
        const k = t.title.toLowerCase();
        if (seen.has(k)) return false;
        seen.add(k);
        return true;
      })
      .slice(0, limit);

    if (!ranked.length) {
      return {
        success: false,
        error: "Trend sources were temporarily unreachable. Retry in a minute or pass a custom topic to ig_seo_generate.",
        trends: []
      };
    }

    return {
      success: true,
      scanned: {
        google_trends: g.length,
        google_news: news.length,
        hacker_news: hn.length,
        reddit: r.length,
        twitter_x: x.length
      },
      keywords: args.keywords || null,
      trends: ranked.map((t, idx) => {
        const cleanTitle = cleanTopicPhrase(t.title);
        const trendHook = buildTrendHook(t.title, idx);
        const coverWords = extractCoreWords(cleanTitle).slice(0, 3).map(titleToken).join(" ").toUpperCase() || trimWords(cleanTitle, 24).toUpperCase();
        const tagSet = buildTopicHashtags(cleanTitle, args.keywords || "", "reel");
        return {
          ...t,
          clean_title: cleanTitle,
          virality_score: Math.min(99, t.score),
          recommended_format: cleanTitle.length > 60 ? "carousel" : "reel",
          cover_title_hook: coverWords,
          suggested_hashtags: tagSet.hashtags,
          reel_blueprint: reelBlueprintFor(cleanTitle),
          ig_hook: trendHook.hook,
          hook_style: trendHook.style
        };
      })
    };
  }

  async function planCarousel(args = {}) {
    const topic = String(args.topic || "High-Retention Instagram Strategy").trim();
    const slideCount = Math.max(4, Math.min(10, Number(args.slide_count) || 7));
    const archetype = args.archetype && IG_VISUAL_ARCHETYPES[args.archetype] ? args.archetype : "editorial_minimal";
    const points = Array.isArray(args.points) && args.points.length
      ? args.points
      : [
          `Why the usual advice on ${topic} silently caps your results`,
          "Step 1: Anchor one unmistakable focal promise on Slide 1",
          "Step 2: Keep each slide under 22 words for effortless swipe momentum",
          "Step 3: Use visual contrast so readers pause instead of skimming",
          "Step 4: Include one real example or mini-framework people want to save",
          "Step 5: Finish with a clean summary checklist card"
        ];

    const slides = [];
    const coverPrompt = buildInstagramCoverPrompt({
      topic,
      format: "carousel",
      slide_label: "Carousel Slide 1 Cover",
      archetype,
      aspect_ratio: args.aspect_ratio || "4:5",
      title_hook: args.title_hook || topic.split(/\s+/).slice(0, 4).join(" ").toUpperCase()
    });

    const hasPlaybookWord = /\b(playbook|guide|blueprint)\b/i.test(topic);
    slides.push({
      slide_number: 1,
      role: "Scroll-Stop Cover Hook",
      headline: coverPrompt.title_hook,
      body_copy: hasPlaybookWord ? `Swipe through the complete ${topic} ->` : `Swipe to see the complete ${topic} playbook ->`,
      alt_text: trimWords(`Cover slide for ${topic} carousel guide.`, 100),
      visual_prompt: coverPrompt.ai_image_model_prompt
    });

    const middleCount = Math.max(1, slideCount - 2);
    for (let i = 0; i < middleCount; i++) {
      const pt = String(points[i % points.length]).trim();
      const shortHead = trimWords(pt.split(/[:.—-]/)[0].trim(), 42);
      slides.push({
        slide_number: i + 2,
        role: i === middleCount - 1 ? "Save-Worthy Summary / Framework" : `Value Slide ${i + 1}`,
        headline: shortHead,
        body_copy: pt,
        alt_text: trimWords(`Slide ${i + 2} explaining ${shortHead} for ${topic}.`, 100),
        visual_prompt: buildInstagramCoverPrompt({
          topic: `${topic} — ${pt}`,
          format: "carousel",
          slide_label: `Carousel Slide ${i + 2}`,
          archetype,
          aspect_ratio: args.aspect_ratio || "4:5",
          title_hook: shortHead.toUpperCase()
        }).ai_image_model_prompt
      });
    }

    slides.push({
      slide_number: slideCount,
      role: "Send / Save / Follow CTA Slide",
      headline: "SAVE & SHARE THIS",
      body_copy: hasPlaybookWord
        ? `Bookmark this ${topic} for later, and send it to a friend building right now.`
        : `Bookmark this ${topic} guide for later, and send it to a friend building right now.`,
      alt_text: trimWords(`Final summary and save reminder slide for ${topic}.`, 100),
      visual_prompt: buildInstagramCoverPrompt({
        topic: `Clean minimalist closing card for ${topic}`,
        format: "carousel",
        slide_label: `Carousel Slide ${slideCount} CTA`,
        archetype,
        aspect_ratio: args.aspect_ratio || "4:5",
        title_hook: "SAVE THIS GUIDE"
      }).ai_image_model_prompt
    });

    const seo = await generateInstagramSeo({ topic, format: "carousel", key_takeaways: points.slice(0, 4) });
    return {
      success: true,
      topic,
      aspect_ratio: args.aspect_ratio || "4:5",
      pixel_target: args.aspect_ratio === "3:4" ? "1080x1440" : args.aspect_ratio === "1:1" ? "1080x1080" : "1080x1350",
      slide_count: slides.length,
      slides,
      caption: seo.caption,
      hashtags: seo.hashtags,
      deepx_batch_prompts: slides.map((s) => s.visual_prompt),
      next_step: "Generate all slide visuals in one shot via deepx_ig_generate_design { prompts: deepx_batch_prompts, aspect_ratio: '4:5' }, then publish with ig_publish { post_type: 'carousel', media_paths, alt_texts, caption }."
    };
  }

  function auditProfileSeo(args = {}) {
    const username = String(args.username || "").replace(/^@/, "").trim();
    const displayName = String(args.display_name || args.name || "").trim();
    const bio = String(args.bio || "").trim();
    const niche = String(args.niche || "").trim();
    const hasLink = Boolean(args.external_url || args.has_link);
    const isProfessional = args.is_professional !== false;

    let score = 100;
    const issues = [];
    const recommendations = [];

    if (!displayName) {
      score -= 20;
      issues.push("Profile Name field is empty (-20): Instagram's Name field (up to 64 chars) is one of the strongest IG Search ranking fields.");
    } else if (niche && !displayName.toLowerCase().includes(niche.toLowerCase().split(/\s+/)[0])) {
      score -= 10;
      recommendations.push(`Include your primary niche keyword in your Profile Name, e.g. "${displayName} | ${niche}".`);
    }

    if (!bio) {
      score -= 25;
      issues.push("Bio is empty (-25): Tell new profile visitors who you help, what value they get, and one clear CTA.");
    } else {
      if (bio.length > 150) {
        score -= 10;
        issues.push(`Bio is ${bio.length} chars (>150 Instagram limit).`);
      }
      const bioTags = bio.match(/#\w+/g) || [];
      if (bioTags.length > 2) {
        score -= 8;
        recommendations.push("Avoid stuffing hashtags in your bio — clickable hashtags send visitors AWAY from your profile. Use plain searchable keywords instead.");
      }
      if (!/[👇↓→•|]|\n/.test(bio) && bio.length > 75) {
        score -= 5;
        recommendations.push("Format your bio into 3 crisp scannable lines: (1) Who/Outcome, (2) Proof/Topic, (3) CTA pointing to link.");
      }
    }

    if (!hasLink) {
      score -= 8;
      recommendations.push("Add a Link-in-Bio (Instagram supports up to 5 native bio links) so Reels/Carousel viewers have a clear next step.");
    }

    if (!isProfessional) {
      recommendations.push("Switch to a free Professional (Creator or Business) account to unlock Instagram Insights, native Meta Business Suite Planner scheduling, and official Graph API publishing.");
    }

    const suggestedBio = [
      `${niche ? `${niche} breakdowns made simple` : "Practical guides & visual breakdowns"}`,
      "New Reels & Carousels every week",
      "Free resources & links below"
    ].join("\n").slice(0, 150);

    return {
      success: true,
      username: username ? `@${username}` : null,
      display_name: displayName || null,
      bio_length: bio.length,
      bio_limit: 150,
      seo_score: Math.max(10, score),
      issues,
      recommendations,
      suggested_name_formula: `${displayName || username || "Your Brand"} | ${niche || "Primary Keyword"}`.slice(0, 64),
      suggested_bio_template: suggestedBio,
      highlights_tip: "Keep 3-5 clean Story Highlights (Start Here, Best Tips, Case Studies, FAQ) with matching minimal covers."
    };
  }

  function buildContentPlan(args = {}) {
    const niche = String(args.niche || args.topic || "Creator Growth").trim();
    const days = Math.max(3, Math.min(30, Number(args.days) || 7));
    const postsPerWeek = Math.max(2, Math.min(14, Number(args.posts_per_week) || 7));
    const pillars = Array.isArray(args.pillars) && args.pillars.length
      ? args.pillars
      : [
          `Myth-busting ${niche}`,
          `Step-by-step ${niche} tutorial`,
          `Common mistakes in ${niche}`,
          `Real ${niche} case study & breakdown`,
          `Quick ${niche} tools & workflow checklist`
        ];

    const formats = ["reel", "carousel", "reel", "photo", "reel", "carousel", "reel"];
    const times = ["09:00", "12:30", "19:00"];
    const hookFormulas = [
      (p) => `Stop believing this myth about ${niche} — here is the 3-step fix.`,
      (p) => `Save this step-by-step ${niche} blueprint before your next post.`,
      (p) => `The quiet ${niche} mistake costing you 3x more DM sends in 2026.`,
      (p) => `Watch this real ${niche} case study from 0-2s hook to profile grid.`,
      (p) => `Steal my ${niche} workflow checklist — takes 5 minutes to set up.`
    ];

    const totalPosts = Math.max(1, Math.min(days * 2, Math.round((days * postsPerWeek) / 7)));
    const schedule = [];
    const now = new Date();

    for (let idx = 0; idx < totalPosts; idx++) {
      const dayOffset = Math.min(days - 1, Math.floor((idx * days) / totalPosts));
      const dt = new Date(now.getTime() + (dayOffset + 1) * 86400000);
      const format = formats[idx % formats.length];
      const pillar = pillars[idx % pillars.length];
      const time = times[idx % times.length];
      const rawHook = hookFormulas[idx % hookFormulas.length](pillar);
      schedule.push({
        day: dayOffset + 1,
        date_local: dt.toISOString().slice(0, 10),
        suggested_time: time,
        format,
        aspect_ratio: format === "reel" ? "9:16" : "4:5",
        pillar,
        hook_idea: trimWords(rawHook, 122),
        story_support: `Post 1-2 behind-the-scenes Stories sharing the new ${format} with a clean poll or question sticker.`
      });
    }

    return {
      success: true,
      niche,
      days,
      posts_per_week: postsPerWeek,
      total_feed_and_reel_posts: schedule.length,
      meta_safety_note: "Paced well within Instagram's organic safety envelope (1-2 Feed/Reels per day max, zero burst posting). Schedule safely with ig_schedule_bulk or Meta Business Suite Planner.",
      plan: schedule
    };
  }

  global.InstagramSeoStudio = {
    IG_BANNED_OR_FLAGGED_HASHTAGS,
    IG_VISUAL_ARCHETYPES,
    normalizeTag,
    isBannedHashtag,
    sanitizeHashtags,
    buildTopicHashtags,
    getAspectSpec,
    buildInstagramCoverPrompt,
    buildInstagramCoverABPrompts,
    generateInstagramSeo,
    auditInstagramCaption,
    keywordResearch,
    trendSearch,
    planCarousel,
    auditProfileSeo,
    buildContentPlan
  };
})(typeof self !== "undefined" ? self : globalThis);
