/**
 * AntiGem WebView MCP Service Worker for Instagram Automation, Cover & SEO Studio (v1.1.0)
 *
 * Architecture:
 * - Built-in DeepX Google Flow v1.2.9 engine (deepx-bundle.js: Nano Banana 3 -> 2.1 -> Pro -> 2 Lite
 *   cascade, Omni Flash 1.2 & Veo 3.1 Lite, reliable Agent <-> Standard mode switching).
 * - Multi-Engine Safe Instagram Publishing:
 *   1. Direct Instagram Web (ig-web.js): Feed Photo, Carousel (1-10), Reel + Custom Cover,
 *      Accessibility Alt Text SEO, Geotag Location, Crop preservation, Phone Deep AI Lock HUD.
 *   2. Meta Business Suite (ig-business-suite.js): Native IG Feed/Carousel/Reel/Story +
 *      Meta's own Planner scheduler (15m-29d ahead; Meta publishes on its own servers).
 *   3. Official Instagram Graph API (optional ig_meta_connect): Official Meta Content Publishing
 *      API for Business/Creator accounts, Insights, and Comments.
 * - Ironclad Meta Compliance & Account Safety Governor:
 *   - ZERO prohibited bots (no follow/unfollow, no auto-like, no mass DM, no scraping).
 *   - Hard daily/hourly ceilings (cannot be weakened), 4-week warm-up ramp, active hours,
 *     randomized human jitter, no catch-up bursts, 30-day SHA-256 anti-duplicate ledger,
 *     banned-hashtag & engagement-bait firewall, and instant Meta warning circuit breaker.
 */

importScripts("deepx-bundle.js");
importScripts("ig-seo-studio.js");
importScripts("ig-business-suite.js");
importScripts("ig-web.js");

const PLUGIN_ID = "instagram-automation";
const PLUGIN_VERSION = "1.1.1";

const DEEPX = self.DeepXFlow;
DEEPX.configureDeepX({ pluginId: PLUGIN_ID, version: PLUGIN_VERSION });

const DEEPX_TOOLS = new Set([
  "deepx_generate",
  "deepx_job_status",
  "deepx_check_login",
  "deepx_status",
  "deepx_cancel_job",
  "deepx_get_options",
  "deepx_flow_agent_status",
  "deepx_flow_agent_toggle",
  "deepx_flow_agent_configure",
  "flow_agent_set_instructions",
  "deepx_flow_agent_approve_all",
  "deepx_flow_agent_batch_queue",
  "deepx_upscale_media",
  "deepx_download_media",
  "deepx_upload_asset",
  "flow_get_last_media",
  "flow_get_media",
  "flow_list_media",
  "deepx_model_status",
  "flow_report_quota_and_fallback",
  "flow_get_ui_diagnostics",
  "flow_highlight_controls"
]);

// Meta / Instagram warning & checkpoint detector (triggers instant circuit breaker)
const IG_RESTRICTION_RE = new RegExp(
  [
    "try again later",
    "we restrict certain activity",
    "action blocked",
    "we suspect automated behavior",
    "help us confirm you own this account",
    "confirm it['’]?s you",
    "confirm your identity",
    "temporarily locked",
    "account has been suspended",
    "disabled your account",
    "goes against our community (guidelines|standards)",
    "we limit how often",
    "feedback_required",
    "checkpoint_required",
    "suspicious login attempt",
    "challenge_required"
  ].join("|"),
  "i"
);

const igJobs = new Map();
const attachedDebuggerTabs = new Set();
let inFlightLock = null;
let schedulerBusy = false;

// ============================================================================
// 1. Core Utilities, Human Pacing, Debugger Leasing & Local Media Resolution
// ============================================================================

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function humanPause(min = 200, max = 460) {
  // Soft bell-curve distribution (feels naturally human, never uniform robotic ticks)
  const bell = (Math.random() + Math.random()) / 2;
  const dur = Math.round(min + bell * Math.max(0, max - min));
  return sleep(dur);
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

function normalizeCaption(text) {
  return String(text || "").trim().toLowerCase().replace(/\s+/g, " ");
}

async function sha256Hex(str) {
  const buf = new TextEncoder().encode(String(str || ""));
  const hashBuf = await crypto.subtle.digest("SHA-256", buf);
  return Array.from(new Uint8Array(hashBuf))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

function newJobId(prefix = "ig") {
  return `${prefix}_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 6)}`;
}

function guessMimeType(filePath) {
  const ext = (String(filePath || "").split("?")[0].split(".").pop() || "").toLowerCase();
  const map = {
    jpg: "image/jpeg",
    jpeg: "image/jpeg",
    png: "image/png",
    webp: "image/webp",
    heic: "image/heic",
    heif: "image/heif",
    mp4: "video/mp4",
    mov: "video/quicktime",
    m4v: "video/mp4",
    webm: "video/webm"
  };
  return map[ext] || "application/octet-stream";
}

function isVideoPath(filePath) {
  return /^video\//.test(guessMimeType(filePath));
}

function isImagePath(filePath) {
  return /^image\//.test(guessMimeType(filePath));
}

async function waitForTabComplete(tabId, timeoutMs = 20000) {
  const end = Date.now() + timeoutMs;
  while (Date.now() < end) {
    const t = await chrome.tabs.get(tabId).catch(() => null);
    if (!t) return false;
    if (t.status === "complete") return true;
    await sleep(350);
  }
  return false;
}

async function ensureDebuggerAttached(tabId) {
  if (!chrome.debugger || typeof chrome.debugger.attach !== "function") return false;
  if (attachedDebuggerTabs.has(tabId)) return true;
  try {
    await chrome.debugger.attach({ tabId }, "1.3");
    attachedDebuggerTabs.add(tabId);
    return true;
  } catch (e) {
    if (/already attached/i.test(String(e && e.message))) {
      attachedDebuggerTabs.add(tabId);
      return true;
    }
    return false;
  }
}

async function releaseDebugger(tabId) {
  if (!attachedDebuggerTabs.has(tabId)) return;
  attachedDebuggerTabs.delete(tabId);
  try {
    await chrome.debugger.detach({ tabId });
  } catch (_) {}
}

async function autoDiscoverLatestMedia(preferVideo = false) {
  if (!chrome.antigem || typeof chrome.antigem.listFiles !== "function") return null;
  const searchDirs = [
    { path: "~/flow-media", recursive: false },
    { path: "~/ig-covers", recursive: false },
    { path: "~/.antigem/uploads", recursive: true },
    { path: "/sdcard/Download/AntiGem", recursive: false },
    { path: "/storage/emulated/0/Download/AntiGem", recursive: false },
    { path: "/sdcard/Download", recursive: false },
    { path: "/sdcard/Movies", recursive: false },
    { path: "/sdcard/DCIM/Camera", recursive: false },
    { path: "/sdcard/Pictures", recursive: false },
    { path: "~/Downloads", recursive: false },
    { path: "~/Pictures", recursive: false },
    { path: "~/Movies", recursive: false }
  ];
  const validExts = preferVideo
    ? new Set(["mp4", "mov", "m4v", "webm"])
    : new Set(["jpg", "jpeg", "png", "webp"]);
  let best = null;
  for (const dir of searchDirs) {
    try {
      const entries = await chrome.antigem.listFiles({ path: dir.path, recursive: dir.recursive, limit: 200 });
      if (!Array.isArray(entries)) continue;
      for (const e of entries) {
        if (!e || !e.isFile || e.isDirectory) continue;
        const ext = (String(e.name || e.path || "").split(".").pop() || "").toLowerCase();
        if (!validExts.has(ext)) continue;
        if (!best || (e.modified || 0) > (best.modified || 0)) best = e;
      }
    } catch (_) {}
  }
  return best ? best.path : null;
}

async function resolveLocalFile(rawPath, preferVideo = false) {
  let clean = String(rawPath || "").trim();
  if (!clean || /^(latest|auto|newest)$/i.test(clean)) {
    const autoPath = await autoDiscoverLatestMedia(preferVideo);
    if (!autoPath) {
      const err = new Error(`No recent local ${preferVideo ? "video" : "photo"} file was found automatically. Please provide the exact file path.`);
      err.code = "FILE_NOT_FOUND";
      throw err;
    }
    clean = autoPath;
  }
  if (/^file:\/\//i.test(clean)) clean = decodeURIComponent(clean.replace(/^file:\/\//i, ""));
  let statInfo = null;
  if (chrome.antigem && typeof chrome.antigem.stat === "function") {
    statInfo = await chrome.antigem.stat({ path: clean }).catch(() => null);
  }
  if (!statInfo || !statInfo.isFile) {
    const err = new Error(`File not found on disk: ${clean}`);
    err.code = "FILE_NOT_FOUND";
    throw err;
  }
  const absPath = statInfo.path || clean;
  const filename = absPath.split("/").pop() || "media";
  return {
    path: absPath,
    filename,
    mimeType: guessMimeType(absPath),
    size: statInfo.size || 0,
    modified: statInfo.modified || 0,
    fingerprint: `${absPath}|${statInfo.size || 0}|${statInfo.modified || 0}`
  };
}

// ============================================================================
// 2. Native Binary Media Inspector (Instagram Specs, Ratios, Watermark & Safe-Zone Check)
// ============================================================================

function decodeBase64Prefix(b64, maxBytes = 65536) {
  const sliceLen = Math.min(b64.length, Math.ceil((maxBytes * 4) / 3) * 4);
  const aligned = sliceLen - (sliceLen % 4);
  const bin = atob(b64.slice(0, aligned));
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}

function decodeBase64Suffix(b64, maxBytes = 131072) {
  const wantChars = Math.ceil((maxBytes * 4) / 3) * 4;
  if (b64.length <= wantChars) return decodeBase64Prefix(b64, maxBytes);
  const start = Math.floor((b64.length - wantChars) / 4) * 4;
  const bin = atob(b64.slice(start));
  const out = new Uint8Array(bin.length);
  for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
  return out;
}

function parseMp4Info(bytes) {
  if (!bytes || bytes.length < 32) return null;
  const u32 = (i) => ((bytes[i] << 24) | (bytes[i + 1] << 16) | (bytes[i + 2] << 8) | bytes[i + 3]) >>> 0;
  const str4 = (i) => String.fromCharCode(bytes[i], bytes[i + 1], bytes[i + 2], bytes[i + 3]);

  let width = null, height = null, codec = null, hasAudio = false;
  for (let i = 4; i + 8 < bytes.length; i++) {
    const tag = str4(i);
    if (tag === "tkhd") {
      const boxSize = u32(i - 4);
      if (boxSize < 80 || i - 4 + boxSize > bytes.length + 16) continue;
      const version = bytes[i + 4];
      const wOff = version === 1 ? i + 92 : i + 80;
      const hOff = version === 1 ? i + 96 : i + 84;
      const mOff = version === 1 ? i + 56 : i + 44;
      if (hOff + 4 <= bytes.length) {
        let w = (u32(wOff) >>> 16);
        let h = (u32(hOff) >>> 16);
        if (w >= 64 && w <= 8192 && h >= 64 && h <= 8192) {
          // Check 90/270 degree rotation matrix in tkhd (a=0, d=0, b/c non-zero)
          const a = u32(mOff) | 0;
          const b = u32(mOff + 4) | 0;
          const c = u32(mOff + 12) | 0;
          const d = u32(mOff + 16) | 0;
          if (a === 0 && d === 0 && b !== 0 && c !== 0) {
            const tmp = w; w = h; h = tmp;
          }
          width = w;
          height = h;
        }
      }
    } else if (tag === "soun") {
      hasAudio = true;
    } else if (!codec && (tag === "avc1" || tag === "avc3")) {
      codec = "h264";
    } else if (!codec && (tag === "hvc1" || tag === "hev1")) {
      codec = "hevc";
    } else if (!codec && tag === "vp09") {
      codec = "vp9";
    }
  }
  return (width && height) || codec || hasAudio ? { width, height, codec, hasAudio } : null;
}

function parseImageDimensions(bytes) {
  if (!bytes || bytes.length < 24) return null;
  // PNG: 89 50 4E 47 ... IHDR width(16..19), height(20..23)
  if (bytes[0] === 0x89 && bytes[1] === 0x50 && bytes[2] === 0x4e && bytes[3] === 0x47) {
    const w = (bytes[16] << 24) | (bytes[17] << 16) | (bytes[18] << 8) | bytes[19];
    const h = (bytes[20] << 24) | (bytes[21] << 16) | (bytes[22] << 8) | bytes[23];
    if (w > 0 && h > 0) return { width: w >>> 0, height: h >>> 0, codec: "PNG" };
  }
  // JPEG: FF D8 ... SOF0..SOF3
  if (bytes[0] === 0xff && bytes[1] === 0xd8) {
    let i = 2;
    while (i + 9 < bytes.length) {
      if (bytes[i] !== 0xff) { i++; continue; }
      const marker = bytes[i + 1];
      const len = (bytes[i + 2] << 8) | bytes[i + 3];
      if ([0xc0, 0xc1, 0xc2, 0xc3].includes(marker)) {
        const h = (bytes[i + 5] << 8) | bytes[i + 6];
        const w = (bytes[i + 7] << 8) | bytes[i + 8];
        if (w > 0 && h > 0) return { width: w, height: h, codec: "JPEG" };
      }
      if (len < 2) break;
      i += 2 + len;
    }
  }
  // WebP: RIFF....WEBP (VP8X extended, VP8 lossy, and VP8L lossless!)
  if (bytes[0] === 0x52 && bytes[1] === 0x49 && bytes[2] === 0x46 && bytes[3] === 0x46 && bytes[8] === 0x57 && bytes[9] === 0x45 && bytes[10] === 0x42 && bytes[11] === 0x50) {
    // VP8X (extended)
    if (bytes[12] === 0x56 && bytes[13] === 0x50 && bytes[14] === 0x38 && bytes[15] === 0x58 && bytes.length >= 30) {
      const w = 1 + (bytes[24] | (bytes[25] << 8) | (bytes[26] << 16));
      const h = 1 + (bytes[27] | (bytes[28] << 8) | (bytes[29] << 16));
      if (w > 0 && h > 0) return { width: w, height: h, codec: "WebP" };
    }
    // VP8  (lossy keyframe: sync bytes 9D 01 2A at offset 23..25, width at 26..27, height at 28..29)
    if (bytes[12] === 0x56 && bytes[13] === 0x50 && bytes[14] === 0x38 && bytes[15] === 0x20 && bytes.length >= 30) {
      if (bytes[23] === 0x9d && bytes[24] === 0x01 && bytes[25] === 0x2a) {
        const w = (bytes[26] | (bytes[27] << 8)) & 0x3fff;
        const h = (bytes[28] | (bytes[29] << 8)) & 0x3fff;
        if (w > 0 && h > 0) return { width: w, height: h, codec: "WebP" };
      }
    }
    // VP8L (lossless: signature 0x2f at byte 20, 14-bit width-1 & 14-bit height-1 packed in bytes 21..24)
    if (bytes[12] === 0x56 && bytes[13] === 0x50 && bytes[14] === 0x38 && bytes[15] === 0x4c && bytes.length >= 25 && bytes[20] === 0x2f) {
      const bits = bytes[21] | (bytes[22] << 8) | (bytes[23] << 16) | (bytes[24] << 24);
      const w = 1 + (bits & 0x3fff);
      const h = 1 + ((bits >>> 14) & 0x3fff);
      if (w > 0 && h > 0) return { width: w, height: h, codec: "WebP" };
    }
  }
  return null;
}

async function igInspectMedia(args = {}) {
  const rawPaths = Array.isArray(args.media_paths) && args.media_paths.length
    ? args.media_paths
    : (args.media_path ? [args.media_path] : args.video_path ? [args.video_path] : []);
  if (!rawPaths.length) {
    return {
      success: false,
      needs_user_input: true,
      action_required: "MEDIA_PATH_REQUIRED",
      user_message: "Please provide the local photo or video file path (or list of paths) to inspect."
    };
  }

  const items = [];
  for (const p of rawPaths) {
    const file = await resolveLocalFile(p, isVideoPath(p));
    const video = isVideoPath(file.path);
    let width = null, height = null, duration = null, codec = null, hasAudio = null;
    const warnings = [];

    if (!video && file.size <= 16 * 1024 * 1024 && chrome.antigem && chrome.antigem.readFile) {
      try {
        const b64 = await chrome.antigem.readFile({ path: file.path, encoding: "base64" });
        const dims = parseImageDimensions(decodeBase64Prefix(typeof b64 === "string" ? b64 : b64.data || "", 65536));
        if (dims) { width = dims.width; height = dims.height; codec = dims.codec; }
      } catch (_) {}
    }
    if (video && chrome.antigem && typeof chrome.antigem.mediaInfo === "function") {
      try {
        const mi = await chrome.antigem.mediaInfo({ path: file.path });
        if (mi && Number.isFinite(Number(mi.duration))) duration = Number(Number(mi.duration).toFixed(2));
        if (mi && Number(mi.width) > 0 && Number(mi.height) > 0) {
          width = Number(mi.width);
          height = Number(mi.height);
        }
      } catch (_) {}
    }
    if (video && (!width || !height) && file.size <= 18 * 1024 * 1024 && chrome.antigem && chrome.antigem.readFile) {
      try {
        const raw = await chrome.antigem.readFile({ path: file.path, encoding: "base64" });
        const b64 = typeof raw === "string" ? raw : (raw && raw.data) || "";
        const headInfo = parseMp4Info(decodeBase64Prefix(b64, 131072));
        const tailInfo = (!headInfo || !headInfo.width) ? parseMp4Info(decodeBase64Suffix(b64, 131072)) : null;
        const mp4 = (headInfo && headInfo.width) ? headInfo : (tailInfo || headInfo);
        if (mp4) {
          if (mp4.width && mp4.height) { width = mp4.width; height = mp4.height; }
          if (mp4.codec) codec = mp4.codec;
          hasAudio = Boolean(mp4.hasAudio);
        }
      } catch (_) {}
    }

    const ratio = width && height ? width / height : null;
    let aspectLabel = "unknown";
    if (ratio) {
      if (Math.abs(ratio - 9 / 16) < 0.08) aspectLabel = "9:16";
      else if (Math.abs(ratio - 4 / 5) < 0.07) aspectLabel = "4:5";
      else if (Math.abs(ratio - 3 / 4) < 0.07) aspectLabel = "3:4";
      else if (Math.abs(ratio - 1.0) < 0.06) aspectLabel = "1:1";
      else if (Math.abs(ratio - 16 / 9) < 0.1) aspectLabel = "16:9";
      else if (Math.abs(ratio - 1.91) < 0.12) aspectLabel = "1.91:1";
      else aspectLabel = `${ratio.toFixed(2)}:1`;
    }

    if (!video && file.size > 8 * 1024 * 1024) {
      warnings.push(`Image is ${(file.size / 1048576).toFixed(1)} MB (>8 MB Instagram Graph API optimal limit; keep under 8 MB for fastest upload).`);
    }
    if (!video && ratio && (ratio < 0.72 || ratio > 1.95)) {
      warnings.push(`Aspect ratio ${aspectLabel} falls outside Instagram Feed's native 4:5 (0.8) to 1.91:1 range — Instagram may crop edges unless posted as a Story or Reel Cover.`);
    }
    if (video && duration != null && duration < 3) {
      warnings.push("Video is under 3 seconds — Instagram Reels require at least 3 seconds.");
    }
    if (video && duration != null && duration > 180) {
      warnings.push(`Video is ${Math.round(duration)}s (>180s). Trim to 15-90s for maximum Instagram Reels completion rate.`);
    }
    if (video && hasAudio === false) {
      warnings.push("No audio track detected — Reels with clear voiceover/audio retain viewers significantly better.");
    }
    if (video && ratio && ratio > 1.15) {
      warnings.push(`Video is horizontal (${aspectLabel}): Instagram Reels perform dramatically better in full-screen vertical 9:16 (1080x1920).`);
    }
    if (/(?:^|[^a-z0-9])(tiktok|snaptik|ssstik|savetik|musically|capcut_wm|reelsave)(?:$|[^a-z0-9])/i.test(file.filename)) {
      warnings.push("Filename suggests a third-party watermarked clip! Instagram actively demotes watermarked videos — use a clean original export.");
    }

    items.push({
      path: file.path,
      filename: file.filename,
      type: video ? "video" : "image",
      mime_type: file.mimeType,
      size_mb: Number((file.size / 1048576).toFixed(2)),
      width,
      height,
      resolution: width && height ? `${width}x${height}` : null,
      aspect_ratio: aspectLabel,
      codec,
      has_audio: hasAudio,
      duration_seconds: duration,
      recommended_ig_format: video ? "reel" : (rawPaths.length > 1 ? "carousel" : (aspectLabel === "9:16" ? "story_or_reel_cover" : "photo")),
      warnings
    });
  }

  // Carousel aspect consistency warning
  const carouselWarnings = [];
  if (items.length > 1) {
    const ratios = [...new Set(items.map((x) => x.aspect_ratio).filter((r) => r !== "unknown"))];
    if (ratios.length > 1) {
      carouselWarnings.push(`Carousel contains mixed aspect ratios (${ratios.join(", ")}). Instagram forces all carousel slides to match Slide 1's aspect ratio (${items[0].aspect_ratio}).`);
    }
    if (items.length > 10) {
      carouselWarnings.push(`Too many slides (${items.length}): Instagram Web supports up to 10 items per Carousel.`);
    }
  }

  return {
    success: true,
    count: items.length,
    recommended_post_type: items.length > 1 ? "carousel" : (items[0].type === "video" ? "reel" : "photo"),
    items,
    carousel_warnings: carouselWarnings,
    grid_safe_zone_reminder: "Keep Reel Cover text & faces inside the center 4:5 / 1:1 band so nothing crops on your Instagram Profile Grid."
  };
}

// ============================================================================
// 3. Ironclad Instagram Account Safety Governor (Anti-Ban, Warm-Up, Jitter, Dedupe)
// ============================================================================

const IG_SAFETY_HARD = {
  max_feed_posts_per_day: 5,
  max_reels_per_day: 4,
  max_stories_per_day: 10,
  max_total_publishes_per_day: 10,
  min_gap_minutes: 60,         // Scheduled gap floor (never lower!)
  manual_burst_gap_minutes: 15,// Hard floor between manual publishes
  story_gap_minutes: 20,
  jitter_minutes: 25,
  max_comment_replies_per_hour: 20,
  min_comment_gap_seconds: 45,
  max_horizon_days: 29
};

const IG_SAFETY_DEFAULTS = {
  max_feed_posts_per_day: 2,
  max_reels_per_day: 2,
  max_stories_per_day: 4,
  max_total_publishes_per_day: 4,
  min_gap_minutes: 120,
  story_gap_minutes: 45,
  active_start: "08:00",
  active_end: "22:00",
  jitter_minutes: 12,
  catchup_grace_minutes: 45,
  max_horizon_days: 29,
  warmup: true,
  ramp_start: null,
  ramp_from: null,
  block_banned_hashtags: true,
  block_engagement_bait: true
};

const IG_WARMUP_STEPS = [2, 3, 4, 5]; // Week 1..4 gradual daily cap ramp

function hhmmToMin(s, fallback) {
  const m = /^(\d{1,2}):(\d{2})$/.exec(String(s || "").trim());
  if (!m) return fallback;
  const h = +m[1], mm = +m[2];
  return h >= 0 && h <= 23 && mm >= 0 && mm <= 59 ? h * 60 + mm : fallback;
}
function minToHHMM(m) {
  const c = Math.max(0, Math.min(23 * 60 + 59, Math.round(m)));
  return `${String(Math.floor(c / 60)).padStart(2, "0")}:${String(c % 60).padStart(2, "0")}`;
}
function localDayKey(ms) {
  const d = new Date(ms);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
}
function minuteOfDay(ms) {
  const d = new Date(ms);
  return d.getHours() * 60 + d.getMinutes();
}

function clampSafety(s = {}) {
  const out = { ...IG_SAFETY_DEFAULTS, ...s };
  const num = (k, lo, hi) => {
    const v = Number(out[k]);
    out[k] = Number.isFinite(v) ? Math.min(hi, Math.max(lo, Math.round(v))) : IG_SAFETY_DEFAULTS[k];
  };
  num("max_feed_posts_per_day", 1, IG_SAFETY_HARD.max_feed_posts_per_day);
  num("max_reels_per_day", 0, IG_SAFETY_HARD.max_reels_per_day);
  num("max_stories_per_day", 0, IG_SAFETY_HARD.max_stories_per_day);
  num("max_total_publishes_per_day", 1, IG_SAFETY_HARD.max_total_publishes_per_day);
  num("min_gap_minutes", IG_SAFETY_HARD.min_gap_minutes, 24 * 60);
  num("story_gap_minutes", IG_SAFETY_HARD.story_gap_minutes, 24 * 60);
  num("jitter_minutes", 0, IG_SAFETY_HARD.jitter_minutes);
  num("catchup_grace_minutes", 15, 6 * 60);
  num("max_horizon_days", 1, IG_SAFETY_HARD.max_horizon_days);

  const a = hhmmToMin(out.active_start, 480);
  const b = hhmmToMin(out.active_end, 1320);
  if (b - a < 4 * 60) {
    out.active_start = IG_SAFETY_DEFAULTS.active_start;
    out.active_end = IG_SAFETY_DEFAULTS.active_end;
  } else {
    out.active_start = minToHHMM(a);
    out.active_end = minToHHMM(b);
  }
  out.warmup = out.warmup !== false;
  out.block_banned_hashtags = out.block_banned_hashtags !== false;
  out.block_engagement_bait = out.block_engagement_bait !== false;
  out.ramp_start = Number.isFinite(Number(s.ramp_start)) && s.ramp_start ? Number(s.ramp_start) : null;
  out.ramp_from = Number.isFinite(Number(s.ramp_from)) && s.ramp_from ? Number(s.ramp_from) : null;
  return out;
}

async function getSafety() {
  const st = await getStorage(["ig_safety_settings"]);
  return clampSafety(st.ig_safety_settings || {});
}

async function saveSafetyPatch(patch = {}) {
  const prev = await getSafety();
  const next = { ...prev, ...patch };
  if (Number(next.max_total_publishes_per_day) > Math.max(IG_WARMUP_STEPS[0], prev.max_total_publishes_per_day)) {
    next.ramp_from = dailyTotalCapFor(Date.now(), prev);
    next.ramp_start = Date.now();
  }
  const clamped = clampSafety(next);
  await setStorage({ ig_safety_settings: clamped });
  return clamped;
}

function dailyTotalCapFor(ms, s) {
  if (!s.warmup || s.max_total_publishes_per_day <= IG_WARMUP_STEPS[0]) return s.max_total_publishes_per_day;
  const start = s.ramp_start || Date.now();
  const week = Math.max(0, Math.floor((ms - start) / (7 * 86400000)));
  const stepCap = IG_WARMUP_STEPS[Math.min(week, IG_WARMUP_STEPS.length - 1)];
  const floor = s.ramp_from ? Math.max(stepCap, s.ramp_from) : stepCap;
  return Math.min(s.max_total_publishes_per_day, floor);
}

async function getPublishLog() {
  const st = await getStorage(["ig_publish_log"]);
  const cutoff = Date.now() - 30 * 86400000;
  return (Array.isArray(st.ig_publish_log) ? st.ig_publish_log : []).filter((e) => e && e.at >= cutoff);
}

async function recordPublishLog(kind, at = Date.now()) {
  const log = await getPublishLog();
  log.push({ at, kind });
  await setStorage({ ig_publish_log: log.slice(-600) });
}

async function recordPostHistory(entry) {
  const st = await getStorage(["ig_posts_history"]);
  const list = Array.isArray(st.ig_posts_history) ? st.ig_posts_history : [];
  list.unshift({ ...entry, timestamp: Date.now(), created_at_iso: new Date().toISOString() });
  await setStorage({ ig_posts_history: list.slice(0, 200) });
}

async function computeMediaHashes(paths = [], preferVideo = false) {
  const hashes = [];
  for (const p of paths) {
    const r = await resolveLocalFile(p, preferVideo);
    let h = null;
    try {
      if (r.size <= 18 * 1024 * 1024 && chrome.antigem && chrome.antigem.readFile) {
        const b64 = await chrome.antigem.readFile({ path: r.path, encoding: "base64" });
        h = "c:" + (await sha256Hex(typeof b64 === "string" ? b64 : b64.data || ""));
      }
    } catch (_) {}
    hashes.push(h || "f:" + (await sha256Hex(r.fingerprint || r.path)));
  }
  return hashes;
}

async function computeCaptionHash(caption) {
  const c = normalizeCaption(caption);
  return c.length > 20 ? sha256Hex(c) : null;
}

async function checkDuplicate(caption, mediaPaths, preferVideo = false) {
  const st = await getStorage(["ig_dedupe_ledger", "ig_scheduled_jobs"]);
  const cutoff = Date.now() - 30 * 86400000;
  const ledger = (Array.isArray(st.ig_dedupe_ledger) ? st.ig_dedupe_ledger : []).filter((e) => e && e.at >= cutoff);
  const jobs = Array.isArray(st.ig_scheduled_jobs) ? st.ig_scheduled_jobs : [];

  const knownCaps = new Set(ledger.filter((e) => e.type === "caption").map((e) => e.hash));
  const knownMedia = new Set(ledger.filter((e) => e.type === "media").map((e) => e.hash));
  for (const j of jobs) {
    if (["queued", "running", "scheduled_on_meta", "completed"].includes(j.status)) {
      if (j.caption_hash) knownCaps.add(j.caption_hash);
      for (const h of j.media_hashes || []) knownMedia.add(h);
    }
  }

  const capHash = await computeCaptionHash(caption);
  const mHashes = await computeMediaHashes(mediaPaths || [], preferVideo);

  if (mHashes.some((h) => knownMedia.has(h))) {
    return { duplicate: true, reason: "This exact photo or video was already posted or queued in the last 30 days. Reposting identical files triggers Meta spam/originality demotion.", media_hashes: mHashes, caption_hash: capHash };
  }
  if (capHash && knownCaps.has(capHash)) {
    return { duplicate: true, reason: "This exact caption was already published or queued recently. Vary your hook and caption to stay 100% organic and Meta-safe.", media_hashes: mHashes, caption_hash: capHash };
  }
  return { duplicate: false, media_hashes: mHashes, caption_hash: capHash };
}

async function recordDedupe(caption, mediaHashes = [], postId = "") {
  const st = await getStorage(["ig_dedupe_ledger"]);
  const cutoff = Date.now() - 30 * 86400000;
  const ledger = (Array.isArray(st.ig_dedupe_ledger) ? st.ig_dedupe_ledger : []).filter((e) => e && e.at >= cutoff);
  const capHash = await computeCaptionHash(caption);
  if (capHash) ledger.push({ type: "caption", hash: capHash, post_id: postId, at: Date.now() });
  for (const h of mediaHashes) ledger.push({ type: "media", hash: h, post_id: postId, at: Date.now() });
  await setStorage({ ig_dedupe_ledger: ledger.slice(-1000) });
}

async function pauseQueue(reason, untilMs = null, kind = "manual") {
  await setStorage({ ig_queue_paused: { reason, at: Date.now(), until: untilMs, kind } });
}

async function triggerRestrictionCircuitBreaker(reason) {
  await pauseQueue(
    `${reason}. Automation stopped immediately to protect your Instagram account. Open Instagram -> Settings -> Account Status to review, wait 24-48 hours, then resume cleanly with ig_manage_queue { action: "resume" }.`,
    null,
    "restriction"
  );
  return {
    success: false,
    safety_block: true,
    stop_loop: true,
    needs_user_input: true,
    action_required: "META_ACCOUNT_RESTRICTION_DETECTED",
    user_message: `Safety Shield activated: ${reason}. All Instagram publishing & scheduling has been paused immediately to protect your account. Please check Instagram Account Status manually, wait 24-48 hours, and resume only when clear.`
  };
}

async function manualPublishGuard(kind, fromScheduler = false) {
  const st = await getStorage(["ig_queue_paused"]);
  if (st.ig_queue_paused && st.ig_queue_paused.kind === "restriction") {
    return {
      success: false,
      safety_block: true,
      stop_loop: true,
      needs_user_input: true,
      action_required: "QUEUE_PAUSED_FOR_SAFETY",
      user_message: `Instagram publishing is currently paused for account safety: ${st.ig_queue_paused.reason}`
    };
  }
  if (fromScheduler) return null;

  const s = await getSafety();
  const log = await getPublishLog();
  const today = localDayKey(Date.now());
  const todays = log.filter((e) => localDayKey(e.at) === today);

  if (kind === "story") {
    if (todays.filter((e) => e.kind === "story").length >= s.max_stories_per_day) {
      return {
        success: false,
        safety_block: true,
        needs_user_input: true,
        action_required: "DAILY_QUOTA_REACHED",
        user_message: `Instagram Safety Limit: ${s.max_stories_per_day} Stories already published today. Schedule the next Story for tomorrow using ig_schedule.`
      };
    }
    return null;
  }

  const todayNonStory = todays.filter((e) => e.kind !== "story");
  const todayCap = dailyTotalCapFor(Date.now(), s);
  if (todayNonStory.length >= todayCap) {
    return {
      success: false,
      safety_block: true,
      needs_user_input: true,
      action_required: "DAILY_QUOTA_REACHED",
      user_message: `Instagram Safety Limit: ${todayNonStory.length}/${todayCap} Feed/Reel posts already published today. Pushing more posts in one day risks Instagram spam suppression — schedule the rest for tomorrow with ig_schedule.`
    };
  }
  if (kind === "reel" && todays.filter((e) => e.kind === "reel").length >= s.max_reels_per_day) {
    return {
      success: false,
      safety_block: true,
      needs_user_input: true,
      action_required: "DAILY_QUOTA_REACHED",
      user_message: `Instagram Safety Limit: ${s.max_reels_per_day} Reels already published today. Schedule the next Reel for tomorrow.`
    };
  }
  const lastPost = log.filter((e) => e.kind !== "story").map((e) => e.at).sort((a, b) => b - a)[0];
  if (lastPost && Date.now() - lastPost < IG_SAFETY_HARD.manual_burst_gap_minutes * 60000) {
    const minsAgo = Math.max(1, Math.round((Date.now() - lastPost) / 60000));
    const waitLeft = IG_SAFETY_HARD.manual_burst_gap_minutes - minsAgo;
    return {
      success: false,
      safety_block: true,
      needs_user_input: true,
      action_required: "COOLDOWN_ACTIVE",
      user_message: `Anti-Burst Protection: your last Instagram post went live ${minsAgo} min ago. Wait ${waitLeft} more min (or schedule it cleanly with ig_schedule) so Meta never flags burst posting.`
    };
  }
  return null;
}

async function commentRateGuard(replyText) {
  const st = await getStorage(["ig_comment_log", "ig_queue_paused"]);
  if (st.ig_queue_paused && st.ig_queue_paused.kind === "restriction") {
    return { blocked: true, reason: `Account safety pause active: ${st.ig_queue_paused.reason}` };
  }
  const now = Date.now();
  const log = (Array.isArray(st.ig_comment_log) ? st.ig_comment_log : []).filter((e) => now - e.at < 3600000);
  if (log.length >= IG_SAFETY_HARD.max_comment_replies_per_hour) {
    return { blocked: true, reason: `Comment Safety Limit (${IG_SAFETY_HARD.max_comment_replies_per_hour}/hour) reached. Wait before replying to more comments to avoid Meta's "Try Again Later" block.` };
  }
  const last = log[log.length - 1];
  if (last && now - last.at < IG_SAFETY_HARD.min_comment_gap_seconds * 1000) {
    const waitS = Math.ceil((IG_SAFETY_HARD.min_comment_gap_seconds * 1000 - (now - last.at)) / 1000);
    return { blocked: true, reason: `Human-pacing cooldown: wait ${waitS}s before sending the next comment reply.` };
  }
  const norm = normalizeCaption(replyText);
  if (norm.length > 10 && log.filter((e) => e.norm === norm).length >= 2) {
    return { blocked: true, reason: "Identical comment reply already sent twice this hour. Vary your reply text so Instagram never flags repetitive commenting." };
  }
  return { blocked: false, log };
}

async function recordCommentLog(replyText) {
  const st = await getStorage(["ig_comment_log"]);
  const now = Date.now();
  const log = (Array.isArray(st.ig_comment_log) ? st.ig_comment_log : []).filter((e) => now - e.at < 3600000);
  log.push({ at: now, norm: normalizeCaption(replyText) });
  await setStorage({ ig_comment_log: log.slice(-100) });
}

// ============================================================================
// 4. Caption Assembly, Compliance Pre-Check & 1-Round User Approval Preflight
// ============================================================================

function assembleInstagramCaption(args = {}, safety = IG_SAFETY_DEFAULTS) {
  const rawCap = String(args.caption || "").replace(/\r\n/g, "\n").trim();
  const hook = String(args.title || args.hook || "").trim();
  const rawTags = Array.isArray(args.hashtags) ? args.hashtags : [];

  const tagClean = self.InstagramSeoStudio.sanitizeHashtags(rawTags, { max: 5 });
  let finalCap = rawCap;
  if (hook && !finalCap.toLowerCase().startsWith(hook.toLowerCase().slice(0, 24))) {
    finalCap = finalCap ? `${hook}\n\n${finalCap}` : hook;
  }

  // Strip any banned hashtags embedded directly inside rawCap when safety protection is ON
  const strippedInline = [];
  if (safety.block_banned_hashtags) {
    finalCap = finalCap.replace(/#[\w\u0900-\u097F]+/g, (tag) => {
      if (self.InstagramSeoStudio.isBannedHashtag(tag)) {
        strippedInline.push(tag);
        return "";
      }
      return tag;
    }).replace(/[ \t]{2,}/g, " ").trim();
  }

  const missingTags = tagClean.hashtags.filter((t) => !finalCap.toLowerCase().includes(t.toLowerCase()));
  if (missingTags.length) {
    finalCap = `${finalCap}\n\n${missingTags.join(" ")}`.trim();
  }

  return {
    caption: finalCap.slice(0, 2200),
    hashtags: tagClean.hashtags,
    removed_banned_hashtags: [...tagClean.removed_banned.map((x) => x.tag), ...strippedInline]
  };
}

function igPreflight({ toolName, items, timingGiven, multi, safety }) {
  const ask = [];
  if (!timingGiven) {
    ask.push({
      id: "timing",
      question: "When should this go live on Instagram?",
      options: multi
        ? ["Publish now (human-spaced)", "Exact date & time per post", "Start time + safe gap between posts"]
        : ["Publish now", "Schedule exact date & time"]
    });
  }

  const reels = items.filter((it) => toolName === "ig_publish_reel" || /^(reel|video)$/i.test(it.post_type || "") || (it.media_paths || []).some((p) => isVideoPath(p)));
  const needCoverChoice = reels.filter((it) => !it.cover_path && !it.thumbnail_path && !it.cover_choice && !it.thumbnail_choice);
  if (needCoverChoice.length) {
    ask.push({
      id: "cover",
      question: needCoverChoice.length > 1 ? `Custom 9:16 Profile-Grid-Safe Cover for the ${needCoverChoice.length} Reels?` : "Custom 9:16 Profile-Grid-Safe Cover for this Reel?",
      options: ["Generate with Google Flow (DeepX)", "I'll provide the cover image", "Use Instagram auto frame"]
    });
  }

  const todo = [];
  for (const it of reels) {
    const choice = it.cover_choice || it.thumbnail_choice;
    if (!it.cover_path && !it.thumbnail_path) {
      if (choice === "flow") {
        todo.push("Generate a grid-safe 9:16 Reel Cover now using deepx_ig_generate_cover, poll deepx_job_status, then pass files[0].path as cover_path.");
      } else if (choice === "manual") {
        ask.push({ id: "cover_file", question: "Share or attach the custom Reel cover image path.", options: [] });
      }
    }
  }

  // Exact caption & Alt Text approval preview
  const unapproved = items.some((it) => !it.caption_approved && it.post_type !== "story" && toolName !== "ig_publish_story");
  if (unapproved) {
    const previews = items.map((it, i) => {
      const assembled = assembleInstagramCaption(it, safety);
      const alt = it.alt_text ? `\n[Alt Text SEO]: ${it.alt_text}` : "";
      return `${items.length > 1 ? `Post ${i + 1}:\n` : ""}${assembled.caption || "(no caption)"}${alt}`;
    });
    ask.push({
      id: "caption",
      question: items.length > 1 ? `Approve these ${items.length} Instagram captions?` : "Approve this Instagram caption & SEO?",
      show_user: previews.join("\n\n———\n\n"),
      options: ["Yes, publish with this", "Edit it (I'll tell you changes)", "Write a fresh caption", "Post without caption"]
    });
  }

  if (!ask.length && !todo.length) return null;
  return {
    success: false,
    needs_user_input: ask.length > 0,
    action_required: "PREFLIGHT_APPROVAL_REQUIRED",
    ask_user: ask,
    todo_before_upload: [...new Set(todo)],
    user_message: ask.length
      ? "Please confirm timing, cover/thumbnail choice, and caption approval before I upload to your Instagram account."
      : todo[0],
    agent_instruction: ask.length
      ? "Ask ALL items in ask_user together in ONE ask_question call. Display the exact show_user caption preview so the user sees every word before posting. Then re-call with publish_now / schedule_time_iso, cover_path or cover_choice:'none', and caption_approved:true."
      : "Complete todo_before_upload first, then call the publish tool again."
  };
}

// ============================================================================
// 5. Official Instagram Graph API Optional Bridge (100% Official Meta Publishing API)
// ============================================================================

const GRAPH_API_BASE = "https://graph.facebook.com/v21.0";

async function igGraphCall(method, path, token, params = {}) {
  const url = new URL(`${GRAPH_API_BASE}/${String(path).replace(/^\/+/, "")}`);
  const init = { method };
  if (method === "GET" || method === "DELETE") {
    for (const [k, v] of Object.entries(params)) if (v != null) url.searchParams.set(k, String(v));
    url.searchParams.set("access_token", token);
  } else {
    const body = new URLSearchParams();
    for (const [k, v] of Object.entries(params)) if (v != null) body.set(k, typeof v === "object" ? JSON.stringify(v) : String(v));
    body.set("access_token", token);
    init.body = body;
  }
  const ac = new AbortController();
  const timer = setTimeout(() => ac.abort(), 90000);
  try {
    const r = await fetch(url.toString(), { ...init, signal: ac.signal });
    const data = await r.json().catch(() => ({}));
    if (!r.ok || data.error) {
      const err = new Error((data.error && data.error.message) || `Instagram Graph API HTTP ${r.status}`);
      err.graph = data.error || { code: r.status };
      throw err;
    }
    return data;
  } finally {
    clearTimeout(timer);
  }
}

const IG_GRAPH_SETUP_GUIDE = [
  "Optional Official Instagram Graph API Setup (Professional Creator/Business accounts linked to a Facebook Page):",
  "1. Open developers.facebook.com -> My Apps -> Create App -> Business.",
  "2. Tools -> Graph API Explorer -> select permissions: instagram_basic, instagram_content_publish, instagram_manage_comments, instagram_manage_insights, pages_show_list, pages_read_engagement.",
  "3. Save {\"user_access_token\":\"...\",\"app_id\":\"...\",\"app_secret\":\"...\"} into ~/ig-meta-credentials.json and pass { credentials_file: '~/ig-meta-credentials.json' } to ig_meta_connect.",
  "4. Credentials file is automatically wiped after connecting — only scoped IG account token is stored locally."
].join("\n");

async function igMetaConnect(args = {}) {
  let creds = {};
  if (args.credentials_file && chrome.antigem && chrome.antigem.readFile) {
    const raw = String(await chrome.antigem.readFile({ path: args.credentials_file, encoding: "utf8" })).trim();
    try { creds = JSON.parse(raw); } catch (_) { creds = { user_access_token: raw }; }
  }
  let userToken = args.user_access_token || creds.user_access_token || creds.access_token || null;
  const appId = args.app_id || creds.app_id;
  const appSecret = args.app_secret || creds.app_secret;
  if (!userToken) {
    return { success: false, needs_user_input: true, action_required: "META_TOKEN_REQUIRED", user_message: "Provide user_access_token or credentials_file to connect the official Instagram Graph API.", setup: IG_GRAPH_SETUP_GUIDE };
  }

  let longLived = false;
  if (appId && appSecret) {
    const ex = await igGraphCall("GET", "oauth/access_token", userToken, {
      grant_type: "fb_exchange_token",
      client_id: appId,
      client_secret: appSecret,
      fb_exchange_token: userToken
    }).catch(() => null);
    if (ex && ex.access_token) { userToken = ex.access_token; longLived = true; }
  }

  const pagesRes = await igGraphCall("GET", "me/accounts", userToken, {
    fields: "id,name,access_token,instagram_business_account{id,username,name,followers_count,media_count}",
    limit: 50
  });
  const accounts = (pagesRes.data || [])
    .filter((p) => p.instagram_business_account && p.instagram_business_account.id)
    .map((p) => ({
      ig_user_id: p.instagram_business_account.id,
      username: p.instagram_business_account.username || null,
      name: p.instagram_business_account.name || p.name,
      followers_count: p.instagram_business_account.followers_count || null,
      media_count: p.instagram_business_account.media_count || null,
      page_id: p.id,
      page_name: p.name,
      token: p.access_token || userToken
    }));

  if (!accounts.length) {
    return {
      success: false,
      needs_user_input: true,
      action_required: "IG_BUSINESS_ACCOUNT_NOT_LINKED",
      user_message: "No Instagram Professional (Creator/Business) account linked to a Facebook Page was found on this token. Link your Instagram account to a Facebook Page first, or post directly via Instagram Web (no API needed!)."
    };
  }

  const def = accounts[0];
  await setStorage({ ig_meta_conn: { accounts, default_ig_user_id: def.ig_user_id, long_lived: longLived, connected_at: Date.now() } });
  let wiped = false;
  if (args.credentials_file && args.wipe_credentials_file !== false && chrome.antigem && chrome.antigem.writeFile) {
    try { await chrome.antigem.writeFile({ path: args.credentials_file, data: "" }); wiped = true; } catch (_) {}
  }

  return {
    success: true,
    connected: true,
    credentials_file_wiped: wiped,
    long_lived: longLived,
    accounts: accounts.map((a) => ({ ig_user_id: a.ig_user_id, username: a.username ? `@${a.username}` : null, name: a.name, page_name: a.page_name })),
    default_account: { ig_user_id: def.ig_user_id, username: def.username ? `@${def.username}` : null }
  };
}

async function igMetaStatus() {
  const st = await getStorage(["ig_meta_conn"]);
  const conn = st.ig_meta_conn;
  if (!conn || !Array.isArray(conn.accounts) || !conn.accounts.length) {
    return {
      success: true,
      connected: false,
      note: "Optional: posting & scheduling already work via Instagram Web and Meta Business Suite without Graph API setup.",
      setup: IG_GRAPH_SETUP_GUIDE
    };
  }
  return {
    success: true,
    connected: true,
    long_lived: Boolean(conn.long_lived),
    default_ig_user_id: conn.default_ig_user_id,
    accounts: conn.accounts.map((a) => ({ ig_user_id: a.ig_user_id, username: a.username ? `@${a.username}` : null, name: a.name, page_name: a.page_name }))
  };
}

async function igGraphPublish(kind, args = {}) {
  const st = await getStorage(["ig_meta_conn"]);
  const conn = st.ig_meta_conn;
  if (!conn || !conn.accounts || !conn.accounts.length) {
    throw new Error("Official Instagram Graph API is not connected. Call ig_meta_connect or use via:'auto' (Instagram Web / Meta Business Suite).");
  }
  const acct = conn.accounts.find((a) => a.ig_user_id === (args.ig_user_id || conn.default_ig_user_id)) || conn.accounts[0];
  const urls = Array.isArray(args.media_urls) ? args.media_urls.filter((u) => /^https?:\/\//i.test(String(u))) : [];
  if (!urls.length) {
    throw new Error("Official Instagram Graph API requires publicly accessible HTTPS media_urls (for local files, use default via:'auto' on Instagram Web / Meta Business Suite).");
  }
  const caption = String(args.final_caption || args.caption || "").trim();

  let containerId = null;
  if (kind === "carousel" && urls.length > 1) {
    const childIds = [];
    for (const u of urls.slice(0, 10)) {
      const isVid = /\.(mp4|mov)(\?|$)/i.test(u);
      const child = await igGraphCall("POST", `${acct.ig_user_id}/media`, acct.token, {
        is_carousel_item: "true",
        ...(isVid ? { media_type: "VIDEO", video_url: u } : { image_url: u })
      });
      childIds.push(child.id);
      await sleep(700);
    }
    const parent = await igGraphCall("POST", `${acct.ig_user_id}/media`, acct.token, {
      media_type: "CAROUSEL",
      children: childIds.join(","),
      caption
    });
    containerId = parent.id;
  } else if (kind === "reel") {
    const params = {
      media_type: "REELS",
      video_url: urls[0],
      caption,
      share_to_feed: args.share_to_feed === false ? "false" : "true"
    };
    if (args.cover_url && /^https?:\/\//i.test(args.cover_url)) params.cover_url = args.cover_url;
    if (args.thumb_offset != null) params.thumb_offset = String(args.thumb_offset);
    const c = await igGraphCall("POST", `${acct.ig_user_id}/media`, acct.token, params);
    containerId = c.id;
  } else if (kind === "story") {
    const isVid = /\.(mp4|mov)(\?|$)/i.test(urls[0]);
    const c = await igGraphCall("POST", `${acct.ig_user_id}/media`, acct.token, {
      media_type: "STORIES",
      ...(isVid ? { video_url: urls[0] } : { image_url: urls[0] })
    });
    containerId = c.id;
  } else {
    const params = { image_url: urls[0], caption };
    if (args.alt_text) params.alt_text = String(args.alt_text).slice(0, 100);
    const c = await igGraphCall("POST", `${acct.ig_user_id}/media`, acct.token, params);
    containerId = c.id;
  }

  // Wait for container processing FINISHED
  for (let i = 0; i < 40; i++) {
    const stRes = await igGraphCall("GET", containerId, acct.token, { fields: "status_code,status" });
    if (stRes.status_code === "FINISHED") break;
    if (stRes.status_code === "ERROR" || stRes.status_code === "EXPIRED") {
      throw new Error(`Meta Graph media container failed: ${stRes.status || stRes.status_code}`);
    }
    await sleep(3000);
  }

  const pub = await igGraphCall("POST", `${acct.ig_user_id}/media_publish`, acct.token, { creation_id: containerId });
  const info = await igGraphCall("GET", pub.id, acct.token, { fields: "id,permalink,timestamp" }).catch(() => ({ id: pub.id }));
  return {
    success: true,
    via: "official_instagram_graph_api",
    kind,
    status: "published",
    username: acct.username ? `@${acct.username}` : null,
    ig_media_id: pub.id,
    post_url: info.permalink || null,
    caption
  };
}

// ============================================================================
// 6. Unified Smart Publisher + Scheduler + Batch Runner
// ============================================================================

async function executeInstagramPublish(kind, args = {}) {
  const safety = await getSafety();

  // 1. Safety Governor Check
  if (!args.dry_run) {
    const blocked = await manualPublishGuard(kind, Boolean(args.from_scheduler));
    if (blocked) return blocked;
  }

  // 2. Assemble & Compliance-Audit Caption (zero engagement-bait, zero banned hashtags)
  const assembled = kind === "story"
    ? { caption: "", hashtags: [], removed_banned_hashtags: [] }
    : assembleInstagramCaption(args, safety);

  if (kind !== "story" && assembled.caption) {
    const audit = self.InstagramSeoStudio.auditInstagramCaption({
      caption: assembled.caption,
      alt_text: args.alt_text || (Array.isArray(args.alt_texts) ? args.alt_texts[0] : ""),
      format: kind,
      media_path: (args.media_paths || [])[0] || ""
    });
    if (safety.block_engagement_bait && audit.engagement_bait_detected.length) {
      return {
        success: false,
        safety_block: true,
        needs_user_input: true,
        action_required: "META_POLICY_CAPTION_BLOCKED",
        audit,
        user_message: `Blocked for Meta Policy safety: caption contains engagement-bait phrasing (${audit.engagement_bait_detected.join(", ")}). Please revise the CTA to a natural question or Save/Send prompt.`
      };
    }
  }

  // 3. Anti-Duplicate SHA-256 Check (30 days)
  const mediaPaths = args.media_paths || (args.video_path ? [args.video_path] : args.media_path ? [args.media_path] : []);
  let dedupeInfo = { duplicate: false, media_hashes: [], caption_hash: null };
  if (!args.dry_run && !args.allow_duplicate && mediaPaths.length) {
    dedupeInfo = await checkDuplicate(assembled.caption, mediaPaths, kind === "reel");
    if (dedupeInfo.duplicate) {
      return {
        success: false,
        duplicate_detected: true,
        needs_user_input: true,
        action_required: "DUPLICATE_POST_BLOCKED",
        user_message: dedupeInfo.reason
      };
    }
  }

  // 4. Route to the safest / best engine
  const via = String(args.via || "auto").toLowerCase();
  const when = args.schedule_ms || (args.schedule_time_iso ? Date.parse(args.schedule_time_iso) : null);
  const payload = {
    ...args,
    media_paths: mediaPaths,
    final_caption: assembled.caption,
    hashtags: assembled.hashtags
  };

  if (inFlightLock) {
    return {
      success: false,
      in_flight_busy: true,
      needs_user_input: false,
      error: `Another Instagram upload (${inFlightLock}) is currently running. Wait for it to finish.`
    };
  }

  inFlightLock = `${kind}_${Date.now()}`;
  try {
    let result = null;
    if (via === "graph_api" || (via === "auto" && Array.isArray(args.media_urls) && args.media_urls.length)) {
      result = await igGraphPublish(kind, payload);
    } else if (kind === "story") {
      // Stories: Meta Business Suite native IG Story composer is the only clean web publisher
      try {
        result = await self.InstagramBS.bsPublishInstagram("story", payload);
      } catch (e) {
        if (e.restriction) return await triggerRestrictionCircuitBreaker(e.restriction);
        if (e.code === "BS_LOGIN_REQUIRED" || e.code === "IG_NOT_LINKED_IN_BUSINESS_SUITE") {
          return {
            success: false,
            needs_user_input: true,
            action_required: e.code,
            user_message: "Instagram Stories from web require a Professional Instagram account linked to Meta Business Suite (business.facebook.com). Please sign in to Meta Business Suite with your linked IG account, or post Feed/Carousel/Reels directly on instagram.com."
          };
        }
        throw e;
      }
    } else if (via === "business_suite" || (via === "auto" && args.save_draft) || (via === "auto" && when && when >= Date.now() + 14 * 60000 && when <= Date.now() + 29 * 86400000)) {
      // Scheduled 15m-29d, save_draft, or explicit Business Suite -> Meta's own Planner / Draft composer!
      try {
        result = await self.InstagramBS.bsPublishInstagram(kind, payload);
      } catch (e) {
        if (e.restriction) return await triggerRestrictionCircuitBreaker(e.restriction);
        if (args.save_draft && (e.code === "BS_LOGIN_REQUIRED" || e.code === "IG_NOT_LINKED_IN_BUSINESS_SUITE")) {
          return {
            success: false,
            needs_user_input: true,
            action_required: e.code,
            user_message: "Saving Instagram drafts from web requires a Professional Instagram account signed into Meta Business Suite (business.facebook.com). Stopped safely without publishing live."
          };
        }
        if (via === "business_suite" || args.save_draft) throw e;
        // If Business Suite not connected for a scheduled post, caller (scheduleOne) falls back cleanly to local Safety Queue!
        e.bs_fallback_eligible = true;
        throw e;
      }
    } else {
      // Default immediate Photo / Carousel / Reel -> Direct Instagram Web (works for Personal, Creator & Business!)
      try {
        result = await self.InstagramWeb.igWebPublish(kind, payload);
      } catch (e) {
        if (e.restriction) return await triggerRestrictionCircuitBreaker(e.restriction);
        if (e.code === "USER_PAUSED_LOCK" || e.code === "USER_UNLOCKED_LOCK") {
          return { success: false, needs_user_input: true, action_required: e.code, user_message: e.message };
        }
        throw e;
      }
    }

    if (result && result.needs_user_input) {
      if (result.action_required === "LOGIN_REQUIRED") {
        await setStorage({
          ig_pending_task: { id: newJobId("pend"), kind, args: payload, saved_at: Date.now() }
        });
      }
      return result;
    }

    if (result && result.success && !result.dry_run) {
      await recordDedupe(assembled.caption, dedupeInfo.media_hashes || [], result.ig_media_id || newJobId("post"));
      await recordPostHistory({
        id: result.ig_media_id || newJobId("post"),
        kind,
        via: result.via,
        status: result.status,
        caption: assembled.caption,
        hashtags: assembled.hashtags,
        alt_text: args.alt_text || null,
        media_paths: mediaPaths,
        cover_path: args.cover_path || args.thumbnail_path || null,
        scheduled_for: result.scheduled_for || null,
        post_url: (result.proof && result.proof.latest_post_url) || result.post_url || null
      });
      if (result.status === "published") {
        await recordPublishLog(kind === "reel" ? "reel" : kind === "story" ? "story" : "feed");
      }
      if (assembled.removed_banned_hashtags.length) {
        result.sanitized_banned_hashtags = assembled.removed_banned_hashtags;
      }
    }
    return result;
  } finally {
    inFlightLock = null;
  }
}

// ============================================================================
// 7. Safe Scheduler, Bulk Planner, Queue Manager & 1-Minute Alarm Worker
// ============================================================================

function buildOccupancy(jobs, log, excludeId = null) {
  const occ = log.map((e) => ({ at: e.at, kind: e.kind || "feed" }));
  for (const j of jobs) {
    if (j && j.job_id !== excludeId && ["queued", "running", "scheduled_on_meta"].includes(j.status) && Number.isFinite(j.run_at_timestamp)) {
      occ.push({ at: j.run_at_timestamp * 1000, kind: j.kind || "feed" });
    }
  }
  return occ;
}

function slotProblem(ms, kind, occ, s) {
  const mod = minuteOfDay(ms);
  const a = hhmmToMin(s.active_start, 480);
  const b = hhmmToMin(s.active_end, 1320);
  if (mod < a || mod >= b) return `outside safe posting hours (${s.active_start}-${s.active_end})`;
  if (ms > Date.now() + s.max_horizon_days * 86400000) return `more than ${s.max_horizon_days} days ahead`;

  const day = localDayKey(ms);
  const sameDay = occ.filter((o) => localDayKey(o.at) === day);
  if (kind === "story") {
    if (sameDay.filter((o) => o.kind === "story").length >= s.max_stories_per_day) return `daily story limit (${s.max_stories_per_day}) reached`;
    if (occ.some((o) => o.kind === "story" && Math.abs(o.at - ms) < s.story_gap_minutes * 60000)) return `less than ${s.story_gap_minutes} min from another story`;
    return null;
  }
  const cap = dailyTotalCapFor(ms, s);
  if (sameDay.filter((o) => o.kind !== "story").length >= cap) return `daily safety cap (${cap}/day) reached`;
  if (kind === "reel" && sameDay.filter((o) => o.kind === "reel").length >= s.max_reels_per_day) return `daily reel limit (${s.max_reels_per_day}) reached`;
  if (kind !== "reel" && sameDay.filter((o) => o.kind !== "story" && o.kind !== "reel").length >= s.max_feed_posts_per_day) return `daily feed limit (${s.max_feed_posts_per_day}) reached`;
  if (occ.some((o) => o.kind !== "story" && Math.abs(o.at - ms) < s.min_gap_minutes * 60000)) return `less than ${s.min_gap_minutes} min from another post`;
  return null;
}

function nextSafeSlot(fromMs, kind, occ, s) {
  const start = new Date(fromMs);
  start.setHours(0, 0, 0, 0);
  const a = hhmmToMin(s.active_start, 480);
  const b = hhmmToMin(s.active_end, 1320);
  const preferred = [a + 60, Math.round((a + b) / 2), b - 120];

  for (let d = 0; d <= s.max_horizon_days + 1; d++) {
    const day = new Date(start);
    day.setDate(start.getDate() + d);
    const base = day.getTime();
    const cands = [];
    for (const pm of preferred) {
      const jitter = Math.round((Math.random() * 2 - 1) * s.jitter_minutes);
      cands.push(base + (pm + jitter) * 60000);
    }
    for (let m = a; m < b; m += 20) {
      const jitter = Math.round(Math.random() * Math.min(8, s.jitter_minutes));
      cands.push(base + (m + jitter) * 60000);
    }
    for (const c of cands) {
      const ms = Math.floor(c / 60000) * 60000;
      if (ms < fromMs) continue;
      if (!slotProblem(ms, kind, occ, s)) return ms;
    }
  }
  return null;
}

function pruneJobs(jobs) {
  const cutoff = Date.now() - 30 * 86400000;
  return jobs.filter((j) => ["queued", "running", "needs_review", "scheduled_on_meta"].includes(j.status) || (j.completed_at || j.created_at || 0) >= cutoff);
}

async function scheduleOne(args = {}) {
  const s = await getSafety();
  const st = await getStorage(["ig_scheduled_jobs", "ig_queue_paused"]);
  if (st.ig_queue_paused && st.ig_queue_paused.kind === "restriction") {
    return { success: false, safety_block: true, needs_user_input: true, action_required: "QUEUE_PAUSED_FOR_SAFETY", user_message: st.ig_queue_paused.reason };
  }
  const jobs = Array.isArray(st.ig_scheduled_jobs) ? st.ig_scheduled_jobs : [];
  const mediaPaths = args.media_paths || (args.video_path ? [args.video_path] : args.media_path ? [args.media_path] : []);
  if (!mediaPaths.length) {
    return { success: false, needs_user_input: true, action_required: "MEDIA_PATH_REQUIRED", user_message: "Please provide media_paths (or video_path / media_path) to schedule on Instagram." };
  }
  const kind = String(args.post_type || (mediaPaths.length > 1 ? "carousel" : isVideoPath(mediaPaths[0]) ? "reel" : "photo")).toLowerCase();
  const assembled = kind === "story" ? { caption: "", hashtags: [], removed_banned_hashtags: [] } : assembleInstagramCaption(args, s);

  // Enforce Meta engagement-bait policy firewall BEFORE queuing!
  if (kind !== "story" && assembled.caption) {
    const audit = self.InstagramSeoStudio.auditInstagramCaption({
      caption: assembled.caption,
      alt_text: args.alt_text || (Array.isArray(args.alt_texts) ? args.alt_texts[0] : ""),
      format: kind,
      media_path: mediaPaths[0] || ""
    });
    if (s.block_engagement_bait && audit.engagement_bait_detected.length) {
      return {
        success: false,
        safety_block: true,
        needs_user_input: true,
        action_required: "META_POLICY_CAPTION_BLOCKED",
        audit,
        user_message: `Blocked for Meta Policy safety: scheduled caption contains engagement-bait phrasing (${audit.engagement_bait_detected.join(", ")}). Please revise to a natural question or Save/Send prompt.`
      };
    }
  }

  const dup = await checkDuplicate(assembled.caption, mediaPaths, kind === "reel");
  if (dup.duplicate) {
    return { success: false, duplicate_detected: true, needs_user_input: true, action_required: "DUPLICATE_POST_BLOCKED", user_message: dup.reason };
  }

  const rawWhen = args.schedule_time_iso || args.run_at_iso || args.run_at_timestamp;
  const asked = rawWhen == null ? null : typeof rawWhen === "number" ? (rawWhen > 1e12 ? rawWhen : rawWhen * 1000) : Date.parse(String(rawWhen));
  if (asked != null && Number.isNaN(asked)) {
    return { success: false, needs_user_input: true, action_required: "INVALID_SCHEDULE_TIME", user_message: "Please provide a valid ISO schedule_time_iso (e.g. 2026-12-20T19:00:00+05:45)." };
  }

  const occ = buildOccupancy(jobs, await getPublishLog());
  const from = Math.max(asked || 0, Date.now() + 15 * 60000);
  const prob = asked ? slotProblem(from, kind, occ, s) : "auto_next_safe_slot";
  const slot = prob ? nextSafeSlot(from, kind, occ, s) : from;
  if (!slot) {
    return { success: false, error: `No safe schedule slot available within the next ${s.max_horizon_days} days.` };
  }

  // Try Meta Business Suite native Planner first when user hasn't forced local device queue!
  if (args.delivery !== "device" && slot >= Date.now() + 15 * 60000 && slot <= Date.now() + 29 * 86400000) {
    const bsState = await self.InstagramBS.bsStatus({ openIfMissing: false }).catch(() => null);
    if (bsState && bsState.logged_in && bsState.instagram_connected) {
      try {
        const bsRes = await executeInstagramPublish(kind, { ...args, media_paths: mediaPaths, schedule_ms: slot, via: "business_suite" });
        if (bsRes && bsRes.success) {
          const job = {
            job_id: newJobId("sched"),
            kind,
            caption: assembled.caption,
            hashtags: assembled.hashtags,
            media_paths: mediaPaths,
            cover_path: args.cover_path || args.thumbnail_path || null,
            alt_text: args.alt_text || null,
            run_at_timestamp: Math.floor(slot / 1000),
            status: "scheduled_on_meta",
            delivery: "meta_business_suite",
            caption_hash: dup.caption_hash,
            media_hashes: dup.media_hashes,
            created_at: Date.now()
          };
          jobs.push(job);
          await setStorage({ ig_scheduled_jobs: pruneJobs(jobs) });
          return {
            ...bsRes,
            job_id: job.job_id,
            delivery: "meta_business_suite",
            run_at_local: new Date(slot).toLocaleString(),
            adjusted_for_safety: Boolean(asked && Math.abs(slot - asked) > 60000),
            adjustment_reason: asked && prob ? prob : undefined
          };
        }
      } catch (_) {}
    }
  }

  // Fallback: Local Safety Governor Queue (publishes gently via Instagram Web while AntiGem is open)
  const job = {
    job_id: newJobId("sched"),
    kind,
    caption: assembled.caption,
    hashtags: assembled.hashtags,
    media_paths: mediaPaths,
    cover_path: args.cover_path || args.thumbnail_path || null,
    alt_text: args.alt_text || null,
    alt_texts: args.alt_texts || null,
    location: args.location || null,
    aspect_crop: args.aspect_crop || "original",
    run_at_timestamp: Math.floor(slot / 1000),
    status: "queued",
    delivery: "device_instagram_web",
    attempts: 0,
    caption_hash: dup.caption_hash,
    media_hashes: dup.media_hashes,
    created_at: Date.now()
  };
  jobs.push(job);
  await setStorage({ ig_scheduled_jobs: pruneJobs(jobs) });

  return {
    success: true,
    status: "scheduled",
    job_id: job.job_id,
    kind,
    delivery: job.delivery,
    run_at_iso: new Date(slot).toISOString(),
    run_at_local: new Date(slot).toLocaleString(),
    adjusted_for_safety: Boolean(asked && Math.abs(slot - asked) > 60000),
    adjustment_reason: asked && prob ? prob : undefined,
    message: `Scheduled Instagram ${kind} for ${new Date(slot).toLocaleString()}${asked && prob ? ` (spaced safely: ${prob})` : ""}. Tip: Sign in to Meta Business Suite with a linked Professional IG account to offload future schedules to Meta's own Planner!`
  };
}

async function scheduleBulk(args = {}) {
  const items = Array.isArray(args.items) ? args.items : [];
  if (!items.length) {
    return { success: false, needs_user_input: true, action_required: "BATCH_ITEMS_REQUIRED", user_message: "Provide an items[] array of Instagram posts/Reels to schedule." };
  }
  const scheduled = [];
  const rejected = [];
  for (let i = 0; i < items.length; i++) {
    const it = items[i];
    const r = await scheduleOne({ ...it, delivery: args.delivery || it.delivery || "device" });
    if (r && r.success) scheduled.push({ index: i + 1, job_id: r.job_id, kind: r.kind, run_at_local: r.run_at_local, delivery: r.delivery });
    else rejected.push({ index: i + 1, error: (r && (r.user_message || r.error)) || "rejected" });
  }
  return {
    success: scheduled.length > 0,
    scheduled_count: scheduled.length,
    rejected_count: rejected.length,
    scheduled,
    rejected,
    safety_note: "All posts were automatically spaced across safe active hours with randomized jitter, warm-up caps, and SHA-256 anti-duplicate validation."
  };
}

async function manageQueue(args = {}) {
  const action = String(args.action || "list").toLowerCase();
  const s = await getSafety();
  const st = await getStorage(["ig_scheduled_jobs", "ig_queue_paused"]);
  const jobs = Array.isArray(st.ig_scheduled_jobs) ? st.ig_scheduled_jobs : [];

  if (action === "list" || action === "status") {
    const upcoming = jobs
      .filter((j) => ["queued", "running", "needs_review", "scheduled_on_meta"].includes(j.status))
      .sort((a, b) => (a.run_at_timestamp || 0) - (b.run_at_timestamp || 0))
      .slice(0, Number(args.limit) || 25)
      .map((j) => ({
        job_id: j.job_id,
        kind: j.kind,
        status: j.status,
        delivery: j.delivery,
        run_at_local: new Date((j.run_at_timestamp || 0) * 1000).toLocaleString(),
        caption_preview: String(j.caption || "").slice(0, 70),
        note: j.last_note || undefined
      }));
    return { success: true, total_active: upcoming.length, paused: st.ig_queue_paused || null, today_cap: dailyTotalCapFor(Date.now(), s), safety: s, upcoming };
  }
  if (action === "pause") {
    await pauseQueue(args.reason || "Paused by user.", null, "manual");
    return { success: true, paused: true };
  }
  if (action === "resume") {
    let stepDown = null;
    if (st.ig_queue_paused && st.ig_queue_paused.kind === "restriction") {
      const lower = Math.max(1, Math.floor(s.max_total_publishes_per_day / 2));
      await saveSafetyPatch({ max_total_publishes_per_day: lower, ramp_start: Date.now() });
      stepDown = { new_daily_cap: lower, warmup_restarted: true };
    }
    await setStorage({ ig_queue_paused: null, ig_sched_failures: 0 });
    return {
      success: true,
      paused: false,
      step_down: stepDown,
      message: `Instagram queue resumed${stepDown ? ` at a gentler ${stepDown.new_daily_cap} post(s)/day after the Meta warning` : ""}. Overdue items will re-slot safely without bursting.`
    };
  }
  if (action === "cancel_all") {
    let n = 0;
    for (const j of jobs) {
      if (j.status === "queued") { j.status = "cancelled"; n++; }
    }
    await setStorage({ ig_scheduled_jobs: pruneJobs(jobs) });
    return { success: true, cancelled: n };
  }
  const job = jobs.find((j) => j.job_id === args.job_id);
  if (!job) return { success: false, error: `Scheduled job not found: ${args.job_id}` };
  if (action === "cancel") {
    job.status = "cancelled";
  } else if (action === "reschedule") {
    const asked = Date.parse(String(args.new_schedule_time_iso || ""));
    if (!Number.isFinite(asked)) return { success: false, needs_user_input: true, action_required: "INVALID_SCHEDULE_TIME", user_message: "Provide a valid ISO new_schedule_time_iso." };
    const occ = buildOccupancy(jobs, await getPublishLog(), job.job_id);
    const slot = nextSafeSlot(Math.max(asked, Date.now() + 10 * 60000), job.kind, occ, s);
    if (!slot) return { success: false, error: "No safe slot available." };
    job.run_at_timestamp = Math.floor(slot / 1000);
    job.status = "queued";
    job.attempts = 0;
  } else {
    return { success: false, error: "action must be list, status, pause, resume, cancel, cancel_all, or reschedule" };
  }
  await setStorage({ ig_scheduled_jobs: pruneJobs(jobs) });
  return {
    success: true,
    action,
    job_id: job.job_id,
    status: job.status,
    ...(action === "reschedule" && job.run_at_timestamp ? {
      run_at_iso: new Date(job.run_at_timestamp * 1000).toISOString(),
      run_at_local: new Date(job.run_at_timestamp * 1000).toLocaleString()
    } : {})
  };
}

async function processDueScheduledJobs() {
  if (inFlightLock || schedulerBusy) return;
  schedulerBusy = true;
  try {
    const st = await getStorage(["ig_scheduled_jobs", "ig_queue_paused", "ig_sched_failures"]);
    if (st.ig_queue_paused) {
      if (st.ig_queue_paused.until && st.ig_queue_paused.until <= Date.now()) await setStorage({ ig_queue_paused: null });
      else return;
    }
    const jobs = Array.isArray(st.ig_scheduled_jobs) ? st.ig_scheduled_jobs : [];
    const s = await getSafety();
    const now = Date.now();
    const log = await getPublishLog();
    let changed = false;

    // Never re-post interrupted "running" jobs blindly (prevents duplicate spam!)
    for (const j of jobs) {
      if (j.status === "running" && (j.started_at || 0) < now - 30 * 60000) {
        j.status = "needs_review";
        j.last_note = "Interrupted mid-upload. Check your Instagram profile before rescheduling.";
        changed = true;
      }
    }

    const due = jobs
      .filter((j) => j.status === "queued" && j.delivery !== "meta_business_suite" && j.run_at_timestamp * 1000 <= now)
      .sort((a, b) => a.run_at_timestamp - b.run_at_timestamp);

    let pick = null;
    for (const j of due) {
      const late = now - j.run_at_timestamp * 1000 > s.catchup_grace_minutes * 60000;
      const pubOcc = log.map((e) => ({ at: e.at, kind: e.kind || "feed" }));
      const blocked = late ? "missed while AntiGem was closed (anti-burst re-slot)" : (pick ? "max 1 publish per tick" : slotProblem(now, j.kind, pubOcc, s));
      if (!blocked && !pick) {
        pick = j;
        j.status = "running";
        j.started_at = now;
        j.attempts = (j.attempts || 0) + 1;
        changed = true;
      } else if (blocked && blocked !== "max 1 publish per tick") {
        const at = nextSafeSlot(now + 10 * 60000, j.kind, buildOccupancy(jobs, log, j.job_id), s);
        if (at) {
          j.run_at_timestamp = Math.floor(at / 1000);
          j.last_note = `Safely moved to ${new Date(at).toLocaleString()} (${blocked}).`;
        } else {
          j.status = "needs_review";
        }
        changed = true;
      }
    }

    if (changed) await setStorage({ ig_scheduled_jobs: pruneJobs(jobs) });
    if (!pick) return;

    const res = await executeInstagramPublish(pick.kind, {
      media_paths: pick.media_paths,
      cover_path: pick.cover_path,
      caption: pick.caption,
      hashtags: pick.hashtags,
      alt_text: pick.alt_text,
      alt_texts: pick.alt_texts,
      location: pick.location,
      aspect_crop: pick.aspect_crop,
      caption_approved: true,
      publish_now: true,
      from_scheduler: true
    }).catch((e) => ({ success: false, error: e.message }));

    const st2 = await getStorage(["ig_scheduled_jobs", "ig_sched_failures"]);
    const jobs2 = Array.isArray(st2.ig_scheduled_jobs) ? st2.ig_scheduled_jobs : [];
    const target = jobs2.find((x) => x.job_id === pick.job_id);
    if (target) {
      if (res && res.success) {
        target.status = "completed";
        target.completed_at = Date.now();
        await setStorage({ ig_scheduled_jobs: pruneJobs(jobs2), ig_sched_failures: 0 });
      } else if (res && res.action_required === "META_ACCOUNT_RESTRICTION_DETECTED") {
        target.status = "queued";
        target.run_at_timestamp = Math.floor((Date.now() + 24 * 3600000) / 1000);
        target.last_note = "Paused by Meta Safety Shield.";
        await setStorage({ ig_scheduled_jobs: pruneJobs(jobs2) });
      } else {
        const fails = (st2.ig_sched_failures || 0) + 1;
        target.status = target.attempts < 2 ? "queued" : "failed";
        if (target.status === "queued") target.run_at_timestamp = Math.floor((Date.now() + 45 * 60000) / 1000);
        target.last_note = (res && (res.user_message || res.error)) || "Publish failed";
        await setStorage({ ig_scheduled_jobs: pruneJobs(jobs2), ig_sched_failures: fails });
        if (fails >= 3) await pauseQueue("3 scheduled Instagram posts failed in a row; paused for 6 hours for account safety.", Date.now() + 6 * 3600000, "failures");
      }
    }
  } finally {
    schedulerBusy = false;
  }
}

if (chrome.alarms) {
  chrome.alarms.create("ig_scheduler_tick", { periodInMinutes: 1 });
  chrome.alarms.onAlarm.addListener((alarm) => {
    if (alarm && alarm.name === "ig_scheduler_tick") {
      processDueScheduledJobs().catch(() => {});
    }
  });
}

// ============================================================================
// 8. Built-in DeepX Google Flow v1.2.9 Wrappers for Instagram Covers, Carousels & Reels
// ============================================================================

const IG_IMAGE_MODEL = (v) => {
  const s = String(v || "").toLowerCase();
  if (!s || /\b(?:nano[- ]*)?banana[- ]*3\b|\bnb3\b/.test(s)) return "Nano Banana 3";
  if (s.includes("pro")) return "Nano Banana Pro";
  if (s.includes("2.1") || s.includes("banana 2")) return "Nano Banana 2.1";
  if (s.includes("lite")) return "Nano Banana 2 Lite";
  return "Nano Banana 3";
};

const IG_VIDEO_MODEL = (v) => (/lite|fast/i.test(String(v || "")) ? "Veo 3.1 - Lite" : "Omni Flash 1.2");
const IG_FLOW_ASPECT = (v) => ({ "4:5": "3:4", "3:4": "3:4", "9:16": "9:16", "1:1": "1:1", "16:9": "16:9" }[String(v || "").trim()] || "3:4");

function attachDeepxNext(res, usageHint) {
  if (res && res.job_id && !res.action_required) {
    res.next_step = `Poll deepx_job_status { job_id: "${res.job_id}", wait_seconds: 30 } until done, then ${usageHint}`;
  }
  return res;
}

async function deepxIgGenerate(kind, args = {}) {
  const common = {
    generation_mode: args.generation_mode || undefined,
    auto_fallback: args.auto_fallback !== false,
    download: true,
    wait_seconds: args.wait_seconds ?? 20
  };

  if (kind === "cover") {
    const spec = self.InstagramSeoStudio.buildInstagramCoverPrompt({
      topic: args.topic || args.prompt,
      format: args.format || "reel",
      title_hook: args.title_hook,
      subtitle: args.subtitle,
      archetype: args.archetype,
      aspect_ratio: args.aspect_ratio || (args.format === "carousel" ? "4:5" : "9:16"),
      text_mode: args.text_mode,
      brand_palette: args.brand_palette
    });
    const res = await DEEPX.deepxGenerate({
      ...common,
      prompt: args.prompt || spec.ai_image_model_prompt,
      media_type: "image",
      aspect_ratio: spec.flow_aspect_ratio,
      image_model: IG_IMAGE_MODEL(args.model)
    });
    return attachDeepxNext({ ...res, cover_prompt: spec.ai_image_model_prompt, grid_safe_zone: spec.grid_safe_zone }, "pass files[0].path as cover_path in ig_publish_reel or media_paths[0] in ig_publish.");
  }

  if (kind === "design") {
    const batch = Array.isArray(args.prompts) && args.prompts.length;
    const res = await DEEPX.deepxGenerate({
      ...common,
      ...(batch ? { prompts: args.prompts } : { prompt: args.prompt }),
      media_type: "image",
      aspect_ratio: IG_FLOW_ASPECT(args.aspect_ratio || "4:5"),
      image_model: IG_IMAGE_MODEL(args.model),
      count: 1
    });
    return attachDeepxNext(res, "pass files[].path into ig_publish { post_type: 'photo' | 'carousel', media_paths }.");
  }

  // Reel video clip (9:16 vertical)
  const res = await DEEPX.deepxGenerate({
    ...common,
    prompt: args.prompt,
    media_type: "video",
    aspect_ratio: args.aspect_ratio === "16:9" ? "16:9" : "9:16",
    video_model: IG_VIDEO_MODEL(args.model),
    duration: Number(args.duration) || 8
  });
  return attachDeepxNext(res, "pass files[0].path as video_path into ig_publish_reel.");
}

// ============================================================================
// 9. Service Worker Lifecycle & Scoped MCP Tool Dispatcher
// ============================================================================

self.addEventListener("install", () => {
  console.log(`[${PLUGIN_ID}] Service Worker installed (v${PLUGIN_VERSION})`);
  self.skipWaiting();
});

self.addEventListener("activate", (event) => {
  console.log(`[${PLUGIN_ID}] Service Worker activated (v${PLUGIN_VERSION})`);
  if (self.clients && self.clients.claim) event.waitUntil(self.clients.claim());
});

function toFriendlyError(err) {
  const msg = (err && err.message) || String(err || "Unknown error");
  const code = (err && err.code) || null;
  const needsInput = Boolean(code && /REQUIRED|NOT_FOUND|PAUSED|UNLOCKED|BLOCKED|LINKED/i.test(code));
  return {
    success: false,
    stop_loop: true,
    needs_user_input: needsInput,
    action_required: code || undefined,
    error: msg,
    user_message: msg,
    agent_instruction: "Explain this plainly in 1-2 short sentences to the user. Do NOT retry in a loop or inspect worker source files."
  };
}

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (!message || message.type !== "mcp_tool_call") return false;

  (async () => {
    const tool = message.tool;
    const args = message.args || {};

    if (DEEPX_TOOLS.has(tool)) {
      return await DEEPX.deepxExecute(tool, args);
    }

    switch (tool) {
      // ---- Status, Login, Lock & Diagnostics ----
      case "ig_status": {
        const openBrowser = args.open_browser !== false;
        const igLogin = await self.InstagramWeb.igCheckLogin({ openIfMissing: openBrowser, activateOnLoginNeeded: openBrowser });
        const bs = await self.InstagramBS.bsStatus({ openIfMissing: false }).catch(() => ({ opened: false, logged_in: null }));
        const safety = await getSafety();
        const st = await getStorage(["ig_scheduled_jobs", "ig_posts_history", "ig_queue_paused", "ig_pending_task", "ig_meta_conn"]);
        const jobs = Array.isArray(st.ig_scheduled_jobs) ? st.ig_scheduled_jobs : [];
        const history = Array.isArray(st.ig_posts_history) ? st.ig_posts_history : [];
        return {
          success: true,
          id: PLUGIN_ID,
          version: PLUGIN_VERSION,
          status: igLogin.logged_in ? "ready" : "awaiting_one_time_login",
          logged_in: Boolean(igLogin.logged_in),
          username: igLogin.username || null,
          business_suite_connected: Boolean(bs && bs.logged_in && bs.instagram_connected),
          graph_api_connected: Boolean(st.ig_meta_conn && st.ig_meta_conn.accounts && st.ig_meta_conn.accounts.length),
          safety_status: st.ig_queue_paused ? `PAUSED (${st.ig_queue_paused.kind})` : `ACTIVE (today cap: ${dailyTotalCapFor(Date.now(), safety)} Feed/Reels, ${safety.max_stories_per_day} Stories)`,
          scheduled_jobs_queued: jobs.filter((j) => ["queued", "scheduled_on_meta"].includes(j.status)).length,
          recent_posts_count: history.length,
          pending_task: st.ig_pending_task || null,
          ...(igLogin.needs_user_input ? { needs_user_input: true, action_required: igLogin.action_required, user_message: igLogin.user_message } : {}),
          agent_instruction: igLogin.logged_in
            ? `Instagram ${igLogin.username || ""} is signed in and Meta-safe guards are active. Reply in ONE short line and ask what they want to create, optimize, or publish.`
            : "Tell the user once to sign in to Instagram in the open AntiGem browser tab, then stop and wait."
        };
      }

      case "ig_login_status":
        return await self.InstagramWeb.igCheckLogin({ openIfMissing: args.open_browser !== false, activateOnLoginNeeded: true });

      case "ig_open_browser": {
        const view = String(args.view || "home").toLowerCase();
        const st = await getStorage(["ig_logged_username"]);
        const handle = String(args.username || st.ig_logged_username || "").replace(/^@/, "");
        if (view === "business_suite" || view === "planner") {
          const url = view === "planner" ? `${self.InstagramBS.BS_ORIGIN}/latest/content_calendar` : self.InstagramBS.BS_HOME_URL;
          await self.InstagramBS.bsEnsureTab(url, { navigate: true, activate: true });
          return await self.InstagramBS.bsStatus({ openIfMissing: false });
        }
        let url = self.InstagramWeb.IG_HOME_URL;
        if (view === "profile" && handle) url = `${self.InstagramWeb.IG_ORIGIN}/${handle}/`;
        else if (view === "reels" && handle) url = `${self.InstagramWeb.IG_ORIGIN}/${handle}/reels/`;
        else if (view === "insights") url = `${self.InstagramWeb.IG_ORIGIN}/accounts/insights/`;
        else if (view === "explore") url = `${self.InstagramWeb.IG_ORIGIN}/explore/`;
        await self.InstagramWeb.igEnsureTab({ targetUrl: url, activate: true, forceNavigate: true });
        return await self.InstagramWeb.igCheckLogin({ openIfMissing: false, activateOnLoginNeeded: true });
      }

      case "ig_safety_settings": {
        const action = String(args.action || "get").toLowerCase();
        if (action === "reset") await setStorage({ ig_safety_settings: null });
        else if (action === "set") {
          const patch = {};
          for (const k of Object.keys(IG_SAFETY_DEFAULTS)) if (args[k] != null) patch[k] = args[k];
          await saveSafetyPatch(patch);
        }
        const s = await getSafety();
        return {
          success: true,
          settings: s,
          today_feed_and_reel_cap: dailyTotalCapFor(Date.now(), s),
          hard_limits: IG_SAFETY_HARD,
          note: "Hard safety limits protect your Instagram account from Meta action-blocks and cannot be loosened — only made stricter."
        };
      }

      case "ig_lock_tab": {
        const action = String(args.action || "lock").toLowerCase();
        const tabs = await chrome.tabs.query({}).catch(() => []);
        const tab = tabs.find((t) => self.InstagramWeb.isInstagramUrl(t.url) || self.InstagramBS.isBusinessSuiteUrl(t.url));
        if (!tab) return { success: false, needs_user_input: true, action_required: "TAB_NOT_FOUND", user_message: "No Instagram or Meta Business Suite tab is open yet." };
        if (action === "unlock") {
          await self.InstagramWeb.igRemoveShield(tab.id);
          try { await chrome.antigem.automation({ tabId: tab.id, locked: false, busy: false }); } catch (_) {}
          return { success: true, tab_id: tab.id, locked: false };
        }
        const paused = action === "pause" ? true : action === "resume" ? false : null;
        const r = await self.InstagramWeb.igInstallShield(tab.id, { stage: args.stage || "Protected Session", paused });
        return { success: true, tab_id: tab.id, locked: action !== "pause", ...r };
      }

      case "ig_doctor": {
        const igLogin = await self.InstagramWeb.igCheckLogin({ openIfMissing: false, activateOnLoginNeeded: false });
        const bs = await self.InstagramBS.bsStatus({ openIfMissing: false }).catch(() => ({ opened: false }));
        const s = await getSafety();
        const st = await getStorage(["ig_scheduled_jobs", "ig_posts_history", "ig_queue_paused", "ig_pending_task", "ig_meta_conn"]);
        return {
          success: true,
          plugin: PLUGIN_ID,
          version: PLUGIN_VERSION,
          antigem_apis: {
            tabs: Boolean(chrome.tabs),
            scripting: Boolean(chrome.scripting),
            debugger: Boolean(chrome.debugger),
            cookies: Boolean(chrome.cookies),
            alarms: Boolean(chrome.alarms),
            antigem_native: Boolean(chrome.antigem)
          },
          instagram_web: igLogin,
          meta_business_suite: bs,
          graph_api_connected: Boolean(st.ig_meta_conn && st.ig_meta_conn.accounts && st.ig_meta_conn.accounts.length),
          safety_governor: { today_cap: dailyTotalCapFor(Date.now(), s), paused: st.ig_queue_paused || null, hard_limits: IG_SAFETY_HARD },
          queued_jobs: (st.ig_scheduled_jobs || []).filter((j) => ["queued", "scheduled_on_meta"].includes(j.status)).length,
          posts_history: (st.ig_posts_history || []).length,
          pending_task: st.ig_pending_task || null
        };
      }

      case "ig_resume_pending": {
        const login = await self.InstagramWeb.igCheckLogin({ openIfMissing: true, activateOnLoginNeeded: true });
        if (!login.logged_in) return login;
        const st = await getStorage(["ig_pending_task"]);
        if (!st.ig_pending_task) return { success: true, logged_in: true, message: "Instagram is logged in and ready. No pending upload was waiting." };
        const task = st.ig_pending_task;
        await setStorage({ ig_pending_task: null });
        return await executeInstagramPublish(task.kind, { ...task.args, caption_approved: true, publish_now: true });
      }

      // ---- Publishing, Batch & Scheduling ----
      case "ig_publish": {
        const media = args.media_paths || (args.media_path ? [args.media_path] : []);
        const kind = String(args.post_type || (media.length > 1 ? "carousel" : (media[0] && isVideoPath(media[0]) ? "reel" : "photo"))).toLowerCase();
        if (!media.length && !(Array.isArray(args.media_urls) && args.media_urls.length)) {
          return { success: false, needs_user_input: true, action_required: "MEDIA_PATH_REQUIRED", user_message: "Instagram Feed Posts and Carousels require at least one photo or video (media_paths)." };
        }
        const safety = await getSafety();
        if (!args.dry_run) {
          const pf = igPreflight({
            toolName: "ig_publish",
            items: [{ ...args, post_type: kind, media_paths: media }],
            timingGiven: Boolean(args.publish_now || args.schedule_time_iso || args.schedule_ms),
            multi: false,
            safety
          });
          if (pf) return pf;
        }
        if (args.schedule_time_iso && !args.dry_run) return await scheduleOne({ ...args, post_type: kind, media_paths: media });
        return await executeInstagramPublish(kind, { ...args, media_paths: media });
      }

      case "ig_publish_reel": {
        const videoPath = args.video_path || (Array.isArray(args.media_paths) ? args.media_paths[0] : null);
        if (!videoPath && !(Array.isArray(args.media_urls) && args.media_urls.length)) {
          return { success: false, needs_user_input: true, action_required: "VIDEO_PATH_REQUIRED", user_message: "Please provide video_path (a vertical 9:16 MP4/MOV) for your Instagram Reel." };
        }
        const safety = await getSafety();
        if (!args.dry_run) {
          const pf = igPreflight({
            toolName: "ig_publish_reel",
            items: [{ ...args, post_type: "reel", media_paths: videoPath ? [videoPath] : [] }],
            timingGiven: Boolean(args.publish_now || args.schedule_time_iso || args.schedule_ms),
            multi: false,
            safety
          });
          if (pf) return pf;
        }
        if (args.schedule_time_iso && !args.dry_run) return await scheduleOne({ ...args, post_type: "reel", media_paths: videoPath ? [videoPath] : [] });
        return await executeInstagramPublish("reel", { ...args, media_paths: videoPath ? [videoPath] : [] });
      }

      case "ig_publish_story": {
        const mediaPath = args.media_path || (Array.isArray(args.media_paths) ? args.media_paths[0] : null);
        if (!mediaPath && !(Array.isArray(args.media_urls) && args.media_urls.length)) {
          return { success: false, needs_user_input: true, action_required: "MEDIA_PATH_REQUIRED", user_message: "Please provide media_path (a photo or vertical video) for your Instagram Story." };
        }
        const safety = await getSafety();
        if (!args.dry_run) {
          const pf = igPreflight({
            toolName: "ig_publish_story",
            items: [{ ...args, post_type: "story", media_paths: mediaPath ? [mediaPath] : [] }],
            timingGiven: Boolean(args.publish_now || args.schedule_time_iso || args.schedule_ms),
            multi: false,
            safety
          });
          if (pf) return pf;
        }
        if (args.schedule_time_iso && !args.dry_run) return await scheduleOne({ ...args, post_type: "story", media_paths: mediaPath ? [mediaPath] : [] });
        return await executeInstagramPublish("story", { ...args, media_paths: mediaPath ? [mediaPath] : [] });
      }

      case "ig_publish_batch": {
        const items = Array.isArray(args.items) ? args.items : [];
        if (!items.length) return { success: false, needs_user_input: true, action_required: "BATCH_ITEMS_REQUIRED", user_message: "Provide an items[] array of Instagram posts/Reels to run." };
        const safety = await getSafety();
        const timing = args.timing || {};
        if (!items.every((i) => i.dry_run)) {
          const pf = igPreflight({ toolName: "ig_publish_batch", items, timingGiven: Boolean(timing.mode), multi: items.length > 1, safety });
          if (pf) return pf;
        }
        // For scheduled modes (exact / gap) -> delegate safely to Safety Governor scheduleBulk so Meta limits are always honored!
        if (timing.mode === "exact" || timing.mode === "gap") {
          const gapMin = Math.max(IG_SAFETY_HARD.min_gap_minutes, Number(timing.gap_minutes) || safety.min_gap_minutes);
          const startMs = timing.start_time_iso ? Date.parse(timing.start_time_iso) : Date.now() + 20 * 60000;
          const mapped = items.map((it, idx) => ({
            ...it,
            schedule_time_iso: timing.mode === "exact" && Array.isArray(timing.times) && timing.times[idx]
              ? timing.times[idx]
              : new Date(startMs + idx * gapMin * 60000).toISOString()
          }));
          return await scheduleBulk({ items: mapped, delivery: args.delivery });
        }

        // Immediate mode: enforces hard cap & anti-burst safety spacing!
        if (items.length > dailyTotalCapFor(Date.now(), safety)) {
          return {
            success: false,
            safety_block: true,
            needs_user_input: true,
            action_required: "DAILY_QUOTA_REACHED",
            user_message: `You asked to publish ${items.length} posts immediately, which exceeds today's Instagram safety cap (${dailyTotalCapFor(Date.now(), safety)}/day). Use timing.mode:"gap" or ig_schedule_bulk so posts spread safely across days!`
          };
        }

        const jobId = newJobId("igbatch");
        const startedAt = Date.now();
        igJobs.set(jobId, { job_id: jobId, status: "running", started_at: startedAt, total: items.length, done: 0, results: [] });

        const runP = (async () => {
          const results = [];
          for (let i = 0; i < items.length; i++) {
            const it = items[i];
            const media = it.media_paths || (it.video_path ? [it.video_path] : it.media_path ? [it.media_path] : []);
            const kind = String(it.post_type || (media.length > 1 ? "carousel" : isVideoPath(media[0]) ? "reel" : "photo")).toLowerCase();
            const r = await executeInstagramPublish(kind, { ...it, media_paths: media, caption_approved: true, publish_now: true }).catch((e) => ({ success: false, error: e.message }));
            results.push({ index: i + 1, ok: Boolean(r && r.success), kind, status: r && r.status, error: r && !r.success ? (r.user_message || r.error) : undefined, screenshot: r && r.proof && r.proof.screenshot });
            igJobs.set(jobId, { job_id: jobId, status: "running", started_at: startedAt, total: items.length, done: results.length, results: [...results] });
            if (r && r.safety_block) break;
            if (i < items.length - 1) await sleep(Math.max(90, Number(timing.spacing_seconds) || 120) * 1000);
          }
          const failed = results.filter((x) => !x.ok).length;
          const shots = results.filter((x) => x.screenshot).map((x) => `![Post ${x.index} proof](${x.screenshot})`).join("\n");
          igJobs.set(jobId, { job_id: jobId, status: failed ? "done_with_errors" : "done", finished: true, started_at: startedAt, finished_at: Date.now(), total: items.length, done: results.length, failed, results, show_user: shots || undefined });
        })();

        await Promise.race([runP, sleep(35000)]);
        const j = igJobs.get(jobId);
        return {
          success: true,
          ...j,
          finished: j.status !== "running",
          agent_instruction: j.status === "running"
            ? `Instagram batch in progress (${j.done}/${items.length}). Poll ig_publish_status { job_id: "${jobId}", wait_seconds: 50 } until finished is true.`
            : "Batch finished. Summarize each post's status and display show_user proof screenshots."
        };
      }

      case "ig_publish_status": {
        const id = args.job_id;
        if (!id) return { success: true, jobs: [...igJobs.values()].slice(-10) };
        const wait = Math.min(50, Math.max(0, Number(args.wait_seconds) || 0)) * 1000;
        const end = Date.now() + wait;
        while (Date.now() < end && igJobs.get(id) && igJobs.get(id).status === "running") await sleep(1000);
        const j = igJobs.get(id);
        if (!j) return { success: false, error: `Unknown job_id "${id}". Check your Instagram profile or Business Suite Planner.` };
        return {
          success: true,
          ...j,
          finished: j.status !== "running",
          elapsed_s: Math.round((Date.now() - j.started_at) / 1000)
        };
      }

      case "ig_schedule": return await scheduleOne(args);
      case "ig_schedule_bulk": return await scheduleBulk(args);
      case "ig_manage_queue": return await manageQueue(args);

      // ---- Official Meta Graph API Optional Bridge ----
      case "ig_meta_connect": return await igMetaConnect(args);
      case "ig_meta_status": return await igMetaStatus();
      case "ig_meta_disconnect":
        await setStorage({ ig_meta_conn: null });
        return { success: true, connected: false, message: "Disconnected official Instagram Graph API credentials." };

      // ---- Content Management, Comments, Insights & Media Inspection ----
      case "ig_list_posts": {
        const limit = Math.max(1, Math.min(50, Number(args.limit) || 15));
        const st = await getStorage(["ig_posts_history", "ig_pending_task"]);
        const local = Array.isArray(st.ig_posts_history) ? st.ig_posts_history : [];
        let liveGrid = null;
        if (args.live_profile) {
          const prof = await self.InstagramWeb.igWebInspectProfile({ username: args.username }).catch(() => null);
          if (prof && prof.success) liveGrid = prof.recent_posts || [];
        }
        return { success: true, local_count: Math.min(limit, local.length), posts: local.slice(0, limit), live_profile_posts: liveGrid, pending_task: st.ig_pending_task || null };
      }

      case "ig_edit_post": return await self.InstagramWeb.igWebEditPost(args);
      case "ig_delete_post": return await self.InstagramWeb.igWebDeletePost(args);

      case "ig_comments": {
        const action = String(args.action || "list").toLowerCase();
        if (action === "reply" || action === "post") {
          const guard = await commentRateGuard(args.text || "");
          if (guard.blocked) {
            return { success: false, safety_block: true, needs_user_input: true, action_required: "COMMENT_SAFETY_COOLDOWN", user_message: guard.reason };
          }
          const res = await self.InstagramWeb.igWebComments(args);
          if (res && res.success) await recordCommentLog(args.text || "");
          return res;
        }
        return await self.InstagramWeb.igWebComments(args);
      }

      case "ig_insights": {
        const st = await getStorage(["ig_meta_conn"]);
        if (st.ig_meta_conn && st.ig_meta_conn.accounts && st.ig_meta_conn.accounts.length) {
          const acct = st.ig_meta_conn.accounts[0];
          const [profile, ins] = await Promise.all([
            igGraphCall("GET", acct.ig_user_id, acct.token, { fields: "username,name,followers_count,follows_count,media_count,biography" }).catch(() => null),
            igGraphCall("GET", `${acct.ig_user_id}/insights`, acct.token, { metric: "reach,accounts_engaged,profile_views", period: "day" }).catch(() => null)
          ]);
          return { success: true, via: "official_instagram_graph_api", profile, insights: (ins && ins.data) || [] };
        }
        const prof = await self.InstagramWeb.igWebInspectProfile({ username: args.username });
        return {
          ...prof,
          via: "instagram_web_profile",
          note: "Live public profile stats + recent grid loaded. Connect Official Graph API (ig_meta_connect) or open Meta Business Suite Insights for deep Reach/Sends/Saves metrics."
        };
      }

      case "ig_inspect_media": return await igInspectMedia(args);

      // ---- Full Instagram SEO, Cover/Thumbnail & Trend Studio ----
      case "ig_seo_generate": return await self.InstagramSeoStudio.generateInstagramSeo(args);
      case "ig_audit_caption": return self.InstagramSeoStudio.auditInstagramCaption(args);
      case "ig_thumbnail_prompt": return self.InstagramSeoStudio.buildInstagramCoverPrompt(args);
      case "ig_thumbnail_ab_prompts": return self.InstagramSeoStudio.buildInstagramCoverABPrompts(args);
      case "ig_keyword_research": return await self.InstagramSeoStudio.keywordResearch(args);
      case "ig_trend_search": return await self.InstagramSeoStudio.trendSearch(args);
      case "ig_carousel_plan": return await self.InstagramSeoStudio.planCarousel(args);
      case "ig_content_plan": return self.InstagramSeoStudio.buildContentPlan(args);

      case "ig_profile_seo_audit": {
        let auditArgs = { ...args };
        if (args.inspect_live) {
          const live = await self.InstagramWeb.igWebInspectProfile({ username: args.username }).catch(() => null);
          if (live && live.success) {
            const lines = live.header_lines || [];
            auditArgs = {
              ...auditArgs,
              username: auditArgs.username || live.username,
              display_name: auditArgs.display_name || lines[1] || "",
              bio: auditArgs.bio || lines.slice(2, 6).join("\n"),
              has_link: live.has_link_in_bio
            };
          }
        }
        return self.InstagramSeoStudio.auditProfileSeo(auditArgs);
      }

      // ---- Built-in DeepX Google Flow v1.2.9 Instagram Generators ----
      case "deepx_ig_status": {
        const login = await DEEPX.deepxExecute("deepx_check_login", {});
        return {
          success: true,
          engine: "built-in DeepX Google Flow v1.2.9",
          google_flow_logged_in: Boolean(login && login.logged_in),
          ...login,
          modes: ["standard", "agent"],
          tools: ["deepx_ig_generate_cover", "deepx_ig_generate_design", "deepx_ig_generate_reel", "deepx_generate", "deepx_job_status"]
        };
      }
      case "deepx_ig_generate_cover": return await deepxIgGenerate("cover", args);
      case "deepx_ig_generate_design": return await deepxIgGenerate("design", args);
      case "deepx_ig_generate_reel": return await deepxIgGenerate("reel", args);

      // ---- Troubleshooting Diagnostics & Proof ----
      case "ig_web_inspect": return await self.InstagramWeb.igWebInspect(args);
      case "ig_web_eval": return await self.InstagramWeb.igWebEval(args);
      case "ig_proof_test": {
        const login = await self.InstagramWeb.igCheckLogin({ openIfMissing: true, activateOnLoginNeeded: true });
        if (!login.logged_in) return login;
        const proof = await self.InstagramWeb.igCaptureProfileProof(login.active_tab_id, login.raw_username, args.kind || "post");
        return { success: Boolean(proof && proof.ok), ...proof, show_user: proof && proof.screenshot ? `![Instagram Proof](${proof.screenshot})` : undefined };
      }

      default:
        throw new Error(`Unknown Instagram MCP tool: ${tool}`);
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
      const payload = toFriendlyError(err);
      sendResponse({
        isError: !payload.needs_user_input,
        error: payload.error,
        content: [{ type: "text", text: JSON.stringify(payload, null, 2) }],
        structuredContent: payload,
        ...payload
      });
    });

  return true;
});
