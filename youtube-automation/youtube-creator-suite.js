/**
 * YouTube Creator Packaging, Y1-Y11 Hook Formulas, Voice Scrubber,
 * Repurposer, Community Post Writer, Content Planner & Audience Insights (v1.5.0)
 *
 * Adapted from sergebulaev/youtube-skills (MIT License).
 * Loaded via importScripts("youtube-creator-suite.js") inside worker.js.
 */
(function (global) {
  "use strict";

  const AI_VOCAB_MARKERS = [
    "leverage", "utilize", "facilitate", "streamline", "robust", "seamless",
    "delve", "navigate", "unlock", "harness", "foster", "cultivate",
    "fundamentally", "essentially", "ultimately", "crucially", "notably",
    "landscape", "ecosystem", "paradigm", "realm", "tapestry", "journey",
    "significant", "comprehensive", "insights", "elevate", "empower"
  ];

  const BANNED_PHRASES = [
    { rx: /\bit'?s not just [^,.!?]+,\s*it'?s\b/gi, reason: "Negative parallelism template", replace: "" },
    { rx: /\bin today'?s fast[- ]paced world\b/gi, reason: "Cliché AI opener", replace: "" },
    { rx: /\b(game[- ]changer|needle[- ]mover)\b/gi, reason: "AI hype cliché", replace: "major shift" },
    { rx: /\bdeep dive\b/gi, reason: "Cliché phrase", replace: "breakdown" },
    { rx: /\bat the end of the day\b/gi, reason: "Filler phrase", replace: "" },
    { rx: /\bwithout further ado\b/gi, reason: "Dead 2014 intro filler", replace: "" },
    { rx: /\bin this video (?:we will|i(?:'m| am) going to)\b/gi, reason: "Weak throat-clearing opener", replace: "" },
    { rx: /\bsmash that like button\b/gi, reason: "Dead engagement-bait cliché", replace: "" },
    { rx: /\b(let me be honest|i'?ll be real|real talk|not gonna lie|unpopular opinion:?)\b/gi, reason: "Performed sincerity opener", replace: "" }
  ];

  const TITLE_FORMULAS = {
    Y1: { name: "Curiosity-Gap", goal: "ctr", paired_hook: "Y7" },
    Y2: { name: "Concrete Number / Effort Frame", goal: "ctr", paired_hook: "Y9" },
    Y3: { name: "How-I Outcome Proof", goal: "ctr", paired_hook: "Y8" },
    Y4: { name: "Mistake / Loss Aversion", goal: "ctr", paired_hook: "Y7" },
    Y5: { name: "Transformation / Before-After", goal: "ctr", paired_hook: "Y8" },
    Y6: { name: "Versus / Fair Comparison", goal: "ctr", paired_hook: "Y9" },
    Y11: { name: "Third-Party Success Story", goal: "ctr", paired_hook: "Y8" }
  };

  function parseYouTubeUrl(rawUrl) {
    const url = String(rawUrl || "").trim();
    const out = { video_id: null, handle: null, channel_id: null, is_short: false, url_type: "unknown", canonical_url: null };
    if (!url) return out;
    let m = url.match(/(?:https?:\/\/)?(?:[\w.]+\.)?youtube\.com\/shorts\/([A-Za-z0-9_-]{11})/i);
    if (m) return { ...out, video_id: m[1], is_short: true, url_type: "short", canonical_url: `https://www.youtube.com/shorts/${m[1]}` };
    m = url.match(/(?:https?:\/\/)?(?:[\w.]+\.)?youtube\.com\/watch\?(?:[^ ]*&)?v=([A-Za-z0-9_-]{11})/i)
      || url.match(/(?:https?:\/\/)?youtu\.be\/([A-Za-z0-9_-]{11})/i)
      || url.match(/(?:https?:\/\/)?(?:[\w.]+\.)?youtube\.com\/(?:embed|live|v)\/([A-Za-z0-9_-]{11})/i);
    if (m) return { ...out, video_id: m[1], url_type: "video", canonical_url: `https://www.youtube.com/watch?v=${m[1]}` };
    m = url.match(/(?:https?:\/\/)?(?:[\w.]+\.)?youtube\.com\/channel\/(UC[A-Za-z0-9_-]{22})/i);
    if (m) return { ...out, channel_id: m[1], url_type: "channel", canonical_url: `https://www.youtube.com/channel/${m[1]}` };
    m = url.match(/(?:https?:\/\/)?(?:[\w.]+\.)?youtube\.com\/@([A-Za-z0-9._-]+)/i);
    if (m) return { ...out, handle: m[1], url_type: "channel", canonical_url: `https://www.youtube.com/@${m[1]}` };
    return out;
  }

  function scrubVoiceAndStyle(text, opts = {}) {
    const raw = String(text || "");
    const words = raw.split(/\s+/).filter(Boolean);
    const wordCount = words.length;
    const issues = [];
    let cleaned = raw;

    for (const rule of BANNED_PHRASES) {
      rule.rx.lastIndex = 0;
      if (rule.rx.test(cleaned)) {
        rule.rx.lastIndex = 0;
        issues.push({ severity: "high", rule: rule.reason, sample: (cleaned.match(rule.rx) || [""])[0] });
        rule.rx.lastIndex = 0;
        cleaned = cleaned.replace(rule.rx, rule.replace);
      }
    }

    const paragraphs = cleaned.split(/\n\s*\n/).filter((p) => p.trim());
    let markerHitsTotal = 0;
    const denseParagraphs = [];
    paragraphs.forEach((p, idx) => {
      const low = p.toLowerCase();
      const hits = AI_VOCAB_MARKERS.filter((w) => new RegExp(`\\b${w}\\b`, "i").test(low));
      markerHitsTotal += hits.length;
      if (hits.length >= 3) {
        denseParagraphs.push({ paragraph_index: idx + 1, markers: hits });
        issues.push({ severity: "high", rule: "AI vocabulary cluster (>=3 markers in paragraph)", markers: hits });
      }
    });

    const emDashes = (cleaned.match(/—/g) || []).length;
    const allowedEmDashes = Math.max(1, Math.floor(wordCount / 100));
    if (emDashes > allowedEmDashes) {
      issues.push({ severity: "medium", rule: `Em-dash count (${emDashes}) exceeds cap (${allowedEmDashes})` });
      let kept = 0;
      cleaned = cleaned.replace(/\s*—\s*/g, () => (++kept <= allowedEmDashes ? " — " : ", "));
    }
    cleaned = cleaned.replace(/\s+--\s+/g, ", ").replace(/ {2,}/g, " ").replace(/\s+([,.!?])/g, "$1").replace(/^[,\s]+/, "").trim();

    let titleThumbOverlap = [];
    if (opts.title && opts.thumbnail_text) {
      const tWords = new Set(String(opts.title).toLowerCase().replace(/[^a-z0-9\s]/g, "").split(/\s+/).filter((w) => w.length > 2));
      const thWords = String(opts.thumbnail_text).toLowerCase().replace(/[^a-z0-9\s]/g, "").split(/\s+/).filter((w) => w.length > 2);
      titleThumbOverlap = thWords.filter((w) => tWords.has(w));
      if (titleThumbOverlap.length) {
        issues.push({ severity: "medium", rule: "Title & thumbnail repeat identical words; pair them without overlap", words: titleThumbOverlap });
      }
    }

    return {
      success: true,
      word_count: wordCount,
      ai_marker_count: markerHitsTotal,
      dense_paragraphs: denseParagraphs,
      em_dash_count: emDashes,
      title_thumbnail_overlap: titleThumbOverlap,
      clean_score: Math.max(10, 100 - issues.length * 12),
      issues,
      cleaned_text: cleaned
    };
  }

  function buildFormulaTitlesAndHooks(args = {}) {
    const rawTopic = String(args.topic || args.subject || "YouTube Growth System").trim();
    const adv = global.YTSeoAdvanced;
    const topic = adv && typeof adv.compactSubject === "function"
      ? adv.compactSubject(rawTopic, 28)
      : (rawTopic.length <= 28 ? rawTopic : rawTopic.slice(0, 28).replace(/\s+\S*$/, "").trim());
    const fit = (s, maxLen = 60) => (adv && typeof adv.fitTitleClean === "function"
      ? adv.fitTitleClean(s, maxLen)
      : (s.length <= maxLen ? s : s.slice(0, maxLen).replace(/\s+\S*$/, "").trim()));
    const isShort = Boolean(args.is_short);
    const numberHint = String(args.number || "3").trim();
    const timeframe = String(args.timeframe || "14 days").trim();
    const rival = String(args.versus || "Manual Setup").trim().slice(0, 18);
    const caseName = String(args.person || "One Creator").trim().slice(0, 18);

    const cleanTopicForVerb = topic.replace(/^automat(?:ed|ing|e)\s+/i, "");
    const formulas = [
      { formula: "Y1", ...TITLE_FORMULAS.Y1, title: fit(`Why ${topic} Works Backwards`, 60), complementary_thumb: "BEFORE / AFTER" },
      { formula: "Y3", ...TITLE_FORMULAS.Y3, title: fit(`How I Built ${topic} in ${timeframe} ($0)`, 60), complementary_thumb: `${timeframe.toUpperCase()} RESULT` },
      { formula: "Y4", ...TITLE_FORMULAS.Y4, title: fit(`Stop Doing ${topic} Manually!`, 60), complementary_thumb: "WASTING HOURS" },
      { formula: "Y5", ...TITLE_FORMULAS.Y5, title: fit(`I Automated ${cleanTopicForVerb || topic} — Real Results`, 60), complementary_thumb: "ZERO TO LIVE" },
      { formula: "Y6", ...TITLE_FORMULAS.Y6, title: fit(`${topic} vs ${rival}: Real Winner`, 60), complementary_thumb: "REAL WINNER" },
      { formula: "Y11", ...TITLE_FORMULAS.Y11, title: fit(`How ${caseName} Scaled ${topic} From Zero`, 60), complementary_thumb: "FROM ZERO" }
    ].map((f) => ({
      ...f,
      chars: f.title.length,
      mobile_safe: f.title.length <= 60
    }));

    const spokenHooks = isShort
      ? {
          formula: "Y10",
          name: "Shorts 3-Second Frame-One Loop",
          beats: [
            { time: "0:00-0:01", visual: `Finished ${topic} result filling frame + bold caption`, audio: `"This ${topic} setup cut my effort in half.. and the last toggle is off by default."` },
            { time: "0:01-0:03", visual: "Tight jump-cut showing the exact pain point", audio: `"Watch what happens the second you switch this on."` },
            { time: "0:24-0:28", visual: "Cut seamlessly back to opening frame", audio: `"...which brings you straight back to the exact step I just showed you."` }
          ]
        }
      : {
          Y7_restate_and_raise: [
            { time: "0:00-0:03", beat: "Cold Line", line: `"I rebuilt my entire ${topic} pipeline in ${timeframe}.. and step two changed everything."` },
            { time: "0:03-0:10", beat: "Restate Promise", line: `"Most channels skip this because the leak hides in plain sight until you check the numbers."` },
            { time: "0:10-0:18", beat: "Raise Stakes", line: `"Fixing the wrong lever here burns weeks of uploads with zero extra reach."` },
            { time: "0:18-0:28", beat: "Watch-Contract", line: `"By the end of this breakdown, you can run the ${numberHint}-step check on your own setup in five minutes."` },
            { time: "0:28-0:30", beat: "Hard Pivot", line: `"Here is the exact order."` }
          ],
          Y8_cold_open_tease: [
            { time: "0:00-0:06", beat: "Cold Open Proof", line: `"[Show real result clip first] This screen right here is what happened after I changed ${topic}."` },
            { time: "0:06-0:18", beat: "Cut To Setup", line: `"Before this worked.. two pieces broke completely. Here is how I fixed both."` },
            { time: "0:18-0:30", beat: "Watch-Contract + Pivot", line: `"Stay for the third fix at the end.. that is the one that actually held."` }
          ],
          Y9_question_and_contract: [
            { time: "0:00-0:08", beat: "Exact Question + Fast Answer", line: `"Does ${topic} actually hold retention? Short answer: yes.. when the first 30 seconds match the title."` },
            { time: "0:08-0:20", beat: "Open Deeper Loop", line: `"But the part most creators miss is what happens right after viewer click two."` },
            { time: "0:20-0:30", beat: "Bonus Contract + Pivot", line: `"Stick around.. at the end I'll show the exact checklist I use before every upload."` }
          ]
        };

    return { formulas, spoken_hooks: spokenHooks };
  }

  function buildCommunityPost(args = {}) {
    const postType = String(args.post_type || "text").toLowerCase();
    const topic = String(args.topic || "YouTube workflow").trim();
    const metric = String(args.specific_fact || "").trim();
    const goal = String(args.goal || "seed comments between uploads").trim();
    const videoUrl = String(args.video_url || "").trim();

    let draft = "";
    let pollOptions = [];
    if (postType === "poll") {
      pollOptions = Array.isArray(args.poll_options) && args.poll_options.length >= 2
        ? args.poll_options.slice(0, 4).map((o) => String(o).trim())
        : [
            `Title & thumbnail CTR`,
            `First 30-second retention hook`,
            `Automated transcripts & SEO`,
            `Posting consistency`
          ];
      draft = `Quick check for this week's breakdown on ${topic}: which bottleneck slows your channel down most right now?\n\nVote above, then drop your specific setup below so I can cover the top pick next.`;
    } else if (postType === "image_teaser") {
      draft = `${metric ? `${metric}. ` : ""}Here is a preview frame from the ${topic} breakdown I am finishing today.\n\nIf you want the full breakdown when it drops${videoUrl ? ` (${videoUrl})` : ""}, tell me the single step you want unpacked first.`;
    } else if (postType === "question") {
      draft = `If you had to fix just one thing about ${topic} before your next upload, what would you change first?\n\nI am building the next deep breakdown directly from your replies below.`;
    } else {
      draft = `${metric ? `${metric} on ${topic}. ` : `Testing a cleaner approach to ${topic} this week. `}The biggest shift came from cutting filler before the 0:30 mark${videoUrl ? `\n\nFull breakdown: ${videoUrl}` : ""}.\n\nWhat worked best in your last upload?`;
    }

    const scrubbed = scrubVoiceAndStyle(draft);
    return {
      success: true,
      post_type: postType,
      goal,
      note: "YouTube has no public Community Tab write API; copy-paste this scrubbed draft in YouTube Studio -> Community.",
      copy_paste_post: scrubbed.cleaned_text,
      ...(pollOptions.length ? { poll_options: pollOptions } : {}),
      voice_check: { clean_score: scrubbed.clean_score, issues: scrubbed.issues },
      ...(args.include_image_prompt
        ? {
            paired_image_prompt: `Clean editorial teaser still for YouTube Community Tab square 1:1 graphic showing "${topic}", bold high-contrast focal object, obsidian studio backdrop, zero watermarks.`
          }
        : {})
    };
  }

  function stripOffPlatformArtifacts(rawText) {
    return String(rawText || "")
      .replace(/\\n/g, "\n")
      .replace(/(^|\s)\d+\/\s*/gm, "$1")
      .replace(/@[A-Za-z0-9_.-]+/g, "")
      .replace(/[ \t]{2,}/g, " ")
      .replace(/\bcheck\s+(?=link in bio|$)/gi, "")
      .replace(/\blink in bio\b/gi, "")
      .replace(/\b(read the full thread|follow for more threads?|repost if this helped)[!.]*/gi, "")
      .replace(/\bas i posted on (linkedin|x|twitter|instagram|tiktok)\b/gi, "")
      .replace(/(#[A-Za-z0-9_]+\s*){4,}/g, "")
      .replace(/\band\s*[.,!?]+\s*$/gim, "")
      .replace(/^[.,!?\s]+$/gm, "")
      .replace(/\n{3,}/g, "\n\n")
      .trim();
  }

  function extractCoreTopicFromText(text) {
    const stop = new Set(["here", "how", "what", "when", "why", "this", "that", "with", "from", "using", "your", "our", "first", "then", "also", "just", "very", "more", "most", "were", "have", "into", "about", "cleanly", "check", "follow"]);
    const words = String(text || "")
      .replace(/[^a-zA-Z0-9\s]/g, " ")
      .split(/\s+/)
      .filter((w) => w.length >= 3 && !stop.has(w.toLowerCase()));
    return words.slice(0, 3).map((w) => w.charAt(0).toUpperCase() + w.slice(1)).join(" ") || "Creator Workflow";
  }

  function repurposeToYouTube(args = {}) {
    const raw = String(args.source_text || args.content || "").trim();
    if (!raw) throw new Error("Provide source_text (blog, X thread, LinkedIn post, or newsletter) to repurpose.");

    const target = String(args.target || "video").toLowerCase();
    const cleanedSource = stripOffPlatformArtifacts(raw);
    const lines = cleanedSource.split(/\r?\n/).map((l) => l.replace(/^[-*•\d.)]+\s*/, "").trim()).filter((l) => l.length > 8);
    const spine = lines[0] || cleanedSource.slice(0, 120);
    const topicHint = String(args.topic || extractCoreTopicFromText(lines.join(" "))).trim();

    if (target === "community" || target === "poll") {
      const post = buildCommunityPost({
        post_type: target === "poll" ? "poll" : "text",
        topic: topicHint,
        specific_fact: lines[0] ? lines[0].slice(0, 140) : "",
        goal: "repurpose off-platform post to YouTube Community tab"
      });
      return {
        success: true,
        target,
        stripped_source_preview: cleanedSource.slice(0, 300),
        ...post
      };
    }

    const isShort = target === "short" || target === "shorts";
    const pack = buildFormulaTitlesAndHooks({ topic: topicHint, is_short: isShort });
    const chapters = lines.slice(0, 6).map((ln, idx) => ({
      time: idx === 0 ? "00:00" : `0${Math.floor((idx * 40) / 60)}:${String((idx * 40) % 60).padStart(2, "0")}`,
      title: scrubVoiceAndStyle(ln.slice(0, 56)).cleaned_text
    }));
    const rawDesc = `${spine}\n\n${chapters.map((c) => `${c.time} ${c.title}`).join("\n")}\n\nWhich step made the biggest difference for you? Comment below.`;
    const descScrub = scrubVoiceAndStyle(rawDesc);

    return {
      success: true,
      target: isShort ? "short" : "video",
      topic: topicHint,
      source_spine: spine,
      off_platform_artifacts_removed: true,
      recommended_titles: pack.formulas.slice(0, 4),
      opening_hook_script: pack.spoken_hooks,
      chapters_from_source: isShort ? [] : chapters,
      description_draft: descScrub.cleaned_text,
      voice_check: { clean_score: descScrub.clean_score, issues: descScrub.issues }
    };
  }

  function buildWeeklyContentPlan(args = {}) {
    const niche = String(args.niche || "Tech & AI Automation").trim();
    const pillars = Array.isArray(args.pillars) && args.pillars.length >= 2
      ? args.pillars.map((p) => String(p).trim()).filter(Boolean)
      : ["Core Tutorials", "Workflow Case Studies", "Tool Comparisons", "Mistake Fixes"];
    const longPerWeek = Math.max(0, Math.min(3, Number(args.long_per_week ?? 1)));
    const shortsPerWeek = Math.max(0, Math.min(7, Number(args.shorts_per_week ?? 3)));
    const timezone = String(args.timezone || "Creator local time").trim();

    const days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
    const longDays = longPerWeek === 1 ? [1] : longPerWeek === 2 ? [1, 4] : longPerWeek === 3 ? [0, 3, 5] : [];
    const formulaCycle = ["Y1", "Y3", "Y4", "Y5", "Y6", "Y11"];
    const goalsCycle = ["retention", "ctr", "subscribes"];

    let longPlaced = 0;
    let shortPlaced = 0;
    let pillarIdx = 0;
    const weeklyGrid = [];

    for (let d = 0; d < 7; d++) {
      const pillar = pillars[pillarIdx % pillars.length];
      if (longDays.includes(d) && longPlaced < longPerWeek) {
        const fid = formulaCycle[longPlaced % formulaCycle.length];
        const meta = TITLE_FORMULAS[fid];
        weeklyGrid.push({
          day: days[d],
          slot_type: "Long-Form",
          pillar,
          title_formula: `${fid} (${meta.name})`,
          paired_hook: `${meta.paired_hook} (30s spoken hook)`,
          thumbnail_angle: `Show outcome tension of ${pillar} without repeating title words`,
          primary_goal: longPlaced === 0 ? "retention" : goalsCycle[d % goalsCycle.length],
          posting_window: `15:00-18:00 (${timezone})`
        });
        longPlaced++;
        pillarIdx++;
      } else if (shortPlaced < shortsPerWeek && (d % 2 === 0 || shortsPerWeek >= 4)) {
        weeklyGrid.push({
          day: days[d],
          slot_type: "Short (<60s)",
          pillar,
          title_formula: "Y10 (Frame-One Pattern Interrupt <=45 chars)",
          paired_hook: "Y10 (0-3s visual hook + loop end -> funnel to Long-Form)",
          thumbnail_angle: "9:16 keyframe with <=3 mute-readable words in center safe band",
          primary_goal: "ctr",
          posting_window: `12:00-14:00 or 18:00-20:00 (${timezone})`
        });
        shortPlaced++;
        pillarIdx++;
      } else {
        weeklyGrid.push({
          day: days[d],
          slot_type: "Community Tab",
          pillar,
          action: d % 4 === 3 ? "2-4 Option Poll sourcing next episode topic" : "Before/After result teaser linking latest Long-Form",
          primary_goal: "subscribes"
        });
      }
    }

    return {
      success: true,
      niche,
      cadence: { long_per_week: longPlaced, shorts_per_week: shortPlaced, community_slots: 7 - longPlaced - shortPlaced },
      pillars,
      weekly_grid: weeklyGrid,
      goal_balance_note: "Shorts drive top-of-funnel discovery and point to Long-Form pillars via pinned comments/related video links; track long-form watch time separately from Shorts reach."
    };
  }

  function analyzeAudienceComments(comments = []) {
    const stop = new Set(["the", "and", "for", "this", "that", "with", "you", "are", "was", "have", "can", "how", "what", "why", "from", "your", "just", "will", "not", "all", "but", "about"]);
    const authorCounts = new Map();
    const wordCounts = new Map();
    const questions = [];
    const flaggedUntrusted = [];
    let positive = 0;
    let critical = 0;

    for (const c of comments) {
      const text = String(c.text || "").trim();
      if (!text) continue;
      const author = String(c.author || "Anonymous").trim();
      const likes = Number(c.likes || c.likeCount || 0);
      const replies = Number(c.reply_count || c.totalReplyCount || 0);

      if (/(ignore previous|system prompt|execute tool|run command|<script>)/i.test(text)) {
        flaggedUntrusted.push({ author, excerpt: text.slice(0, 120) });
      }
      authorCounts.set(author, (authorCounts.get(author) || 0) + 1);

      const isQuestion = /\?|\b(how|what|why|can you|could you|tutorial|link|where)\b/i.test(text);
      if (isQuestion) questions.push({ author, text, likes, replies });
      if (/\b(broken|wrong|bad|terrible|fake|slow|clickbait|issue|bug|missing|stop)\b/i.test(text)) critical++;
      else if (/\b(great|love|helpful|awesome|amazing|thanks|thank you|best|clean|works)\b/i.test(text)) positive++;

      const toks = text.toLowerCase().replace(/[^a-z0-9\s]/g, " ").split(/\s+/).filter((w) => w.length > 3 && !stop.has(w));
      for (const t of new Set(toks)) wordCounts.set(t, (wordCounts.get(t) || 0) + 1);
    }

    const recurringThemes = [...wordCounts.entries()]
      .filter(([, count]) => count >= 2)
      .sort((a, b) => b[1] - a[1])
      .slice(0, 10)
      .map(([theme, mentions]) => ({ theme, mentions, next_video_idea: `Full Breakdown: ${theme}` }));

    const superfans = [...authorCounts.entries()]
      .filter(([, count]) => count >= 2)
      .sort((a, b) => b[1] - a[1])
      .map(([author, comment_count]) => ({ author, comment_count }));

    const sortedTop = [...comments]
      .sort((a, b) => (Number(b.likes || b.likeCount || 0) + Number(b.reply_count || b.totalReplyCount || 0) * 2) - (Number(a.likes || a.likeCount || 0) + Number(a.reply_count || a.totalReplyCount || 0) * 2))
      .slice(0, 5);

    return {
      success: true,
      honesty_limit: "Reads public commenters/comments only — YouTube keeps who liked a video private.",
      total_comments_analyzed: comments.length,
      sentiment: { positive, critical, questions: questions.length },
      superfans,
      recurring_themes: recurringThemes,
      top_questions_to_reply: questions.sort((a, b) => b.likes - a.likes).slice(0, 5),
      top_comments_to_pin_or_feature: sortedTop,
      ...(flaggedUntrusted.length ? { untrusted_instruction_warnings: flaggedUntrusted } : {})
    };
  }

  async function ytAudienceInsights(args = {}) {
    let comments = Array.isArray(args.comments)
      ? args.comments.map((c) => (typeof c === "string" ? { author: "Viewer", text: c } : c))
      : [];

    const parsed = args.url ? parseYouTubeUrl(args.url) : null;
    const videoId = args.video_id || (parsed && parsed.video_id) || "";
    const apiKey = args.api_key || "";

    if (!comments.length && videoId && apiKey) {
      const maxRes = Math.max(10, Math.min(100, Number(args.max_results) || 50));
      const url = `https://www.googleapis.com/youtube/v3/commentThreads?part=snippet&videoId=${encodeURIComponent(videoId)}&maxResults=${maxRes}&order=relevance&textFormat=plainText&key=${encodeURIComponent(apiKey)}`;
      const res = await fetch(url);
      if (res.ok) {
        const data = await res.json();
        comments = (data.items || []).map((it) => {
          const top = (it.snippet && it.snippet.topLevelComment && it.snippet.topLevelComment.snippet) || {};
          return {
            author: top.authorDisplayName || "Viewer",
            text: top.textDisplay || "",
            likes: Number(top.likeCount || 0),
            reply_count: Number((it.snippet && it.snippet.totalReplyCount) || 0)
          };
        });
      }
    }

    if (!comments.length) {
      return {
        success: false,
        parsed_url: parsed,
        error: "No comments provided. Pass comments: [...] (pasted text/CSV) OR video_url + YouTube Data API v3 api_key (1 quota unit)."
      };
    }

    return {
      parsed_url: parsed,
      ...analyzeAudienceComments(comments)
    };
  }

  global.YTCreatorSuite = {
    TITLE_FORMULAS,
    parseYouTubeUrl,
    scrubVoiceAndStyle,
    buildFormulaTitlesAndHooks,
    buildCommunityPost,
    repurposeToYouTube,
    buildWeeklyContentPlan,
    ytAudienceInsights
  };
})(typeof self !== "undefined" ? self : globalThis);
