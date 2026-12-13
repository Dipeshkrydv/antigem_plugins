/**
 * Instagram SEO, Cover/Thumbnail Prompt Studio & Meta Policy Compliance Engine (v1.0.0)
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

  function extractCoreWords(topic) {
    const stop = new Set([
      "the", "and", "for", "with", "that", "this", "from", "your", "about",
      "how", "why", "what", "when", "into", "over", "more", "most", "best",
      "tips", "guide", "video", "post", "reel", "instagram", "insta"
    ]);
    return String(topic || "")
      .toLowerCase()
      .replace(/[^a-z0-9\s\u0900-\u097F]/g, " ")
      .split(/\s+/)
      .filter((w) => w.length >= 3 && !stop.has(w));
  }

  function buildTopicHashtags(topic, niche = "", format = "reel", customTags = []) {
    const baseWords = extractCoreWords(topic);
    const nicheWords = extractCoreWords(niche);
    const camel = (arr) =>
      arr
        .slice(0, 2)
        .map((w) => w.charAt(0).toUpperCase() + w.slice(1))
        .join("");

    const candidates = [...(Array.isArray(customTags) ? customTags : [])];
    if (baseWords.length >= 2) candidates.push(`#${camel(baseWords)}`);
    if (baseWords[0]) candidates.push(`#${baseWords[0].charAt(0).toUpperCase() + baseWords[0].slice(1)}Tips`);
    if (nicheWords.length >= 1) candidates.push(`#${camel(nicheWords)}`);
    if (baseWords[0] && nicheWords[0] && baseWords[0] !== nicheWords[0]) {
      candidates.push(`#${camel([nicheWords[0], baseWords[0]])}`);
    }
    if (baseWords[0]) candidates.push(`#${baseWords[0].charAt(0).toUpperCase() + baseWords[0].slice(1)}Strategy`);

    const formatDefaults = {
      reel: ["#ReelsTips", "#CreatorGrowth", "#ContentStrategy"],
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
      .replace(/#[\w\u0900-\u097F]+/g, "")
      .replace(/[^\w\s\u0900-\u097F!?:'’-]/g, " ")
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

    const prompt = [
      `Magazine-grade Instagram ${format === "reel" ? "Reel Cover" : format === "carousel" ? "Carousel Slide 1 Cover" : format === "story" ? "Story Visual" : "Feed Post"} (${aspectSpec.aspect_ratio} aspect ratio, ${aspectSpec.pixel_target}).`,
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

  function generateInstagramSeo(args = {}) {
    const topic = String(args.topic || "Smart Content Strategy").trim();
    const niche = String(args.niche || args.category || "").trim();
    const format = String(args.format || args.post_type || "reel").toLowerCase();
    const language = String(args.language || "English").trim();
    const tone = String(args.tone || "authentic_expert").trim();
    const takeaways = Array.isArray(args.key_takeaways) && args.key_takeaways.length
      ? args.key_takeaways.slice(0, 5)
      : [
          `Focus on the 1 core shift in ${topic} instead of chasing noisy tactics.`,
          "Keep the first 3 seconds visually clear so viewers stay past the hook.",
          "Package one actionable takeaway worth saving or sending to a friend."
        ];

    const primaryKeyword = String(args.primary_keyword || topic).trim();
    const hookCandidate = args.hook
      ? String(args.hook).trim()
      : format === "carousel"
        ? `Save this ${primaryKeyword} breakdown before your next post.`
        : `Most people get ${primaryKeyword} completely backwards — here is what actually works.`;
    // Strictly <= 125 chars so the entire hook shows BEFORE Instagram's "...more" fold!
    const hookLine = hookCandidate.length <= 122 ? hookCandidate : hookCandidate.slice(0, 119).trim() + "...";

    const bodyLines = takeaways.map((pt, i) => `${i + 1}. ${String(pt).trim()}`);
    const sendSaveCta = format === "carousel"
      ? "Save this carousel for later, and send it to a teammate who needs this breakdown. Which slide helped you most?"
      : "Send this to someone working on this right now, and drop your biggest takeaway below.";

    const tagResult = buildTopicHashtags(topic, niche, format, args.hashtags || []);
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
    const altBase = `${format === "carousel" ? "Visual guide slides" : format === "reel" ? "Vertical video cover" : "Editorial photo"} showing ${primaryKeyword}${niche ? ` in ${niche}` : ""}`;
    const altText = trimWords(altBase, 100);

    const cover = buildInstagramCoverPrompt({
      topic,
      format,
      title_hook: args.title_hook || primaryKeyword.split(/\s+/).slice(0, 4).join(" ").toUpperCase(),
      aspect_ratio: args.aspect_ratio || (format === "reel" ? "9:16" : "4:5")
    });

    const firstComment = args.link_cta
      ? `Want the full checklist? Check the link in bio or tell me "${String(args.link_cta).slice(0, 30)}" in the comments and I will share the details.`
      : `Quick question for anyone reading the comments: what part of ${primaryKeyword} feels hardest right now?`;

    const audit = auditInstagramCaption({ caption, alt_text: altText, format });

    return {
      success: true,
      format,
      language,
      tone,
      primary_keyword: primaryKeyword,
      above_fold_hook: hookLine,
      above_fold_chars: hookLine.length,
      caption,
      caption_chars: caption.length,
      hashtags,
      removed_unsafe_hashtags: tagResult.removed_banned,
      alt_text: altText,
      first_comment_idea: firstComment,
      cover_prompt: cover.ai_image_model_prompt,
      cover_spec: {
        aspect_ratio: cover.aspect_ratio,
        pixel_target: cover.pixel_target,
        grid_safe_zone: cover.grid_safe_zone
      },
      algorithm_checklist: [
        "Above-the-fold hook fits cleanly under 125 chars before '...more'",
        "Primary Instagram Search keyword woven naturally into line 1 + Alt Text",
        "3-5 laser-targeted niche hashtags (zero banned/pod tags, zero 30-tag spam)",
        "Optimized for Sends per Reach (DM shares) + Saves + authentic comment discussion",
        "Zero unclickable URLs dumped in caption; zero third-party TikTok/CapCut watermarks"
      ],
      best_posting_windows: [
        "Morning commute: 08:00–09:30 local audience time",
        "Midday break: 12:00–13:30 local audience time",
        "Evening prime: 18:30–21:00 local audience time"
      ],
      audit_preview: {
        seo_score: audit.seo_score,
        compliance_status: audit.compliance_status,
        distribution_tier: audit.distribution_tier
      }
    };
  }

  function auditInstagramCaption(args = {}) {
    const caption = typeof args === "string" ? args : String(args.caption || "");
    const altText = typeof args === "object" && args ? String(args.alt_text || "").trim() : "";
    const format = typeof args === "object" && args ? String(args.format || args.post_type || "reel").toLowerCase() : "reel";
    const filenameHint = typeof args === "object" && args ? String(args.media_filename || args.media_path || "") : "";

    const lines = caption.split("\n").map((l) => l.trim()).filter(Boolean);
    const firstLine = lines[0] || "";
    const words = caption.trim().split(/\s+/).filter(Boolean);
    const rawHashtags = caption.match(/#[\w\u0900-\u097F]+/g) || [];
    const urls = caption.match(/https?:\/\/\S+|www\.\S+/gi) || [];
    const mentions = caption.match(/@[a-zA-Z0-9._]+/g) || [];

    let score = 100;
    const penalties = [];
    const warnings = [];
    const suggestions = [];
    let policyRisk = false;

    if (!caption.trim()) {
      score -= 35;
      penalties.push("Empty caption (-35): Instagram Search indexes caption keywords; blank captions lose Search & Explore discovery.");
    }
    if (caption.length > 2200) {
      score -= 30;
      penalties.push(`Caption exceeds Instagram's 2,200-character limit (${caption.length} chars) (-30). Trim by ${caption.length - 2200} chars.`);
    }
    if (firstLine.length > 125) {
      score -= 12;
      penalties.push(`Line 1 is ${firstLine.length} chars (>125) (-12): Instagram truncates hooks after ~125 chars with '...more'.`);
      suggestions.push("Tighten line 1 to a punchy <=110-char hook containing your main search keyword.");
    } else if (firstLine.length > 0 && firstLine.length < 15) {
      score -= 5;
      warnings.push("Line 1 is very short (<15 chars): make sure it carries real curiosity or a search keyword.");
    }

    // Hashtag discipline (2025-2026 Instagram guidance: 3-5 focused tags)
    const bannedHits = rawHashtags.filter((t) => isBannedHashtag(t));
    if (bannedHits.length) {
      score -= 25;
      policyRisk = true;
      penalties.push(`Banned/spam-pod hashtags detected (${bannedHits.join(", ")}) (-25): can suppress Explore & hashtag reach.`);
      suggestions.push("Remove flagged hashtags immediately and use 3-5 niche-relevant keywords.");
    }
    if (rawHashtags.length > 30) {
      score -= 30;
      policyRisk = true;
      penalties.push(`Over Instagram's hard 30-hashtag limit (${rawHashtags.length}) (-30): Instagram will reject or strip the caption.`);
    } else if (rawHashtags.length > 8) {
      score -= 15;
      penalties.push(`Too many hashtags (${rawHashtags.length}) (-15): Meta recommends 3-5 relevant hashtags; >8 looks spammy.`);
      suggestions.push("Cut down to 3-5 laser-focused niche hashtags.");
    } else if (rawHashtags.length === 0 && format !== "story") {
      score -= 8;
      warnings.push("No hashtags found (-8): 3-5 relevant niche hashtags help initial topic categorization.");
    }

    // Meta Engagement-Bait & Spam Compliance Firewall
    const baitHits = [];
    for (const pat of IG_ENGAGEMENT_BAIT_PATTERNS) {
      if (pat.re.test(caption)) baitHits.push(pat.label);
    }
    if (baitHits.length) {
      score -= 25;
      policyRisk = true;
      penalties.push(`Meta Policy / Engagement-Bait warning (${baitHits.join("; ")}) (-25): Meta actively demotes engagement bait and can restrict accounts.`);
      suggestions.push("Replace bait with a genuine question or helpful Save/Send prompt.");
    }

    // Unclickable links in IG caption
    if (urls.length > 0) {
      score -= 12;
      penalties.push(`Raw URL in caption (${urls[0]}) (-12): Instagram captions do NOT make URLs clickable and external URLs hurt conversion.`);
      suggestions.push("Point viewers to 'Link in bio' or use an interactive Story Link Sticker instead.");
    }

    // Mention spam guard
    if (mentions.length > 5) {
      score -= 10;
      warnings.push(`High @mention count (${mentions.length}): unsolicited mass-tagging triggers Instagram spam filters.`);
    }

    // Wall-of-text readability
    if (lines.length === 1 && words.length > 40) {
      score -= 12;
      penalties.push("Dense wall-of-text (-12): hard to read on mobile.");
      suggestions.push("Break into crisp 1-2 line paragraphs separated by blank lines.");
    }

    // Alt text check (Search SEO)
    if (!altText && format !== "story") {
      score -= 5;
      suggestions.push("Add Accessibility Alt Text (<=100 chars describing the visual + primary keyword) to boost Instagram Search indexing.");
    } else if (altText.length > 100) {
      warnings.push(`Alt text is ${altText.length} chars: keep Alt Text crisp and natural (<=100 chars).`);
    }

    // Watermark filename safety check (catches underscore/hyphen/dot separated names like tiktok_clip_final.mp4)
    if (/(?:^|[^a-z0-9])(tiktok|snaptik|ssstik|savetik|musically|capcut_wm|reelsave)(?:$|[^a-z0-9])/i.test(filenameHint)) {
      score -= 20;
      policyRisk = true;
      penalties.push("Possible third-party watermark source detected in filename (-20): Instagram Reels actively demotes recycled watermarked clips.");
      suggestions.push("Export a clean original master video without TikTok/third-party watermarks.");
    }

    // Conversation / Send-Save signal check
    if (caption.trim() && !/\?|save|send|share|tell me|which|what/i.test(caption)) {
      score -= 4;
      suggestions.push("Add a natural Save/Send cue or genuine question at the end to lift Sends-per-Reach and comments.");
    }

    score = Math.max(5, Math.min(100, score));
    const safeTagClean = sanitizeHashtags(rawHashtags, { max: 5 });
    const complianceStatus = policyRisk ? "POLICY_RISK" : (penalties.length ? "REVIEW_WARNINGS" : "SAFE");
    const distributionTier = score >= 90
      ? "High Explore & Reels Discovery Potential"
      : score >= 75
        ? "Strong Organic & Search Reach"
        : score >= 55
          ? "Average Follower Reach (optimize hook/tags)"
          : "Low Reach / Risk — Fix penalties before posting";

    return {
      success: true,
      seo_score: score,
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
      seed,
      `${seed} tips`,
      `${seed} instagram`,
      `how to ${seed}`
    ];

    const suggestionsSet = new Set();
    await Promise.all(
      queries.map(async (q) => {
        const txt = await fetchTextSafe(
          `https://suggestqueries.google.com/complete/search?client=firefox&hl=en&gl=${encodeURIComponent(region)}&q=${encodeURIComponent(q)}`,
          6000
        );
        if (!txt) return;
        try {
          const parsed = JSON.parse(txt);
          if (Array.isArray(parsed) && Array.isArray(parsed[1])) {
            for (const item of parsed[1].slice(0, 8)) {
              const clean = String(item || "").trim();
              if (clean && clean.length <= 70) suggestionsSet.add(clean);
            }
          }
        } catch (_) {}
      })
    );

    const liveQueries = [...suggestionsSet].slice(0, 18);
    const derivedTags = [];
    for (const q of [seed, ...liveQueries.slice(0, 8)]) {
      const words = extractCoreWords(q);
      if (words.length >= 1) {
        const tag = "#" + words.slice(0, 2).map((w) => w.charAt(0).toUpperCase() + w.slice(1)).join("");
        derivedTags.push(tag);
      }
    }
    const tagSet = buildTopicHashtags(seed, niche, "reel", derivedTags);
    const nameKeywords = [seed, niche].filter(Boolean).join(" | ").slice(0, 30);

    return {
      success: true,
      seed_topic: seed,
      niche: niche || null,
      live_search_phrases: liveQueries,
      recommended_caption_keywords: liveQueries.slice(0, 6),
      recommended_hashtags_3_to_5: tagSet.hashtags,
      profile_name_seo_example: nameKeywords,
      alt_text_template: `Editorial guide on ${seed}: visual steps and practical examples for ${niche || "creators"}.`.slice(0, 100),
      seo_tip: "Instagram Search indexes your Profile Name, Bio, first 125 chars of your Caption, on-screen Reel text, and Accessibility Alt Text."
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

    const scanGoogle = async (geos) => {
      const out = [];
      await Promise.all(
        geos.map(async (geo) => {
          const xml = await fetchTextSafe(`https://trends.google.com/trending/rss?geo=${geo}`);
          if (!xml) return;
          for (const item of xml.split("<item>").slice(1, limit + 2)) {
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

    const scanReddit = async (subs) => {
      const out = [];
      await Promise.all(
        subs.map(async (sub) => {
          const txt = await fetchTextSafe(`https://www.reddit.com/r/${sub}/hot.json?limit=${limit}`);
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
            out.push({ platform: "twitter_x", source: `X Trends (${reg})`, title: t, score: scoreIgTrend(t, 0.95) });
            if (seen.size >= limit) break;
          }
        })
      );
      return out;
    };

    const [g, r, x] = await Promise.all([
      want("google") || want("youtube") ? scanGoogle(["IN", "US", "GB"]) : [],
      want("reddit") ? scanReddit(["todayilearned", "Damnthatsinteresting", "science", "technology", "design", "explainlikeimfive"]) : [],
      want("x") || want("twitter") ? scanX(["india", "united-states"]) : []
    ]);

    let all = [...g, ...r, ...x];
    const kw = String(args.keywords || "").toLowerCase().split(/[,\s]+/).filter((w) => w.length > 2);
    if (kw.length) {
      all = all.map((t) => ({
        ...t,
        score: t.score + (kw.some((k) => t.title.toLowerCase().includes(k)) ? 18 : 0)
      }));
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
      scanned: { google_trends: g.length, reddit: r.length, twitter_x: x.length },
      keywords: args.keywords || null,
      trends: ranked.map((t) => ({
        ...t,
        virality_score: Math.min(99, t.score),
        recommended_format: t.title.length > 60 ? "carousel" : "reel",
        reel_blueprint: reelBlueprintFor(t.title),
        ig_hook: generateInstagramSeo({ topic: t.title, format: "reel" }).above_fold_hook
      }))
    };
  }

  function planCarousel(args = {}) {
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
      archetype,
      aspect_ratio: args.aspect_ratio || "4:5",
      title_hook: args.title_hook || topic.split(/\s+/).slice(0, 4).join(" ").toUpperCase()
    });

    slides.push({
      slide_number: 1,
      role: "Scroll-Stop Cover Hook",
      headline: coverPrompt.title_hook,
      body_copy: `Swipe to see the complete ${topic} playbook ->`,
      alt_text: `Cover slide for ${topic} carousel guide.`.slice(0, 100),
      visual_prompt: coverPrompt.ai_image_model_prompt
    });

    const middleCount = Math.max(1, slideCount - 2);
    for (let i = 0; i < middleCount; i++) {
      const pt = String(points[i % points.length]).trim();
      const shortHead = pt.split(/[:.—-]/)[0].trim().slice(0, 42);
      slides.push({
        slide_number: i + 2,
        role: i === middleCount - 1 ? "Save-Worthy Summary / Framework" : `Value Slide ${i + 1}`,
        headline: shortHead,
        body_copy: pt,
        alt_text: `Slide ${i + 2} explaining ${shortHead} for ${topic}.`.slice(0, 100),
        visual_prompt: buildInstagramCoverPrompt({
          topic: `${topic} — ${pt}`,
          format: "carousel",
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
      body_copy: `Bookmark this ${topic} guide for later, and send it to a friend building right now.`,
      alt_text: `Final summary and save reminder slide for ${topic}.`.slice(0, 100),
      visual_prompt: buildInstagramCoverPrompt({
        topic: `Clean minimalist closing card for ${topic}`,
        format: "carousel",
        archetype,
        aspect_ratio: args.aspect_ratio || "4:5",
        title_hook: "SAVE THIS GUIDE"
      }).ai_image_model_prompt
    });

    const seo = generateInstagramSeo({ topic, format: "carousel", key_takeaways: points.slice(0, 4) });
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
          `Real breakdown / case study`,
          `Quick tools & workflow checklist`
        ];

    const formats = ["reel", "carousel", "reel", "photo", "reel", "carousel", "reel"];
    const times = ["09:00", "12:30", "19:00"];
    const stepDays = Math.max(1, Math.round(7 / Math.min(7, postsPerWeek)));
    const schedule = [];
    const now = new Date();

    for (let d = 0, idx = 0; d < days; d += stepDays, idx++) {
      const dt = new Date(now.getTime() + (d + 1) * 86400000);
      const format = formats[idx % formats.length];
      const pillar = pillars[idx % pillars.length];
      const time = times[idx % times.length];
      schedule.push({
        day: d + 1,
        date_local: dt.toISOString().slice(0, 10),
        suggested_time: time,
        format,
        aspect_ratio: format === "reel" ? "9:16" : "4:5",
        pillar,
        hook_idea: generateInstagramSeo({ topic: pillar, niche, format }).above_fold_hook,
        story_support: `Post 1-2 behind-the-scenes Stories sharing the new ${format} with a clean poll or question sticker.`
      });
    }

    return {
      success: true,
      niche,
      days,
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
