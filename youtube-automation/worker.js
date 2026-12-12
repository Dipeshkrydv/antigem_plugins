/**
 * AntiGem WebView MCP Service Worker for YouTube Automation & SEO Studio (v3.1.0)
 *
 * Architecture:
 * - Runs natively inside AntiGem's WebView browser (no external Chrome bridge).
 * - Built-in DeepX Google Flow engine v1.2.9 (deepx-bundle.js: Standard & Agent modes + quota fallback)
 *   plus MeiGen editorial art-direction prompts for YouTube thumbnails.
 * - Channel-aware SEO & Analytics suite (youtube-seo-advanced.js, youtube-creator-suite.js):
 *   YouTube Suggest keyword research, cached search & competitor benchmarks, 15s hook scripts,
 *   VideoObject JSON-LD, Community Tab publishing, Studio Analytics, and comment moderation.
 * - Fast media inspector (yt_inspect_media + scripts/analyze_video.py) with sibling .srt/.vtt/script reuse.
 * - Full YouTube Studio lifecycle automation (yt-studio.js): channel profile memory, upload transfer vs
 *   SD/HD processing vs Public Checks tracking, Shorts & Videos catalog/proof verification, and scheduling.
 */

importScripts("deepx-bundle.js");
importScripts("yt-studio.js");
importScripts("meigen-prompts-engine.js");
importScripts("youtube-seo-advanced.js");
importScripts("youtube-creator-suite.js");

const DEEPX = self.DeepXFlow;
DEEPX.configureDeepX({ pluginId: "youtube-automation", version: "3.2.0" });

const DEEPX_TOOLS = new Set([
  "deepx_generate",
  "deepx_job_status",
  "deepx_check_login",
  "deepx_status",
  "deepx_cancel_job",
  "deepx_get_options",
  "deepx_upscale_media",
  "deepx_download_media",
  "deepx_upload_asset",
  "deepx_model_status",
  "flow_agent_status",
  "deepx_flow_agent_status",
  "flow_agent_toggle",
  "deepx_flow_agent_toggle",
  "flow_agent_configure",
  "deepx_flow_agent_configure",
  "flow_report_quota_and_fallback",
  "flow_get_ui_diagnostics",
  "flow_highlight_controls",
  "flow_get_last_media",
  "flow_get_media",
  "flow_list_media"
]);

const PLUGIN_ID = "youtube-automation";
const PLUGIN_VERSION = "3.2.0";
const ytJobs = new Map();
const attachedDebuggerTabs = new Set();
const debuggerLeases = new Map();

// ============================================================================
// 1. Utility, Storage, Debugger Lease & Local File Resolution
// ============================================================================

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function getStorage(keys) {
  try {
    return await chrome.storage.local.get(keys);
  } catch (_) {
    return {};
  }
}

async function setStorage(obj) {
  try {
    await chrome.storage.local.set(obj);
  } catch (_) {}
}

async function sha256Hex(str) {
  const buf = new TextEncoder().encode(String(str || ""));
  const hashBuf = await crypto.subtle.digest("SHA-256", buf);
  return Array.from(new Uint8Array(hashBuf))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

const YT_SUPPORTED_VIDEO_EXTS = new Set([
  "mp4", "mov", "m4v", "webm", "mkv", "avi", "wmv", "flv",
  "3gp", "3gpp", "mpeg", "mpg", "mpe", "mts", "m2ts", "ts",
  "ogv", "hevc", "h265", "divx", "xvid"
]);

const YT_SUPPORTED_IMAGE_EXTS = new Set(["jpg", "jpeg", "png", "webp", "gif", "bmp"]);

function guessMimeType(filePath) {
  const ext = (String(filePath || "").split("?")[0].split(".").pop() || "").toLowerCase();
  const map = {
    jpg: "image/jpeg",
    jpeg: "image/jpeg",
    png: "image/png",
    webp: "image/webp",
    gif: "image/gif",
    bmp: "image/bmp",
    avif: "image/avif",
    mp4: "video/mp4",
    mov: "video/quicktime",
    m4v: "video/x-m4v",
    webm: "video/webm",
    mkv: "video/x-matroska",
    avi: "video/x-msvideo",
    wmv: "video/x-ms-wmv",
    flv: "video/x-flv",
    "3gp": "video/3gpp",
    "3gpp": "video/3gpp",
    mpeg: "video/mpeg",
    mpg: "video/mpeg",
    mpe: "video/mpeg",
    mts: "video/mp2t",
    m2ts: "video/mp2t",
    ts: "video/mp2t",
    ogv: "video/ogg",
    hevc: "video/mp4",
    h265: "video/mp4",
    divx: "video/x-msvideo",
    xvid: "video/x-msvideo",
    srt: "text/plain",
    vtt: "text/vtt",
    txt: "text/plain",
    json: "application/json"
  };
  return map[ext] || "application/octet-stream";
}

function isVideoPath(filePath) {
  return /^video\//.test(guessMimeType(filePath));
}

function isImagePath(filePath) {
  return /^image\//.test(guessMimeType(filePath));
}

function classifyYouTubeVideoFormat({
  width = null,
  height = null,
  rotation = 0,
  dimsAlreadyOriented = false,
  duration = 0,
  filename = "",
  mimeType = "",
  videoCodec = null,
  audioCodec = null,
  hasAudio = null
} = {}) {
  let w = Number(width) || null;
  let h = Number(height) || null;
  const rotNorm = ((Math.round(Number(rotation) || 0) % 360) + 360) % 360;
  const rotated90or270 = rotNorm === 90 || rotNorm === 270;
  if (!dimsAlreadyOriented && rotated90or270 && w && h) {
    const tmp = w;
    w = h;
    h = tmp;
  }

  let aspectRatio = null;
  let ratioNum = null;
  let orientation = "unknown";
  if (w && h) {
    ratioNum = w / h;
    if (Math.abs(ratioNum - 21 / 9) < 0.16) aspectRatio = "21:9";
    else if (Math.abs(ratioNum - 16 / 9) < 0.12) aspectRatio = "16:9";
    else if (Math.abs(ratioNum - 3 / 2) < 0.08) aspectRatio = "3:2";
    else if (Math.abs(ratioNum - 4 / 3) < 0.09) aspectRatio = "4:3";
    else if (Math.abs(ratioNum - 1.0) < 0.08) aspectRatio = "1:1";
    else if (Math.abs(ratioNum - 4 / 5) < 0.09) aspectRatio = "4:5";
    else if (Math.abs(ratioNum - 2 / 3) < 0.06) aspectRatio = "2:3";
    else if (Math.abs(ratioNum - 9 / 16) < 0.12) aspectRatio = "9:16";
    else {
      const gcd = (a, b) => (b === 0 ? a : gcd(b, a % b));
      const g = gcd(Math.round(w), Math.round(h)) || 1;
      const rw = Math.round(w / g);
      const rh = Math.round(h / g);
      aspectRatio = (rw <= 40 && rh <= 40) ? `${rw}:${rh}` : `${ratioNum.toFixed(2)}:1`;
    }
    if (Math.abs(ratioNum - 1.0) < 0.08) orientation = "square";
    else if (h > w) orientation = "vertical";
    else orientation = "landscape";
  } else if (/\bshorts?\b|\bvertical\b|\b9x16\b|\b9_16\b/i.test(filename)) {
    orientation = "vertical";
    aspectRatio = "9:16";
  }

  const dur = Number(duration) || 0;
  const isVerticalOrSquare = orientation === "vertical" || orientation === "square";
  const withinShortsDuration = dur <= 0 || dur <= 180.5;
  const filenameHintShort = /\bshorts?\b|\bvertical\b|\b9x16\b|\b9_16\b/i.test(filename);
  const isShort = Boolean(
    (isVerticalOrSquare && withinShortsDuration) ||
    (dur > 0 && dur <= 180.5 && filenameHintShort)
  );
  const shortTier = !isShort ? "long_form" : (dur > 60.5 ? "extended_short_3min" : "classic_short_60s");
  const ext = (String(filename || "").split(".").pop() || "").toLowerCase();
  const containerSupported = !ext || YT_SUPPORTED_VIDEO_EXTS.has(ext);
  const recommendedThumbAspect = isShort ? "9:16" : "16:9";

  const warnings = [];
  if (rotated90or270 && !dimsAlreadyOriented) {
    warnings.push(`Phone rotation metadata (${rotNorm}°) detected: effective frame is ${w}x${h} (${aspectRatio}).`);
  }
  if (isShort && dur > 60.5) {
    warnings.push(`Extended Short (${Math.round(dur)}s <= 180s): YouTube classifies vertical/square videos up to 3 minutes as Shorts.`);
  }
  if (isVerticalOrSquare && dur > 180.5) {
    warnings.push(`Vertical video is ${Math.round(dur)}s (> 180s limit), so YouTube Studio treats it as a standard Long-Form video rather than a Short.`);
  }
  if (!containerSupported) {
    warnings.push(`Uncommon extension ".${ext}": verify YouTube Studio accepts it or remux cleanly to .mp4 (H.264/AAC).`);
  }
  if (hasAudio === false) {
    warnings.push("Video stream has no audio track detected; music or narration recommended before publishing.");
  }

  return {
    container: ext || "unknown",
    mime_type: mimeType || guessMimeType(filename),
    container_supported_by_youtube: containerSupported,
    width: w,
    height: h,
    resolution: (w && h) ? `${w}x${h}` : null,
    rotation: rotNorm,
    aspect_ratio: aspectRatio,
    orientation,
    duration: dur ? Number(dur.toFixed(2)) : 0,
    is_short: isShort,
    short_tier: shortTier,
    youtube_format: isShort ? "youtube_short" : "long_video",
    recommended_thumbnail_aspect: recommendedThumbAspect,
    recommended_thumbnail_policy: isShort ? "shorts_web_optional" : "custom_16_9_recommended",
    video_codec: videoCodec || undefined,
    audio_codec: audioCodec || undefined,
    has_audio: typeof hasAudio === "boolean" ? hasAudio : undefined,
    warnings
  };
}

async function autoDiscoverLatestMedia(preferVideo = false) {
  if (!chrome.antigem || typeof chrome.antigem.listFiles !== "function") return null;
  const searchDirs = [
    { path: "~/flow-media", recursive: false },
    { path: "~/yt-thumbs", recursive: false },
    { path: "~/.antigem/uploads", recursive: true },
    { path: "/sdcard/Download/AntiGem", recursive: false },
    { path: "/storage/emulated/0/Download/AntiGem", recursive: false },
    { path: "/sdcard/Download", recursive: false },
    { path: "/storage/emulated/0/Download", recursive: false },
    { path: "/sdcard/Movies", recursive: false },
    { path: "/storage/emulated/0/Movies", recursive: false },
    { path: "/sdcard/DCIM/Camera", recursive: false },
    { path: "/storage/emulated/0/DCIM/Camera", recursive: false },
    { path: "/sdcard/DCIM/ScreenRecorder", recursive: false },
    { path: "/storage/emulated/0/DCIM/ScreenRecorder", recursive: false },
    { path: "/sdcard/Videos", recursive: false },
    { path: "/storage/emulated/0/Videos", recursive: false },
    { path: "/sdcard/Pictures", recursive: false },
    { path: "/storage/emulated/0/Pictures", recursive: false },
    { path: "~/Downloads", recursive: false },
    { path: "~/Desktop", recursive: false },
    { path: "~/Movies", recursive: false },
    { path: "~/Pictures", recursive: false }
  ];
  const validExts = preferVideo ? YT_SUPPORTED_VIDEO_EXTS : YT_SUPPORTED_IMAGE_EXTS;
  let best = null;
  for (const item of searchDirs) {
    try {
      const entries = await chrome.antigem.listFiles({ path: item.path, recursive: item.recursive, limit: 200 });
      if (!Array.isArray(entries)) continue;
      for (const entry of entries) {
        if (!entry || !entry.isFile || entry.isDirectory) continue;
        const ext = (String(entry.name || entry.path || "").split(".").pop() || "").toLowerCase();
        if (!validExts.has(ext) || (entry.size || 0) < 1024) continue;
        const mtime = entry.modified || entry.mtime || 0;
        if (!best || mtime > best.mtime) {
          best = {
            path: entry.path,
            size: entry.size || 0,
            mtime,
            mimeType: guessMimeType(entry.path),
            filename: entry.name || entry.path.split("/").pop(),
            fingerprint: `file:${entry.path}:${entry.size || 0}:${mtime}`,
            verified: true
          };
        }
      }
    } catch (_) {}
  }
  return best;
}

async function resolveLocalFile(rawPath, preferVideo = false) {
  let trimmed = String(rawPath || "").trim();
  if (trimmed.startsWith("file://")) {
    try { trimmed = decodeURIComponent(trimmed.replace(/^file:\/\//i, "")); }
    catch (_) { trimmed = trimmed.replace(/^file:\/\//i, ""); }
  }
  if (!trimmed || /^(latest|newest|auto|last|recent)$/i.test(trimmed)) {
    const discovered = await autoDiscoverLatestMedia(preferVideo);
    if (discovered) return discovered;
    if (!trimmed) {
      const err = new Error("No media file path provided and no recent media found.");
      err.code = "MEDIA_PATH_MISSING";
      err.needsUserInput = true;
      err.userMessage = preferVideo
        ? "Please provide the local file path to the video you want to upload (no recent video file was found automatically)."
        : "Please provide the local file path to the image or subtitle file.";
      throw err;
    }
  }

  const candidates = [trimmed];
  if (trimmed.startsWith("~/")) {
    const rel = trimmed.slice(2);
    candidates.push(
      `/data/data/com.antigem.app/files/home/${rel}`,
      `/data/data/com.termux/files/home/${rel}`,
      `/storage/emulated/0/${rel}`,
      `/sdcard/${rel}`
    );
  } else if (trimmed.startsWith("/sdcard/")) {
    candidates.push(`/storage/emulated/0/${trimmed.slice("/sdcard/".length)}`);
  } else if (trimmed.startsWith("/storage/emulated/0/")) {
    candidates.push(`/sdcard/${trimmed.slice("/storage/emulated/0/".length)}`);
  } else if (!trimmed.startsWith("/")) {
    candidates.push(
      `~/flow-media/${trimmed}`,
      `~/yt-thumbs/${trimmed}`,
      `~/Movies/${trimmed}`,
      `~/Pictures/${trimmed}`,
      `~/Downloads/${trimmed}`,
      `~/Desktop/${trimmed}`,
      `/sdcard/Download/AntiGem/${trimmed}`,
      `/storage/emulated/0/Download/AntiGem/${trimmed}`,
      `/sdcard/Download/${trimmed}`,
      `/storage/emulated/0/Download/${trimmed}`,
      `/sdcard/Movies/${trimmed}`,
      `/storage/emulated/0/Movies/${trimmed}`,
      `/sdcard/DCIM/Camera/${trimmed}`,
      `/storage/emulated/0/DCIM/Camera/${trimmed}`,
      `/sdcard/DCIM/ScreenRecorder/${trimmed}`,
      `/storage/emulated/0/DCIM/ScreenRecorder/${trimmed}`,
      `/sdcard/Videos/${trimmed}`,
      `/storage/emulated/0/Videos/${trimmed}`,
      `/sdcard/Pictures/${trimmed}`,
      `/storage/emulated/0/Pictures/${trimmed}`
    );
  }

  if (chrome.antigem && typeof chrome.antigem.stat === "function") {
    for (const c of candidates) {
      try {
        const st = await chrome.antigem.stat({ path: c });
        if (st && st.isFile !== false && !st.isDirectory && (st.size || 0) > 0) {
          const p = st.path || c;
          const mtime = st.modified || st.mtime || 0;
          return {
            path: p,
            size: st.size || 0,
            mtime,
            mimeType: guessMimeType(p),
            filename: p.split("/").pop() || "upload.bin",
            fingerprint: `file:${p}:${st.size || 0}:${mtime}`,
            verified: true
          };
        }
      } catch (_) {}
    }
  }

  const err = new Error(`Local file not found or empty: ${trimmed}`);
  err.code = "FILE_NOT_FOUND";
  err.needsUserInput = true;
  err.missingPath = trimmed;
  err.userMessage = `I couldn't find the file "${trimmed}" on your device (or it is empty). Please check the file path and send the correct one.`;
  err.askUser = [{ id: "file_path", question: `File not found: ${trimmed}. Please enter or verify the file path.` }];
  throw err;
}

async function waitForTabComplete(tabId, timeoutMs = 20000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    try {
      const tab = await chrome.tabs.get(tabId);
      if (tab && tab.status === "complete" && tab.url && tab.url !== "about:blank") return tab;
    } catch (_) {
      return null;
    }
    await sleep(300);
  }
  return null;
}

async function ensureDebuggerAttached(tabId) {
  if (!chrome.debugger || typeof chrome.debugger.attach !== "function") return false;
  if (attachedDebuggerTabs.has(tabId)) {
    debuggerLeases.set(tabId, (debuggerLeases.get(tabId) || 0) + 1);
    return true;
  }
  const deadline = Date.now() + 10000;
  let selfReset = false;
  for (;;) {
    try {
      await chrome.debugger.attach({ tabId }, "1.3");
      attachedDebuggerTabs.add(tabId);
      debuggerLeases.set(tabId, (debuggerLeases.get(tabId) || 0) + 1);
      return true;
    } catch (err) {
      const msg = String((err && err.message) || err || "");
      if (/already attached/i.test(msg) && !/another/i.test(msg) && !selfReset) {
        selfReset = true;
        try { await chrome.debugger.detach({ tabId }); } catch (_) {}
        continue;
      }
      if (!/another/i.test(msg) || Date.now() >= deadline) return false;
      await sleep(400);
    }
  }
}

async function releaseDebugger(tabId) {
  const left = Math.max(0, (debuggerLeases.get(tabId) || 0) - 1);
  if (left) {
    debuggerLeases.set(tabId, left);
    return;
  }
  debuggerLeases.delete(tabId);
  if (!attachedDebuggerTabs.delete(tabId)) return;
  try { await chrome.debugger.detach({ tabId }); } catch (_) {}
}

if (chrome.debugger && chrome.debugger.onDetach) {
  chrome.debugger.onDetach.addListener((source) => {
    if (source && source.tabId) {
      attachedDebuggerTabs.delete(source.tabId);
      debuggerLeases.delete(source.tabId);
    }
  });
}

// ============================================================================
// 2. Transcript-Driven YouTube SEO Engine & Thumbnail Prompt Builder
// ============================================================================

const YT_NICHES = {
  tech_ai: {
    keywords: ["ai", "agent", "mcp", "automation", "python", "javascript", "code", "coding", "api", "app", "software", "gemini", "claude", "gpt", "whisper", "docker", "linux", "plugin", "extension", "browser", "youtube", "workflow"],
    power_words: ["Automated", "Unfair", "24/7", "Step-by-Step", "Zero-Code", "Secret", "Insane", "Full System"],
    category: "Science & Technology",
    archetype: "dark_pro_ui_showcase",
    ab_archetypes: ["dark_pro_ui_showcase", "split_before_after", "isometric_tech_cutaway"]
  },
  finance_business: {
    keywords: ["money", "finance", "business", "startup", "income", "revenue", "sales", "marketing", "client", "profit", "passive", "invest", "stock", "crypto", "growth", "agency"],
    power_words: ["Scalable", "High-Leverage", "Profitable", "Compounding", "Hidden", "Truth", "Zero-Risk"],
    category: "Education",
    archetype: "swiss_youtube_growth",
    ab_archetypes: ["swiss_youtube_growth", "dual_exposure_portrait", "minimalist_monolith"]
  },
  motivation_mindset: {
    keywords: ["habit", "focus", "discipline", "mindset", "dopamine", "procrastination", "routine", "success", "brain", "psychology", "confidence", "goal", "productivity"],
    power_words: ["Unstoppable", "Relentless", "Rewire", "Brutal Truth", "Life-Changing", "Mastery"],
    category: "Education",
    archetype: "dual_exposure_portrait",
    ab_archetypes: ["dual_exposure_portrait", "classical_fusion", "spatial_typography_3d"]
  },
  fitness_health: {
    keywords: ["gym", "workout", "muscle", "fat", "diet", "health", "sleep", "protein", "running", "body", "training"],
    power_words: ["Science-Backed", "Fix This", "Optimal", "Zero-BS", "Proven"],
    category: "Howto & Style",
    archetype: "split_before_after",
    ab_archetypes: ["split_before_after", "minimalist_monolith", "surreal_metaphor"]
  },
  story_explainer: {
    keywords: [
      "history", "story", "mystery", "case", "war", "spy", "secret", "ancient", "crime", "documentary",
      "why", "truth", "hidden", "moral", "lesson", "missed", "second", "seconds", "minute", "choice", "decision",
      "कहानी", "सबक", "ज़िंदगी", "जिंदगी", "मौका", "सेकंड", "मिनट", "सच", "सीख", "ट्रेन", "गाड़ी", "फैसला"
    ],
    power_words: ["Untold", "Exposed", "Real Story", "True Lesson", "Turning Point", "Don't Miss"],
    category: "Entertainment",
    archetype: "classical_fusion",
    ab_archetypes: ["classical_fusion", "surreal_metaphor", "dual_exposure_portrait"]
  },
  general: {
    keywords: [],
    power_words: ["Real Story", "Truth", "What Happened", "Important", "Lesson", "Watch This"],
    category: "Entertainment",
    archetype: "swiss_youtube_growth",
    ab_archetypes: ["swiss_youtube_growth", "dual_exposure_portrait", "classical_fusion"]
  }
};

const STOP_WORDS = new Set([
  "the", "and", "for", "with", "that", "this", "from", "your", "our", "you", "are", "have", "has", "had",
  "was", "were", "been", "being", "more", "about", "what", "when", "where", "which", "while", "who", "how",
  "why", "into", "will", "just", "most", "some", "they", "them", "their", "there", "here", "then", "than",
  "also", "very", "much", "many", "such", "only", "even", "back", "over", "after", "before", "because",
  "could", "would", "should", "going", "make", "like", "know", "want", "need", "today", "video", "welcome",
  "guys", "hello", "watch", "really", "actually", "basically", "right", "thing", "things", "something",
  "first", "next", "finally", "complete", "wrong", "instead", "straight", "automatically",
  "using", "use", "used", "step", "steps", "can", "not", "but", "out", "now", "all", "one", "two", "three",
  "get", "got", "did", "does", "way", "let", "lets", "see", "show", "build", "create", "guide", "tutorial",
  "है", "हैं", "था", "थी", "थे", "का", "की", "के", "को", "में", "से", "पर", "और", "एक", "वह", "वो", "यह", "ये",
  "उस", "उसने", "उसके", "उसकी", "उन", "अपनी", "अपने", "अपना", "लिए", "गया", "गई", "गए", "कर", "किया", "करने",
  "नहीं", "भी", "तो", "ही", "जब", "तब", "इस", "सिर्फ", "सिर्फ़", "तभी", "रहा", "रही", "रहे", "होता", "हुआ", "हुई",
  "था।", "है।", "गया।", "बहुत", "कुछ", "सब", "तरफ", "तरफ़", "पास", "साथ", "बाद", "पहले", "लेकिन", "मगर", "अगर", "या"
]);

const SHORT_DOMAIN_TOKENS = new Set(["ai", "ml", "ui", "ux", "js", "ts", "2d", "3d", "go", "vr", "ar", "os"]);

function detectYtNiche(text) {
  const lower = String(text || "").toLowerCase();
  let best = "general";
  let topScore = 0;
  for (const [key, conf] of Object.entries(YT_NICHES)) {
    if (!conf.keywords || !conf.keywords.length) continue;
    let score = 0;
    for (const kw of conf.keywords) {
      if (/[^\x00-\x7F]/.test(kw)) {
        if (lower.includes(kw.toLowerCase())) score++;
      } else if (new RegExp(`\\b${kw}\\b`, "i").test(lower)) {
        score++;
      }
    }
    if (score > topScore) {
      topScore = score;
      best = key;
    }
  }
  return { niche: best, config: YT_NICHES[best] || YT_NICHES.general };
}

function extractKeywordsFromTranscript(text, maxTerms = 14) {
  const cleaned = String(text || "")
    .toLowerCase()
    .replace(/[\u0964\u0965।॥]/g, " ")
    .replace(/[^a-z0-9\s\u0900-\u097F]/g, " ");
  const tokens = cleaned.split(/\s+/).filter((w) => (w.length >= 3 || SHORT_DOMAIN_TOKENS.has(w)) && !STOP_WORDS.has(w));
  const freq = new Map();
  for (const w of tokens) freq.set(w, (freq.get(w) || 0) + 1);

  const bigrams = new Map();
  for (let i = 0; i < tokens.length - 1; i++) {
    if (tokens[i] === tokens[i + 1]) continue;
    const bg = `${tokens[i]} ${tokens[i + 1]}`;
    bigrams.set(bg, (bigrams.get(bg) || 0) + 1);
  }

  const topBigrams = [...bigrams.entries()]
    .filter(([, c]) => c >= 2)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 5)
    .map(([k]) => k);

  const domainKeywords = new Set(Object.values(YT_NICHES).flatMap((n) => n.keywords));
  const topWords = [...freq.entries()]
    .sort((a, b) => {
      const scoreA = a[1] + (domainKeywords.has(a[0]) ? 1.5 : 0);
      const scoreB = b[1] + (domainKeywords.has(b[0]) ? 1.5 : 0);
      return scoreB - scoreA;
    })
    .slice(0, maxTerms)
    .map(([k]) => k);

  return [...new Set([...topBigrams, ...topWords])].slice(0, maxTerms);
}

function formatTs(seconds) {
  const s = Math.max(0, Math.round(Number(seconds) || 0));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const sec = s % 60;
  if (h > 0) return `${h}:${String(m).padStart(2, "0")}:${String(sec).padStart(2, "0")}`;
  return `${String(m).padStart(2, "0")}:${String(sec).padStart(2, "0")}`;
}

function deriveChaptersFromSegments(segments, durationSec) {
  if (!Array.isArray(segments) || segments.length < 3) return [];
  const totalDur = durationSec || Number(segments[segments.length - 1].end) || 0;
  if (totalDur < 35) return [];

  const targetCount = totalDur < 90 ? 3 : totalDur < 240 ? 4 : totalDur < 600 ? 5 : 6;
  const cleanHeading = (txt, fb) => {
    const words = String(txt || "").replace(/[\r\n]+/g, " ").trim().split(/\s+/).filter(Boolean);
    if (!words.length) return fb;
    let h = words.slice(0, 7).join(" ").replace(/[.,;:!?-]+$/, "");
    if (h.length > 56) h = h.slice(0, 53).replace(/\s+\S*$/, "");
    return h.charAt(0).toUpperCase() + h.slice(1);
  };

  const pickWithGap = (gap) => {
    const out = [{ time: "00:00", title: cleanHeading(segments[0].text, "Introduction & Hook") }];
    let lastSec = 0;
    for (let i = 1; i < segments.length; i++) {
      const sec = Number(segments[i].start) || 0;
      if (sec - lastSec >= gap && (totalDur - sec) >= 10) {
        out.push({ time: formatTs(sec), title: cleanHeading(segments[i].text, `Part ${out.length + 1}`) });
        lastSec = sec;
        if (out.length >= targetCount) break;
      }
    }
    return out;
  };

  const primary = pickWithGap(Math.max(10, totalDur / (targetCount + 0.5)));
  if (primary.length >= 3) return primary;
  const fallback = pickWithGap(10);
  return fallback.length >= 3 ? fallback : [];
}

function generateYouTubeTags({ topic, keywords = [], liveKeywords = [], competitorKeywords = [], isShort = false, isHindi = false, niche = "general", channelName = "", maxChars = 260, maxTags = isShort ? 8 : 10 }) {
  const cleanPhrase = (s) =>
    String(s || "")
      .toLowerCase()
      .replace(/[,<>#\u0964\u0965।॥]+/g, " ")
      .replace(/\s+/g, " ")
      .trim()
      .replace(/\b([a-z0-9]+)(?:\s+\1\b)+/gi, "$1");

  const base = cleanPhrase(topic);
  const coreTopic = base.replace(/^(how to|how|why|what|when|where)\s+/i, "").trim() || base;
  const coreWords = coreTopic.split(" ").filter((w) => w && !["the", "a", "an", "and", "or", "with", "for"].includes(w));
  const anchor = coreTopic.length > 32 ? coreWords.slice(0, 4).join(" ") : coreTopic;
  const anchorWords = new Set(anchor.split(" ").filter(Boolean));
  const weakSingleTags = new Set([
    "non", "runs", "handles", "think", "means", "part", "way", "thing", "things", "using", "used",
    "gets", "makes", "video", "youtube", "viral", "free", "best", "full", "कभी", "देखी", "हाथ", "साढ़े"
  ]);

  // Focused 5-10 high-signal tags (no over-tagging or comma-stuffed single filler tokens)
  const pool = [];
  if (base && base.length <= 42) pool.push(base);
  if (anchor && anchor !== base && anchor.length <= 42) pool.push(anchor);
  for (const lk of (liveKeywords || []).slice(0, 6)) {
    const k = cleanPhrase(lk);
    if (k && k.length >= 4 && k.length <= 42) pool.push(k);
  }
  for (const ck of (competitorKeywords || []).slice(0, 4)) {
    const k = cleanPhrase(ck);
    if (k && k.length >= 4 && k.length <= 42) pool.push(k);
  }

  for (const kw of (keywords || [])) {
    const k = cleanPhrase(kw);
    if (!k) continue;
    const kWords = k.split(" ").filter(Boolean);
    if (kWords.length === 1 && (kWords[0].length < 4 || weakSingleTags.has(kWords[0]))) continue;
    if (kWords.length >= 2) pool.push(k);
    else if (pool.length < maxTags - 2) pool.push(k);
  }

  const isTutorialContext = niche === "tech_ai" || /\b(how to|tutorial|guide|setup|install|step by step|build|automate)\b/i.test(`${base} ${(keywords || []).join(" ")}`);
  if (isTutorialContext && anchor && !anchorWords.has("tutorial") && `${anchor} tutorial`.length <= 42) {
    pool.push(`${anchor} tutorial`);
  } else if (niche === "story_explainer") {
    const isHi = isHindi || /[\u0900-\u097F]/.test(anchor);
    pool.push(isHi ? "hindi story" : "short story", isHi ? "moral story" : "storytime");
  }
  if (isShort) pool.push("youtube shorts", "shorts");

  const brandTag = channelName && channelName !== "YouTube Creator" ? cleanPhrase(channelName).replace(/^@/, "") : "";
  const brandReserve = brandTag ? brandTag.length + 1 : 0;

  const seen = new Set();
  const wordCounts = new Map();
  const tags = [];
  let charTotal = 0;
  const budgetBeforeBrand = Math.max(100, maxChars - brandReserve);

  for (const raw of pool) {
    if (tags.length >= (brandTag ? maxTags - 1 : maxTags)) break;
    const tag = cleanPhrase(raw);
    if (!tag || tag.length < 3 || tag.length > 42 || seen.has(tag) || tag === brandTag) continue;
    const words = tag.split(" ");
    if (words.some((w, idx) => idx > 0 && w === words[idx - 1])) continue;
    if (words.some((w) => (wordCounts.get(w) || 0) >= 3)) continue;
    const added = (tags.length ? 1 : 0) + tag.length;
    if (charTotal + added > budgetBeforeBrand) continue;
    seen.add(tag);
    tags.push(tag);
    charTotal += added;
    for (const w of words) wordCounts.set(w, (wordCounts.get(w) || 0) + 1);
  }

  if (brandTag && tags.length < maxTags && !seen.has(brandTag) && charTotal + (tags.length ? 1 : 0) + brandTag.length <= maxChars) {
    tags.push(brandTag);
  }
  return tags;
}

const YT_THUMBNAIL_STYLE_MODES = {
  realistic: {
    render_spec: "Natural 35mm documentary & creator photography (Kodak Portra 400 / Sony FX3 filmic still), candid human micro-detail, natural daylight or practical lamp key, subtle authentic 35mm grain, zero airbrushed wax skin or glossy CGI",
    lighting_bias: "Motivated practical lamp or window daylight with deep natural shadows"
  },
  documentary: {
    render_spec: "Investigative Leica 35mm archival editorial photograph, moody practical desk lamp pool, genuine physical paper, concrete and worn metal textures, unpolished analog realism",
    lighting_bias: "Focused overhead warm tungsten lamp falling off cleanly into dark charcoal shadows"
  },
  anime: {
    render_spec: "1990s hand-painted theatrical cel anime key frame (clean inked linework and hand-painted gouache backgrounds), natural morning/evening light, zero glowing digital particles",
    lighting_bias: "Warm directional window or sky light casting clean cel shadow shapes"
  },
  illustration: {
    render_spec: "Authentic Vox / NYT cut-paper & halftone print editorial collage on warm cream cotton cardstock, matte offset ink and real scissors-cut edges, restrained 3-color palette, zero 3D plastic extrusions",
    lighting_bias: "Flat diffused tabletop light casting crisp real paper-cut depth shadows"
  }
};

// Proven YouTube Creator & Editorial Documentary Thumbnail Archetypes (zero AI-slop / zero fake charts / zero template pills)
const YT_THUMBNAIL_PRESETS = {
  swiss_youtube_growth: {
    label: "Editorial Story & Growth Tension",
    camera_optics: "35mm natural documentary portrait framing at f/2.0 with crisp shallow background bokeh",
    lighting_setup: "Warm practical key light against a quiet shadowy wall with one saturated crimson accent prop",
    color_palette: "deep slate charcoal, off-white paper, signal crimson red, muted walnut",
    material_physics: "real human expression, matte cardstock or physical prop, subtle 35mm grain (screens turned away or softly blurred with zero tiny unreadable text)",
    spatial_layers: {
      foreground: "expressive creator or concrete focal prop framed cleanly on the right third",
      midground: "subtle real physical contrast object or hand-drawn red marker strike on paper",
      background: "uncluttered dark matte room leaving clean open space on the left third"
    },
    typography_style: "heavy condensed flat white grotesque type anchored on open left third"
  },
  split_before_after: {
    label: "Real-World 50/50 Contrast Split",
    camera_optics: "28mm straight-on symmetrical documentary comparison divided cleanly down the vertical center",
    lighting_setup: "Cold dreary overcast fluorescent look on the left contrasted against bright warm sunlit clarity on the right",
    color_palette: "cold desaturated grey-blue left vs warm golden daylight neutral right with crisp thin white center divider",
    material_physics: "real-world environmental contrast — genuine tangled chaos on left vs calm minimal setup on right",
    spatial_layers: {
      foreground: "razor-straight thin white vertical center divider",
      midground: "left frame shows visible physical struggle/mess; right frame shows calm resolved outcome",
      background: "two authentic contrasting environments legible at thumbnail size"
    },
    typography_style: "bold flat sans label anchored clean top-left"
  },
  dual_exposure_portrait: {
    label: "Documentary Close-Up & Archival Print",
    camera_optics: "85mm f/1.8 intimate documentary portrait layered cleanly over silver-gelatin archival backdrop",
    lighting_setup: "Dramatic single-side studio bounce light separating natural skin texture against dark silver-black backdrop",
    color_palette: "charcoal black, silver-gelatin monochrome, natural human skin tones, one signal red hairline accent",
    material_physics: "authentic medium-format film grain, real hair strands and eyes in tack-sharp focus",
    spatial_layers: {
      foreground: "candid high-emotion close-up portrait (subtle determination, shock, or focus — never exaggerated cartoon faces) on right third",
      midground: "faded black-and-white archival scene quietly veiled behind",
      background: "deep dark shadow field leaving clean left breathing room"
    },
    typography_style: "stark white condensed magazine display type with clean shadow separation"
  },
  spatial_typography_3d: {
    label: "Editorial Poster Subject-Over-Type",
    camera_optics: "35mm low-angle editorial hero framing with genuine physical depth",
    lighting_setup: "Overhead diffused key light casting soft grounded contact shadow behind physical foreground subject",
    color_palette: "deep matte off-black wall, stark chalk-white matte letters, warm brass or terracotta accent",
    material_physics: "physical hero object cleanly positioned in front of matte painted background letters",
    spatial_layers: {
      foreground: "single iconic real-world hero object anchored firmly in lower-center foreground",
      midground: "subtle natural cast shadow between object and matte wall",
      background: "quiet uncluttered dark matte plaster wall"
    },
    typography_style: "colossal flat matte white architectural sans lettering partially tucked behind foreground subject"
  },
  dark_neon_saas_dashboard: {
    label: "Dark-Mode Pro Hardware & Studio Focus",
    camera_optics: "35mm intimate over-shoulder or tabletop angle at f/1.8 shallow depth of field",
    lighting_setup: "Warm practical tungsten desk lamp cutting across a dark room with soft screen rim light on hands",
    color_palette: "deep matte charcoal, warm walnut wood, brushed dark aluminum, warm tungsten amber, clean off-white",
    material_physics: "real brushed metal hardware, worn mechanical keyboard or camera lens, monitor slightly angled/out-of-focus in shallow bokeh so NO messy fake UI text appears",
    spatial_layers: {
      foreground: "expressive hands holding hardware or leaning beside dark matte laptop on the right",
      midground: "softly blurred practical warm lamp and quiet workstation bokeh",
      background: "dark unobstructed shadowy studio corner on top-left"
    },
    typography_style: "crisp matte white sans headline in dark open top-left space"
  },
  isometric_tech_cutaway: {
    label: "Hands-On Hardware & Schematic Breakdown",
    camera_optics: "45-degree clean overhead workshop photography at f/4.0 sharp detail",
    lighting_setup: "Even diffused overhead shop daylight showing real metal, wire, and paper grain",
    color_palette: "matte drafting slate, brushed aluminum, raw copper wire, subtle safety amber mark",
    material_physics: "real disassembled hardware parts arranged neatly on a cutting mat with crisp physical caliper/ink line",
    spatial_layers: {
      foreground: "authentic physical mechanism/device opened cleanly on drafting mat",
      midground: "two clean thin graphic callout pointers leading to the broken/upgraded part",
      background: "quiet neutral matte grey bench top with clean top-left open zone"
    },
    typography_style: "sharp architectural grotesque display title in crisp white"
  },
  tactile_workspace: {
    label: "Candid Creator Behind-The-Scenes Shot",
    camera_optics: "35mm candid documentary over-the-shoulder shot in a real lived-in creator room",
    lighting_setup: "Window daylight from one side balanced with warm 3000K desk lamp",
    color_palette: "natural oiled oak, deep shadows, warm skin tone, crisp white",
    material_physics: "authentic camera lens glass, dynamic XLR microphone boom, messy real notes/cables blurred gently behind",
    spatial_layers: {
      foreground: "creator reacting naturally at desk beside real camera rig on right half",
      midground: "warm out-of-focus monitor glow (zero readable gibberish UI text)",
      background: "clean dark/uncluttered left wall space"
    },
    typography_style: "punchy flat white condensed sans text in clean upper-left"
  },
  classical_fusion: {
    label: "Investigative Dossier & Historical Proof",
    camera_optics: "50mm moody documentary tabletop framing at f/2.0",
    lighting_setup: "Single overhead practical reading lamp spotlighting paper evidence on dark wood table",
    color_palette: "aged manila paper, charcoal slate, deep crimson wax/marker, warm tungsten gold",
    material_physics: "real physical case folder, faded silver-print photo, red grease-pencil circle, brass object on dark oak",
    spatial_layers: {
      foreground: "open archival photograph or key piece of physical evidence lit sharply in warm pool of light",
      midground: "manila case file edge and subtle red ink circle (zero fake gibberish paragraphs)",
      background: "dark shadowy walnut table fading to near-black at top-left"
    },
    typography_style: "stark editorial ivory condensed headline in open shadow space"
  },
  surreal_metaphor: {
    label: "Editorial Conceptual Physical Metaphor",
    camera_optics: "50mm crisp commercial photography still isolating ONE bold real-world visual metaphor",
    lighting_setup: "Directional natural hard-soft key light carving dramatic shape and shadow on real tabletop",
    color_palette: "travertine stone, deep charcoal, burnished brass, vivid vermilion accent",
    material_physics: "tangible physical metaphor photographed in real life — e.g. heavy padlock, tipped brass balance scale, burning match, cracked porcelain cup",
    spatial_layers: {
      foreground: "one unmistakable bold physical object telling the whole conflict in 0.3 seconds",
      midground: "subtle tension detail (tilting weight, snapped cord, single shadow)",
      background: "clean uncluttered matte stone/charcoal sweep"
    },
    typography_style: "heavy stark flat sans headline in open opposite third"
  },
  kinetic_blueprint: {
    label: "Vox Archival Cutout & Editorial Collage",
    camera_optics: "Flat overhead copy-stand scan composite with authentic real paper elevation",
    lighting_setup: "Even copy-stand light highlighting paper grain and torn/cut edges",
    color_palette: "warm archival cream paper, deep charcoal ink, bold vermilion red, solid cobalt blue",
    material_physics: "crisp B&W halftone newspaper photo cutout placed over ONE bold solid flat crimson/cobalt geometric shape on textured graph paper",
    spatial_layers: {
      foreground: "real halftone cutout subject with narrow rough-cut white paper margin and single hand-drawn red marker arrow",
      midground: "giant solid flat vermilion circle or cobalt block anchoring composition",
      background: "warm textured cream graph paper canvas"
    },
    typography_style: "black Swiss grotesque type with translucent yellow marker stroke"
  },
  minimalist_monolith: {
    label: "Bold Object Macro Isolation",
    camera_optics: "85mm macro prime lens stripping away every distraction except one iconic object",
    lighting_setup: "Clean dramatic overhead rim light carving edges out of dark matte backdrop",
    color_palette: "deep matte obsidian, brushed silver, warm amber rim highlight, pure white",
    material_physics: "machined metal, smoked glass, leather or stone in tack-sharp macro focus",
    spatial_layers: {
      foreground: "one oversized iconic object pushed cleanly onto the right third",
      midground: "clean subtle contact reflection on dark surface",
      background: "quiet seamless deep charcoal fade on left and bottom-right"
    },
    typography_style: "giant stark off-white condensed type on clean dark left third"
  }
};

const DANGLING_TAIL_WORDS = new Set([
  "of", "to", "in", "on", "for", "with", "and", "or", "the", "a", "an",
  "by", "from", "at", "into", "our", "your", "their", "my", "is", "are", "was", "were"
]);

function normalizeThumbHook(rawText, topic) {
  const cleaned = String(rawText || topic || "THE REAL REASON")
    .replace(/#[a-zA-Z0-9_]+/g, "")
    .replace(/\b(full|complete|step[\s-]+by[\s-]+step|tutorial|guide|workflow|overview|watch\s+this)\b/gi, " ")
    .replace(/[\s:—\-/|]+/g, " ")
    .trim();
  const words = cleaned.split(/\s+/).filter(Boolean).slice(0, 3);
  while (words.length > 1 && DANGLING_TAIL_WORDS.has(words[words.length - 1].toLowerCase())) {
    words.pop();
  }
  return (words.join(" ") || "ONE FIX").toUpperCase();
}

function deriveThumbHookFromTopic(topic, niche = "tech_ai") {
  const txt = String(topic || "").trim();
  const pct = txt.match(/\b(\d{1,3}%)\b/);
  if (pct && /\b(burn\s*out|quit|fail|lose|stop|drop|mistake|miss)\b/i.test(txt)) {
    const verb = /\b(burn\s*out|quit)\b/i.test(txt) ? "QUIT" : (/\bfail\b/i.test(txt) ? "FAIL" : "MISS THIS");
    return `${pct[1]} ${verb}`;
  }
  return buildComplementaryThumbHook(txt, txt, niche);
}

function defaultThumbSubtitle() {
  // Never auto-stuff cheesy secondary promo badges ("FULL GUIDE", "AUTOPILOT"); only render if caller explicitly supplies subtitle.
  return "";
}

function buildTopicVisualScene(topic, draftContext = "", niche = "tech_ai", archKey = "swiss_youtube_growth") {
  const combined = `${topic} ${draftContext}`.toLowerCase();

  let coreSubject = `a candid documentary photograph capturing "${topic}" through one unmistakable real-world object and expressive human tension in natural shallow focus`;
  if (draftContext) {
    coreSubject = `${draftContext.replace(/\.+$/, "")} staged as an authentic documentary photograph with natural imperfections and blurred background (zero tiny screen text)`;
  } else if (/\b(burn\s*out|exhaust|quit|stress|overwhelm|late\s+night)\b/.test(combined)) {
    coreSubject = "an exhausted creator resting elbows on an empty wooden table late at night beside a cold mug and switched-off camera in dim window light";
  } else if (/\b(youtube|studio|ctr|thumbnail|views|algorithm|channel|creator|upload|shorts)\b/.test(combined)) {
    coreSubject = "a tired creator staring intently at a single red view-drop warning note taped beside a real cinema camera in quiet late-evening studio light";
  } else if (/\b(fix|bug|error|broken|crash|mistake|fail|stop|debug|problem)\b/.test(combined)) {
    coreSubject = "hands resting beside an old brass alarm clock reading midnight and a bold red grease-pencil cross marked through an open paper notebook";
  } else if (/\b(ai|agent|automation|workflow|mcp|bot|code|coding|script|api|tech|saas|software)\b/.test(combined)) {
    coreSubject = "a close-up over-the-shoulder shot of a developer turning away from a softly out-of-focus dark laptop monitor toward a clean steel desk lamp (no readable screen gibberish)";
  } else if (/\b(money|revenue|profit|finance|crypto|stock|startup|business|wealth|sales|scam)\b/.test(combined)) {
    coreSubject = "a heavy vintage brass balance scale on dark walnut stacked unevenly with torn paper bills against a single gold weight under overhead tungsten light";
  } else if (/\b(story|mystery|secret|truth|crime|history|documentary|exposed|case|war|spy)\b/.test(combined)) {
    coreSubject = "an open weathered kraft manila evidence dossier on dark oak beside a vintage black-and-white photograph pinned with a red grease-pencil circle under a warm reading lamp";
  } else if (/\b(gym|workout|sleep|health|diet|muscle|running|fat)\b/.test(combined)) {
    coreSubject = "an athlete paused catching breath in moody early-morning rain beside a stark bedside clock showing 3:14 AM in cold blue window light";
  } else if (niche === "motivation_mindset" || /\b(brain|focus|mindset|habit|dopamine|productivity)\b/.test(combined)) {
    coreSubject = "a calm person standing alone by a bright morning window holding a heavy steel chain and open hardcover journal in natural film grain";
  } else if (/\b(phone|camera|hardware|iphone|android|mic|lens|pc|gpu)\b/.test(combined)) {
    coreSubject = "real hands dissecting exposed anodized metal and copper hardware components on a worn grey shop cutting mat in crisp daylight";
  }

  if (archKey === "split_before_after") {
    return draftContext
      ? `authentic 50/50 split photograph contrasting ${coreSubject}: desaturated cold chaotic left half divided by a razor-straight thin white line from bright calm resolved right half`
      : `authentic 50/50 comparison photograph divided by a straight thin white line: cold overcast frustrated left half vs bright sunlit resolved right half of ${coreSubject}`;
  }
  if (archKey === "isometric_tech_cutaway") {
    return `clean overhead workshop photograph of real physical hardware parts and schematics for "${topic}" neatly laid on matte slate cutting mat (zero tiny fake labels)`;
  }
  if (archKey === "dual_exposure_portrait") {
    return `editorial documentary portrait where a candid full-color foreground reaction of ${coreSubject} sits sharply over a quiet silver-gelatin monochrome backdrop`;
  }
  if (archKey === "kinetic_blueprint") {
    return `authentic Vox-style cut-paper editorial collage of ${coreSubject}: crisp monochrome archival halftone cutout with thin hand-cut white border over a bold solid red circle on cream graph cardstock`;
  }
  if (archKey === "spatial_typography_3d") {
    return `clean dramatic editorial hero shot where physical ${coreSubject} overlaps the lower edge of oversized matte flat background wall lettering`;
  }
  if (archKey === "tactile_workspace") {
    return `authentic candid behind-the-scenes creator room shot featuring ${coreSubject}, natural window light and out-of-focus studio shelf`;
  }
  if (archKey === "classical_fusion") {
    return `moody investigative documentary tabletop shot of ${coreSubject} lit cleanly by a single overhead tungsten lamp against dark charcoal shadow`;
  }
  if (archKey === "surreal_metaphor") {
    return `stark conceptual editorial still-life photograph visualizing ${coreSubject} against an uncluttered stone wall`;
  }
  if (archKey === "minimalist_monolith") {
    return `dramatic 85mm macro product isolation of ${coreSubject} emerging from deep dark matte shadow on the right third`;
  }
  return `compelling documentary photograph centered on ${coreSubject}, pushed cleanly to the right third with quiet open breathing space on the left`;
}

if (typeof YT_THUMBNAIL_PRESETS === "object" && !YT_THUMBNAIL_PRESETS.dark_pro_ui_showcase && YT_THUMBNAIL_PRESETS.dark_neon_saas_dashboard) {
  YT_THUMBNAIL_PRESETS.dark_pro_ui_showcase = YT_THUMBNAIL_PRESETS.dark_neon_saas_dashboard;
}

function buildYtThumbnailPrompt(args = {}) {
  const topic = String(args.topic || args.title || "Viral Video Breakdown").trim();
  const aspect = (args.aspect_ratio === "9:16" || args.is_short) ? "9:16" : "16:9";
  const detectedNiche = detectYtNiche(`${topic} ${args.title_hook || ""} ${args.draft_prompt || ""}`);
  const requestedArch = args.archetype === "dark_neon_saas_dashboard" ? "dark_pro_ui_showcase" : args.archetype;
  const archKey = requestedArch && YT_THUMBNAIL_PRESETS[requestedArch] ? requestedArch : detectedNiche.config.archetype;
  const preset = YT_THUMBNAIL_PRESETS[archKey] || YT_THUMBNAIL_PRESETS.swiss_youtube_growth;
  const styleKey = YT_THUMBNAIL_STYLE_MODES[args.style_mode] ? args.style_mode : "realistic";
  const styleSpec = YT_THUMBNAIL_STYLE_MODES[styleKey];
  const cleanArtwork = Boolean(args.no_text || args.text_mode === "clean_artwork");

  const dominantHook = args.title_hook
    ? normalizeThumbHook(args.title_hook, topic)
    : (args.title ? normalizeThumbHook(args.title, topic) : deriveThumbHookFromTopic(topic, detectedNiche.niche));
  const subtitle = args.subtitle ? String(args.subtitle).trim().toUpperCase() : "";
  const colorPalette = String(args.color_palette || preset.color_palette)
    .replace(/#[0-9A-Fa-f]{3,8}\b/g, "")
    .replace(/\s*,\s*/g, ", ")
    .replace(/^,\s*|,\s*$/g, "")
    .replace(/\s{2,}/g, " ")
    .trim() || preset.color_palette;
  const draftContext = String(args.visual_scene || args.draft_prompt || "").trim();

  const safeZoneRule = aspect === "9:16"
    ? "Keep key subject centered inside the middle 60% vertical band, leaving the upper edge open and lower-right dark."
    : "Push focal subject cleanly to the right third (or clean 50/50 split) so the left/top-left third stays calm and unobstructed and bottom-right stays dark for YouTube's timestamp badge.";

  const focalConcept = buildTopicVisualScene(topic, draftContext, detectedNiche.niche, archKey);

  const textDirective = cleanArtwork
    ? "Artwork ONLY — strictly NO text, NO letters, NO numbers, NO watermarks, NO UI dashboards, keeping the left/top-left third quiet for crisp post-production typography."
    : (subtitle
        ? `Place ONLY short stark bold flat headline text reading "${dominantHook}" with a tiny subtle tag "${subtitle}" in the open left space (zero glowing bezels, zero extra tiny text elsewhere).`
        : `Place ONLY 1 ultra-clean bold matte display phrase reading "${dominantHook}" in the quiet open left/top space with subtle shadow separation — zero secondary badges, zero buttons, zero extra text anywhere in the scene.`);

  const realismDirective = "Genuine human photography and restrained editorial design: authentic skin texture, real physical imperfections, subtle 35mm grain — zero glossy CGI skin, zero crystal brains, zero glowing holograms, zero sci-fi neon rings, zero cheesy Canva icons or busy screen UI gibberish.";

  const prompt = [
    `${aspect} cinematic still: ${styleSpec.render_spec}.`,
    `${focalConcept}, captured via ${preset.camera_optics}.`,
    `${preset.lighting_setup}; ${styleSpec.lighting_bias}; restrained ${colorPalette} tones and ${preset.material_physics}.`,
    `${safeZoneRule} ${textDirective} ${realismDirective}`
  ].filter(Boolean).join(" ").replace(/\s{2,}/g, " ").trim();

  const hookSlug = topic.toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "").slice(0, 28) || "thumb";
  return {
    success: true,
    topic,
    title_hook: dominantHook,
    subtitle,
    text_mode: cleanArtwork ? "clean_artwork" : "minimal_text",
    archetype: archKey,
    archetype_label: preset.label,
    style_mode: styleKey,
    aspect_ratio: aspect,
    enhanced_from_draft: Boolean(draftContext),
    ai_image_model_prompt: prompt,
    compositor_command: `python3 ~/extensions/youtube-automation/scripts/render_thumbnail.py --image "<flow_image_path>" --text "${dominantHook}" --aspect ${aspect} --out ~/yt-thumbs/${hookSlug}.jpg`,
    technical_blueprint: {
      method: "Human Creator & Documentary Art-Direction Engine",
      text_mode: cleanArtwork ? "clean_artwork" : "minimal_text",
      archetype: archKey,
      style_mode: styleKey,
      aspect_ratio: aspect,
      camera_optics: preset.camera_optics,
      lighting_setup: preset.lighting_setup,
      color_palette: colorPalette,
      material_physics: preset.material_physics,
      spatial_layers: preset.spatial_layers,
      typography: {
        dominant_hook: dominantHook,
        secondary_badge: subtitle || undefined,
        treatment: preset.typography_style
      },
      safe_zone_rule: safeZoneRule
    }
  };
}

function buildYtThumbnailABPrompts(args = {}) {
  const topic = String(args.topic || args.title || "Viral Video Breakdown").trim();
  const detectedNiche = detectYtNiche(`${topic} ${args.title_hook || ""} ${args.draft_prompt || ""}`);
  const count = Math.max(2, Math.min(4, Number(args.count || args.ab_count) || 3));

  const customList = Array.isArray(args.archetypes) ? args.archetypes.filter((a) => YT_THUMBNAIL_PRESETS[a]) : [];
  const defaultCycle = detectedNiche.config.ab_archetypes || [detectedNiche.config.archetype, "split_before_after", "spatial_typography_3d", "swiss_youtube_growth"];
  const fallbackPool = ["split_before_after", "spatial_typography_3d", "swiss_youtube_growth", "dual_exposure_portrait"];
  const selectedArchetypes = [];
  for (const key of [...customList, ...defaultCycle, ...fallbackPool]) {
    if (YT_THUMBNAIL_PRESETS[key] && !selectedArchetypes.includes(key)) selectedArchetypes.push(key);
    if (selectedArchetypes.length >= count) break;
  }

  const styleRotation = args.style_mode && YT_THUMBNAIL_STYLE_MODES[args.style_mode]
    ? [args.style_mode]
    : ["realistic", "documentary", "illustration", "anime"];
  const titleWordsLow = new Set(topic.toLowerCase().replace(/[^a-z0-9\s]/g, " ").split(/\s+/).filter((w) => w.length >= 3));
  const angleCandidates = [
    args.title_hook ? normalizeThumbHook(args.title_hook, topic) : deriveThumbHookFromTopic(topic, detectedNiche.niche),
    "WHY IT FAILS",
    "THE HIDDEN COST",
    "ONE SIMPLE FIX",
    "NO ONE KNEW",
    "STOP THIS NOW",
    "THE REAL REASON"
  ];
  const hookSuffixes = [];
  for (const cand of angleCandidates) {
    if (hookSuffixes.includes(cand)) continue;
    const cWords = cand.toLowerCase().replace(/[^a-z0-9\s]/g, " ").split(/\s+/).filter((w) => w.length >= 3);
    if (hookSuffixes.length === 0 || !cWords.some((w) => titleWordsLow.has(w))) {
      hookSuffixes.push(cand);
    }
    if (hookSuffixes.length >= 4) break;
  }
  while (hookSuffixes.length < 4) hookSuffixes.push("THE TRUTH");
  const badgeCycle = args.subtitle ? [args.subtitle] : ["", "", "", ""];

  const variants = selectedArchetypes.map((archKey, idx) => {
    const bp = buildYtThumbnailPrompt({
      ...args,
      archetype: archKey,
      style_mode: styleRotation[idx % styleRotation.length],
      title_hook: hookSuffixes[idx],
      subtitle: badgeCycle[idx] || ""
    });
    return {
      variant_id: String.fromCharCode(65 + idx),
      direction: `${bp.archetype_label} (${bp.style_mode})`,
      archetype: bp.archetype,
      style_mode: bp.style_mode,
      text_mode: bp.text_mode,
      title_hook: bp.title_hook,
      ai_image_model_prompt: bp.ai_image_model_prompt,
      compositor_command: bp.compositor_command,
      technical_blueprint: bp.technical_blueprint
    };
  });

  return {
    success: true,
    method: "MeiGen Pro Composite A/B Prompt-Crafter (distinct visual directions)",
    topic,
    niche: detectedNiche.niche,
    aspect_ratio: variants[0].technical_blueprint.aspect_ratio,
    count: variants.length,
    variants,
    deepx_batch_prompts: variants.map((v) => v.ai_image_model_prompt),
    next_step: "Pass deepx_batch_prompts into deepx_generate { prompts, aspect_ratio, media_type: 'image', generation_mode } (standard or agent) or call deepx_yt_generate_thumbnail { topic, ab_count: 3 } to render via Google Flow (MeiGen is for prompting only; never generate media via MeiGen)."
  };
}

function toCleanTitleCase(raw) {
  const acronyms = new Set(["ai", "seo", "api", "ui", "ux", "2d", "3d", "yt", "tv", "hd", "4k", "us", "uk"]);
  const minor = new Set(["a", "an", "and", "at", "by", "for", "from", "in", "of", "on", "or", "the", "to", "with"]);
  const words = String(raw || "").trim().split(/\s+/).filter(Boolean);
  return words.map((w, idx) => {
    const bare = w.replace(/[^a-zA-Z0-9]/g, "").toLowerCase();
    if (acronyms.has(bare)) return w.toUpperCase();
    if (/^youtube$/i.test(bare)) return "YouTube";
    if (idx > 0 && idx < words.length - 1 && minor.has(bare)) return w.toLowerCase();
    return w.charAt(0).toUpperCase() + w.slice(1);
  }).join(" ");
}

function buildComplementaryThumbHook(primaryTitle, topic, niche = "tech_ai") {
  const titleWords = new Set(
    String(primaryTitle || "").toLowerCase().replace(/[^a-z0-9\s]/g, " ").split(/\s+/).filter((w) => w.length >= 3)
  );
  const poolByNiche = {
    tech_ai: ["IT BROKE.", "ONE FIX", "$0 SETUP", "STOP THIS", "BEFORE/AFTER", "WHY IT FAILS"],
    finance_business: ["REAL COST", "THE TRAP", "DO THIS FIRST", "$0 TO LIVE", "WHY IT FAILED"],
    story_explainer: ["NO ONE KNEW", "THE TRUTH", "WHAT HAPPENED", "IT LIED.", "EXPOSED"],
    motivation_mindset: ["DO THIS FIRST", "STOP WAITING", "THE SHIFT", "CHANGE ONE THING"],
    fitness_health: ["DAY 1 TO 30", "FIX THIS", "REAL TEST", "STOP DOING THIS"]
  };
  const candidates = [...(poolByNiche[niche] || poolByNiche.tech_ai), "WHY IT FAILS", "REAL PROOF", "THE REAL REASON", "ONE FIX"];
  for (const cand of candidates) {
    const words = cand.toLowerCase().replace(/[^a-z0-9\s]/g, " ").split(/\s+/).filter((w) => w.length >= 3);
    const overlap = words.filter((w) => titleWords.has(w));
    if (overlap.length === 0) return cand;
  }
  return "THE TRUTH";
}

function inferVideoUploadProfile({ videoPath = "", transcriptText = "", topic = "", duration = 0, isShort = false, niche = "general", category = "", channelName = "", channelProfile = null } = {}) {
  const combined = `${videoPath} ${topic} ${transcriptText}`.toLowerCase();
  const cp = channelProfile && typeof channelProfile === "object" ? channelProfile : {};

  // 1. Language detection (supports Devanagari, Hinglish, Perso-Arabic warning, Spanish, and channel profile default)
  const hasDevanagari = /[\u0900-\u097F]/.test(`${topic} ${transcriptText}`);
  const hasPersoArabic = /[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]/.test(transcriptText);
  const hinglishHits = (transcriptText.toLowerCase().match(/\b(kaise|kya|hai|hain|mein|nahi|aur|karo|samjho|dosto|aaj|video mein|apne|kyunki|bhai|waqt|samay|kahani|sabak|zindagi)\b/g) || []).length;
  const spanishHits = (transcriptText.toLowerCase().match(/\b(como|para|pero|porque|hola|gracias|este|todo|muy|quiero)\b/g) || []).length;
  let language = cp.default_language || "English";
  let languageConfidence = cp.default_language ? "channel_profile" : "default";
  if (hasDevanagari || hinglishHits >= 2) {
    language = "Hindi";
    languageConfidence = hasDevanagari ? "high" : "medium_hinglish";
  } else if (hasPersoArabic && /hi|hindi/i.test(String(cp.default_language || ""))) {
    language = "Hindi";
    languageConfidence = "script_warning_perso_arabic";
  } else if (spanishHits >= 3) {
    language = "Spanish";
    languageConfidence = "medium";
  }

  // 2. Altered / Synthetic AI content disclosure inference
  const aiPathSignals = /(\/flow-media\/|deepx|veo|omni|sora|kling|runway|midjourney|2d-video-editing-studio|ai_generated|synthetic|tts_|cartesia|elevenlabs)/i.test(videoPath);
  const aiTextSignals = /\b(ai generated|ai-generated|synthetic voice|ai avatar|deepfake|voice clone|generated with ai|text to video|google flow|veo 3)\b/i.test(combined);
  const alteredContent = typeof cp.default_altered_content === "boolean" && !aiPathSignals && !aiTextSignals
    ? cp.default_altered_content
    : (aiPathSignals || aiTextSignals);
  const alteredReason = aiPathSignals
    ? `File path/origin indicates AI-rendered media (${String(videoPath).split("/").slice(-2).join("/")}).`
    : (aiTextSignals ? "Transcript/topic references AI/synthetic generation." : "No explicit synthetic-media markers found; confirm with user if AI visuals or voiceovers were used.");

  // 3. Made for Kids audience inference
  const kidsSignals = /\b(nursery rhyme|kids song|alphabet song|phonics|toddler|kindergarten|bedtime story for kids|cartoon for children|cocome|baby shark)\b/i.test(combined);
  const madeForKids = kidsSignals || (typeof cp.default_made_for_kids === "boolean" ? cp.default_made_for_kids : false);
  const kidsReason = kidsSignals
    ? "Content appears explicitly directed at children/toddlers."
    : "General audience content (set Not Made for Kids unless explicitly directed at children).";

  // 4. Paid Promotion inference
  const paidSignals = /\b(sponsored by|this video is sponsored|paid promotion|promo code|use my affiliate link|discount code)\b/i.test(combined);
  const paidReason = paidSignals
    ? "Sponsor/promo language detected in transcript."
    : "No sponsor/paid-placement cues detected.";

  // 5. Category & Studio engagement defaults
  const catByNiche = {
    tech_ai: "Science & Technology",
    finance_business: "Education",
    motivation_mindset: "Education",
    fitness_health: "Howto & Style",
    story_explainer: "Entertainment",
    general: "Entertainment"
  };
  let resolvedCat = category || cp.default_category || catByNiche[niche] || "Entertainment";
  if (/\b(minecraft|roblox|valorant|fortnite|gaming|gameplay|playthrough|esports|boss fight)\b/i.test(combined)) resolvedCat = "Gaming";
  else if (/\b(music video|song|lyrics|instrumental|beats)\b/i.test(combined)) resolvedCat = "Music";
  const catEntry = Object.entries(self.YTStudio.YT_CATEGORY_MAP || {}).find(([, name]) => name === resolvedCat);

  return {
    language,
    language_confidence: languageConfidence,
    altered_content: alteredContent,
    altered_content_reason: alteredReason,
    made_for_kids: madeForKids,
    made_for_kids_reason: kidsReason,
    paid_promotion: paidSignals,
    paid_promotion_reason: paidReason,
    category: resolvedCat,
    category_id: catEntry ? catEntry[0] : "24",
    automatic_chapters: !isShort && duration >= 60,
    comments_mode: cp.default_comments_mode || "HOLD_POTENTIALLY_INAPPROPRIATE",
    is_short: Boolean(isShort),
    channel_name: channelName || cp.channel_name || undefined
  };
}

function selectContentArchetype(text, fallbackArch) {
  const low = String(text || "").toLowerCase();
  if (/\b(house|building|architect|wireframe|floorplan|3d|model|diorama|cutaway|engine|hardware|robot|drone)\b/i.test(low)) {
    return "isometric_tech_cutaway";
  }
  if (/\b(before|after|vs|mistake|stop|wrong|compare|switch)\b/i.test(low)) {
    return "split_before_after";
  }
  if (/\b(story|mystery|secret|truth|case|documentary|history|crime|exposed)\b/i.test(low)) {
    return "classical_fusion";
  }
  if (/\b(desk|setup|workflow|workspace|editing|studio|code|coding|script|terminal)\b/i.test(low)) {
    return "tactile_workspace";
  }
  return fallbackArch || "swiss_youtube_growth";
}

function dedupeTitleWords(title) {
  return String(title || "")
    .replace(/—/g, ":")
    .replace(/\b([a-z0-9]+)(?:\s+\1\b)+/gi, "$1")
    .replace(/\bbreakdown\b([^]*?)\bbreakdown\b/i, "Breakdown$1Guide")
    .replace(/\bguide\b([^]*?)\bguide\b/i, "Guide$1Playbook")
    .replace(/\s+/g, " ")
    .trim();
}

async function generateSeoFromTranscript(args = {}) {
  let analysisData = null;
  if (args.analysis_json_path && chrome.antigem && typeof chrome.antigem.readFile === "function") {
    try {
      const raw = await chrome.antigem.readFile({ path: args.analysis_json_path, encoding: "utf8" });
      analysisData = JSON.parse(typeof raw === "string" ? raw : raw.data);
    } catch (_) {}
  }

  let segments = Array.isArray(args.segments) ? args.segments : (analysisData && analysisData.transcript && analysisData.transcript.segments) || [];
  let transcriptText = "";
  if (typeof args.transcript === "string") {
    transcriptText = args.transcript.trim();
  } else if (Array.isArray(args.transcript)) {
    segments = args.transcript;
    transcriptText = segments.map((s) => s.text || "").join(" ").trim();
  } else if (analysisData && analysisData.transcript && analysisData.transcript.text) {
    transcriptText = String(analysisData.transcript.text).trim();
  }
  if (!transcriptText && segments.length) {
    transcriptText = segments.map((s) => s.text || "").join(" ").trim();
  }

  const videoInfo = (analysisData && analysisData.video) || {};
  const videoPath = args.video_path || videoInfo.path || videoInfo.media_path || "";
  const duration = Number(args.duration ?? videoInfo.duration ?? 0);
  const isShort = args.is_short != null ? Boolean(args.is_short) : Boolean(videoInfo.is_short);
  const srtPath = args.srt_path || (analysisData && analysisData.transcript && analysisData.transcript.srt_path) || null;

  const extractedKeywords = extractKeywordsFromTranscript(`${args.topic || ""} ${transcriptText}`);
  let keywords = [...extractedKeywords];
  const stemRaw = String(videoInfo.stem || videoPath.split("/").pop()?.replace(/\.[^.]+$/, "") || "").replace(/[_-]+/g, " ").trim();
  const isGenericStem = !stemRaw || /^(?:flow\s*clip|clip|video|short|shorts|reel|render|output|export|master|final|draft|v\d+|version|untitled|test|project|audio|voice|compressed|edited|new|copy)(?:[\s_-]*(?:\d+|clip|video|render|output|export|master|final|draft|edit|edited|v\d+|copy))*$/i.test(stemRaw);
  const hasExplicitContext = Boolean(String(args.topic || args.preferred_title || transcriptText).trim());

  const isFlowClip = /(\/flow-media\/|deepx|veo|omni)/i.test(videoPath);
  const projectFolderStem = String(videoPath.split("/").slice(-3, -1).find((p) => p && !/^(output|out|render|renders|build|dist)$/i.test(p)) || "")
    .replace(/[_-]+/g, " ")
    .trim();
  const firstTranscriptClause = transcriptText
    ? transcriptText.split(/[.!?।\n]+/).map((s) => s.trim()).find((s) => s.length >= 12) || ""
    : "";
  const deriveClauseTopic = (s) => {
    const words = String(s || "").replace(/[….,!?;:"'()\[\]]+/g, " ").trim().split(/\s+/).filter(Boolean);
    return words.slice(0, 6).join(" ").slice(0, 44).trim();
  };
  const hasDevanagariTranscript = /[\u0900-\u097F]/.test(firstTranscriptClause);
  const cleanFolderTopic = (projectFolderStem && !/^(projects|output|desktop|videos|downloads)$/i.test(projectFolderStem)) ? projectFolderStem : "";
  const rawTopic = String(
    args.topic ||
    (!isGenericStem ? stemRaw : "") ||
    (hasDevanagariTranscript ? deriveClauseTopic(firstTranscriptClause) : "") ||
    cleanFolderTopic ||
    deriveClauseTopic(firstTranscriptClause) ||
    (keywords.slice(0, 2).join(" ")) ||
    (isFlowClip ? "Visual Showcase" : "Video Story")
  ).trim();
  const inferredTopic = /[\u0900-\u097F]/.test(rawTopic) ? rawTopic : toCleanTitleCase(rawTopic);
  const coreSubject = inferredTopic.replace(/^(How to|How|Why|What|When|Where)\s+/i, "").trim() || inferredTopic;

  let channelProfile = args.channel_profile || null;
  if (!channelProfile && !args.skip_channel_profile && self.YTStudio && typeof self.YTStudio.ytGetChannelProfile === "function") {
    channelProfile = await self.YTStudio.ytGetChannelProfile(args.channel_id).catch(() => null);
  }

  const adv = self.YTSeoAdvanced;
  const hasPersoArabic = Boolean(adv && typeof adv.hasPersoArabic === "function" && adv.hasPersoArabic(transcriptText));
  const hasDevanagariText = /[\u0900-\u097F]/.test(`${args.topic || ""} ${transcriptText}`);
  const detectedHindi = (adv && typeof adv.detectHindiContext === "function"
    ? adv.detectHindiContext(`${inferredTopic} ${transcriptText}`, args.language || (channelProfile && channelProfile.default_language) || "")
    : hasDevanagariText) || hasDevanagariText;
  const scriptWarning = hasPersoArabic && !hasDevanagariText && (detectedHindi || /hi|hindi/i.test(String(args.language || (channelProfile && channelProfile.default_language) || "")))
    ? "Transcript contains Perso-Arabic/Urdu script while Hindi/Devanagari is expected; verify Devanagari titles/subtitles or re-run analyze_video.py."
    : null;

  const seoGeo = String(args.geo || (channelProfile && channelProfile.geo) || "IN").toUpperCase().slice(0, 2);
  const seoLang = String(args.language || (detectedHindi ? "hi" : (channelProfile && channelProfile.default_language ? (channelProfile.default_language.toLowerCase().startsWith("hi") ? "hi" : "en") : "en")));

  let liveResearch = null;
  let competitorData = null;
  let liveKeywords = [];
  let competitorKeywords = [];

  if (hasExplicitContext && args.use_live_suggest !== false && adv) {
    try {
      const kwPromise = typeof adv.ytKeywordResearch === "function"
        ? Promise.race([
            adv.ytKeywordResearch({
              seed: inferredTopic,
              transcript: transcriptText.slice(0, 2000),
              geo: seoGeo,
              language: seoLang,
              expand_az: false,
              limit: 20
            }).catch(() => null),
            sleep(2000).then(() => null)
          ])
        : Promise.resolve(null);

      // Skip slow live HTML competitor scraping unless deep_research / use_competitor_analysis === true
      const wantComp = (args.deep_research === true || args.use_competitor_analysis === true) && typeof adv.ytCompetitorAnalysis === "function";
      const compQuery = adv.extractCoreSeeds
        ? (adv.extractCoreSeeds(inferredTopic, transcriptText.slice(0, 1500), seoLang)[0] || inferredTopic)
        : (adv.compactSubject ? adv.compactSubject(inferredTopic, 36) : inferredTopic);
      const compPromise = wantComp
        ? Promise.race([
            adv.ytCompetitorAnalysis({
              query: compQuery,
              geo: seoGeo,
              language: seoLang,
              limit: 8,
              timeout_ms: 5500,
              channel_handle: args.channel_handle || args.channel_url || (channelProfile && channelProfile.handle) || ""
            }).catch(() => null),
            sleep(6500).then(() => null)
          ])
        : Promise.resolve(null);

      const [kwRes, compRes] = await Promise.all([kwPromise, compPromise]);
      liveResearch = kwRes;
      competitorData = compRes;
      if (kwRes && Array.isArray(kwRes.keywords) && kwRes.keywords.length) {
        liveKeywords = kwRes.keywords.map((k) => k.keyword).filter(Boolean);
      }
      if (compRes && Array.isArray(compRes.competitor_keywords) && compRes.competitor_keywords.length) {
        competitorKeywords = compRes.competitor_keywords.filter(Boolean);
      }
      keywords = [...new Set([...liveKeywords, ...competitorKeywords, ...keywords])].slice(0, 24);
    } catch (_) {}
  }

  const { niche, config } = detectYtNiche(`${inferredTopic} ${transcriptText}`);
  const pw = config.power_words;

  const fitTitle = (t, maxLen) => {
    if (adv && typeof adv.fitTitleClean === "function") return adv.fitTitleClean(t, maxLen);
    if (t.length <= maxLen) return t;
    let cut = t.slice(0, maxLen).replace(/\s+\S*$/, "").trim() || t.slice(0, maxLen).trim();
    return cut.replace(/[:|-]\s*$/, "").trim();
  };

  const primaryKw = String(
    args.primary_keyword ||
    liveKeywords.find((k) => k.length >= 6 && k.length <= 42) ||
    competitorKeywords.find((k) => k.length >= 6 && k.length <= 42) ||
    (adv && adv.compactSubject ? adv.compactSubject(inferredTopic, 34).toLowerCase() : inferredTopic.toLowerCase())
  ).trim();

  const surfaceTitles = adv
    ? adv.buildSurfaceTitles({
        topic: inferredTopic,
        primaryKeyword: primaryKw,
        liveKeywords,
        competitorData,
        transcriptText,
        isShort,
        language: seoLang,
        powerWords: pw
      })
    : [
        { id: "A", title: fitTitle(`${coreSubject} - What Actually Happens`, 60), surface: "Browse", hook_type: "Outcome", chars: 0, mobile_safe: true }
      ];

  const titleOptions = surfaceTitles.map((v) => {
    const scrubbed = self.YTCreatorSuite ? self.YTCreatorSuite.scrubVoiceAndStyle(v.title).cleaned_text : v.title;
    return fitTitle(dedupeTitleWords(scrubbed), isShort ? 58 : 60);
  });

  const primaryTitle = args.preferred_title
    ? fitTitle(dedupeTitleWords(String(args.preferred_title)), 60)
    : (titleOptions[0] || fitTitle(inferredTopic, 60));

  const sentences = transcriptText
    .split(/(?<=[.!?।])\s+/)
    .map((s) => s.trim())
    .filter((s) => s.length >= 16 && s.length <= 240 && !(hasPersoArabic && !hasDevanagariText));

  const cleanTopicEntities = [...new Set([...extractedKeywords, ...competitorKeywords])]
    .map((k) => String(k || "").trim())
    .filter((k) => {
      if (k.length < 3) return false;
      const low = k.toLowerCase();
      if (low === inferredTopic.toLowerCase() || low === coreSubject.toLowerCase()) return false;
      return true;
    })
    .slice(0, 8);

  const isHiOut = detectedHindi || /^hi/i.test(seoLang);

  // 1) Above-the-fold opening grounded in actual story/transcript context (zero hardcoded device/price templates)
  const leadHook = sentences[0]
    ? sentences[0]
    : (isHiOut
        ? `${coreSubject} - इस वीडियो में जानिए पूरी कहानी और इसका सबसे ज़रूरी सबक।`
        : `${coreSubject}: the real turning point, context, and key takeaway from start to finish.`);

  const weaveTerms = [...new Set([
    ...liveKeywords.slice(0, 5),
    ...competitorKeywords.slice(0, 3),
    ...cleanTopicEntities.slice(0, 4)
  ])].filter((t) => t.length >= 3 && t.length <= 44).slice(0, 6);

  const naturalSummary = sentences.length >= 3
    ? sentences.slice(1, 3).join(" ")
    : (sentences[1] || (isHiOut
        ? (isShort ? `पूरी बात 60 सेकंड में समझिए। वीडियो पसंद आए तो लाइक और सब्सक्राइब ज़रूर करें।` : `इस वीडियो में हर अहम पहलू को साफ और सरल तरीके से समझाया गया है।`)
        : (weaveTerms.length
            ? `Key themes covered: ${weaveTerms.slice(0, 4).join(", ")}.`
            : `Focused breakdown of ${coreSubject} with clear context and takeaways.`)));

  const extraSentences = sentences.slice(3, 7);
  const compGaps = (competitorData && Array.isArray(competitorData.content_gaps)) ? competitorData.content_gaps : [];
  const isTutorialOrList = niche === "tech_ai" || /\b(how to|step|tips|mistakes|guide|setup|list)\b/i.test(`${inferredTopic} ${transcriptText}`);
  const storyBodyParagraph = extraSentences.length
    ? extraSentences.join(" ")
    : "";
  const takeaways = isTutorialOrList
    ? (extraSentences.length >= 2
        ? extraSentences.map((s) => `- ${s}`)
        : (!isShort
            ? [
                `- Practical walkthrough for ${coreSubject}.`,
                ...(weaveTerms.length >= 2 ? [`- Covers ${weaveTerms.slice(0, 3).join(", ")}.`] : []),
                ...(compGaps[0] ? [`- Key insight: ${compGaps[0]}`] : [])
              ]
            : []))
    : [];

  // Shorts do not need YouTube chapter blocks
  let chapters = [];
  if (!isShort) {
    chapters = Array.isArray(args.chapters) && args.chapters.length
      ? args.chapters
      : (analysisData && analysisData.transcript && analysisData.transcript.chapters && analysisData.transcript.chapters.length
          ? analysisData.transcript.chapters
          : deriveChaptersFromSegments(segments, duration));

    if ((!chapters || chapters.length < 3) && duration >= 60) {
      const refDur = duration;
      const shortChTopic = adv && adv.compactSubject ? adv.compactSubject(coreSubject, 28) : coreSubject.slice(0, 28);
      const marks = [
        { frac: 0, label: isHiOut ? `शुरुआत: ${shortChTopic}` : `Opening & ${shortChTopic}` },
        { frac: 0.25, label: isHiOut ? `मुख्य घटना और मोड़` : `Key Context & Turning Point` },
        { frac: 0.65, label: isHiOut ? `असली वजह और विश्लेषण` : `Closer Look & Breakdown` },
        { frac: 0.88, label: isHiOut ? `निष्कर्ष और सीख` : `Final Takeaway` }
      ];
      chapters = marks.map((m) => ({
        time: m.frac === 0 ? "00:00" : formatTs(Math.max(10, Math.round(refDur * m.frac))),
        title: m.label
      }));
    }
  }

  const chaptersBlock = (!isShort && chapters.length >= 3)
    ? `Chapters:\n${chapters.map((c) => `${c.time} ${c.title}`).join("\n")}`
    : "";

  const resourceLines = [];
  if (args.whatsapp_url) resourceLines.push(`- Community & Updates: ${args.whatsapp_url}`);
  if (args.github_url) resourceLines.push(`- Repository: ${args.github_url}`);
  if (Array.isArray(args.resources)) {
    for (const r of args.resources) {
      if (typeof r === "string" && r.trim()) resourceLines.push(`- ${r.trim()}`);
      else if (r && r.url) resourceLines.push(`- ${r.label || "Resource"}: ${r.url}`);
    }
  }
  if (Array.isArray(args.links)) {
    for (const l of args.links) {
      if (typeof l === "string" && l.trim()) resourceLines.push(`- ${l.trim()}`);
    }
  }
  if (!resourceLines.length && channelProfile && Array.isArray(channelProfile.signature_links)) {
    for (const l of channelProfile.signature_links) {
      if (typeof l === "string" && l.trim()) resourceLines.push(`- ${l.trim()}`);
      else if (l && l.url) resourceLines.push(`- ${l.label || "Link"}: ${l.url}`);
    }
  }
  const resourcesBlock = resourceLines.length ? `Links & Resources:\n${resourceLines.join("\n")}` : "";

  const relatedList = Array.isArray(args.related_videos) && args.related_videos.length
    ? args.related_videos
    : (competitorData && competitorData.channel_comparison && Array.isArray(competitorData.channel_comparison.watch_next_links)
        ? competitorData.channel_comparison.watch_next_links.slice(0, 4)
        : []);
  const relatedBlock = relatedList.length
    ? `Watch Next:\n${relatedList.map((v) => typeof v === "string" ? `- ${v}` : `- ${v.title || "Related Video"}: ${v.url}`).join("\n")}`
    : "";

  const cleanTagsForHash = [...liveKeywords, ...keywords]
    .map((k) => k.replace(/[^a-zA-Z0-9\u0900-\u097F]/g, ""))
    .filter((k) => k.length >= 4 && k.length <= 22 && !STOP_WORDS.has(k.toLowerCase()))
    .map((k) => (k.length <= 3 ? k.toUpperCase() : (/^[a-z]/.test(k) ? k.charAt(0).toUpperCase() + k.slice(1) : k)));
  const channelDefaultHashes = (channelProfile && Array.isArray(channelProfile.default_hashtags))
    ? channelProfile.default_hashtags.map((h) => String(h).replace(/^#/, "").trim()).filter(Boolean)
    : [];
  const nicheDefaultHashes = isShort
    ? (niche === "story_explainer" ? ["Shorts", isHiOut ? "HindiStory" : "StoryTime", isHiOut ? "MoralStory" : "ShortStory"] : ["Shorts", "YouTubeShorts"])
    : (niche === "tech_ai" ? ["Technology", "Explainer"] : (isHiOut ? ["HindiKahani", "LifeLesson"] : ["Storytelling", "Insights"]));
  const seenHash = new Set();
  const hashtags = [];
  const hashCandidates = isShort
    ? [...channelDefaultHashes, ...nicheDefaultHashes, ...cleanTagsForHash]
    : [...channelDefaultHashes, ...cleanTagsForHash, ...nicheDefaultHashes];
  for (const cand of hashCandidates) {
    const cleanH = cand.replace(/^#/, "").trim();
    if (!cleanH || cleanH.length < 3) continue;
    const low = cleanH.toLowerCase();
    if (seenHash.has(low)) continue;
    seenHash.add(low);
    hashtags.push(`#${cleanH}`);
    if (hashtags.length >= 3) break;
  }

  const subscribeLine = args.subscribe_url ? `\nSubscribe: ${args.subscribe_url}` : "";
  const closingCta = isHiOut
    ? (isShort
        ? `इस कहानी का कौन-सा पल आपको सबसे ज़्यादा छू गया? कमेंट में बताएं।${subscribeLine}`
        : `आप इस बारे में क्या सोचते हैं? कमेंट में अपनी बात ज़रूर लिखें।${subscribeLine}`)
    : (isShort
        ? `Did you expect that ending? Share your thoughts below.${subscribeLine}`
        : `What would you have done in this situation? Let us know in the comments.${subscribeLine}`);

  const rawDescription = [
    leadHook,
    "",
    naturalSummary,
    (!isTutorialOrList && storyBodyParagraph) ? "" : null,
    (!isTutorialOrList && storyBodyParagraph) ? storyBodyParagraph : null,
    resourcesBlock ? "" : null,
    resourcesBlock || null,
    chaptersBlock ? "" : null,
    chaptersBlock || null,
    relatedBlock ? "" : null,
    relatedBlock || null,
    takeaways.length ? "" : null,
    takeaways.length ? (isHiOut ? "मुख्य बिंदु:" : "Key Highlights:") : null,
    ...(takeaways.length ? takeaways : []),
    "",
    closingCta,
    "",
    hashtags.join(" ")
  ].filter((x) => x !== null).join("\n").replace(/\n{3,}/g, "\n\n").trim();

  const description = (self.YTCreatorSuite ? self.YTCreatorSuite.scrubVoiceAndStyle(rawDescription).cleaned_text : rawDescription)
    .replace(/—/g, "-")
    .slice(0, 4950);

  const tags = generateYouTubeTags({
    topic: inferredTopic,
    keywords,
    liveKeywords,
    competitorKeywords,
    isShort,
    isHindi: isHiOut,
    niche,
    channelName: args.channel_name || (channelProfile && channelProfile.channel_name) || "",
    maxChars: 260,
    maxTags: isShort ? 8 : 10
  }).filter((t) => t.length <= 42);

  const pinnedComment = isHiOut
    ? `इस पल ने आपको क्या एहसास दिलाया? नीचे अपनी बात लिखें!`
    : `How did this moment hit you? Share your thoughts below!`;

  const chosenArchetype = args.archetype || selectContentArchetype(`${inferredTopic} ${transcriptText}`, config.archetype);
  const zeroOverlapHook = (surfaceTitles[0] && surfaceTitles[0].complementary_thumb)
    || buildComplementaryThumbHook(primaryTitle, inferredTopic, niche);
  const thumbSpecArgs = {
    topic: inferredTopic,
    title_hook: zeroOverlapHook,
    ...(args.subtitle ? { subtitle: args.subtitle } : {}),
    ...(args.text_mode ? { text_mode: args.text_mode } : {}),
    ...(args.no_text != null ? { no_text: Boolean(args.no_text) } : {}),
    ...(args.visual_scene ? { visual_scene: args.visual_scene } : {}),
    ...(args.draft_prompt ? { draft_prompt: args.draft_prompt } : {}),
    aspect_ratio: isShort ? "9:16" : "16:9",
    is_short: isShort
  };
  const thumbPrompt = buildYtThumbnailPrompt({
    ...thumbSpecArgs,
    archetype: chosenArchetype
  });

  const thumbAB = buildYtThumbnailABPrompts({
    ...thumbSpecArgs,
    count: 3
  });

  const hookScript15s = adv ? adv.buildHookScript15s({ topic: inferredTopic, primaryKeyword: primaryKw, isShort, competitorData }) : null;
  const keyMomentsSchema = adv
    ? adv.buildKeyMomentsSchema({ title: primaryTitle, description: leadHook, durationSec: duration || 180, chapters, channelName: args.channel_name || (channelProfile && channelProfile.channel_name) || "" })
    : null;

  const inferredPerms = inferVideoUploadProfile({
    videoPath,
    transcriptText,
    topic: inferredTopic,
    duration,
    isShort,
    niche,
    category: args.category || "",
    channelName: args.channel_name,
    channelProfile
  });

  const effectivePerms = {
    made_for_kids: args.made_for_kids != null ? Boolean(args.made_for_kids) : inferredPerms.made_for_kids,
    altered_content: args.altered_content != null ? Boolean(args.altered_content) : inferredPerms.altered_content,
    paid_promotion: args.paid_promotion != null ? Boolean(args.paid_promotion) : inferredPerms.paid_promotion,
    category: args.category || inferredPerms.category,
    category_id: inferredPerms.category_id,
    language: args.language || inferredPerms.language,
    automatic_chapters: args.automatic_chapters != null ? Boolean(args.automatic_chapters) : inferredPerms.automatic_chapters,
    comments_mode: args.comments_mode || inferredPerms.comments_mode
  };

  const videoFormat = args.video_format || (analysisData && analysisData.video ? classifyYouTubeVideoFormat({
    width: videoInfo.width,
    height: videoInfo.height,
    rotation: videoInfo.rotation,
    dimsAlreadyOriented: true,
    duration,
    filename: videoPath.split("/").pop() || "",
    videoCodec: videoInfo.video_codec,
    audioCodec: videoInfo.audio_codec,
    hasAudio: videoInfo.has_audio
  }) : classifyYouTubeVideoFormat({
    duration,
    filename: videoPath.split("/").pop() || ""
  }));

  const selfAudit = auditYouTubeSeo({
    title: primaryTitle,
    description,
    tags,
    is_short: isShort,
    has_thumbnail: true,
    has_subtitles: Boolean(srtPath),
    has_chapters: chapters.length >= 3,
    niche
  });

  return {
    success: true,
    niche,
    ...(scriptWarning ? { script_warning: scriptWarning } : {}),
    channel_profile_used: channelProfile ? { channel_id: channelProfile.channel_id, channel_name: channelProfile.channel_name, brand_tone: channelProfile.brand_tone } : null,
    topic_inferred_from_fallback: !hasExplicitContext && isGenericStem,
    suggested_category: effectivePerms.category,
    suggested_category_id: effectivePerms.category_id,
    is_short: isShort,
    video_format: videoFormat,
    recommended_thumbnail_aspect: videoFormat.recommended_thumbnail_aspect || (isShort ? "9:16" : "16:9"),
    topic: inferredTopic,
    primary_keyword: primaryKw,
    primary_title: primaryTitle,
    title_options: titleOptions,
    surface_titles: surfaceTitles,
    description,
    description_char_count: description.length,
    chapters,
    tags,
    tags_char_count: tags.join(",").length,
    hashtags,
    pinned_comment: pinnedComment,
    srt_path: srtPath,
    extracted_keywords: keywords,
    live_search_keywords: (liveResearch && liveResearch.keywords ? liveResearch.keywords.slice(0, 15) : []),
    competitor_analysis: competitorData
      ? {
          source: competitorData.source,
          competitors_found: competitorData.competitors_found,
          metrics: competitorData.metrics,
          top_outliers: competitorData.top_outliers,
          content_gaps: competitorData.content_gaps,
          competitor_keywords: competitorData.competitor_keywords,
          ...(competitorData.channel_comparison ? { channel_comparison: competitorData.channel_comparison } : {})
        }
      : null,
    seo_audit: {
      seo_score: selfAudit.seo_score,
      tier: selfAudit.tier,
      clean_score: selfAudit.voice_check ? selfAudit.voice_check.clean_score : 100,
      penalties: selfAudit.penalties || [],
      suggestions: selfAudit.suggestions || []
    },
    hook_script_15s: hookScript15s,
    key_moments_json_ld: keyMomentsSchema,
    niche_benchmarks: (adv && adv.NICHE_BENCHMARKS[niche]) || null,
    inferred_permissions: inferredPerms,
    recommended_publish_fields: {
      video_path: videoPath || undefined,
      title: primaryTitle,
      description,
      tags,
      srt_path: srtPath || undefined,
      category: effectivePerms.category,
      language: effectivePerms.language,
      made_for_kids: effectivePerms.made_for_kids,
      altered_content: effectivePerms.altered_content,
      paid_promotion: effectivePerms.paid_promotion,
      automatic_chapters: effectivePerms.automatic_chapters,
      comments_mode: effectivePerms.comments_mode,
      visibility: "PRIVATE"
    },
    thumbnail_hook_zero_overlap: zeroOverlapHook,
    ai_thumbnail_prompt: thumbPrompt.ai_image_model_prompt,
    thumbnail_compositor_command: thumbPrompt.compositor_command,
    thumbnail_blueprint: thumbPrompt.technical_blueprint,
    thumbnail_ab_prompts: thumbAB.variants.map((v) => ({
      variant_id: v.variant_id,
      direction: v.direction,
      archetype: v.archetype,
      style_mode: v.style_mode,
      compositor_command: v.compositor_command,
      ai_image_model_prompt: v.ai_image_model_prompt
    })),
    transcript_word_count: transcriptText ? transcriptText.split(/\s+/).length : 0
  };
}

function auditYouTubeSeo(args = {}) {
  const title = String(args.title || "").trim();
  const desc = String(args.description || "").trim();
  const tags = Array.isArray(args.tags) ? args.tags : String(args.tags || "").split(",").map((s) => s.trim()).filter(Boolean);
  const isShort = Boolean(args.is_short);

  let score = 100;
  const penalties = [];
  const suggestions = [];

  if (!title) {
    score -= 30;
    penalties.push("Missing video title (-30).");
  } else if (title.length > 75) {
    score -= 8;
    penalties.push(`Title is ${title.length} chars — truncates on mobile search after ~65–70 chars (-8).`);
    suggestions.push("Tighten title to 45–70 characters with the primary keyword near the start.");
  } else if (title.length < 20) {
    score -= 10;
    penalties.push("Title is too short (<20 chars) and misses search keywords (-10).");
  }

  if (!desc || desc.length < 100) {
    score -= 20;
    penalties.push("Description is empty or under 100 characters (-20).");
    suggestions.push("Add a strong 150-char above-the-fold hook, detailed overview, step-by-step takeaways, chapters, and 3 hashtags.");
  } else if (!isShort && desc.length < 350) {
    suggestions.push("Expand description to 500+ chars with a Detailed Overview, Step-by-Step Takeaways, and Key Concepts for stronger Search indexing.");
  }

  if (!isShort && !/\b0{1,2}:00\b/.test(desc)) {
    score -= 10;
    penalties.push("Long-form video description has no 00:00 YouTube Chapters (-10).");
    suggestions.push("Include at least 3 timestamped chapters starting at 00:00 from the transcript.");
  }

  const hashCount = (desc.match(/#[\w\u0900-\u097F]+/g) || []).length;
  if (hashCount > 15) {
    score -= 15;
    penalties.push(`Too many hashtags (${hashCount} > 15) — YouTube ignores all hashtags when >15 (-15).`);
  } else if (hashCount === 0) {
    score -= 5;
    suggestions.push("Add 3–5 relevant #hashtags at the end of the description.");
  }

  const tagChars = tags.join(",").length;
  if (!tags.length) {
    score -= 10;
    penalties.push("No tags provided (-10).");
  } else if (tagChars > 500) {
    score -= 10;
    penalties.push(`Tags exceed YouTube's 500-character limit (${tagChars} chars) (-10).`);
  }

  if (!isShort && !args.has_thumbnail) {
    score -= 12;
    penalties.push("No custom 16:9 thumbnail attached (-12).");
    suggestions.push("Generate a high-CTR thumbnail with deepx_yt_generate_thumbnail or pass thumbnail_path.");
  }

  if (!args.has_subtitles) {
    score -= 5;
    suggestions.push("Attach the Whisper .srt subtitle file in Video Elements for higher retention & search indexing.");
  }

  score = Math.max(5, Math.min(100, score));
  const tier = score >= 90 ? "90+ High-CTR & Search Optimized" : score >= 75 ? "75-89 Strong Upload Readiness" : "Needs SEO Fixes";
  const baseResult = { success: true, seo_score: score, tier, title_length: title.length, description_length: desc.length, tags_count: tags.length, tags_char_count: tagChars, hashtag_count: hashCount, penalties, suggestions, ready: score >= 70 };
  const advanced = self.YTSeoAdvanced ? self.YTSeoAdvanced.auditSeoAdvanced(args, baseResult) : baseResult;
  if (self.YTCreatorSuite && (title || desc)) {
    advanced.voice_check = self.YTCreatorSuite.scrubVoiceAndStyle(`${title}\n\n${desc}`, {
      title,
      thumbnail_text: args.thumbnail_text || ""
    });
  }
  return advanced;
}

// ============================================================================
// 3. Live Trend Search (Google/YouTube Trends + Reddit + X)
// ============================================================================

const decodeXml = (s) => String(s || "")
  .replace(/<!\[CDATA\[([\s\S]*?)\]\]>/g, "$1")
  .replace(/&amp;/g, "&").replace(/&lt;/g, "<").replace(/&gt;/g, ">")
  .replace(/&quot;/g, '"').replace(/&#39;|&apos;/g, "'")
  .replace(/&#(\d+);/g, (_, n) => String.fromCharCode(+n)).trim();

async function fetchText(url, ms = 8000) {
  const ac = new AbortController();
  const timer = setTimeout(() => ac.abort(), ms);
  try {
    const r = await fetch(url, { signal: ac.signal, headers: { "User-Agent": "Mozilla/5.0 Chrome/124 Safari/537.36", "Accept": "*/*" } });
    return r.ok ? await r.text() : null;
  } catch (_) {
    return null;
  } finally {
    clearTimeout(timer);
  }
}

function scoreTrend(title, weight = 1) {
  const t = String(title).toLowerCase();
  let s = 52 * weight;
  for (const k of ["why", "how", "secret", "truth", "ai", "2026", "money", "broken", "first", "million", "hidden", "guide"]) {
    if (new RegExp(`\\b${k}\\b`).test(t)) s += 7;
  }
  if (title.length >= 30 && title.length <= 100) s += 8;
  if (title.includes("?")) s += 5;
  return Math.round(Math.min(99, Math.max(20, s)) * 10) / 10;
}

async function ytTrendSearch(args = {}) {
  const limit = Math.max(1, Math.min(15, Number(args.limit) || 5));
  const src = String(args.sources || "all").toLowerCase();
  const want = (k) => src === "all" || src.includes(k);

  const [g, r, x] = await Promise.all([
    (want("youtube") || want("google")) ? (async () => {
      const out = [];
      for (const geo of ["US", "IN", "GB"]) {
        const xml = await fetchText(`https://trends.google.com/trending/rss?geo=${geo}`);
        if (!xml) continue;
        for (const item of xml.split("<item>").slice(1, limit + 1)) {
          const title = decodeXml((item.match(/<title>([\s\S]*?)<\/title>/) || [])[1]);
          const traffic = decodeXml((item.match(/<ht:approx_traffic>([\s\S]*?)<\/ht:approx_traffic>/) || [])[1]);
          if (title) out.push({ platform: "youtube_google", source: `Google/YT Trends (${geo})`, title, traffic, link: `https://www.youtube.com/results?search_query=${encodeURIComponent(title)}`, score: scoreTrend(title, 1) });
        }
      }
      return out;
    })() : [],
    want("reddit") ? (async () => {
      const out = [];
      for (const sub of ["todayilearned", "technology", "artificial", "youtube", "explainlikeimfive"]) {
        const txt = await fetchText(`https://www.reddit.com/r/${sub}/hot.json?limit=${limit}`);
        try {
          for (const c of JSON.parse(txt).data.children.slice(0, limit)) {
            const title = (c.data.title || "").replace(/^(TIL (that|about|how)|ELI5:?|YSK:?)\s*/i, "").trim();
            if (title && !c.data.stickied) out.push({ platform: "reddit", source: `r/${sub}`, title, upvotes: c.data.ups, link: `https://www.reddit.com${c.data.permalink}`, score: scoreTrend(title, 1.05) });
          }
        } catch (_) {}
      }
      return out;
    })() : [],
    (want("twitter") || want("x")) ? (async () => {
      const out = [];
      for (const reg of ["united-states", "india"]) {
        const html = await fetchText(`https://trends24.in/${reg}/`);
        if (!html) continue;
        const seen = new Set();
        for (const m of html.matchAll(/<a[^>]*class="trend-link"[^>]*>([^<]+)<\/a>/g)) {
          const t = decodeXml(m[1]);
          if (!t || seen.has(t)) continue;
          seen.add(t);
          out.push({ platform: "x_twitter", source: `X Trends (${reg})`, title: t, link: `https://x.com/search?q=${encodeURIComponent(t)}`, score: scoreTrend(t, 0.95) });
          if (seen.size >= limit) break;
        }
      }
      return out;
    })() : []
  ]);

  let all = [...g, ...r, ...x];
  const kw = String(args.keywords || "").toLowerCase().split(/[,\s]+/).filter((w) => w.length > 2);
  if (kw.length) {
    all = all.map((t) => ({ ...t, score: t.score + (kw.some((k) => t.title.toLowerCase().includes(k)) ? 15 : 0) }));
  }
  const seen = new Set();
  const ranked = all.sort((a, b) => b.score - a.score).filter((t) => {
    const k = t.title.toLowerCase();
    if (seen.has(k)) return false;
    seen.add(k);
    return true;
  }).slice(0, limit);

  return {
    success: ranked.length > 0,
    scanned: { youtube_google: g.length, reddit: r.length, x_twitter: x.length },
    trends: ranked.map((t) => ({
      ...t,
      title_idea: `Why ${t.title} Is Blowing Up Right Now`
    }))
  };
}

// ============================================================================
// 4. Built-in DeepX Google Flow Media Helpers
// ============================================================================

const YT_IMAGE_MODEL = (v) => {
  const s = String(v || "").toLowerCase();
  if (!s || /\b(?:nano[- ]*)?banana[- ]*3\b|\bnb3\b|imagen|narwhal|beluga_thinking_med/.test(s)) return "Nano Banana 3";
  if (s.includes("pro") && !s.includes("project")) return "Nano Banana Pro";
  if (s.includes("2.1") || s === "nano banana" || s === "nano-banana-2" || s.includes("beluga")) return "Nano Banana 2.1";
  if (s.includes("lite") || s.includes("harbor")) return "Nano Banana 2 Lite";
  return "Nano Banana 3";
};
const YT_VIDEO_MODEL = (v) => {
  const s = String(v || "").toLowerCase();
  return (s.includes("lite") || s.includes("fast")) ? "Veo 3.1 - Lite" : "Omni Flash 1.2";
};

function deepxNext(res) {
  if (res && res.job_id && !res.action_required) {
    res.next_step = "Poll deepx_job_status {job_id, wait_seconds:30} until done, then pass files[0].path as thumbnail_path (or video_path) to yt_publish.";
  }
  return res;
}

async function ytDeepxGenerate(kind, args = {}) {
  // Never call external MeiGen generation — MeiGen blueprints are prompt-engineering only; rendering goes through built-in DeepX Google Flow (Standard or Agent Mode v1.2.9 + local keyframe/gradient compositor fallback).
  const reqMode = String(args.generation_mode || "standard").toLowerCase() === "agent" ? "agent" : "standard";
  const allowFallback = args.auto_fallback !== undefined ? Boolean(args.auto_fallback) : true;
  const common = {
    generation_mode: reqMode,
    auto_fallback: allowFallback,
    dry_run: Boolean(args.dry_run),
    download: args.download !== undefined ? Boolean(args.download) : true,
    wait_seconds: args.wait_seconds ?? 20
  };
  if (kind === "thumbnail") {
    const aspect = args.aspect_ratio === "9:16" ? "9:16" : "16:9";
    const abCount = Number(args.ab_count) || 1;
    const accent = String(args.accent_color || "yellow").toLowerCase();
    const pos = args.position ? ` --position ${args.position}` : "";
    const buildFallbackCmd = (hook, slug) => {
      const safeHook = String(hook || "WATCH THIS").replace(/"/g, '\\"');
      if (args.video_path) {
        return `python3 ~/extensions/youtube-automation/scripts/render_thumbnail.py --video "${args.video_path}" --text "${safeHook}" --aspect ${aspect} --accent-color ${accent}${pos} --out ~/yt-thumbs/${slug}_final.jpg`;
      }
      return `python3 ~/extensions/youtube-automation/scripts/render_thumbnail.py --gradient --text "${safeHook}" --aspect ${aspect} --accent-color ${accent}${pos} --out ~/yt-thumbs/${slug}_final.jpg`;
    };
    const buildCompositeCmd = (imgPath, hook, slug) => {
      const safeHook = String(hook || "WATCH THIS").replace(/"/g, '\\"');
      return `python3 ~/extensions/youtube-automation/scripts/render_thumbnail.py --image "${imgPath || "<flow_image_path>"}" --text "${safeHook}" --aspect ${aspect} --accent-color ${accent}${pos} --out ~/yt-thumbs/${slug}_final.jpg`;
    };
    const runFlowWithFallback = async (genPayload) => {
      let res = null;
      let firstErr = null;
      try {
        res = await DEEPX.deepxGenerate(genPayload);
      } catch (e) {
        firstErr = e.message || String(e);
      }
      const failedFirst = !res || res.status === "failed" || (!res.job_id && res.action_required !== "LOGIN_REQUIRED");
      if (failedFirst && allowFallback && genPayload.generation_mode === "standard" && !genPayload.dry_run && res?.action_required !== "LOGIN_REQUIRED") {
        try {
          const agentRes = await DEEPX.deepxGenerate({ ...genPayload, generation_mode: "agent", auto_fallback: false });
          if (agentRes && agentRes.status !== "failed") {
            return { res: agentRes, usedAgentFallback: true, firstErr: firstErr || res?.error || null };
          }
          firstErr = [firstErr || res?.error, agentRes?.error].filter(Boolean).join(" | ");
        } catch (e2) {
          firstErr = [firstErr || res?.error, e2.message || String(e2)].filter(Boolean).join(" | ");
        }
      }
      return { res, usedAgentFallback: false, firstErr: firstErr || res?.error || null };
    };

    if (!args.prompt && abCount > 1) {
      const ab = buildYtThumbnailABPrompts({
        topic: args.topic,
        title_hook: args.title_hook,
        subtitle: args.subtitle,
        text_mode: args.text_mode,
        no_text: args.no_text,
        draft_prompt: args.draft_prompt,
        visual_scene: args.visual_scene,
        style_mode: args.style_mode,
        color_palette: args.color_palette,
        count: abCount,
        aspect_ratio: aspect
      });
      const hook0 = ab.variants?.[0]?.title_hook || normalizeThumbHook(args.title_hook, args.topic);
      const slug0 = String(args.topic || "thumb").toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "").slice(0, 28) || "thumb";
      const { res, usedAgentFallback, firstErr } = await runFlowWithFallback({
        ...common,
        prompts: ab.deepx_batch_prompts,
        media_type: "image",
        aspect_ratio: aspect,
        image_model: YT_IMAGE_MODEL(args.model)
      });
      if (!res || res.status === "failed" || res.action_required === "LOGIN_REQUIRED") {
        return {
          ...(res || {}),
          success: false,
          flow_failed: true,
          fallback_available: true,
          error: firstErr || res?.message || "Google Flow thumbnail generation failed.",
          recommended_hook: hook0,
          fallback_compositor_command: buildFallbackCmd(hook0, slug0),
          ab_mode: true,
          ab_variants: ab.variants.map((v) => ({ variant_id: v.variant_id, direction: v.direction, archetype: v.archetype, style_mode: v.style_mode, compositor_command: v.compositor_command })),
          thumbnail_prompts: ab.deepx_batch_prompts,
          next_step: "Google Flow did not complete the thumbnail; run fallback_compositor_command immediately to extract a sharp video keyframe (or styled studio gradient) with bold YouTube typography so the upload pipeline never stalls."
        };
      }
      return deepxNext({
        ...res,
        used_agent_fallback: usedAgentFallback,
        ab_mode: true,
        recommended_hook: hook0,
        fallback_compositor_command: buildFallbackCmd(hook0, slug0),
        ab_variants: ab.variants.map((v) => ({ variant_id: v.variant_id, direction: v.direction, archetype: v.archetype, style_mode: v.style_mode, compositor_command: v.compositor_command })),
        thumbnail_prompts: ab.deepx_batch_prompts
      });
    }
    const spec = buildYtThumbnailPrompt({
      topic: args.topic || args.prompt,
      title_hook: args.title_hook,
      subtitle: args.subtitle,
      text_mode: args.text_mode,
      no_text: args.no_text,
      draft_prompt: args.draft_prompt,
      visual_scene: args.visual_scene,
      archetype: args.archetype,
      style_mode: args.style_mode,
      color_palette: args.color_palette,
      aspect_ratio: aspect
    });
    const slug = String(args.topic || args.prompt || "thumb").toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_|_$/g, "").slice(0, 28) || "thumb";
    const { res, usedAgentFallback, firstErr } = await runFlowWithFallback({
      ...common,
      prompt: args.prompt || spec.ai_image_model_prompt,
      media_type: "image",
      aspect_ratio: aspect,
      image_model: YT_IMAGE_MODEL(args.model)
    });
    if (!res || res.status === "failed" || res.action_required === "LOGIN_REQUIRED") {
      return {
        ...(res || {}),
        success: false,
        flow_failed: true,
        fallback_available: true,
        error: firstErr || res?.message || "Google Flow thumbnail generation failed.",
        recommended_hook: spec.title_hook,
        thumbnail_prompt: args.prompt || spec.ai_image_model_prompt,
        compositor_command: buildCompositeCmd("<flow_image_path>", spec.title_hook, slug),
        fallback_compositor_command: buildFallbackCmd(spec.title_hook, slug),
        technical_blueprint: spec.technical_blueprint,
        next_step: "Google Flow did not complete the thumbnail; run fallback_compositor_command immediately to extract a sharp video keyframe (or styled studio gradient) with bold YouTube typography so the upload pipeline never stalls."
      };
    }
    const baseImgPath = res?.files?.[0]?.path || "<flow_image_path>";
    const compCmd = buildCompositeCmd(baseImgPath, spec.title_hook, slug);
    const out = deepxNext({
      ...res,
      used_agent_fallback: usedAgentFallback,
      recommended_hook: spec.title_hook,
      thumbnail_prompt: args.prompt || spec.ai_image_model_prompt,
      compositor_command: compCmd,
      fallback_compositor_command: buildFallbackCmd(spec.title_hook, slug),
      post_process_recommended: Boolean(args.no_text || args.text_mode === "clean_artwork"),
      technical_blueprint: spec.technical_blueprint
    });
    if (res?.files?.[0]?.path) {
      out.next_step = `Run compositor_command to apply crisp bold YouTube typography at exact 1280x720 (<2MB): ${compCmd}`;
    }
    return out;
  }
  return deepxNext(await DEEPX.deepxGenerate({
    ...common,
    prompt: args.prompt,
    media_type: "video",
    aspect_ratio: args.aspect_ratio === "9:16" ? "9:16" : "16:9",
    video_model: YT_VIDEO_MODEL(args.model),
    duration: Number(args.duration) || 8
  }));
}

// ============================================================================
// 5. Media Inspector + Creative Director Autopilot + Single-Round Preflight
// ============================================================================

function parseImageDimensionsFromBase64(b64, pathOrMime = "") {
  try {
    const clean = String(b64 || "").slice(0, 65536);
    const bin = atob(clean);
    const len = bin.length;
    if (len < 24) return null;
    // PNG IHDR: magic 89 50 4E 47, width @16..19, height @20..23
    if (bin.charCodeAt(0) === 0x89 && bin.charCodeAt(1) === 0x50 && bin.charCodeAt(2) === 0x4E && bin.charCodeAt(3) === 0x47) {
      const w = ((bin.charCodeAt(16) << 24) | (bin.charCodeAt(17) << 16) | (bin.charCodeAt(18) << 8) | bin.charCodeAt(19)) >>> 0;
      const h = ((bin.charCodeAt(20) << 24) | (bin.charCodeAt(21) << 16) | (bin.charCodeAt(22) << 8) | bin.charCodeAt(23)) >>> 0;
      if (w > 0 && h > 0 && w < 30000 && h < 30000) return { width: w, height: h };
    }
    // JPEG SOF0/SOF2
    if (bin.charCodeAt(0) === 0xFF && bin.charCodeAt(1) === 0xD8) {
      let i = 2;
      while (i + 9 < len) {
        if (bin.charCodeAt(i) !== 0xFF) { i++; continue; }
        const marker = bin.charCodeAt(i + 1);
        if (marker === 0xC0 || marker === 0xC2) {
          const h = (bin.charCodeAt(i + 5) << 8) | bin.charCodeAt(i + 6);
          const w = (bin.charCodeAt(i + 7) << 8) | bin.charCodeAt(i + 8);
          if (w > 0 && h > 0) return { width: w, height: h };
        }
        const segLen = (bin.charCodeAt(i + 2) << 8) | bin.charCodeAt(i + 3);
        if (segLen < 2) break;
        i += 2 + segLen;
      }
    }
  } catch (_) {}
  return null;
}

async function discoverCachedAnalysisJson(videoPath) {
  if (!videoPath || !chrome.antigem || typeof chrome.antigem.listFiles !== "function" || typeof chrome.antigem.readFile !== "function") {
    return null;
  }
  const stem = String(videoPath).split("/").pop()?.replace(/\.[^.]+$/, "") || "";
  if (!stem) return null;
  const safeStem = (stem.replace(/[^A-Za-z0-9._-]+/g, "_").replace(/^_+|_+$/g, "").slice(0, 40) || "video").toLowerCase();
  const rawStem = stem.toLowerCase();
  try {
    const dirs = await chrome.antigem.listFiles({ path: "~/yt-analysis", recursive: false, limit: 200 });
    if (!Array.isArray(dirs)) return null;
    const safePrefix = `${safeStem}_`;
    const rawPrefix = `${rawStem}_`;
    const matches = dirs
      .filter((d) => {
        if (!d || !d.isDirectory) return false;
        const name = String(d.name || "").toLowerCase();
        return name.startsWith(safePrefix) || name.startsWith(rawPrefix);
      })
      .sort((a, b) => (b.modified || b.mtime || 0) - (a.modified || a.mtime || 0));
    for (const d of matches.slice(0, 3)) {
      try {
        const jsonPath = `${d.path}/analysis.json`;
        const raw = await chrome.antigem.readFile({ path: jsonPath, encoding: "utf8" });
        const parsed = JSON.parse(typeof raw === "string" ? raw : raw.data);
        if (parsed && parsed.success) return { path: jsonPath, data: parsed };
      } catch (_) {}
    }
  } catch (_) {}
  return null;
}

function parseSrtOrVttTimestamp(ts) {
  const m = String(ts || "").trim().match(/^(?:(\d+):)?(\d{1,2}):(\d{2})(?:[,.](\d{1,3}))?$/);
  if (!m) return 0;
  const h = Number(m[1] || 0);
  const min = Number(m[2] || 0);
  const s = Number(m[3] || 0);
  const ms = Number((m[4] || "0").padEnd(3, "0").slice(0, 3));
  return Number((h * 3600 + min * 60 + s + ms / 1000).toFixed(2));
}

function parseSrtOrVttContent(raw) {
  const txt = String(raw || "").replace(/^\uFEFF/, "").replace(/^WEBVTT[^\n]*\n+/i, "");
  const blocks = txt.split(/\r?\n\r?\n+/);
  const segments = [];
  for (const blk of blocks) {
    const lines = blk.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
    const timeIdx = lines.findIndex((l) => l.includes("-->"));
    if (timeIdx === -1) continue;
    const parts = lines[timeIdx].split("-->");
    const start = parseSrtOrVttTimestamp(parts[0]);
    const end = parseSrtOrVttTimestamp((parts[1] || "").split(/\s+/)[0]);
    const text = lines.slice(timeIdx + 1).join(" ").replace(/<[^>]+>/g, "").replace(/\s+/g, " ").trim();
    if (text) segments.push({ start, end: end > start ? end : start + 1, text });
  }
  return segments;
}

function parseScriptOrLinesTsvContent(raw, filename = "") {
  const lines = String(raw || "").replace(/^\uFEFF/, "").split(/\r?\n/);
  if (/\.tsv$/i.test(filename)) {
    const out = [];
    for (const line of lines) {
      const s = line.trim();
      if (!s || /^id\t/i.test(s) || /^line\t/i.test(s) || /^#/.test(s)) continue;
      const cols = s.split("\t");
      const text = (cols.length >= 2 ? cols[cols.length - 1] : cols[0]).trim();
      if (text) out.push(text);
    }
    return out.join(" ").replace(/\s+/g, " ").trim();
  }
  const clean = [];
  for (const line of lines) {
    let s = line.trim();
    if (!s || /^\[.*\]$/.test(s) || /^#{1,4}\s/.test(s)) continue;
    s = s.replace(/^\[\d{1,2}:\d{2}\s*[-–]\s*\d{1,2}:\d{2}\]\s*/i, "");
    s = s.replace(/^Line\s*\d+\s*:\s*/i, "").trim();
    if (s) clean.push(s);
  }
  return clean.join(" ").replace(/\s+/g, " ").trim();
}

async function discoverSiblingTranscriptInJs(videoPath) {
  if (!videoPath || !chrome.antigem || typeof chrome.antigem.listFiles !== "function" || typeof chrome.antigem.readFile !== "function") {
    return null;
  }
  const clean = String(videoPath);
  const slash = clean.lastIndexOf("/");
  const dir = slash > 0 ? clean.slice(0, slash) : "";
  const filename = slash >= 0 ? clean.slice(slash + 1) : clean;
  const stem = filename.replace(/\.[^.]+$/, "").toLowerCase();
  const pSlash = dir.lastIndexOf("/");
  const parentDir = pSlash > 0 ? dir.slice(0, pSlash) : "";
  const searchDirs = [...new Set([dir, parentDir, dir ? `${dir}/plans` : "", parentDir ? `${parentDir}/plans` : "", parentDir ? `${parentDir}/output` : "", parentDir ? `${parentDir}/scripts` : ""].filter(Boolean))];

  const dirListings = await Promise.all(
    searchDirs.map((d) => chrome.antigem.listFiles({ path: d, recursive: false, limit: 120 }).catch(() => []))
  );

  const srtCandidates = [];
  const txtCandidates = [];
  const preferredSrt = new Set([`${stem}.srt`, `${stem}.vtt`, "captions.srt", "subtitles.srt", "captions.vtt", "subtitles.vtt"]);
  const preferredTxt = new Set([`${stem}.txt`, "script.txt", "aistudio_script.txt", "transcript.txt", "lines.tsv"]);

  for (const entries of dirListings) {
    if (!Array.isArray(entries)) continue;
    for (const ent of entries) {
      if (!ent || ent.isDirectory || !ent.name || !ent.path) continue;
      const low = String(ent.name).toLowerCase();
      if (/\.(srt|vtt)$/i.test(low)) {
        srtCandidates.push({ path: ent.path, name: ent.name, priority: preferredSrt.has(low) ? 0 : 1 });
      } else if (preferredTxt.has(low)) {
        txtCandidates.push({ path: ent.path, name: ent.name, priority: low === "lines.tsv" ? 1 : 0 });
      }
    }
  }

  srtCandidates.sort((a, b) => a.priority - b.priority);
  txtCandidates.sort((a, b) => a.priority - b.priority);

  let srtPath = null;
  let segments = [];
  let text = "";
  let engine = null;

  for (const cand of srtCandidates.slice(0, 3)) {
    try {
      const raw = await chrome.antigem.readFile({ path: cand.path, encoding: "utf8" });
      const data = typeof raw === "string" ? raw : (raw && raw.data) || "";
      const parsed = parseSrtOrVttContent(data);
      if (parsed.length) {
        srtPath = cand.path;
        segments = parsed;
        text = parsed.map((s) => s.text).join(" ").trim();
        engine = `project_files:${cand.name}`;
        break;
      }
    } catch (_) {}
  }

  for (const cand of txtCandidates.slice(0, 3)) {
    try {
      const raw = await chrome.antigem.readFile({ path: cand.path, encoding: "utf8" });
      const data = typeof raw === "string" ? raw : (raw && raw.data) || "";
      const parsedText = parseScriptOrLinesTsvContent(data, cand.name);
      if (parsedText && parsedText.length > text.length) {
        // Prefer full script prose when rich, while keeping timed SRT segments & srt_path
        text = parsedText;
        engine = engine ? `${engine}+${cand.name}` : `project_files:${cand.name}`;
        break;
      }
    } catch (_) {}
  }

  if (!text) return null;
  const adv = self.YTSeoAdvanced;
  const hasDevanagari = /[\u0900-\u097F]/.test(text);
  const lang = hasDevanagari || (adv && typeof adv.detectHindiContext === "function" && adv.detectHindiContext(text, "")) ? "hi" : "en";
  return {
    engine,
    language: lang,
    text,
    segments,
    srt_path: srtPath
  };
}

function base64ToUint8Array(b64) {
  const clean = String(b64 || "").replace(/^data:[^;]+;base64,/, "");
  const bin = atob(clean);
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}

function readU16BE(b, o) {
  return ((b[o] << 8) | b[o + 1]) >>> 0;
}

function readU32BE(b, o) {
  return (((b[o] << 24) | (b[o + 1] << 16) | (b[o + 2] << 8) | b[o + 3]) >>> 0);
}

function readI32BE(b, o) {
  return (b[o] << 24) | (b[o + 1] << 16) | (b[o + 2] << 8) | b[o + 3];
}

function readFourCC(b, o) {
  return String.fromCharCode(b[o], b[o + 1], b[o + 2], b[o + 3]);
}

function walkMp4Boxes(buf, start, end, onBox) {
  let pos = start;
  while (pos + 8 <= end) {
    let size = readU32BE(buf, pos);
    const type = readFourCC(buf, pos + 4);
    let hdr = 8;
    if (size === 1) {
      if (pos + 16 > end) break;
      size = readU32BE(buf, pos + 8) * 4294967296 + readU32BE(buf, pos + 12);
      hdr = 16;
    } else if (size === 0) {
      size = end - pos;
    }
    if (size < hdr) break;
    const boxEnd = Math.min(end, pos + size);
    onBox(type, pos + hdr, boxEnd);
    pos = boxEnd;
  }
}

function parseMp4ContainerBytes(buf) {
  if (!buf || buf.length < 16) return null;
  const firstType = readFourCC(buf, 4);
  if (firstType !== "ftyp" && firstType !== "moov" && firstType !== "mdat" && firstType !== "wide" && firstType !== "free") {
    return null;
  }
  const out = { width: null, height: null, rotation: 0, duration: 0, videoCodec: null, audioCodec: null, hasAudio: null };

  const inspectMoov = (mStart, mEnd) => {
    walkMp4Boxes(buf, mStart, mEnd, (type, p, boxEnd) => {
      if (type === "mvhd" && p + 20 <= boxEnd) {
        const ver = buf[p];
        let ts = 0, dur = 0;
        if (ver === 0 && p + 20 <= boxEnd) {
          ts = readU32BE(buf, p + 12);
          dur = readU32BE(buf, p + 16);
        } else if (ver === 1 && p + 32 <= boxEnd) {
          ts = readU32BE(buf, p + 20);
          dur = readU32BE(buf, p + 24) * 4294967296 + readU32BE(buf, p + 28);
        }
        if (ts > 0 && dur > 0 && !out.duration) out.duration = Number((dur / ts).toFixed(2));
      } else if (type === "trak") {
        let handler = "";
        let tkhdW = 0, tkhdH = 0, tkhdRot = 0;
        let stsdCodec = "", stsdW = 0, stsdH = 0;
        let trackDur = 0;

        const walkMdia = (s, e) => walkMp4Boxes(buf, s, e, (t, tp, te) => {
          if (t === "mdhd" && tp + 20 <= te) {
            const v = buf[tp];
            const ts = v === 1 && tp + 32 <= te ? readU32BE(buf, tp + 20) : readU32BE(buf, tp + 12);
            const dur = v === 1 && tp + 32 <= te
              ? readU32BE(buf, tp + 24) * 4294967296 + readU32BE(buf, tp + 28)
              : readU32BE(buf, tp + 16);
            if (ts > 0 && dur > 0) trackDur = Number((dur / ts).toFixed(2));
          } else if (t === "hdlr" && tp + 12 <= te) {
            const ht = readFourCC(buf, tp + 8);
            if (ht === "vide" || ht === "soun") handler = ht;
          } else if (t === "minf" || t === "stbl") {
            walkMdia(tp, te);
          } else if (t === "stsd" && tp + 16 <= te) {
            const entryStart = tp + 8;
            if (entryStart + 8 <= te) {
              stsdCodec = readFourCC(buf, entryStart + 4).replace(/\0/g, "").trim();
              if (entryStart + 36 <= te) {
                stsdW = readU16BE(buf, entryStart + 32);
                stsdH = readU16BE(buf, entryStart + 34);
              }
            }
          }
        });

        walkMp4Boxes(buf, p, boxEnd, (t, tp, te) => {
          if (t === "tkhd" && tp + 84 <= te) {
            const ver = buf[tp];
            const q = tp + (ver === 1 ? 36 : 24);
            const matOff = q + 16;
            if (matOff + 44 <= te) {
              const a = readI32BE(buf, matOff) / 65536;
              const b = readI32BE(buf, matOff + 4) / 65536;
              if (Math.abs(a) > 0.001 || Math.abs(b) > 0.001) {
                tkhdRot = ((Math.round((Math.atan2(-b, a) * 180) / Math.PI) % 360) + 360) % 360;
              }
              const rw = Math.round(readU32BE(buf, matOff + 36) / 65536);
              const rh = Math.round(readU32BE(buf, matOff + 40) / 65536);
              if (rw > 0 && rw < 20000 && rh > 0 && rh < 20000) {
                tkhdW = rw;
                tkhdH = rh;
              }
            }
          } else if (t === "mdia") {
            walkMdia(tp, te);
          }
        });

        if (handler === "vide") {
          const vw = tkhdW || stsdW;
          const vh = tkhdH || stsdH;
          if (vw > 0 && vh > 0 && !out.width) {
            out.width = vw;
            out.height = vh;
            out.rotation = tkhdRot;
          }
          if (stsdCodec && !out.videoCodec) out.videoCodec = stsdCodec;
          if (!out.duration && trackDur > 0) out.duration = trackDur;
        } else if (handler === "soun") {
          out.hasAudio = true;
          if (stsdCodec && !out.audioCodec) out.audioCodec = stsdCodec;
        }
      }
    });
  };

  walkMp4Boxes(buf, 0, buf.length, (type, p, boxEnd) => {
    if (type === "moov") inspectMoov(p, boxEnd);
  });

  if (out.width && out.hasAudio === null) out.hasAudio = false;
  return (out.width || out.duration) ? out : null;
}

function readEbmlVint(buf, pos, maskFirst = true) {
  if (pos >= buf.length) return null;
  const first = buf[pos];
  if (!first) return null;
  let len = 1;
  let mask = 0x80;
  while (len <= 8 && !(first & mask)) {
    mask >>= 1;
    len++;
  }
  if (len > 8 || pos + len > buf.length) return null;
  let val = maskFirst ? (first & (mask - 1)) : first;
  for (let i = 1; i < len; i++) val = val * 256 + buf[pos + i];
  return { value: val, length: len };
}

function readEbmlUint(buf, start, size) {
  let v = 0;
  for (let i = 0; i < size; i++) v = v * 256 + buf[start + i];
  return v;
}

function readEbmlFloat(buf, start, size) {
  if (size !== 4 && size !== 8) return 0;
  const dv = new DataView(buf.buffer, buf.byteOffset + start, size);
  return size === 4 ? dv.getFloat32(0, false) : dv.getFloat64(0, false);
}

function parseWebmMkvContainerBytes(buf) {
  if (!buf || buf.length < 16) return null;
  if (buf[0] !== 0x1A || buf[1] !== 0x45 || buf[2] !== 0xDF || buf[3] !== 0xA3) return null;
  const out = { width: null, height: null, rotation: 0, duration: 0, videoCodec: null, audioCodec: null, hasAudio: false };
  let timecodeScale = 1000000;
  let rawDur = 0;

  const walkEbml = (start, end, depth) => {
    if (depth > 5) return;
    let pos = start;
    while (pos < end) {
      const idTok = readEbmlVint(buf, pos, false);
      if (!idTok) break;
      const szTok = readEbmlVint(buf, pos + idTok.length, true);
      if (!szTok) break;
      const dataStart = pos + idTok.length + szTok.length;
      const isUnknownSize = szTok.length <= 4 && szTok.value === (Math.pow(2, 7 * szTok.length) - 1);
      const dataEnd = isUnknownSize ? end : Math.min(end, dataStart + szTok.value);
      const id = idTok.value;

      if (id === 0x18538067 || id === 0x1549A966 || id === 0x1654AE6B || id === 0xE0) {
        walkEbml(dataStart, dataEnd, depth + 1);
      } else if (id === 0x2AD7B1 && szTok.value <= 8) {
        const ts = readEbmlUint(buf, dataStart, dataEnd - dataStart);
        if (ts > 0) timecodeScale = ts;
      } else if (id === 0x4489) {
        rawDur = readEbmlFloat(buf, dataStart, dataEnd - dataStart);
      } else if (id === 0xAE) {
        let trackType = 0, codec = "", pw = 0, ph = 0;
        const scanTrack = (ts, te) => {
          let tp = ts;
          while (tp < te) {
            const tid = readEbmlVint(buf, tp, false);
            if (!tid) break;
            const tsz = readEbmlVint(buf, tp + tid.length, true);
            if (!tsz) break;
            const d0 = tp + tid.length + tsz.length;
            const d1 = Math.min(te, d0 + tsz.value);
            if (tid.value === 0x83) trackType = readEbmlUint(buf, d0, d1 - d0);
            else if (tid.value === 0x86) {
              codec = Array.from(buf.slice(d0, d1), (c) => String.fromCharCode(c)).join("").replace(/\0/g, "");
            } else if (tid.value === 0xE0) scanTrack(d0, d1);
            else if (tid.value === 0xB0) pw = readEbmlUint(buf, d0, d1 - d0);
            else if (tid.value === 0xBA) ph = readEbmlUint(buf, d0, d1 - d0);
            if (d1 <= tp) break;
            tp = d1;
          }
        };
        scanTrack(dataStart, dataEnd);
        if (trackType === 1 && !out.width && pw > 0 && ph > 0) {
          out.width = pw;
          out.height = ph;
          out.videoCodec = codec || null;
        } else if (trackType === 2) {
          out.hasAudio = true;
          if (!out.audioCodec) out.audioCodec = codec || null;
        }
      }
      if (isUnknownSize || dataEnd <= pos) break;
      pos = dataEnd;
    }
  };

  walkEbml(0, buf.length, 0);
  if (rawDur > 0) out.duration = Number(((rawDur * timecodeScale) / 1e9).toFixed(2));
  return (out.width || out.duration) ? out : null;
}

function probeVideoContainerFromBytes(buf) {
  return parseMp4ContainerBytes(buf) || parseWebmMkvContainerBytes(buf);
}

async function probeVideoContainerMetadata(videoFile) {
  if (!videoFile || !videoFile.path || !chrome.antigem || typeof chrome.antigem.readFile !== "function") return null;
  if ((videoFile.size || 0) <= 0 || videoFile.size > 12 * 1024 * 1024) return null;
  try {
    const raw = await chrome.antigem.readFile({ path: videoFile.path, encoding: "base64" });
    const b64 = typeof raw === "string" ? raw : raw && raw.data;
    if (!b64) return null;
    return probeVideoContainerFromBytes(base64ToUint8Array(b64));
  } catch (_) {
    return null;
  }
}

async function ytInspectMedia(args = {}) {
  const videoFile = await resolveLocalFile(args.video_path, true);
  let mediaInfo = null;
  if (chrome.antigem && typeof chrome.antigem.mediaInfo === "function") {
    mediaInfo = await chrome.antigem.mediaInfo({ path: videoFile.path }).catch(() => null);
  }
  let cachedAnalysis = null;
  let resolvedAnalysisPath = args.analysis_json_path || null;
  if (args.analysis_json_path && chrome.antigem && typeof chrome.antigem.readFile === "function") {
    try {
      const raw = await chrome.antigem.readFile({ path: args.analysis_json_path, encoding: "utf8" });
      cachedAnalysis = JSON.parse(typeof raw === "string" ? raw : raw.data);
    } catch (_) {}
  } else {
    const autoFound = await discoverCachedAnalysisJson(videoFile.path);
    if (autoFound) {
      cachedAnalysis = autoFound.data;
      resolvedAnalysisPath = autoFound.path;
    }
  }

  // Instant sibling .srt/.vtt/script.txt fallback — avoids slow Whisper runs when project transcripts exist,
  // and rescues Hindi projects from stale Perso-Arabic Whisper caches.
  const cachedText = (cachedAnalysis && cachedAnalysis.transcript && cachedAnalysis.transcript.text) || "";
  const adv = self.YTSeoAdvanced;
  const cachedLooksCorrupt = Boolean(cachedText && adv && typeof adv.hasPersoArabic === "function" && adv.hasPersoArabic(cachedText) && !/[\u0900-\u097F]/.test(cachedText));
  let siblingTranscript = null;
  if (!cachedText || cachedLooksCorrupt) {
    siblingTranscript = await discoverSiblingTranscriptInJs(videoFile.path).catch(() => null);
    if (siblingTranscript && siblingTranscript.text) {
      cachedAnalysis = {
        ...(cachedAnalysis || { success: true, video: {} }),
        transcript: {
          ...((cachedAnalysis && cachedAnalysis.transcript) || {}),
          engine: siblingTranscript.engine,
          language: siblingTranscript.language,
          text: siblingTranscript.text,
          segments: siblingTranscript.segments,
          srt_path: siblingTranscript.srt_path || (cachedAnalysis && cachedAnalysis.transcript && cachedAnalysis.transcript.srt_path) || null
        }
      };
    }
  }

  const caVid = (cachedAnalysis && cachedAnalysis.video) || {};
  let duration = Number((mediaInfo && mediaInfo.duration) || caVid.duration || 0);
  const rawMiWidth = Number(mediaInfo && (mediaInfo.width || mediaInfo.videoWidth || mediaInfo.displayWidth) || 0) || null;
  const rawMiHeight = Number(mediaInfo && (mediaInfo.height || mediaInfo.videoHeight || mediaInfo.displayHeight) || 0) || null;
  const miRot = mediaInfo && (mediaInfo.rotation ?? mediaInfo.rotate ?? mediaInfo.orientation);
  let rawRotation = miRot != null ? miRot : (caVid.rotation ?? 0);

  let width = rawMiWidth || (Number(caVid.width || 0) || null);
  let height = rawMiHeight || (Number(caVid.height || 0) || null);
  let dimsAlreadyOriented = !rawMiWidth && Boolean(caVid.width && caVid.height);
  let probedVideoCodec = null;
  let probedAudioCodec = null;
  let probedHasAudio = null;

  // Native binary container header fallback (MP4/MOV/M4V/3GP tkhd+mvhd + WebM/MKV EBML) when mediaInfo omits dimensions, rotation, or duration
  if ((!width || !height || !duration || miRot == null) && !caVid.width) {
    const hdr = await probeVideoContainerMetadata(videoFile);
    if (hdr) {
      if (!duration && hdr.duration > 0) duration = hdr.duration;
      if ((!width || !height) && hdr.width && hdr.height) {
        width = hdr.width;
        height = hdr.height;
        dimsAlreadyOriented = false;
      }
      if (miRot == null && hdr.rotation) rawRotation = hdr.rotation;
      if (hdr.videoCodec) probedVideoCodec = hdr.videoCodec;
      if (hdr.audioCodec) probedAudioCodec = hdr.audioCodec;
      if (typeof hdr.hasAudio === "boolean") probedHasAudio = hdr.hasAudio;
    }
  }

  const rotation = ((Math.round(Number(rawRotation) || 0) % 360) + 360) % 360;

  const keyframes = Array.isArray(cachedAnalysis && cachedAnalysis.keyframes) && cachedAnalysis.keyframes.length
    ? cachedAnalysis.keyframes
    : [];
  if (!keyframes.length && args.extract_frames !== false && chrome.antigem && typeof chrome.antigem.mediaFrame === "function" && duration > 0) {
    for (const [label, frac] of [["hook", 0.12], ["mid", 0.5], ["climax", 0.85]]) {
      const f = await chrome.antigem.mediaFrame({ path: videoFile.path, at_seconds: Math.max(0.2, duration * frac) }).catch(() => null);
      if (f && f.path) keyframes.push({ label, path: f.path });
    }
  }

  // Fallback dimension probe via first keyframe (or lightweight 1-frame probe when container probe could not read >12MB headers)
  if ((!width || !height) && chrome.antigem && typeof chrome.antigem.readFile === "function") {
    let probePath = keyframes[0] && keyframes[0].path;
    if (!probePath && args.probe_dimensions !== false && typeof chrome.antigem.mediaFrame === "function") {
      const pf = await chrome.antigem.mediaFrame({
        path: videoFile.path,
        at_seconds: duration > 0 ? Math.max(0.1, Math.min(1.0, duration * 0.2)) : 0.2
      }).catch(() => null);
      if (pf && pf.path) probePath = pf.path;
    }
    if (probePath) {
      try {
        const rawImg = await chrome.antigem.readFile({ path: probePath, encoding: "base64" });
        const b64 = typeof rawImg === "string" ? rawImg : rawImg && rawImg.data;
        const dims = parseImageDimensionsFromBase64(b64, probePath);
        if (dims) {
          width = dims.width;
          height = dims.height;
          dimsAlreadyOriented = true;
        }
      } catch (_) {}
    }
  }

  const formatInfo = classifyYouTubeVideoFormat({
    width,
    height,
    rotation,
    dimsAlreadyOriented,
    duration,
    filename: videoFile.filename,
    mimeType: videoFile.mimeType,
    videoCodec: (mediaInfo && (mediaInfo.videoCodec || mediaInfo.codec)) || caVid.video_codec || probedVideoCodec || null,
    audioCodec: (mediaInfo && mediaInfo.audioCodec) || caVid.audio_codec || probedAudioCodec || null,
    hasAudio: (mediaInfo && typeof mediaInfo.hasAudio === "boolean") ? mediaInfo.hasAudio : (typeof caVid.has_audio === "boolean" ? caVid.has_audio : probedHasAudio)
  });

  width = formatInfo.width;
  height = formatInfo.height;
  const aspectRatio = formatInfo.aspect_ratio || caVid.aspect_ratio || null;
  const isShort = Boolean(caVid.is_short || formatInfo.is_short);

  return {
    success: true,
    file: videoFile,
    duration,
    duration_formatted: duration ? formatTs(duration) : null,
    resolution: formatInfo.resolution,
    rotation: formatInfo.rotation,
    orientation: formatInfo.orientation,
    aspect_ratio: aspectRatio,
    is_short_inferred: isShort,
    short_tier: formatInfo.short_tier,
    youtube_format: formatInfo.youtube_format,
    recommended_thumbnail_aspect: formatInfo.recommended_thumbnail_aspect,
    recommended_thumbnail_policy: isShort ? "shorts_auto_frame_in_web_studio" : formatInfo.recommended_thumbnail_policy,
    format_warnings: formatInfo.warnings,
    video_format: formatInfo,
    keyframes,
    analysis_json_path: resolvedAnalysisPath,
    transcript_source: (cachedAnalysis && cachedAnalysis.transcript && cachedAnalysis.transcript.engine) || (resolvedAnalysisPath ? "cached_analysis" : null),
    cached_analysis: cachedAnalysis,
    whisper_command: `python3 ~/extensions/youtube-automation/scripts/analyze_video.py "${videoFile.path}" --json`,
    audio_loudness_command: `python3 ~/extensions/youtube-automation/scripts/audio_loudness.py "${videoFile.path}"`,
    note: siblingTranscript
      ? `Loaded adjacent project transcript/captions instantly (${siblingTranscript.engine}).`
      : (cachedAnalysis
          ? "Loaded existing Whisper transcript & analysis JSON automatically."
          : "Run whisper_command in terminal for full Whisper transcript/.srt/chapters, or inspect keyframes visually if video has no spoken dialogue.")
  };
}

async function ytCreativeAutopilot(args = {}) {
  const inspected = args.video_path ? await ytInspectMedia({
    video_path: args.video_path,
    analysis_json_path: args.analysis_json_path,
    extract_frames: args.extract_frames !== false
  }) : null;

  const analysis = (inspected && inspected.cached_analysis) || null;
  const videoPath = (inspected && inspected.file && inspected.file.path) || args.video_path || "";
  const duration = args.duration ?? (inspected && inspected.duration) ?? (analysis && analysis.video && analysis.video.duration) ?? 0;
  const isShort = args.is_short != null
    ? Boolean(args.is_short)
    : Boolean((inspected && inspected.is_short_inferred) || (analysis && analysis.video && analysis.video.is_short));

  let channelProfile = args.channel_profile || null;
  if (!channelProfile && !args.skip_channel_profile && self.YTStudio && typeof self.YTStudio.ytGetChannelProfile === "function") {
    channelProfile = await self.YTStudio.ytGetChannelProfile(args.channel_id).catch(() => null);
  }

  const rawCaRot = analysis && analysis.video && analysis.video.rotation;
  const videoFormat = (inspected && inspected.video_format) || classifyYouTubeVideoFormat({
    width: analysis && analysis.video && analysis.video.width,
    height: analysis && analysis.video && analysis.video.height,
    rotation: ((Math.round(Number(rawCaRot) || 0) % 360) + 360) % 360,
    dimsAlreadyOriented: Boolean(analysis && analysis.video),
    duration,
    filename: videoPath ? (videoPath.split("/").pop() || "") : ""
  });

  const seo = await generateSeoFromTranscript({
    video_path: videoPath,
    transcript: args.transcript || (analysis && analysis.transcript && analysis.transcript.text),
    segments: args.segments || (analysis && analysis.transcript && analysis.transcript.segments),
    analysis_json_path: args.analysis_json_path || (inspected && inspected.analysis_json_path) || undefined,
    topic: args.topic || args.notes,
    preferred_title: args.preferred_title || args.title,
    duration,
    is_short: isShort,
    video_format: videoFormat,
    channel_id: args.channel_id,
    channel_name: args.channel_name || (channelProfile && channelProfile.channel_name),
    channel_profile: channelProfile,
    skip_channel_profile: args.skip_channel_profile,
    category: args.category,
    language: args.language,
    made_for_kids: args.made_for_kids,
    altered_content: args.altered_content,
    paid_promotion: args.paid_promotion,
    automatic_chapters: args.automatic_chapters,
    comments_mode: args.comments_mode,
    srt_path: args.srt_path || (analysis && analysis.transcript && analysis.transcript.srt_path),
    use_live_suggest: args.use_live_suggest,
    deep_research: args.deep_research,
    use_competitor_analysis: Boolean(args.deep_research || args.use_competitor_analysis === true),
    geo: args.geo,
    channel_handle: args.channel_handle || (channelProfile && channelProfile.handle),
    channel_url: args.channel_url,
    whatsapp_url: args.whatsapp_url,
    github_url: args.github_url,
    resources: args.resources,
    related_videos: args.related_videos,
    text_mode: args.text_mode,
    no_text: args.no_text,
    visual_scene: args.visual_scene,
    draft_prompt: args.draft_prompt
  });

  // Resolve existing thumbnail or discover latest Flow image if requested
  let resolvedThumb = null;
  if (args.thumbnail_path) {
    resolvedThumb = await resolveLocalFile(args.thumbnail_path, false).catch(() => null);
  } else if (args.find_latest_thumbnail) {
    resolvedThumb = await autoDiscoverLatestMedia(false).catch(() => null);
  }

  let deepxJob = null;
  if (!resolvedThumb && args.generate_thumbnail && (!isShort || args.force_short_thumbnail)) {
    deepxJob = await ytDeepxGenerate("thumbnail", {
      topic: seo.topic,
      title_hook: seo.thumbnail_hook_zero_overlap,
      subtitle: seo.thumbnail_blueprint && seo.thumbnail_blueprint.typography && seo.thumbnail_blueprint.typography.secondary_badge,
      text_mode: args.text_mode,
      no_text: args.no_text,
      archetype: args.archetype || (seo.thumbnail_blueprint && seo.thumbnail_blueprint.archetype),
      style_mode: args.style_mode || "realistic",
      model: args.model,
      visual_scene: args.visual_scene,
      draft_prompt: args.draft_prompt,
      ab_count: Number(args.ab_count) || 1,
      aspect_ratio: videoFormat.recommended_thumbnail_aspect || (isShort ? "9:16" : "16:9"),
      generation_mode: args.generation_mode || "standard",
      wait_seconds: args.wait_seconds ?? 20
    });
    if (deepxJob && Array.isArray(deepxJob.files) && deepxJob.files[0] && deepxJob.files[0].path) {
      resolvedThumb = await resolveLocalFile(deepxJob.files[0].path, false).catch(() => null);
    }
  }

  const chosenTitle = seo.primary_title;
  const thumbHook = (seo.thumbnail_blueprint && seo.thumbnail_blueprint.typography && seo.thumbnail_blueprint.typography.dominant_hook) || seo.thumbnail_hook_zero_overlap;
  const audit = auditYouTubeSeo({
    title: chosenTitle,
    description: seo.description,
    tags: seo.tags,
    primary_keyword: seo.primary_keyword || seo.topic,
    thumbnail_text: thumbHook,
    is_short: seo.is_short,
    has_thumbnail: Boolean(resolvedThumb || deepxJob || seo.is_short),
    has_subtitles: Boolean(seo.srt_path || seo.is_short),
    niche: seo.niche,
    integrated_lufs: args.integrated_lufs,
    true_peak_dbtp: args.true_peak_dbtp
  });

  const readyPayload = {
    ...seo.recommended_publish_fields,
    thumbnail_path: resolvedThumb ? resolvedThumb.path : undefined
  };

  let dryRunCheck = null;
  if (videoPath && args.dry_run === true) {
    dryRunCheck = await self.YTStudio.ytDryRunPublish({ ...readyPayload, _video_format: videoFormat }).catch((e) => ({ ok: false, error: e.message }));
  }

  const needsVisualTopic = Boolean(seo.topic_inferred_from_fallback && inspected && inspected.keyframes && inspected.keyframes.length);
  return {
    success: true,
    creative_director: {
      video_inspected: inspected ? {
        path: videoPath,
        duration_formatted: inspected.duration_formatted,
        resolution: inspected.resolution,
        rotation: inspected.rotation,
        orientation: inspected.orientation,
        aspect_ratio: inspected.aspect_ratio,
        youtube_format: inspected.youtube_format,
        short_tier: inspected.short_tier,
        recommended_thumbnail_aspect: inspected.recommended_thumbnail_aspect,
        format_warnings: inspected.format_warnings,
        video_format: inspected.video_format,
        is_short: seo.is_short,
        keyframes: inspected.keyframes,
        analysis_json_path: inspected.analysis_json_path || undefined,
        whisper_command: inspected.whisper_command,
        audio_loudness_command: inspected.audio_loudness_command
      } : { video_format: videoFormat, is_short: seo.is_short },
      needs_visual_topic: needsVisualTopic,
      visual_instruction: needsVisualTopic
        ? `No speech/transcript found and filename is generic. Inspect ${inspected.keyframes[0].path} with read_file to see what happens in the video, then re-call yt_creative_autopilot with topic set cleanly to the visual subject!`
        : undefined,
      inferred_permissions: seo.inferred_permissions,
      thumbnail_design: {
        method: "Human Creator & Documentary Art-Direction Engine (prompt-only + optional local DIN/Impact compositor) -> DeepX Google Flow",
        text_mode: (args.no_text || args.text_mode === "clean_artwork") ? "clean_artwork" : "minimal_text",
        zero_overlap_hook: thumbHook,
        archetype: seo.thumbnail_blueprint && seo.thumbnail_blueprint.archetype,
        recommended_aspect_ratio: videoFormat.recommended_thumbnail_aspect || (seo.is_short ? "9:16" : "16:9"),
        short_thumb_note: seo.is_short ? "Shorts on YouTube Web Studio restrict custom thumbnail upload (unavailable_in_studio); mobile/API handles Short covers gracefully." : undefined,
        ai_thumbnail_prompt: seo.ai_thumbnail_prompt,
        compositor_command: seo.thumbnail_compositor_command,
        ab_prompts: seo.thumbnail_ab_prompts,
        resolved_thumbnail: resolvedThumb ? {
          path: resolvedThumb.path,
          bytes: resolvedThumb.size,
          needs_2mb_optimize: resolvedThumb.size > self.YTStudio.YT_MAX_THUMB_BYTES
        } : null,
        deepx_generation: deepxJob
      }
    },
    seo_package: {
      primary_title: chosenTitle,
      title_options: seo.title_options,
      surface_titles: seo.surface_titles,
      description: seo.description,
      chapters: seo.chapters,
      tags: seo.tags,
      tags_char_count: seo.tags_char_count,
      hashtags: seo.hashtags,
      pinned_comment: seo.pinned_comment,
      srt_path: seo.srt_path,
      hook_script_15s: seo.hook_script_15s
    },
    seo_audit: audit,
    ready_for_yt_publish: readyPayload,
    dry_run_preview: dryRunCheck,
    next_step: needsVisualTopic
      ? `Inspect ${inspected.keyframes[0].path} visually, re-run yt_creative_autopilot { video_path, topic: "<what is in the video>" }, then confirm inferred_permissions & call yt_publish.`
      : (resolvedThumb
          ? "Review ready_for_yt_publish & inferred_permissions with the user in ONE ask_question card, then call yt_publish with seo_approved:true."
          : "If generating a thumbnail, run deepx_yt_generate_thumbnail (or pass generate_thumbnail:true), confirm inferred_permissions with the user, then call yt_publish with seo_approved:true.")
  };
}

async function autoEnrichPublishItem(rawItem = {}) {
  const n = self.YTStudio.ytNormalizeArgs(rawItem);
  let channelProfile = null;
  if (self.YTStudio && typeof self.YTStudio.ytGetChannelProfile === "function") {
    channelProfile = await self.YTStudio.ytGetChannelProfile(n.channel_id).catch(() => null);
  }
  if (channelProfile) {
    if (!n.category && channelProfile.default_category) n.category = channelProfile.default_category;
    if (!n.language && channelProfile.default_language) n.language = channelProfile.default_language;
    if (!n.comments_mode && channelProfile.default_comments_mode) n.comments_mode = channelProfile.default_comments_mode;
    if (!n.visibility && !n.publish_now && !n.save_draft && !n.schedule_time_iso && channelProfile.default_visibility) {
      n.visibility = channelProfile.default_visibility;
    }
    if (n.trust_inferred_permissions === true) {
      if (typeof n.made_for_kids !== "boolean" && typeof channelProfile.default_made_for_kids === "boolean") {
        n.made_for_kids = channelProfile.default_made_for_kids;
      }
      if (typeof n.altered_content !== "boolean" && typeof channelProfile.default_altered_content === "boolean") {
        n.altered_content = channelProfile.default_altered_content;
      }
    }
  }
  if (n.auto_seo === false || n.strict_manual_only) return n;

  const missingCore = Boolean(
    !String(n.title || "").trim() ||
    !String(n.description || "").trim() ||
    !(Array.isArray(n.tags) && n.tags.length) ||
    !n.category ||
    !n.language ||
    typeof n.made_for_kids !== "boolean" ||
    typeof n.altered_content !== "boolean"
  );

  if (!n.video_path) return n;

  // Always run lightweight format check so Shorts / rotated phone videos / aspect ratios are accurate even when manual SEO is passed
  if (!missingCore) {
    const quickInspect = await ytInspectMedia({ video_path: n.video_path, extract_frames: false }).catch(() => null);
    if (quickInspect && quickInspect.video_format) {
      return {
        ...n,
        _video_format: quickInspect.video_format,
        _is_short: Boolean(quickInspect.is_short_inferred)
      };
    }
    return n;
  }

  // Keep autoEnrichPublishItem fast (<2s): disable live Suggest & competitor scraping unless caller explicitly opted in
  const cap = await ytCreativeAutopilot({
    video_path: n.video_path,
    analysis_json_path: n.analysis_json_path,
    topic: n.topic || n.notes || n.title,
    title: n.title,
    category: n.category,
    language: n.language,
    srt_path: n.srt_path,
    channel_id: n.channel_id,
    channel_profile: channelProfile,
    extract_frames: false,
    generate_thumbnail: false,
    use_live_suggest: n.use_live_suggest === true,
    use_competitor_analysis: n.use_competitor_analysis === true
  }).catch(() => null);

  if (!cap || !cap.ready_for_yt_publish) return n;
  const r = cap.ready_for_yt_publish;
  const perms = cap.creative_director && cap.creative_director.inferred_permissions;
  const inspectedFmt = cap.creative_director && cap.creative_director.video_inspected && cap.creative_director.video_inspected.video_format;
  const out = { ...n };
  let autoFilled = false;

  if (!String(out.title || "").trim() && r.title) { out.title = r.title; autoFilled = true; }
  if (!String(out.description || "").trim() && r.description) { out.description = r.description; autoFilled = true; }
  if ((!Array.isArray(out.tags) || !out.tags.length) && Array.isArray(r.tags) && r.tags.length) { out.tags = r.tags; autoFilled = true; }
  if (!out.srt_path && r.srt_path) out.srt_path = r.srt_path;
  if (!out.category && r.category) out.category = r.category;
  if (!out.language && r.language) out.language = r.language;
  if (typeof out.paid_promotion !== "boolean" && typeof r.paid_promotion === "boolean") out.paid_promotion = r.paid_promotion;
  if (typeof out.automatic_chapters !== "boolean" && typeof r.automatic_chapters === "boolean") out.automatic_chapters = r.automatic_chapters;
  if (!out.comments_mode && r.comments_mode) out.comments_mode = r.comments_mode;

  if (inspectedFmt) {
    out._video_format = inspectedFmt;
    out._is_short = Boolean(inspectedFmt.is_short);
  }

  // Preserve explicit user consent on altered_content / made_for_kids unless trust_inferred_permissions is true
  if (out.trust_inferred_permissions === true) {
    if (typeof out.altered_content !== "boolean" && typeof r.altered_content === "boolean") out.altered_content = r.altered_content;
    if (typeof out.made_for_kids !== "boolean" && typeof r.made_for_kids === "boolean") out.made_for_kids = r.made_for_kids;
  } else {
    if (typeof out.altered_content !== "boolean") out._suggested_altered_content = perms ? perms.altered_content : r.altered_content;
    if (typeof out.made_for_kids !== "boolean") out._suggested_made_for_kids = perms ? perms.made_for_kids : r.made_for_kids;
    if (perms && perms.altered_content_reason) out._altered_reason = perms.altered_content_reason;
  }
  out._auto_enriched = autoFilled;
  if (cap.creative_director && cap.creative_director.thumbnail_design) {
    out._thumb_prompt = cap.creative_director.thumbnail_design.ai_thumbnail_prompt;
  }
  return out;
}

function ytPreflight({ items, timingGiven, multi }) {
  const ask = [];
  if (!timingGiven) {
    ask.push(multi
      ? { id: "timing", question: "How should these YouTube videos be published?", options: ["Publish all now (Public)", "Exact schedule times", "Start time + gap between uploads", "Upload all as Private / Draft"] }
      : { id: "timing", question: "How should this YouTube video be published?", options: ["Upload as Private (Recommended Safe)", "Upload as Unlisted", "Publish now (Public)", "Schedule date & time", "Save as Draft"] });
  }

  // YouTube Web Studio disables custom thumbnail upload on Shorts; only prompt for long-form videos or explicit ask_short_thumbnail
  const noThumb = items.filter((it) => !it.thumbnail_path && !(Array.isArray(it.thumbnail_paths) && it.thumbnail_paths.length) && it.thumbnail_choice !== "none" && !it.allow_missing_thumbnail && (!it._is_short || it.ask_short_thumbnail === true));
  const needChoice = noThumb.filter((it) => !it.thumbnail_choice);
  if (needChoice.length) {
    const allShorts = needChoice.every((it) => Boolean(it._is_short));
    ask.push({
      id: "thumbnail",
      question: needChoice.length > 1
        ? `Thumbnail for the ${needChoice.length} videos?`
        : (allShorts ? "Thumbnail for this YouTube Short? (Web Studio typically auto-selects Short frames)" : "Thumbnail for this YouTube video?"),
      options: allShorts
        ? ["No custom thumbnail (Recommended for Shorts in Web Studio)", "Generate with DeepX (9:16 editorial cover)", "I'll provide the image path"]
        : ["Generate with DeepX (Pro editorial prompt)", "I'll provide the image path", "No custom thumbnail"]
    });
  }

  const needAiDisclosure = items.some((it) => typeof it.altered_content !== "boolean");
  if (needAiDisclosure) {
    const recAi = items.find((it) => typeof it._suggested_altered_content === "boolean");
    const recNote = recAi
      ? ` [Video check suggests: ${recAi._suggested_altered_content ? "Yes (AI/synthetic)" : "No (human/real)"} — ${recAi._altered_reason || ""}]`
      : "";
    ask.push({
      id: "altered_content",
      question: `Does this video contain altered or synthetic AI content (AI visuals, cloned voice, Flow/Veo clips)?${recNote}`,
      options: recAi && recAi._suggested_altered_content
        ? ["Yes, AI / synthetic media (altered_content: true) [Recommended]", "No, real/screen recording (altered_content: false)"]
        : ["No, real/screen recording (altered_content: false) [Recommended]", "Yes, AI / synthetic media (altered_content: true)"]
    });
  }

  const needKids = items.some((it) => typeof it.made_for_kids !== "boolean");
  if (needKids) {
    const recKids = items.find((it) => typeof it._suggested_made_for_kids === "boolean");
    ask.push({
      id: "made_for_kids",
      question: "Audience setting: Is this video Made for Kids?",
      options: recKids && recKids._suggested_made_for_kids
        ? ["Yes, it's made for kids (made_for_kids: true) [Recommended]", "No, it's NOT made for kids (made_for_kids: false)"]
        : ["No, it's NOT made for kids (recommended for creator/tutorial)", "Yes, it's made for kids"]
    });
  }

  const incomplete = items.some((it) => !it.allow_incomplete_seo && (!String(it.description || "").trim() || !(Array.isArray(it.tags) && it.tags.length)));
  if (incomplete) {
    ask.push({
      id: "seo_completeness",
      question: "Description or Tags are missing. Auto-generate complete SEO or provide manually?",
      options: ["Auto-generate full SEO + tags + chapters with yt_creative_autopilot", "Upload only with explicit allow_incomplete_seo: true"]
    });
  }

  const todo = [];
  for (const it of noThumb) {
    if (it.thumbnail_choice === "flow") {
      todo.push("Call deepx_yt_generate_thumbnail (aspect_ratio '16:9' for long video, '9:16' for Short), poll deepx_job_status, then pass files[0].path as thumbnail_path.");
    }
    if (it.thumbnail_choice === "manual") {
      ask.push({ id: "thumbnail_file", question: "Provide the local image path for the YouTube thumbnail.", options: [] });
    }
  }

  const unapproved = items.some((it) => !it.seo_approved);
  if (unapproved) {
    const previews = items.map((it, idx) => {
      const descPrev = String(it.description || "").slice(0, 260) + (String(it.description || "").length > 260 ? "..." : "");
      const tagsLine = Array.isArray(it.tags) && it.tags.length ? `Tags (${it.tags.length}): ${it.tags.slice(0, 8).join(", ")}` : "Tags: NONE";
      const thumbLine = (Array.isArray(it.thumbnail_paths) && it.thumbnail_paths.length >= 2)
        ? `Thumbnail A/B Test: ${it.thumbnail_paths.length} variants (${it.thumbnail_paths.join(", ")})`
        : (it.thumbnail_path
          ? `Thumbnail: ${it.thumbnail_path}`
          : (it._is_short ? "Thumbnail: Auto frame in Web Studio (YouTube Short)" : `Thumbnail: ${it.thumbnail_choice || "NOT SET"}`));
      const formatLine = `Format: ${it._is_short ? "YouTube Short" : "Standard Video"}`;
      const altVal = typeof it.altered_content === "boolean" ? it.altered_content : `Suggested: ${it._suggested_altered_content}`;
      const kidsVal = typeof it.made_for_kids === "boolean" ? it.made_for_kids : `Suggested: ${it._suggested_made_for_kids}`;
      const permsLine = `${formatLine} · Category: ${it.category || "default"} · Lang: ${it.language || "default"} · Kids: ${kidsVal} · AI/Altered: ${altVal} · Paid Promo: ${Boolean(it.paid_promotion)}`;
      const srtLine = it.srt_path ? `Subtitles (.srt): ${it.srt_path}` : "Subtitles: none";
      return `${items.length > 1 ? `Video ${idx + 1}:\n` : ""}Title: ${it.title || "(untitled)"}\n${tagsLine}\n${thumbLine}\n${permsLine}\n${srtLine}\n\n${descPrev}`;
    }).join("\n\n---\n\n");

    ask.push({
      id: "seo_approval",
      question: items.length > 1 ? `Upload these ${items.length} videos with this SEO & permission setup?` : "Upload with this YouTube SEO & permission setup?",
      show_user: previews,
      options: ["Yes, upload with this exact SEO & permissions", "Edit title/description/tags/permissions"]
    });
  }

  if (!ask.length && !todo.length) return null;
  return {
    success: false,
    needs_user_input: ask.length > 0,
    ask_user: ask,
    enriched_preview_fields: items.map((it) => ({
      title: it.title,
      description: it.description,
      tags: it.tags,
      category: it.category,
      language: it.language,
      srt_path: it.srt_path,
      is_short: Boolean(it._is_short),
      suggested_altered_content: typeof it.altered_content === "boolean" ? it.altered_content : it._suggested_altered_content,
      suggested_made_for_kids: typeof it.made_for_kids === "boolean" ? it.made_for_kids : it._suggested_made_for_kids
    })),
    todo_before_upload: [...new Set(todo)],
    agent_instruction: ask.length
      ? "ASK THE USER NOW, all missing choices together in ONE ask_question call using these options. Include the exact show_user SEO + permissions preview (Title, Tags, Thumbnail, Made-for-Kids, AI/Altered disclosure, Category, Language, and Description). Re-call yt_publish with confirmed fields + seo_approved:true."
      : "Execute todo_before_upload steps immediately, then call yt_publish / yt_publish_batch again."
  };
}

async function buildDeterministicJobKey(toolName, fields = {}) {
  const keys = Object.keys(fields).sort();
  const parts = [toolName];
  for (const k of keys) parts.push(k, String(fields[k] ?? ""));
  const hex = await sha256Hex(parts.join("\0"));
  return `yt_${hex.slice(0, 14)}`;
}

async function validatePublishFiles(args = {}) {
  const n = self.YTStudio.ytNormalizeArgs(args);
  if (n.video_path) {
    const vf = await resolveLocalFile(n.video_path, true);
    n.video_path = vf.path;
  }
  if (n.thumbnail_path) {
    const tf = await resolveLocalFile(n.thumbnail_path, false);
    if (tf.size > self.YTStudio.YT_MAX_THUMB_BYTES && n.auto_optimize_thumbnail === false) {
      const mb = (tf.size / (1024 * 1024)).toFixed(2);
      const err = new Error(`Thumbnail file size (${mb} MB) exceeds YouTube's 2 MB limit.`);
      err.code = "THUMBNAIL_TOO_LARGE";
      err.needsUserInput = true;
      err.userMessage = `Your thumbnail image is ${mb} MB, which is over YouTube's 2 MB limit. Let me auto-compress it (or share a smaller image).`;
      err.askUser = [{ id: "thumb_size", question: `Thumbnail is ${mb} MB (YouTube max is 2 MB). Auto-compress it?`, options: ["Yes, auto-compress under 2 MB", "I'll use a different thumbnail"] }];
      throw err;
    }
    n.thumbnail_path = tf.path;
  }
  if (Array.isArray(n.thumbnail_paths) && n.thumbnail_paths.length) {
    const resolvedAb = [];
    for (const tp of n.thumbnail_paths.slice(0, 3)) {
      const tf = await resolveLocalFile(tp, false);
      if (tf.size > self.YTStudio.YT_MAX_THUMB_BYTES && n.auto_optimize_thumbnail === false) {
        const mb = (tf.size / (1024 * 1024)).toFixed(2);
        const err = new Error(`Thumbnail file size (${mb} MB) exceeds YouTube's 2 MB limit.`);
        err.code = "THUMBNAIL_TOO_LARGE";
        err.needsUserInput = true;
        err.userMessage = `A/B thumbnail "${tf.filename}" is ${mb} MB, which is over YouTube's 2 MB limit. Allow auto-compression or choose a smaller image.`;
        throw err;
      }
      resolvedAb.push(tf.path);
    }
    n.thumbnail_paths = resolvedAb;
  }
  if (n.srt_path) {
    const sf = await resolveLocalFile(n.srt_path, false);
    n.srt_path = sf.path;
  }
  if (n.schedule_time_iso) {
    const when = Date.parse(n.schedule_time_iso);
    if (!Number.isFinite(when) || when < Date.now() + 5 * 60000) {
      const err = new Error("schedule_time_iso / publish_at must be a valid future ISO timestamp (>= 5 minutes ahead).");
      err.code = "INVALID_SCHEDULE_TIME";
      err.needsUserInput = true;
      err.userMessage = "That scheduled publish date/time is invalid or less than 5 minutes in the future. Please pick a later time or upload as Private/Unlisted/Public instead.";
      throw err;
    }
  }
  return n;
}

function ytFormatUserFriendlyError(err) {
  const rawMsg = (err && err.message) ? String(err.message) : String(err || "Unknown error");
  let code = (err && (err.code || err.action_required)) || "";
  let needsUserInput = Boolean(err && err.needsUserInput);
  let userMessage = (err && (err.userMessage || err.user_message)) || "";
  let askUser = (err && (err.askUser || err.ask_user)) || undefined;

  if (!code) {
    if (/sign in|login|ServiceLogin|accounts\.google/i.test(rawMsg)) code = "LOGIN_REQUIRED";
    else if (/No active YouTube channel|CHANNEL_NOT_CONNECTED/i.test(rawMsg)) code = "CHANNEL_NOT_CONNECTED";
    else if (/not yet confirmed|confirm_channel/i.test(rawMsg)) code = "CHANNEL_CONFIRMATION_REQUIRED";
    else if (/phone verification|verify.*phone|15\s*min|Intermediate Features/i.test(rawMsg)) code = "PHONE_VERIFICATION_REQUIRED";
    else if (/paused by user|Resume AI/i.test(rawMsg)) code = "USER_PAUSED_LOCK";
    else if (/unlocked the tab/i.test(rawMsg)) code = "USER_UNLOCKED_LOCK";
    else if (/blocked by user/i.test(rawMsg)) code = "CHANNEL_BLOCKED_BY_USER";
    else if (/channel switched|CHANNEL_DRIFT/i.test(rawMsg)) code = "CHANNEL_DRIFT";
    else if (/Local file not found|No media file path provided/i.test(rawMsg)) code = "FILE_NOT_FOUND";
    else if (/2 MB limit/i.test(rawMsg)) code = "THUMBNAIL_TOO_LARGE";
    else if (/future.*timestamp|schedule_time_iso/i.test(rawMsg)) code = "INVALID_SCHEDULE_TIME";
    else if (/video_path is required/i.test(rawMsg)) code = "VIDEO_PATH_REQUIRED";
    else if (/title is required/i.test(rawMsg)) code = "TITLE_REQUIRED";
    else if (/channel_name is required/i.test(rawMsg)) code = "CHANNEL_NAME_REQUIRED";
    else if (/Playlist title is required/i.test(rawMsg)) code = "PLAYLIST_TITLE_REQUIRED";
    else if (/daily upload limit/i.test(rawMsg)) code = "YOUTUBE_DAILY_LIMIT_REACHED";
    else if (/video_id.*required/i.test(rawMsg)) code = "VIDEO_ID_REQUIRED";
    else if (/At least one update field|No customization fields/i.test(rawMsg)) code = "UPDATE_FIELDS_REQUIRED";
    else if (/already public/i.test(rawMsg)) code = "VIDEO_ALREADY_PUBLIC";
    else if (/Post text is required/i.test(rawMsg)) code = "POST_TEXT_REQUIRED";
    else if (/comment not found/i.test(rawMsg)) code = "COMMENT_NOT_FOUND";
    else if (/reply_text is required/i.test(rawMsg)) code = "COMMENT_REPLY_REQUIRED";
    else if (/timing\.(mode|times|gap_minutes|start_time_iso)/i.test(rawMsg)) code = "INVALID_BATCH_TIMING";
    else if (/Unsupported yt_/i.test(rawMsg)) code = "UNSUPPORTED_ACTION";
  }

  const userActionCodes = new Set([
    "LOGIN_REQUIRED",
    "CHANNEL_NOT_CONNECTED",
    "CHANNEL_CONFIRMATION_REQUIRED",
    "CHANNEL_BLOCKED_BY_USER",
    "CHANNEL_DRIFT",
    "USER_PAUSED_LOCK",
    "USER_UNLOCKED_LOCK",
    "PHONE_VERIFICATION_REQUIRED",
    "FILE_NOT_FOUND",
    "MEDIA_PATH_MISSING",
    "THUMBNAIL_TOO_LARGE",
    "INVALID_SCHEDULE_TIME",
    "VIDEO_PATH_REQUIRED",
    "VIDEO_ID_REQUIRED",
    "UPDATE_FIELDS_REQUIRED",
    "VIDEO_ALREADY_PUBLIC",
    "STUDIO_EDIT_LOAD_FAILED",
    "TITLE_REQUIRED",
    "CHANNEL_NAME_REQUIRED",
    "PLAYLIST_TITLE_REQUIRED",
    "INVALID_BATCH_TIMING",
    "BATCH_ITEMS_REQUIRED",
    "POST_TEXT_REQUIRED",
    "COMMENT_REPLY_REQUIRED",
    "COMMENT_NOT_FOUND",
    "UNSUPPORTED_ACTION",
    "DAILY_QUOTA_REACHED",
    "YOUTUBE_DAILY_LIMIT_REACHED",
    "COOLDOWN_ACTIVE",
    "DUPLICATE_UPLOAD_BLOCKED",
    "CHECKS_WARNING_HALTED"
  ]);
  if (userActionCodes.has(code)) needsUserInput = true;

  if (!userMessage) {
    switch (code) {
      case "LOGIN_REQUIRED":
        userMessage = "Please sign in to your Google / YouTube account in the AntiGem browser tab first, then tell me to continue.";
        break;
      case "CHANNEL_NOT_CONNECTED":
        userMessage = "You're signed into Google, but no YouTube channel is set up on this account yet. Would you like me to create one or switch accounts?";
        break;
      case "CHANNEL_CONFIRMATION_REQUIRED":
        userMessage = "Please confirm the target YouTube channel before I upload anything.";
        break;
      case "PHONE_VERIFICATION_REQUIRED":
        userMessage = "YouTube requires a one-time phone verification (Intermediate Features) on this channel for this action (custom thumbnails or >15 min uploads). Verify your phone in Studio Settings -> Channel -> Feature eligibility.";
        break;
      case "USER_PAUSED_LOCK":
        userMessage = "You paused the YouTube Studio automation. Tap 'Resume AI' on screen or tell me when you want to continue.";
        break;
      case "USER_UNLOCKED_LOCK":
        userMessage = "Automation stopped because you unlocked the YouTube Studio tab. Let me know if you want to resume.";
        break;
      case "CHANNEL_BLOCKED_BY_USER":
        userMessage = "That YouTube channel is currently in your blocked safety list. Please switch to an allowed channel in the browser.";
        break;
      case "CHANNEL_DRIFT":
        userMessage = "The active YouTube channel changed in the browser while working, so I paused safely. Please confirm which channel to use.";
        break;
      case "FILE_NOT_FOUND":
      case "MEDIA_PATH_MISSING":
        userMessage = rawMsg.includes(":") ? `I couldn't access that file (${rawMsg}). Please double-check the file path and send it again.` : rawMsg;
        break;
      case "THUMBNAIL_TOO_LARGE":
        userMessage = "Your thumbnail image is over YouTube's 2 MB limit. Allow auto-compression or choose a smaller image.";
        break;
      case "INVALID_SCHEDULE_TIME":
        userMessage = "Please provide a valid future publish date & time (at least 5 minutes ahead), or upload as Private/Unlisted/Public instead.";
        break;
      case "VIDEO_PATH_REQUIRED":
        userMessage = "Please provide the local path of the video file you want me to upload to YouTube.";
        break;
      case "TITLE_REQUIRED":
        userMessage = "Please provide a title for the YouTube video (or let me generate the title, description, and tags).";
        break;
      case "CHANNEL_NAME_REQUIRED":
        userMessage = "What name (and optional @handle) would you like me to use for the new YouTube channel?";
        break;
      case "PLAYLIST_TITLE_REQUIRED":
        userMessage = "What title should I give the new playlist?";
        break;
      case "YOUTUBE_DAILY_LIMIT_REACHED":
        userMessage = "YouTube's account upload limit has been reached for today. Verify Intermediate/Advanced features in Studio Settings or wait until tomorrow.";
        break;
      case "VIDEO_ID_REQUIRED":
        userMessage = "Please tell me which YouTube video URL or video ID you want me to update or check.";
        break;
      case "UPDATE_FIELDS_REQUIRED":
        userMessage = "Please tell me what details you want me to update (title, description, tags, thumbnail, subtitles, visibility, schedule, or customization).";
        break;
      case "VIDEO_ALREADY_PUBLIC":
        userMessage = "That video is already Public on your channel — scheduling it would unpublish it until the scheduled date.";
        break;
      case "STUDIO_EDIT_LOAD_FAILED":
        userMessage = "I couldn't open that video's edit page in YouTube Studio. Make sure you're signed into the channel that owns it.";
        break;
      case "INVALID_BATCH_TIMING":
      case "BATCH_ITEMS_REQUIRED":
        userMessage = rawMsg || "Please share the videos and how you want them published/scheduled (Private, Unlisted, Public, exact dates, or timed gap).";
        break;
      case "POST_TEXT_REQUIRED":
        userMessage = "What text or question would you like me to publish as a Community Post?";
        break;
      case "COMMENT_REPLY_REQUIRED":
        userMessage = "What reply message should I post on that comment?";
        break;
      case "COMMENT_NOT_FOUND":
        userMessage = "I couldn't find that comment in your Studio Comments Inbox. Share the viewer's name or exact text to match.";
        break;
      case "UNSUPPORTED_ACTION":
        userMessage = rawMsg;
        break;
      default:
        userMessage = `Something went wrong while running YouTube Studio: ${rawMsg}`;
        break;
    }
  }

  return {
    success: false,
    stop_loop: true,
    needs_user_input: needsUserInput,
    ...(code ? { action_required: code } : {}),
    user_message: userMessage,
    ...(askUser ? { ask_user: askUser } : {}),
    error: rawMsg,
    agent_instruction: needsUserInput
      ? "Tell the user cleanly in plain language what is needed from them using user_message (and ask_user if helpful). Do NOT retry in a loop until they respond."
      : "Explain the issue simply using user_message and suggest the next step."
  };
}

async function recordUploadHistory(entry) {
  const st = await getStorage(["yt_uploads_history"]);
  const hist = Array.isArray(st.yt_uploads_history) ? st.yt_uploads_history : [];
  hist.unshift({ ...entry, recorded_at: new Date().toISOString() });
  await setStorage({ yt_uploads_history: hist.slice(0, 50) });
}

// ============================================================================
// 6. Service Worker Lifecycle & MCP Tool Dispatcher
// ============================================================================

self.addEventListener("install", () => {
  console.log(`[${PLUGIN_ID}] Service Worker installed (v${PLUGIN_VERSION})`);
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  console.log(`[${PLUGIN_ID}] Service Worker activated (v${PLUGIN_VERSION})`);
  if (self.clients && self.clients.claim) event.waitUntil(self.clients.claim());
});

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (!message || message.type !== "mcp_tool_call") return false;

  (async () => {
    const tool = message.tool;
    const args = message.args || {};

    if (DEEPX_TOOLS.has(tool)) {
      if (tool === "deepx_generate") {
        const mode = String(args.generation_mode || "standard").toLowerCase() === "agent" ? "agent" : "standard";
        const autoFallback = args.auto_fallback !== undefined ? Boolean(args.auto_fallback) : true;
        return await DEEPX.deepxExecute(tool, { ...args, generation_mode: mode, auto_fallback: autoFallback });
      }
      if (tool === "deepx_status") {
        const st = await DEEPX.deepxExecute(tool, args);
        return {
          ...st,
          default_mode: "standard",
          agent_mode_enabled: true,
          meigen_mode: "prompting_only",
          modes: {
            standard: "Direct Google Flow Standard mode (exact model/ratio/count)",
            agent: "Google Flow Agent Mode (batch dispatch + automatic quota fallback)"
          }
        };
      }
      if (tool === "deepx_get_options") {
        const res = await DEEPX.deepxExecute(tool, args);
        const note = "## YouTube Automation Mode Policy\n- **Google Flow v1.2.9 Dual Mode**: Supports both Standard Mode and Agent Mode (including automatic fallback).\n- **MeiGen Prompt-Only Law**: Thumbnail prompt blueprints use local styling only — render assets via Google Flow (`deepx_yt_generate_thumbnail` / `deepx_generate`).\n\n";
        if (Array.isArray(res?.content) && res.content[0]?.type === "text") {
          return { ...res, content: [{ type: "text", text: note + res.content[0].text }, ...res.content.slice(1)] };
        }
        return res;
      }
      return await DEEPX.deepxExecute(tool, args);
    }

    switch (tool) {
      case "yt_status": {
        const res = await self.YTStudio.ytStatus({
          openBrowser: args.open_browser !== false,
          confirmChannel: Boolean(args.confirm_channel)
        });
        const st = await getStorage(["yt_uploads_history"]);
        const hist = Array.isArray(st.yt_uploads_history) ? st.yt_uploads_history : [];
        let instruction = "";
        if (!res.opened && res.logged_in == null) {
          instruction = "YouTube Studio tab is not currently open (checked passively because open_browser:false). Call yt_status {open_browser:true} to verify login and connected channel.";
        } else if (!res.logged_in) {
          instruction = "STEP 1 STOP: YouTube login NOT detected. Ask the user via ask_question (use ask_user) to sign in inside the open AntiGem browser tab, then wait.";
        } else if (!res.channel_connected) {
          instruction = "STEP 1 STOP: Signed in to Google, but NO active YouTube channel is connected. Ask the user via ask_question (use ask_user) to connect/create a channel or switch accounts, then wait.";
        } else if (!res.channel_confirmed) {
          instruction = `STEP 1 GATE READY: Connected to "${res.channel_name}" (${res.handle || res.channel_id}). Ask the user via ask_question once to confirm continuing with this channel or switching channels, then call yt_status {confirm_channel:true} (or yt_channels {switch_to}).`;
        } else {
          instruction = `YouTube Studio connected & confirmed: "${res.channel_name}" (${res.channel_id}). Channel profile loaded; proceed directly with the task.`;
        }
        return {
          id: PLUGIN_ID,
          version: PLUGIN_VERSION,
          step_1_login_detected: res.logged_in === null ? null : Boolean(res.logged_in),
          step_2_channel_connected: res.channel_connected === null ? null : Boolean(res.channel_connected),
          step_3_ask_user: Boolean(res.logged_in !== null && (!res.logged_in || !res.channel_connected || !res.channel_confirmed)),
          ...res,
          recent_uploads_count: hist.length,
          agent_instruction: instruction
        };
      }

      case "yt_channel_profile":
        return await self.YTStudio.ytChannelProfileTool(args);

      case "yt_setup_channel":
        return await self.YTStudio.ytSetupChannel(args);

      case "yt_playlists":
        return await self.YTStudio.ytManagePlaylists(args);

      case "yt_analytics":
        return await self.YTStudio.ytGetAnalytics(args);

      case "yt_comments":
        return await self.YTStudio.ytManageComments(args);

      case "yt_check_processing":
        return await self.YTStudio.ytCheckProcessingStatus(args);

      case "yt_connection_status":
        return await self.YTStudio.ytConnectionStatus(args);

      case "yt_lock_tab":
        return await self.YTStudio.ytLockTabTool(args);

      case "yt_safety_settings":
        return await self.YTStudio.ytSafetySettingsTool(args);

      case "yt_recover_uploads":
        return await self.YTStudio.ytRecoverUploads(args);

      case "yt_inspect_media":
        return await ytInspectMedia(args);

      case "yt_seo_from_transcript":
        return await generateSeoFromTranscript(args);

      case "yt_audit_seo":
        return auditYouTubeSeo(args);

      case "yt_keyword_research":
        return await self.YTSeoAdvanced.ytKeywordResearch(args);

      case "yt_competitor_analysis":
        return await self.YTSeoAdvanced.ytCompetitorAnalysis(args);

      case "yt_seo_optimize": {
        const res = await self.YTSeoAdvanced.ytSeoOptimize(args);
        if (self.YTCreatorSuite) {
          const pack = self.YTCreatorSuite.buildFormulaTitlesAndHooks(args);
          res.formula_titles_y1_y11 = pack.formulas;
          res.spoken_hooks_30s = pack.spoken_hooks;
          if (args.description) res.voice_check = self.YTCreatorSuite.scrubVoiceAndStyle(args.description, { title: args.title || "", thumbnail_text: args.thumbnail_text || "" });
        }
        return res;
      }

      case "yt_community_post": {
        if (args.publish || args.dry_run) {
          let postText = String(args.text || args.post_text || "").trim();
          let built = null;
          if (!postText && args.topic) {
            built = self.YTCreatorSuite.buildCommunityPost(args);
            postText = built.post_text || "";
          }
          const pubRes = await self.YTStudio.ytPublishCommunityPost({
            ...args,
            text: postText
          });
          return built ? { ...pubRes, generated_draft: built } : pubRes;
        }
        return self.YTCreatorSuite.buildCommunityPost(args);
      }

      case "yt_repurpose_to_youtube":
        return self.YTCreatorSuite.repurposeToYouTube(args);

      case "yt_content_plan":
        return self.YTCreatorSuite.buildWeeklyContentPlan(args);

      case "yt_audience_insights":
        return await self.YTCreatorSuite.ytAudienceInsights(args);

      case "yt_thumbnail_prompt":
        return buildYtThumbnailPrompt(args);

      case "yt_thumbnail_ab_prompts":
        return buildYtThumbnailABPrompts(args);

      case "yt_trend_search":
        return await ytTrendSearch(args);

      case "deepx_yt_status": {
        const login = await DEEPX.deepxExecute("deepx_check_login", {});
        return {
          engine: "built-in DeepX Google Flow engine v1.2.9 (MeiGen is local prompt-style engine ONLY)",
          google_flow_logged_in: !!login.logged_in,
          ...login,
          default_mode: "standard",
          agent_mode_enabled: true,
          modes: ["standard", "agent"],
          auto_fallback: true,
          meigen_mode: "prompting_only",
          tools: ["yt_creative_autopilot", "deepx_yt_generate_thumbnail", "deepx_yt_generate_video", "deepx_generate", "deepx_job_status"]
        };
      }

      case "yt_creative_autopilot":
        return await ytCreativeAutopilot(args);

      case "deepx_yt_generate_thumbnail":
        return await ytDeepxGenerate("thumbnail", args);

      case "deepx_yt_generate_video":
        return await ytDeepxGenerate("video", args);

      case "yt_publish": {
        const validated = await validatePublishFiles(args);
        const resolvedVideoPath = validated.video_path || validated.file_path || validated.path;
        if (!resolvedVideoPath) {
          return ytFormatUserFriendlyError(Object.assign(new Error("video_path is required for YouTube upload."), {
            code: "VIDEO_PATH_REQUIRED",
            needsUserInput: true,
            userMessage: "Please share the file path of the video you want me to upload to YouTube.",
            askUser: [{ id: "video_path", question: "Which local video file should I upload to YouTube?" }]
          }));
        }
        const enriched = await autoEnrichPublishItem(validated);
        if (enriched.dry_run) {
          const dryRes = await self.YTStudio.ytDryRunPublish(enriched);
          return { ...dryRes, auto_enriched: Boolean(enriched._auto_enriched), finished: true };
        }
        const safetyCfg = await self.YTStudio.ytSafetySettingsTool({}).then((r) => r.config).catch(() => ({}));
        const timingGiven = Boolean(
          enriched.publish_now ||
          enriched.save_draft ||
          enriched.schedule_time_iso ||
          enriched.use_default_visibility ||
          /^(PUBLIC|UNLISTED|PRIVATE)$/i.test(String(enriched.visibility || ""))
        );
        const pf = ytPreflight({ items: [enriched], timingGiven, multi: false });
        if (pf) return pf;
        if (!enriched.visibility && !enriched.publish_now && !enriched.save_draft && !enriched.schedule_time_iso && safetyCfg.default_visibility) {
          enriched.visibility = safetyCfg.default_visibility;
        }

        const norm = { ...enriched };
        delete norm._suggested_altered_content;
        delete norm._suggested_made_for_kids;
        delete norm._altered_reason;
        delete norm._auto_enriched;
        delete norm._thumb_prompt;

        const safetyPre = await self.YTStudio.ytPreflightCheckSafety(norm);
        if (!safetyPre.ok) return safetyPre.payload;

        const ch = (await getStorage(["yt_default_channel"])).yt_default_channel;
        const jobId = await buildDeterministicJobKey("yt_publish", { channel_id: (ch && ch.channel_id) || "default", video_path: norm.video_path || "" });

        const existing = ytJobs.get(jobId);
        if (existing && existing.status === "running") {
          return {
            success: true,
            ...existing,
            finished: false,
            deduplicated: true,
            agent_instruction: `An upload for this video is already running (${jobId}). Poll yt_publish_status {job_id: "${jobId}", wait_seconds: 50} instead of starting a duplicate.`
          };
        }

        const startedAt = Date.now();
        ytJobs.set(jobId, { job_id: jobId, tool: "yt_publish", status: "running", phase: "starting", stage_label: "Initializing Studio", started_at: startedAt, total: 1, done: 0 });

        const run = self.YTStudio.ytPublishWithProof({
          ...norm,
          _job_id: jobId,
          _on_progress: async (st) => {
            const cur = ytJobs.get(jobId);
            if (cur && cur.status === "running") {
              ytJobs.set(jobId, {
                ...cur,
                phase: st.phase || cur.phase,
                upload_pct: st.upload_pct ?? cur.upload_pct,
                stage_label: st.stage_label || cur.stage_label
              });
            }
          }
        }).then(async (res) => {
          if (res && res.success && !res.dry_run) {
            const defCh = (await getStorage(["yt_default_channel"])).yt_default_channel;
            await recordUploadHistory({
              id: jobId,
              channel_id: res.channel_id || (defCh && defCh.channel_id) || null,
              title: res.title,
              status: res.status,
              video_url: res.video_url,
              scheduled_for: res.scheduled_for || null
            });
          }
          ytJobs.set(jobId, {
            job_id: jobId,
            tool: "yt_publish",
            status: res && res.success ? "done" : "failed",
            started_at: startedAt,
            finished_at: Date.now(),
            total: 1,
            done: res && res.success ? 1 : 0,
            result: res,
            show_user: res && res.show_user ? res.show_user : undefined
          });
        }).catch((e) => {
          const friendly = ytFormatUserFriendlyError(e);
          ytJobs.set(jobId, {
            job_id: jobId,
            tool: "yt_publish",
            status: "failed",
            ...friendly,
            error: e.message,
            started_at: startedAt,
            finished_at: Date.now(),
            total: 1,
            done: 0
          });
        });

        await Promise.race([run, sleep(42000)]);
        const j = ytJobs.get(jobId);
        if (j && j.status === "running") {
          return {
            success: true,
            ...j,
            finished: false,
            agent_instruction: `Upload in progress. Keep calling yt_publish_status {job_id: "${jobId}", wait_seconds: 50} until finished is true.`
          };
        }
        return j && j.result
          ? { ...j.result, job_id: jobId, finished: true }
          : { success: false, ...j, finished: true };
      }

      case "yt_update_video": {
        const validated = await validatePublishFiles(args);
        return await self.YTStudio.ytUpdateVideo(validated);
      }

      case "yt_list_videos":
        return await self.YTStudio.ytListVideos(args);

      case "yt_channels":
        return await self.YTStudio.ytListChannels(args);

      case "yt_publish_batch": {
        const rawItems = Array.isArray(args.items) ? args.items : [];
        if (!rawItems.length) {
          return ytFormatUserFriendlyError(Object.assign(new Error("yt_publish_batch requires at least 1 item in items[]."), {
            code: "BATCH_ITEMS_REQUIRED",
            needsUserInput: true,
            userMessage: "Please share the list of videos you want me to upload in this batch."
          }));
        }
        const tMode = String((args.timing && args.timing.mode) || "").toLowerCase();
        const timingDefaults = tMode === "private"
          ? { visibility: "PRIVATE" }
          : tMode === "unlisted"
            ? { visibility: "UNLISTED" }
            : tMode === "draft"
              ? { save_draft: true, visibility: "PRIVATE" }
              : {};
        const items = [];
        for (const rawIt of rawItems) {
          const val = await validatePublishFiles({ ...timingDefaults, ...rawIt });
          items.push(await autoEnrichPublishItem(val));
        }
        if (items.length && items.every((i) => i && i.dry_run)) {
          const dryResults = await self.YTStudio.ytRunBatch(items, args.timing || { mode: "now" });
          return { success: true, dry_run: true, finished: true, total: items.length, results: [...dryResults] };
        }
        const timingGiven = Boolean(args.timing && args.timing.mode);
        const pf = ytPreflight({ items, timingGiven, multi: items.length > 1 });
        if (pf) return pf;
        for (const it of items) {
          delete it._suggested_altered_content;
          delete it._suggested_made_for_kids;
          delete it._altered_reason;
          delete it._auto_enriched;
          delete it._thumb_prompt;
        }
        try { self.YTStudio.ytPlanTimes(items.length, args.timing); }
        catch (e) { return ytFormatUserFriendlyError(e); }

        const jobId = `yt_batch_${Date.now().toString(36)}`;
        const startedAt = Date.now();
        ytJobs.set(jobId, { job_id: jobId, tool: "yt_publish_batch", status: "running", started_at: startedAt, total: items.length, done: 0, results: [] });

        const run = self.YTStudio.ytRunBatch(items, args.timing, async (results) => {
          ytJobs.set(jobId, { job_id: jobId, tool: "yt_publish_batch", status: "running", started_at: startedAt, total: items.length, done: results.length, results: [...results] });
          const last = results[results.length - 1];
          if (last && last.ok) {
            const defCh = (await getStorage(["yt_default_channel"])).yt_default_channel;
            await recordUploadHistory({
              id: `${jobId}_${last.index}`,
              channel_id: last.channel_id || (defCh && defCh.channel_id) || null,
              title: last.title,
              status: last.status,
              video_url: last.video_url,
              scheduled_for: last.scheduled_for || null
            });
          }
        }).then((results) => {
          const failed = results.filter((r) => !r.ok).length;
          const userStop = results.find((r) => !r.ok && (r.needs_user_input || r.user_message));
          const proofs = results.proofs || [];
          ytJobs.set(jobId, {
            job_id: jobId,
            tool: "yt_publish_batch",
            status: failed ? "done_with_errors" : "done",
            started_at: startedAt,
            finished_at: Date.now(),
            total: items.length,
            done: results.length,
            failed,
            ...(userStop ? {
              needs_user_input: true,
              action_required: userStop.action_required,
              user_message: userStop.user_message,
              ...(userStop.ask_user ? { ask_user: userStop.ask_user } : {}),
              agent_instruction: "Tell the user simply what stopped the batch using user_message (and ask_user if provided)."
            } : {}),
            results: [...results],
            proofs,
            show_user: proofs.filter((p) => p.screenshot).map((p) => `![YouTube Proof](${p.screenshot})`).join("\n")
          });
        }).catch((e) => {
          const friendly = ytFormatUserFriendlyError(e);
          ytJobs.set(jobId, {
            job_id: jobId,
            tool: "yt_publish_batch",
            status: "failed",
            ...friendly,
            error: e.message,
            started_at: startedAt,
            finished_at: Date.now(),
            total: items.length,
            results: (ytJobs.get(jobId) || {}).results || []
          });
        });

        await Promise.race([run, sleep(42000)]);
        const j = ytJobs.get(jobId);
        return {
          success: true,
          ...j,
          finished: j.status !== "running",
          agent_instruction: j.status === "running"
            ? `Batch in progress (${j.done}/${items.length}). Keep calling yt_publish_status {job_id: "${jobId}", wait_seconds: 50} until finished is true.`
            : "Batch finished. Report each video result and show the proof screenshot(s)."
        };
      }

      case "yt_publish_status": {
        const id = args.job_id;
        if (!id) return { jobs: [...ytJobs.values()].slice(-10) };
        const wait = Math.min(50, Math.max(0, +args.wait_seconds || 0)) * 1000;
        const end = Date.now() + wait;
        while (Date.now() < end && ytJobs.get(id) && ytJobs.get(id).status === "running") await sleep(1000);
        const j = ytJobs.get(id);
        if (!j) {
          const st = await getStorage(["yt_upload_checkpoints"]);
          const cp = st.yt_upload_checkpoints && st.yt_upload_checkpoints[id];
          if (cp) {
            return {
              success: cp.stage === "submitted_verified" || cp.stage === "draft_saved",
              recovered_checkpoint: true,
              finished: true,
              checkpoint: cp,
              agent_instruction: "Worker reloaded; recovered upload checkpoint from durable storage. Call yt_recover_uploads for full details."
            };
          }
          return { success: false, error: "Unknown job_id (worker may have reloaded; no checkpoint found)." };
        }
        return j.status === "running"
          ? { ...j, finished: false, elapsed_s: Math.round((Date.now() - j.started_at) / 1000), agent_instruction: "Still uploading and waiting for YouTube processing/checks. Call yt_publish_status again with wait_seconds 50." }
          : {
              ...(j.result || {}),
              ...j,
              finished: true,
              agent_instruction: j.status === "failed"
                ? (j.agent_instruction || "Upload stopped. Tell the user simply what happened or what is needed using user_message.")
                : "Finished. Report the result and show the proof screenshot(s) in your reply."
            };
      }

      case "yt_list_uploads": {
        const st = await getStorage(["yt_uploads_history"]);
        const hist = Array.isArray(st.yt_uploads_history) ? st.yt_uploads_history : [];
        const limit = Math.max(1, Math.min(50, Number(args.limit) || 15));
        return { success: true, count: Math.min(limit, hist.length), uploads: hist.slice(0, limit) };
      }

      case "yt_proof_test":
        return await self.YTStudio.ytProof(args.status || "published", args.title || "", args.video_url || "");

      case "yt_studio_inspect":
        return await self.YTStudio.ytInspect(args);

      case "yt_studio_eval":
        return await self.YTStudio.ytEvalTool(args);

      default:
        throw new Error(`Unknown MCP tool: ${tool}`);
    }
  })()
    .then((result) =>
      sendResponse({
        content: [{ type: "text", text: JSON.stringify(result, null, 2) }],
        structuredContent: result,
        isError: false,
        ...(result && typeof result === "object" ? result : { value: result })
      })
    )
    .catch((err) => {
      const formatted = ytFormatUserFriendlyError(err);
      sendResponse({
        isError: !formatted.needs_user_input,
        error: formatted.error,
        structuredContent: formatted,
        ...formatted,
        content: [{
          type: "text",
          text: JSON.stringify(formatted, null, 2)
        }]
      });
    });

  return true;
});
