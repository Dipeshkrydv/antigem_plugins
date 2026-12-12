/**
 * YouTube Studio WebView Automation Engine (studio.youtube.com) for youtube-automation.
 * Modeled on meta-suite-automation/meta-bs.js for AntiGem WebView MCP (Android & Desktop).
 *
 * Uses Shadow DOM traversal (ytcp-* / tp-yt-*), chrome.antigem.automation screen lock,
 * chrome.antigem.uploadFiles / chunked DataTransfer for large videos, CDP keyboard/paste,
 * and Page.captureScreenshot proof capture.
 *
 * Loaded by worker.js via importScripts("yt-studio.js"); relies on helpers defined in worker.js:
 * sleep, getStorage, setStorage, waitForTabComplete, resolveLocalFile, ensureDebuggerAttached,
 * releaseDebugger, isVideoPath.
 */

const YT_ORIGIN = "https://studio.youtube.com";
const YT_WATCH_ORIGIN = "https://www.youtube.com";
const YT_W = (ms) => new Promise((r) => setTimeout(r, ms));
const YT_HUMAN_PAUSE = (min = 240, max = 460) => YT_W(Math.round(min + Math.random() * Math.max(0, max - min)));

const YT_CHUNK = 1024 * 1024; // 1 MiB base64 chunk transfer (safe for Android WebView IPC)
const YT_BIG_FILE = 20 * 1024 * 1024; // >20 MiB PC Chrome Extension in-page ceiling
const YT_BIG_FILE_MOBILE = 18 * 1024 * 1024; // Android WebView in-page fallback ceiling (CDP/native chooser handle any size)
const YT_MAX_THUMB_BYTES = 2 * 1024 * 1024; // YouTube strict 2 MiB thumbnail ceiling
const YT_CATALOG_TTL_MS = 5 * 60 * 1000;
let YT_FORCE_CHOOSER = false;
let YT_UPLOAD_METHOD = "auto";
const ytCatalogCache = new Map();
const ytTabChains = new Map();
const ytExplicitLocks = new Set();

const YT_DEFAULT_SAFETY = {
  default_visibility: "PRIVATE",
  max_uploads_per_day: 10,
  min_gap_minutes: 2,
  strict_metadata_verify: true,
  halt_on_checks_issue: true,
  fallback_private_on_warning: false,
  duplicate_guard: true,
  require_channel_confirmation: true,
  require_lock_during_upload: true,
  blocked_channels: []
};

function ytNormChannelToken(s) {
  return String(s || "").trim().toLowerCase().replace(/^@/, "");
}

function ytIsChannelBlocked(cfg, channelId = "", channelName = "", handle = "") {
  const list = Array.isArray(cfg && cfg.blocked_channels) ? cfg.blocked_channels : [];
  if (!list.length) return false;
  const candidates = [channelId, channelName, handle].map(ytNormChannelToken).filter(Boolean);
  if (!candidates.length) return false;
  return list.some((entry) => {
    const t = ytNormChannelToken(entry);
    return Boolean(t && candidates.some((c) => c === t || (!/^uc[a-z0-9_-]{10,}$/i.test(t) && c.includes(t))));
  });
}

const YT_CATEGORY_MAP = {
  "1": "Film & Animation",
  "2": "Autos & Vehicles",
  "10": "Music",
  "15": "Pets & Animals",
  "17": "Sports",
  "19": "Travel & Events",
  "20": "Gaming",
  "22": "People & Blogs",
  "23": "Comedy",
  "24": "Entertainment",
  "25": "News & Politics",
  "26": "Howto & Style",
  "27": "Education",
  "28": "Science & Technology",
  "29": "Nonprofits & Activism"
};

const YT_LANGUAGE_MAP = {
  en: "English", "en-us": "English (United States)", "en-gb": "English (United Kingdom)", "en-in": "English (India)",
  hi: "Hindi", "hi-in": "Hindi", hinglish: "Hindi",
  es: "Spanish", fr: "French", de: "German", pt: "Portuguese", it: "Italian", ru: "Russian",
  ja: "Japanese", ko: "Korean", zh: "Chinese", ar: "Arabic", bn: "Bengali", ta: "Tamil",
  te: "Telugu", mr: "Marathi", gu: "Gujarati", pa: "Punjabi", id: "Indonesian", tr: "Turkish",
  vi: "Vietnamese", th: "Thai", ur: "Urdu", ne: "Nepali"
};

function resolveYtCategoryName(raw) {
  const s = String(raw || "").trim();
  if (!s) return "";
  return YT_CATEGORY_MAP[s] || s;
}

function resolveYtLanguageName(raw) {
  const s = String(raw || "").trim();
  if (!s) return "";
  return YT_LANGUAGE_MAP[s.toLowerCase()] || s;
}

function ytCoerceBool(val) {
  if (typeof val === "boolean") return val;
  if (typeof val === "string") {
    const low = val.trim().toLowerCase();
    if (["true", "yes", "1", "ai", "kids"].includes(low)) return true;
    if (["false", "no", "0", "not_kids", "human"].includes(low)) return false;
  }
  return undefined;
}

function resolveYtCommentsMode(raw) {
  const s = String(raw || "").trim().toLowerCase();
  if (!s) return "";
  if (s === "all" || s === "allow_all" || s === "on") return "ALL";
  if (s.includes("hold_all") || s === "review_all") return "HOLD_ALL";
  if (s.includes("hold") || s.includes("inappropriate") || s === "moderate") return "HOLD_POTENTIALLY_INAPPROPRIATE";
  if (s === "disabled" || s === "off" || s === "disable" || s === "none") return "DISABLED";
  return s.toUpperCase();
}

function ytInvalidateCatalog(channelId) {
  if (channelId) {
    ytCatalogCache.delete(channelId);
    ytCatalogCache.delete(`${channelId}:shorts`);
  } else {
    ytCatalogCache.clear();
  }
}

function ytNormalizeArgs(args = {}) {
  const out = { ...args };
  if (!out.title && out.primary_title) {
    out.title = String(out.primary_title);
  }
  const aiAlias = out.altered_content != null
    ? out.altered_content
    : (out.contains_synthetic_media != null ? out.contains_synthetic_media : (out.ai_generated != null ? out.ai_generated : out.is_ai_content));
  const aiBool = ytCoerceBool(aiAlias);
  if (typeof aiBool === "boolean") out.altered_content = aiBool;

  const kidsBool = ytCoerceBool(out.made_for_kids);
  if (typeof kidsBool === "boolean") out.made_for_kids = kidsBool;

  const paidBool = ytCoerceBool(out.paid_promotion);
  if (typeof paidBool === "boolean") out.paid_promotion = paidBool;

  const chapBool = ytCoerceBool(out.automatic_chapters);
  if (typeof chapBool === "boolean") out.automatic_chapters = chapBool;

  if (!out.visibility && out.privacy_status) {
    out.visibility = String(out.privacy_status).toUpperCase();
  }
  if (!out.schedule_time_iso && out.publish_at) {
    out.schedule_time_iso = out.publish_at;
  }
  if (!out.srt_path && out.subtitle_path) {
    out.srt_path = out.subtitle_path;
  }
  if (!out.language && out.video_language) {
    out.language = out.video_language;
  }
  if (out.language) {
    out.language = resolveYtLanguageName(out.language);
  }
  if (!out.category && (out.suggested_category || out.category_id || out.suggested_category_id)) {
    out.category = resolveYtCategoryName(out.suggested_category || out.category_id || out.suggested_category_id);
  } else if (out.category) {
    out.category = resolveYtCategoryName(out.category);
  }
  if (out.comments_mode) {
    out.comments_mode = resolveYtCommentsMode(out.comments_mode);
  }
  if ((!Array.isArray(out.playlists) || !out.playlists.length) && out.playlist_id) {
    out.playlists = [out.playlist_id];
  }
  if (typeof out.tags === "string") {
    out.tags = out.tags.split(",").map((s) => s.trim()).filter(Boolean);
  }
  return out;
}

function extractYouTubeVideoId(raw) {
  const s = String(raw || "").trim();
  if (!s) return "";
  if (/^[a-zA-Z0-9_-]{11}$/.test(s)) return s;
  const m = s.match(/(?:youtu\.be\/|v=|\/shorts\/|\/video\/)([a-zA-Z0-9_-]{11})/);
  return m ? m[1] : s;
}

function isYouTubeStudioUrl(u) {
  return /^https:\/\/studio\.youtube\.com\//i.test(String(u || ""));
}

function isGoogleLoginUrl(u) {
  const s = String(u || "");
  try {
    const host = new URL(s).hostname.toLowerCase();
    if (host === "accounts.youtube.com" || host === "myaccount.google.com" || /^accounts\.google\.[a-z.]+$/.test(host)) {
      return true;
    }
  } catch (_) {}
  return /^https:\/\/accounts\.(google|youtube)\./i.test(s) || /\/ServiceLogin|\/signin/i.test(s);
}

async function ytExec(tabId, func, args = []) {
  const [r] = await chrome.scripting.executeScript({ world: "MAIN", target: { tabId }, func, args });
  return r ? r.result : undefined;
}

async function ytWaitFor(tabId, func, args = [], timeoutMs = 15000, every = 400) {
  const end = Date.now() + timeoutMs;
  let last = null;
  while (Date.now() < end) {
    last = await ytExec(tabId, func, args).catch(() => null);
    if (last && (last === true || last.ok)) return last;
    await YT_W(every);
  }
  return last || null;
}

function ytTabSerial(tabId, fn) {
  const key = String(tabId || "default");
  const prev = ytTabChains.get(key) || Promise.resolve();
  const next = prev.catch(() => {}).then(fn);
  const tail = next.catch(() => {});
  ytTabChains.set(key, tail);
  tail.then(() => {
    if (ytTabChains.get(key) === tail) ytTabChains.delete(key);
  });
  return next;
}

async function ytDetectEnvironment() {
  const env = {
    browser_connected: false,
    connection_mode: "none",
    platform_os: "unknown",
    capabilities: {
      tabs: false,
      scripting: Boolean(chrome.scripting && typeof chrome.scripting.executeScript === "function"),
      antigem_automation: Boolean(chrome.antigem && typeof chrome.antigem.automation === "function"),
      antigem_upload_files: Boolean(chrome.antigem && typeof chrome.antigem.uploadFiles === "function"),
      antigem_files: Boolean(chrome.antigem && typeof chrome.antigem.readFile === "function" && typeof chrome.antigem.stat === "function"),
      antigem_media: Boolean(chrome.antigem && typeof chrome.antigem.mediaInfo === "function"),
      debugger: Boolean(chrome.debugger && typeof chrome.debugger.attach === "function"),
      cdp_zoom: false
    },
    error: null
  };
  try {
    if (chrome.runtime && typeof chrome.runtime.getPlatformInfo === "function") {
      const pi = await chrome.runtime.getPlatformInfo().catch(() => null);
      if (pi && pi.os) env.platform_os = pi.os;
    }
    const tabs = await chrome.tabs.query({});
    env.browser_connected = true;
    env.capabilities.tabs = true;
    env.tab_count = tabs.length;
    if (tabs.length && typeof chrome.tabs.getZoom === "function") {
      try {
        await chrome.tabs.getZoom(tabs[0].id);
        env.capabilities.cdp_zoom = true;
        env.connection_mode = "android_webview";
      } catch (zErr) {
        const msg = String((zErr && zErr.message) || zErr || "");
        env.connection_mode = /Chrome extension|not available/i.test(msg) ? "pc_chrome_extension" : "android_webview";
      }
    } else {
      env.connection_mode = "connected_no_tabs";
    }
  } catch (err) {
    env.error = String((err && err.message) || err || "Browser not connected");
  }
  return env;
}

async function ytGetLockStorage() {
  const st = await getStorage(["yt_lock_state"]);
  const cur = st.yt_lock_state && typeof st.yt_lock_state === "object" ? st.yt_lock_state : { tabs: {} };
  if (!cur.tabs || typeof cur.tabs !== "object") cur.tabs = {};
  return cur;
}

async function ytSaveLockEntry(tabId, entry) {
  const st = await ytGetLockStorage();
  if (entry) st.tabs[String(tabId)] = entry;
  else delete st.tabs[String(tabId)];
  await setStorage({ yt_lock_state: st });
}

let _ytCachedAndroid = null;
async function ytIsAndroidPlatform() {
  if (_ytCachedAndroid !== null) return _ytCachedAndroid;
  try {
    if (chrome.runtime && typeof chrome.runtime.getPlatformInfo === "function") {
      const pi = await chrome.runtime.getPlatformInfo().catch(() => null);
      if (pi && pi.os) {
        _ytCachedAndroid = String(pi.os).toLowerCase() === "android";
        return _ytCachedAndroid;
      }
    }
  } catch (_) {}
  _ytCachedAndroid = /Android/i.test((typeof navigator !== "undefined" && navigator.userAgent) || "");
  return _ytCachedAndroid;
}

async function ytInstallInPageShield(tabId, { stage = "Studio Guard Active", channelId = null, uploadActive = false, paused = null } = {}) {
  const tab = await chrome.tabs.get(tabId).catch(() => null);
  if (!tab || isGoogleLoginUrl(tab.url)) return { skipped: "google_login_page" };
  const isMobileHost = await ytIsAndroidPlatform();
  return await ytExec(tabId, (opts) => {
    const touchCapable = ("ontouchstart" in window) || ((navigator.maxTouchPoints || 0) > 0);
    const uaMobile = /Android|Mobile|iPhone|iPad/i.test(navigator.userAgent || "");
    const vw = window.innerWidth || 1024;
    const isMobile = Boolean(opts.isMobileHost) || vw < 760 || uaMobile || touchCapable;
    const isPhoneDesktopMode = isMobile && vw >= 760;
    const hudScale = isPhoneDesktopMode ? Math.min(2.2, Math.max(1.35, vw / 480)) : 1;

    const state = window.__agYtDeepLock || {
      token: `${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 7)}`,
      pausedByUser: false,
      unlockedByUser: false,
      dockPosition: "bottom",
      navigating: false,
      uploadActive: false,
      expectedChannelId: opts.channelId || null,
      stage: opts.stage
    };
    state.stage = opts.stage || state.stage;
    if (opts.channelId) state.expectedChannelId = opts.channelId;
    if (typeof opts.uploadActive === "boolean") state.uploadActive = opts.uploadActive;
    if (typeof opts.paused === "boolean") {
      state.pausedByUser = opts.paused;
      if (!opts.paused) state.unlockedByUser = false;
    }
    state.lastHeartbeatAt = Date.now();
    window.__agYtDeepLock = state;

    if (!window.__agYtBeforeUnloadBound) {
      window.__agYtBeforeUnloadBound = true;
      window.addEventListener("beforeunload", (ev) => {
        const s = window.__agYtDeepLock;
        if (s && s.uploadActive && !s.navigating && !s.pausedByUser && !s.unlockedByUser) {
          ev.preventDefault();
          ev.returnValue = "YouTube Studio upload in progress.";
          return ev.returnValue;
        }
      });
    }

    if (isMobile && document.head && !document.getElementById("ag-yt-mobile-fast")) {
      const stFast = document.createElement("style");
      stFast.id = "ag-yt-mobile-fast";
      stFast.textContent = [
        "html, body { overscroll-behavior: none !important; }",
        "ytcp-uploads-dialog, ytcp-uploads-dialog tp-yt-paper-dialog, tp-yt-paper-dialog, ytcp-playlist-dialog, ytcp-text-menu {",
        "  max-width: 98vw !important; touch-action: manipulation !important;",
        "}"
      ].join("\n");
      document.head.appendChild(stFast);
    }

    // Subtle touch interceptor so accidental taps cannot break an active Studio form save
    let blocker = document.getElementById("ag-yt-deep-lock-blocker");
    if (!blocker && document.documentElement) {
      blocker = document.createElement("div");
      blocker.id = "ag-yt-deep-lock-blocker";
      blocker.style.cssText = "position:fixed;inset:0;z-index:2147483644;background:rgba(15,23,42,0.02);pointer-events:auto;touch-action:none;overscroll-behavior:none;-webkit-user-select:none;user-select:none;";
      const swallow = (ev) => {
        const s = window.__agYtDeepLock;
        if (!s || s.pausedByUser || s.unlockedByUser || blocker.dataset.agTapPass === "1") return;
        if (ev && ev.cancelable) ev.preventDefault();
        if (ev) ev.stopPropagation();
      };
      for (const evt of ["touchstart", "touchmove", "touchend", "pointerdown", "pointerup", "mousedown", "click", "wheel"]) {
        blocker.addEventListener(evt, swallow, { passive: false, capture: true });
      }
      document.documentElement.appendChild(blocker);
    }

    let frame = document.getElementById("ag-yt-deep-lock-frame");
    if (!frame && document.documentElement) {
      frame = document.createElement("div");
      frame.id = "ag-yt-deep-lock-frame";
      frame.style.cssText = `position:fixed;inset:0;pointer-events:none;z-index:2147483645;border:${Math.round(2 * hudScale)}px solid rgba(59,130,246,0.5);box-sizing:border-box;transition:border-color 0.25s;`;
      document.documentElement.appendChild(frame);
    }

    const applyPillPosition = (el, pos) => {
      if (!el) return;
      if (pos === "top") {
        el.style.bottom = "auto";
        el.style.top = `${Math.round(8 * hudScale)}px`;
      } else {
        el.style.top = "auto";
        el.style.bottom = `${Math.round(14 * hudScale)}px`;
      }
      el.style.left = "50%";
      el.style.transform = `translateX(-50%) scale(${Math.min(1.5, hudScale).toFixed(2)})`;
      el.style.transformOrigin = pos === "top" ? "top center" : "bottom center";
    };

    const syncVisualState = () => {
      const s = window.__agYtDeepLock;
      const lbl = document.getElementById("ag-yt-deep-lock-text");
      const pauseBtn = document.getElementById("ag-yt-deep-lock-pause");
      const fr = document.getElementById("ag-yt-deep-lock-frame");
      const blk = document.getElementById("ag-yt-deep-lock-blocker");
      if (!s) return;
      if (s.unlockedByUser) {
        if (lbl) lbl.textContent = "Unlocked";
        if (fr) fr.style.borderColor = "rgba(148,163,184,0.35)";
        if (blk) { blk.style.pointerEvents = "none"; blk.style.touchAction = "auto"; blk.style.background = "transparent"; }
      } else if (s.pausedByUser) {
        if (lbl) lbl.textContent = "Paused · Tap Resume";
        if (pauseBtn) {
          pauseBtn.textContent = "Resume";
          pauseBtn.style.background = "#10b981";
        }
        if (fr) fr.style.borderColor = "rgba(250,204,21,0.65)";
        if (blk) { blk.style.pointerEvents = "none"; blk.style.touchAction = "auto"; blk.style.background = "transparent"; }
      } else {
        if (lbl) lbl.textContent = `Studio · ${s.stage}`;
        if (pauseBtn) {
          pauseBtn.textContent = "Pause";
          pauseBtn.style.background = "#3b82f6";
        }
        if (fr) fr.style.borderColor = "rgba(59,130,246,0.5)";
        if (blk && blk.dataset.agTapPass !== "1") {
          blk.style.pointerEvents = "auto";
          blk.style.touchAction = "none";
          blk.style.background = "rgba(15,23,42,0.02)";
        }
      }
    };

    const bindMobileTap = (el, handler) => {
      if (!el || el.__agTapBound) return;
      el.__agTapBound = true;
      let lastFire = 0;
      const run = (e) => {
        if (e && e.cancelable) e.preventDefault();
        if (e) e.stopPropagation();
        const now = Date.now();
        if (now - lastFire < 240) return;
        lastFire = now;
        handler();
      };
      el.addEventListener("pointerup", run, { passive: false });
      el.addEventListener("touchend", run, { passive: false });
      el.addEventListener("click", run, { passive: false });
    };

    let pill = document.getElementById("ag-yt-deep-lock-pill");
    if (!pill && document.documentElement) {
      pill = document.createElement("div");
      pill.id = "ag-yt-deep-lock-pill";
      pill.style.cssText = `position:fixed;z-index:2147483647;display:flex;align-items:center;gap:${isMobile ? 6 : 8}px;max-width:94vw;padding:${isMobile ? "6px 11px" : "6px 12px"};border-radius:999px;background:rgba(15,23,42,0.92);color:#fff;font:600 12px/1.2 -apple-system,BlinkMacSystemFont,Segoe UI,Roboto,sans-serif;box-shadow:0 8px 24px rgba(0,0,0,0.35);border:1px solid rgba(255,255,255,0.18);pointer-events:auto;touch-action:manipulation;user-select:none;-webkit-user-select:none;`;
      applyPillPosition(pill, state.dockPosition);

      const dot = document.createElement("span");
      dot.style.cssText = "width:7px;height:7px;border-radius:999px;background:#3b82f6;flex:0 0 auto;";

      const txt = document.createElement("span");
      txt.id = "ag-yt-deep-lock-text";
      txt.style.cssText = "white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:44vw;";

      const btn = document.createElement("button");
      btn.id = "ag-yt-deep-lock-pause";
      btn.type = "button";
      btn.style.cssText = "background:#ef4444;color:#fff;border:0;border-radius:999px;padding:5px 10px;font:600 11px/1.1 inherit;cursor:pointer;touch-action:manipulation;flex:0 0 auto;";
      bindMobileTap(btn, () => {
        const s = window.__agYtDeepLock;
        if (!s) return;
        s.pausedByUser = !s.pausedByUser;
        if (s.pausedByUser) s.uploadActive = false;
        syncVisualState();
      });

      const dockBtn = document.createElement("button");
      dockBtn.id = "ag-yt-deep-lock-dock";
      dockBtn.type = "button";
      dockBtn.title = "Move Lock Bar";
      dockBtn.textContent = "⇅";
      dockBtn.style.cssText = "background:rgba(255,255,255,0.16);color:#e2e8f0;border:0;border-radius:999px;padding:5px 8px;font:600 11px/1.1 inherit;cursor:pointer;touch-action:manipulation;flex:0 0 auto;";
      bindMobileTap(dockBtn, () => {
        const s = window.__agYtDeepLock;
        if (!s) return;
        s.dockPosition = s.dockPosition === "bottom" ? "top" : "bottom";
        applyPillPosition(pill, s.dockPosition);
      });

      const unlockBtn = document.createElement("button");
      unlockBtn.id = "ag-yt-deep-lock-unlock";
      unlockBtn.type = "button";
      unlockBtn.title = "Release AI Lock";
      unlockBtn.textContent = "Unlock";
      unlockBtn.style.cssText = "background:rgba(255,255,255,0.16);color:#fca5a5;border:0;border-radius:999px;padding:5px 9px;font:600 11px/1.1 inherit;cursor:pointer;touch-action:manipulation;flex:0 0 auto;";
      bindMobileTap(unlockBtn, () => {
        if (window.__agYtDeepLock) {
          window.__agYtDeepLock.pausedByUser = true;
          window.__agYtDeepLock.unlockedByUser = true;
          window.__agYtDeepLock.uploadActive = false;
        }
        try { window.__agYtShieldObserver && window.__agYtShieldObserver.disconnect(); } catch (_) {}
        document.getElementById("ag-yt-mobile-fast")?.remove();
        document.getElementById("ag-yt-deep-lock-blocker")?.remove();
        document.getElementById("ag-yt-deep-lock-frame")?.remove();
        document.getElementById("ag-yt-deep-lock-pill")?.remove();
      });

      pill.appendChild(dot);
      pill.appendChild(txt);
      pill.appendChild(btn);
      pill.appendChild(dockBtn);
      pill.appendChild(unlockBtn);
      document.documentElement.appendChild(pill);
    } else if (pill) {
      applyPillPosition(pill, state.dockPosition);
    }
    syncVisualState();

    // SPA persistence guard: re-attach shield nodes if Studio clears documentElement children
    if (!window.__agYtShieldObserver && typeof MutationObserver === "function" && document.documentElement) {
      try {
        window.__agYtShieldObserver = new MutationObserver(() => {
          const s = window.__agYtDeepLock;
          if (!s || s.unlockedByUser) return;
          if (blocker && !blocker.isConnected) document.documentElement.appendChild(blocker);
          if (frame && !frame.isConnected) document.documentElement.appendChild(frame);
          if (pill && !pill.isConnected) document.documentElement.appendChild(pill);
        });
        window.__agYtShieldObserver.observe(document.documentElement, { childList: true });
      } catch (_) {}
    }

    return {
      ok: true,
      token: state.token,
      pausedByUser: state.pausedByUser,
      unlockedByUser: state.unlockedByUser,
      stage: state.stage,
      mobileMode: isMobile,
      phoneDesktopMode: isPhoneDesktopMode,
      touchBlockerActive: !state.pausedByUser && !state.unlockedByUser,
      hudScale: Number(hudScale.toFixed(2)),
      dockPosition: state.dockPosition
    };
  }, [{ stage, channelId, uploadActive, paused, isMobileHost }]).catch((e) => ({ ok: false, error: e.message }));
}

async function ytWithBlockerPass(tabId, fn) {
  const setPass = async (pass) => {
    await ytExec(tabId, (p) => {
      const blk = document.getElementById("ag-yt-deep-lock-blocker");
      const pill = document.getElementById("ag-yt-deep-lock-pill");
      const s = window.__agYtDeepLock;
      if (blk) {
        blk.dataset.agTapPass = p ? "1" : "0";
        if (p) {
          blk.style.pointerEvents = "none";
        } else if (s && !s.pausedByUser && !s.unlockedByUser) {
          blk.style.pointerEvents = "auto";
        }
      }
      if (pill) {
        pill.style.pointerEvents = p ? "none" : "auto";
      }
    }, [pass]).catch(() => {});
  };
  await setPass(true);
  try {
    return await fn();
  } finally {
    await setPass(false);
  }
}

async function ytRemoveInPageShield(tabId) {
  await ytExec(tabId, () => {
    if (window.__agYtDeepLock) {
      window.__agYtDeepLock.uploadActive = false;
      window.__agYtDeepLock.navigating = false;
    }
    try { window.__agYtShieldObserver && window.__agYtShieldObserver.disconnect(); } catch (_) {}
    delete window.__agYtShieldObserver;
    document.getElementById("ag-yt-mobile-fast")?.remove();
    document.getElementById("ag-yt-deep-lock-blocker")?.remove();
    document.getElementById("ag-yt-deep-lock-frame")?.remove();
    document.getElementById("ag-yt-deep-lock-pill")?.remove();
    delete window.__agYtDeepLock;
    return true;
  }).catch(() => {});
}

async function ytDeepLockSetNavigating(tabId, navigating) {
  await ytExec(tabId, (flag) => {
    if (window.__agYtDeepLock) window.__agYtDeepLock.navigating = !!flag;
    return true;
  }, [navigating]).catch(() => {});
}

async function ytDeepLockAssert(tabId, expectedChannelId = null) {
  const tab = await chrome.tabs.get(tabId).catch(() => null);
  if (!tab) throw new Error("YouTube Studio tab was closed during automation.");
  if (isGoogleLoginUrl(tab.url)) {
    const err = new Error("Google sign-in redirect detected during automation. Please sign in and retry.");
    err.code = "LOGIN_REQUIRED";
    err.needsUserInput = true;
    err.userMessage = "You need to sign in to your Google / YouTube account in the AntiGem browser before continuing.";
    err.askUser = [{ id: "login", question: "Please sign in to Google / YouTube in the browser tab and tell me when ready.", options: ["I signed in — continue", "Cancel"] }];
    throw err;
  }
  const state = await ytExec(tabId, () => ({
    url: location.href,
    shield: window.__agYtDeepLock || null
  })).catch(() => null);
  if (state && state.shield && state.shield.unlockedByUser) {
    await ytDeepLockRelease(tabId, { forceUnlock: true }).catch(() => {});
    const err = new Error("Automation stopped because user unlocked the tab via phone AI Lock controls.");
    err.code = "USER_UNLOCKED_LOCK";
    err.needsUserInput = true;
    err.userMessage = "You unlocked and stopped the YouTube Studio automation from the screen controls. Tell me if you want me to resume.";
    throw err;
  }
  if (state && state.shield && state.shield.pausedByUser) {
    const err = new Error("Automation paused by user via Deep AI Lock shield. Tap 'Resume AI' or call yt_lock_tab { action: 'resume' }.");
    err.code = "USER_PAUSED_LOCK";
    err.needsUserInput = true;
    err.userMessage = "You paused the YouTube Studio automation. Tap 'Resume AI' on screen or tell me to continue when you're ready.";
    err.askUser = [{ id: "resume_lock", question: "YouTube Studio automation is paused. Resume now?", options: ["Yes, resume automation", "Keep paused / Cancel"] }];
    throw err;
  }
  if (state && !state.shield) {
    const ledger = await ytGetLockStorage();
    const entry = ledger.tabs && ledger.tabs[String(tabId)];
    if (entry || ytExplicitLocks.has(tabId)) {
      await ytInstallInPageShield(tabId, {
        stage: (entry && entry.stage) || "Deep AI Lock Active",
        channelId: expectedChannelId || (entry && entry.channelId) || null,
        uploadActive: true
      }).catch(() => {});
    }
  }
  const liveUrl = (state && state.url) || tab.url || "";
  const activeChannelMatch = liveUrl.match(/\/channel\/(UC[a-zA-Z0-9_-]+)/);
  const activeCid = activeChannelMatch ? activeChannelMatch[1] : null;
  const cfg = await ytGetSafetyConfig().catch(() => YT_DEFAULT_SAFETY);
  if (ytIsChannelBlocked(cfg, activeCid || expectedChannelId || "", "", "")) {
    const err = new Error(`Target YouTube channel (${activeCid || expectedChannelId}) is blocked by user safety policy.`);
    err.code = "CHANNEL_BLOCKED_BY_USER";
    err.needsUserInput = true;
    err.userMessage = `Channel "${activeCid || expectedChannelId}" is on your blocked list in safety settings, so I stopped before touching it. Switch to an allowed channel in the browser or update your safety list.`;
    throw err;
  }
  if (expectedChannelId) {
    if (activeCid && activeCid !== expectedChannelId) {
      const err = new Error(`Active channel switched in tab (${activeCid} != confirmed ${expectedChannelId}). Aborting safely.`);
      err.code = "CHANNEL_DRIFT";
      err.needsUserInput = true;
      err.userMessage = `The active YouTube channel in the browser switched unexpectedly (now ${activeCid}, expected ${expectedChannelId}), so I stopped safely. Switch back to the channel you want to upload to and confirm.`;
      throw err;
    }
  }
  return { ok: true, url: liveUrl, shield: state ? state.shield : null };
}

async function ytDeepLockAcquire(tabId, { reason = "YouTube Studio Automation", stage = "Locking Studio Tab", channelId = null, uploadActive = false, explicit = false, forceResume = false } = {}) {
  const tab = await chrome.tabs.get(tabId).catch(() => null);
  if (!tab) throw new Error(`Tab ${tabId} not found.`);
  if (isGoogleLoginUrl(tab.url)) {
    const err = new Error("Cannot lock Google sign-in page. Sign in first, then recheck yt_status.");
    err.code = "LOGIN_REQUIRED";
    err.needsUserInput = true;
    err.userMessage = "You need to sign in to Google / YouTube in the browser first before I can continue.";
    throw err;
  }
  if (chrome.antigem && chrome.antigem.automation) {
    await chrome.antigem.automation({ tabId, busy: true, locked: true }).catch(() => {});
  }
  if (explicit) ytExplicitLocks.add(tabId);
  const shield = await ytInstallInPageShield(tabId, {
    stage,
    channelId,
    uploadActive,
    ...(forceResume ? { paused: false } : {})
  });
  await ytSaveLockEntry(tabId, {
    tabId,
    url: tab.url || "",
    channelId: channelId || null,
    reason,
    stage,
    explicit: explicit || ytExplicitLocks.has(tabId),
    lockedAt: Date.now()
  });
  return { ok: true, tab_id: tabId, locked: true, stage, shield };
}

async function ytDeepLockUpdateStage(tabId, stage, { uploadActive } = {}) {
  await ytInstallInPageShield(tabId, { stage, uploadActive }).catch(() => {});
  const st = await ytGetLockStorage();
  if (st.tabs[String(tabId)]) {
    st.tabs[String(tabId)].stage = stage;
    if (typeof uploadActive === "boolean") st.tabs[String(tabId)].uploadActive = uploadActive;
    await setStorage({ yt_lock_state: st });
  }
}

async function ytDeepLockRelease(tabId, { forceUnlock = false } = {}) {
  const keepNativeLock = !forceUnlock && ytExplicitLocks.has(tabId);
  if (forceUnlock) ytExplicitLocks.delete(tabId);
  await ytRemoveInPageShield(tabId);
  try {
    if (chrome.antigem && chrome.antigem.automation) {
      await chrome.antigem.automation(keepNativeLock ? { tabId, busy: false } : { tabId, locked: false, busy: false });
    }
  } catch (_) {}
  if (!keepNativeLock) await ytSaveLockEntry(tabId, null);
}

async function ytLock(tabId, on) {
  if (on) return ytDeepLockAcquire(tabId, { stage: "Active Session" });
  return ytDeepLockRelease(tabId, { forceUnlock: false });
}

async function ytRunWithDbg(tabId, dbgMode, fn) {
  if (!dbgMode) return await fn(false);
  if (dbgMode === true) return await fn(true);
  const attached = await ensureDebuggerAttached(tabId);
  if (!attached) return await fn(false);
  try {
    return await fn(true);
  } finally {
    await releaseDebugger(tabId);
  }
}

let ytBatchDepth = 0;
async function ytSession(tabId, fn, opts = {}) {
  return ytTabSerial(tabId, async () => {
    const dbgToken = opts.lazyDebugger !== false ? "lazy" : await ensureDebuggerAttached(tabId);
    if (ytBatchDepth > 0) {
      try { return await fn(dbgToken); } finally { if (dbgToken === true) await releaseDebugger(tabId); }
    }
    await ytDeepLockAcquire(tabId, {
      reason: opts.reason || "YouTube Studio Session",
      stage: opts.stage || "Preparing Studio",
      channelId: opts.channelId || null,
      uploadActive: Boolean(opts.uploadActive)
    });
    const hb = setInterval(() => {
      chrome.antigem && chrome.antigem.automation && chrome.antigem.automation({ tabId, busy: true, locked: true }).catch(() => {});
    }, 10000);
    try {
      return await fn(dbgToken);
    } finally {
      clearInterval(hb);
      if (dbgToken === true) await releaseDebugger(tabId);
      await ytDeepLockRelease(tabId, { forceUnlock: false });
    }
  });
}

const ytCdp = (tabId, m, p = {}) => chrome.debugger.sendCommand({ tabId }, m, p);

async function ytKey(tabId, key) {
  const map = { Enter: [13, "\r", "Enter"], Tab: [9, "", "Tab"], Escape: [27, "", "Escape"], Backspace: [8, "", "Backspace"], ",": [188, ",", "Comma"] };
  const [code, text, domCode] = map[key] || [0, "", key];
  await ytCdp(tabId, "Input.dispatchKeyEvent", {
    type: "keyDown", key, code: domCode, windowsVirtualKeyCode: code, nativeVirtualKeyCode: code, text: text || undefined
  });
  await ytCdp(tabId, "Input.dispatchKeyEvent", {
    type: "keyUp", key, code: domCode, windowsVirtualKeyCode: code, nativeVirtualKeyCode: code
  });
}

async function ytSelectAll(tabId) {
  // Send both Ctrl+A (modifiers=2) and Meta+A (modifiers=4) across Linux/Android/macOS WebViews
  for (const mod of [2, 4]) {
    await ytCdp(tabId, "Input.dispatchKeyEvent", {
      type: "keyDown", key: "a", code: "KeyA", modifiers: mod, windowsVirtualKeyCode: 65, nativeVirtualKeyCode: 65
    }).catch(() => {});
    await ytCdp(tabId, "Input.dispatchKeyEvent", {
      type: "keyUp", key: "a", code: "KeyA", modifiers: mod, windowsVirtualKeyCode: 65, nativeVirtualKeyCode: 65
    }).catch(() => {});
  }
}

const ytType = (tabId, text) => ytCdp(tabId, "Input.insertText", { text });

/**
 * Finds or opens the YouTube Studio tab.
 */
async function ytEnsureTab(url = YT_ORIGIN, { navigate = true } = {}) {
  let tab = null;
  try {
    const tabs = await chrome.tabs.query({});
    tab = tabs.find((t) => isYouTubeStudioUrl(t.url || t.pendingUrl));
    if (!tab) {
      tab = tabs.find((t) => isGoogleLoginUrl(t.url || t.pendingUrl) && /youtube/i.test(t.url || t.pendingUrl || ""));
    }
  } catch (_) {}
  if (!tab) {
    tab = await chrome.tabs.create({ url, active: true });
    await waitForTabComplete(tab.id, 25000).catch(() => {});
    await YT_W(350);
    return await chrome.tabs.get(tab.id).catch(() => tab);
  }
  if (!tab.active) tab = await chrome.tabs.update(tab.id, { active: true });
  if (navigate && url) {
    const live = await ytExec(tab.id, () => location.href).catch(() => tab.url);
    if (live !== url) await ytNavigate(tab.id, url);
  }
  return await chrome.tabs.get(tab.id).catch(() => tab);
}

/**
 * Navigates the Studio tab cleanly across both PC Chrome Extension (tabs.update) and Android WebView (on-demand CDP fallback).
 */
async function ytNavigate(tabId, url) {
  await ytDeepLockSetNavigating(tabId, true);
  const currentTab = await chrome.tabs.get(tabId).catch(() => null);
  const skipDbg = currentTab && isGoogleLoginUrl(currentTab.url);
  let dbg = false;
  const onEv = (src, method) => {
    if (src && src.tabId === tabId && method === "Page.javascriptDialogOpening") {
      chrome.debugger.sendCommand({ tabId }, "Page.handleJavaScriptDialog", { accept: true }).catch(() => {});
    }
  };
  try {
    for (let attempt = 0; attempt < 3; attempt++) {
      // Clear any in-page beforeunload trap before navigating
      await ytExec(tabId, () => {
        if (window.__agYtDeepLock) window.__agYtDeepLock.navigating = true;
      }).catch(() => {});
      let navigated = false;
      if (attempt === 0) {
        await chrome.tabs.update(tabId, { url }).catch(() => {});
        navigated = true;
      } else if (!skipDbg && !dbg) {
        dbg = await ensureDebuggerAttached(tabId);
        if (dbg) {
          chrome.debugger.onEvent.addListener(onEv);
          await chrome.debugger.sendCommand({ tabId }, "Page.enable", {}).catch(() => {});
        }
      }
      if (!navigated && dbg) {
        try {
          await chrome.debugger.sendCommand({ tabId }, "Page.navigate", { url });
          navigated = true;
        } catch (_) {
          navigated = false;
        }
      }
      if (!navigated) {
        await chrome.tabs.update(tabId, { url });
      }
      await YT_W(350);
      await waitForTabComplete(tabId, 25000).catch(() => {});
      await YT_W(350);
      const cur = await ytExec(tabId, () => location.href).catch(async () => {
        const t = await chrome.tabs.get(tabId).catch(() => null);
        return (t && t.url) || "";
      });
      let targetPath = "";
      try { targetPath = new URL(url).pathname.replace(/\/+$/, ""); } catch (_) {}
      const reachedTarget = cur && (
        cur.startsWith(url) ||
        isGoogleLoginUrl(cur) ||
        (targetPath && cur.includes(targetPath)) ||
        (!targetPath && isYouTubeStudioUrl(cur))
      );
      if (reachedTarget) break;
    }
  } finally {
    await ytDeepLockSetNavigating(tabId, false);
    const ledger = await ytGetLockStorage().catch(() => ({ tabs: {} }));
    const entry = ledger.tabs && ledger.tabs[String(tabId)];
    if (entry || ytExplicitLocks.has(tabId)) {
      await ytInstallInPageShield(tabId, {
        stage: (entry && entry.stage) || "Protected AI Control",
        channelId: (entry && entry.channelId) || null,
        uploadActive: Boolean(entry && entry.uploadActive)
      }).catch(() => {});
    }
    if (dbg) {
      chrome.debugger.onEvent.removeListener(onEv);
      await releaseDebugger(tabId);
    }
  }
}

/**
 * Diagnostic: compact Shadow-DOM-aware dump of visible controls/inputs/dialogs in YouTube Studio.
 */
async function ytInspect(args = {}) {
  const url = args.url
    ? (String(args.url).startsWith("http") ? args.url : `${YT_ORIGIN}${args.url}`)
    : null;
  const tab = await ytEnsureTab(url || YT_ORIGIN, { navigate: !!url });
  if (args.wait_ms) await YT_W(Math.min(15000, +args.wait_ms));
  if (args.click_text) {
    await ytExec(tab.id, (t) => {
      const re = new RegExp(t, "i");
      const out = [];
      const walk = (root) => {
        if (!root) return;
        for (const el of root.querySelectorAll('ytcp-button,tp-yt-paper-button,tp-yt-paper-item,tp-yt-paper-radio-button,button,[role="button"],[role="tab"],[role="menuitem"],a,label')) {
          out.push(el);
        }
        const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
        let n = tw.currentNode;
        while (n) { if (n.shadowRoot) walk(n.shadowRoot); n = tw.nextNode(); }
      };
      walk(document);
      const el = out.find((e) => re.test((e.getAttribute("aria-label") || e.innerText || e.textContent || "").trim()));
      if (el) el.click();
      return !!el;
    }, [args.click_text]);
    await YT_W(+args.after_click_ms || 2000);
  }
  const data = await ytExec(tab.id, (flt, max) => {
    const vis = (el) => {
      const b = el.getBoundingClientRect();
      const s = getComputedStyle(el);
      return b.width > 2 && b.height > 2 && s.visibility !== "hidden" && s.display !== "none";
    };
    const re = flt ? new RegExp(flt, "i") : null;
    const items = [];
    const seen = new Set();
    const sel = 'ytcp-button,tp-yt-paper-button,tp-yt-paper-item,tp-yt-paper-radio-button,tp-yt-paper-checkbox,ytcp-checkbox-lit,ytcp-form-select,button,[role="button"],[role="tab"],[role="menuitem"],[role="radio"],[role="checkbox"],[role="option"],input,textarea,[contenteditable="true"],[role="textbox"]';
    const walk = (root) => {
      if (!root || items.length >= max) return;
      for (const el of root.querySelectorAll(sel)) {
        if (seen.has(el)) continue;
        seen.add(el);
        const isFile = el.tagName === "INPUT" && el.type === "file";
        if (!isFile && !vis(el)) continue;
        const label = (el.getAttribute("aria-label") || el.getAttribute("placeholder") || el.innerText || el.value || el.id || "").replace(/\s+/g, " ").trim().slice(0, 75);
        if (re && !re.test(label) && !isFile && !re.test(el.id || "")) continue;
        const b = el.getBoundingClientRect();
        items.push({
          tag: el.tagName.toLowerCase(),
          id: el.id || undefined,
          name: el.getAttribute("name") || undefined,
          role: el.getAttribute("role") || undefined,
          type: el.type || undefined,
          label,
          accept: isFile ? el.getAttribute("accept") : undefined,
          checked: el.getAttribute("aria-checked") || (el.checked ? "true" : undefined),
          disabled: el.getAttribute("aria-disabled") === "true" || el.disabled || undefined,
          xy: [Math.round(b.left), Math.round(b.top)]
        });
        if (items.length >= max) break;
      }
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n && items.length < max) { if (n.shadowRoot) walk(n.shadowRoot); n = tw.nextNode(); }
    };
    walk(document);
    return { url: location.href, title: document.title, viewport: [innerWidth, innerHeight], items };
  }, [args.filter || "", Math.min(350, +args.max || 140)]);
  return { success: true, tab_id: tab.id, ...data };
}

async function ytCdpEval(tabId, expression, { returnByValue = true, awaitPromise = true } = {}) {
  const ok = await ensureDebuggerAttached(tabId);
  if (!ok) throw new Error("Could not attach debugger to the YouTube Studio tab.");
  try {
    const r = await chrome.debugger.sendCommand({ tabId }, "Runtime.evaluate", {
      expression, returnByValue, awaitPromise, userGesture: true
    });
    if (r && r.exceptionDetails) {
      throw new Error((r.exceptionDetails.exception && r.exceptionDetails.exception.description) || r.exceptionDetails.text || "evaluate failed");
    }
    return r && r.result;
  } finally {
    await releaseDebugger(tabId);
  }
}

async function ytEvalTool(args = {}) {
  const tab = await ytEnsureTab(args.url || YT_ORIGIN, { navigate: !!args.url });
  const r = await ytCdpEval(tab.id, String(args.expression || "location.href"));
  return { success: true, tab_id: tab.id, value: r ? (r.value !== undefined ? r.value : r.description) : null };
}

// ===========================================================================
// Channel Status & Discovery
// ===========================================================================

async function ytDismissMobileStudioInterstitial(tabId) {
  const clicked = await ytExec(tabId, () => {
    const bodyTxt = (document.body ? document.body.innerText : "") || "";
    const looksLikeAppGate = /get the app|try the youtube studio app|open the youtube studio app|continue to studio|use youtube studio on the web/i.test(bodyTxt);
    if (!looksLikeAppGate) return { dismissed: false };
    const re = /^(continue to studio|continue to web|use youtube studio on the web|continue in browser|not now)$/i;
    const walk = (root, out = []) => {
      if (!root) return out;
      try { out.push(...root.querySelectorAll('a, button, ytcp-button, tp-yt-paper-button, ytm-button-renderer, [role="button"]')); } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) walk(n.shadowRoot, out); n = tw.nextNode(); }
      return out;
    };
    for (const el of walk(document)) {
      const b = el.getBoundingClientRect();
      if (b.width < 10 || b.height < 10) continue;
      const t = (el.getAttribute("aria-label") || el.innerText || el.textContent || "").replace(/\s+/g, " ").trim();
      if (re.test(t) || /continue to studio/i.test(t)) {
        try { el.click(); return { dismissed: true, label: t }; } catch (_) {}
      }
    }
    return { dismissed: false };
  }).catch(() => ({ dismissed: false }));
  if (clicked && clicked.dismissed) {
    await YT_W(1200);
    await waitForTabComplete(tabId, 12000).catch(() => {});
  }
  return clicked || { dismissed: false };
}

async function ytGetChannelProfile(channelId) {
  if (!channelId) return null;
  const st = await getStorage(["yt_channel_profiles"]);
  const map = (st.yt_channel_profiles && typeof st.yt_channel_profiles === "object") ? st.yt_channel_profiles : {};
  return map[channelId] || null;
}

async function ytChannelProfileTool(args = {}) {
  const action = String(args.action || (Object.keys(args).some((k) => !["action", "channel_id"].includes(k) && args[k] !== undefined) ? "set" : "get")).toLowerCase();
  const st = await getStorage(["yt_default_channel", "yt_channel_profiles"]);
  const channelId = args.channel_id || (st.yt_default_channel && st.yt_default_channel.channel_id);
  if (!channelId) {
    throw new Error("No active YouTube channel detected. Call yt_status first.");
  }
  const map = (st.yt_channel_profiles && typeof st.yt_channel_profiles === "object") ? { ...st.yt_channel_profiles } : {};
  if (action === "clear") {
    delete map[channelId];
    await setStorage({ yt_channel_profiles: map });
    return { success: true, channel_id: channelId, profile: null, cleared: true };
  }
  if (action === "set") {
    const prev = map[channelId] || {};
    const fields = [
      "niche", "brand_tone", "tone", "default_language", "language", "geo",
      "audience_persona", "target_audience", "default_category",
      "default_made_for_kids", "default_altered_content", "default_comments_mode",
      "default_hashtags", "signature_links", "cadence",
      "preferred_schedule_days", "preferred_schedule_times",
      "default_visibility", "notes", "brand_notes",
      "channel_name", "handle", "country", "channel_description",
      "channel_keywords", "default_tags", "feature_eligibility"
    ];
    const next = { ...prev, channel_id: channelId, updated_at: new Date().toISOString() };
    for (const f of fields) {
      if (args[f] !== undefined) next[f] = args[f];
    }
    if (args.tone !== undefined && args.brand_tone === undefined) next.brand_tone = args.tone;
    if (args.brand_tone !== undefined && args.tone === undefined) next.tone = args.brand_tone;
    if (args.language !== undefined && args.default_language === undefined) next.default_language = args.language;
    if (args.default_language !== undefined && args.language === undefined) next.language = args.default_language;
    if (args.target_audience !== undefined && args.audience_persona === undefined) next.audience_persona = args.target_audience;
    if (args.audience_persona !== undefined && args.target_audience === undefined) next.target_audience = args.audience_persona;
    if (args.brand_notes !== undefined && args.notes === undefined) next.notes = args.brand_notes;
    if (args.notes !== undefined && args.brand_notes === undefined) next.brand_notes = args.notes;
    map[channelId] = next;
    await setStorage({ yt_channel_profiles: map });
    return { success: true, channel_id: channelId, profile: next, updated: true };
  }
  return { success: true, channel_id: channelId, profile: map[channelId] || null };
}

async function ytStatus({ openBrowser = true, confirmChannel = false } = {}) {
  const st = await getStorage(["yt_default_channel", "yt_confirmed_channel_id", "yt_channel_profiles"]);
  const cached = st.yt_default_channel || null;
  let confirmedId = st.yt_confirmed_channel_id || null;
  const profiles = (st.yt_channel_profiles && typeof st.yt_channel_profiles === "object") ? st.yt_channel_profiles : {};
  const startUrl = YT_ORIGIN;

  let tab = null;
  if (openBrowser) {
    tab = await ytEnsureTab(startUrl, { navigate: false });
    const live = await ytExec(tab.id, () => location.href).catch(() => "");
    if (!isYouTubeStudioUrl(live) && !isGoogleLoginUrl(live)) {
      await ytNavigate(tab.id, startUrl);
    }
    await ytDismissMobileStudioInterstitial(tab.id).catch(() => {});
  } else {
    const tabs = await chrome.tabs.query({}).catch(() => []);
    tab = tabs.find((t) => isYouTubeStudioUrl(t.url || t.pendingUrl) || isGoogleLoginUrl(t.url || t.pendingUrl)) || null;
    if (!tab) {
      return {
        opened: false,
        logged_in: null,
        channel_connected: null,
        channel_confirmed: false,
        default_channel: cached,
        channel_profile: cached && cached.channel_id ? (profiles[cached.channel_id] || null) : null
      };
    }
  }

  const probeTabStatus = () => ytWaitFor(tab.id, () => {
    const u = location.href;
    if (/accounts\.google\.com|ServiceLogin|\/signin/i.test(u)) {
      return { ok: true, logged_in: false, needs_channel_creation: false, url: u, reason: "google_login_redirect" };
    }
    const bodyTxt = (document.body ? document.body.innerText : "") || "";
    if (/Sign in to continue|Choose an account|Use your Google Account/i.test(bodyTxt) && !/studio\.youtube\.com\/channel\//i.test(u)) {
      return { ok: true, logged_in: false, needs_channel_creation: false, url: u, reason: "signin_screen" };
    }
    if (/you don['’]t have permission to view this page|return to studio/i.test(bodyTxt) || /^Oops\b/i.test(document.title || "")) {
      return { ok: true, no_permission: true, logged_in: true, url: u };
    }

    const walkFind = (selectors, root = document) => {
      for (const s of selectors) {
        try { const d = root.querySelector(s); if (d) return d; } catch (_) {}
      }
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) {
        if (n.shadowRoot) { const r = walkFind(selectors, n.shadowRoot); if (r) return r; }
        n = tw.nextNode();
      }
      return null;
    };

    const needsChannelCreation = Boolean(
      /channel_create|create_channel/i.test(u) ||
      (/Create a channel|How you'll appear|You don't have a YouTube channel|Your channel is being created/i.test(bodyTxt) && !/studio\.youtube\.com\/channel\/UC/i.test(u)) ||
      walkFind(["ytd-channel-creation-dialog-renderer", "#create-channel-button"])
    );

    let channelId = (u.match(/\/channel\/(UC[a-zA-Z0-9_-]+)/) || [])[1] || null;
    try {
      if (!channelId && window.ytcfg && typeof window.ytcfg.get === "function") {
        channelId = window.ytcfg.get("CHANNEL_ID") || null;
      }
    } catch (_) {}
    if (!channelId) {
      for (const s of document.querySelectorAll("script")) {
        const m = (s.textContent || "").match(/"(?:CHANNEL_ID|channelId)"\s*:\s*"(UC[a-zA-Z0-9_-]+)"/);
        if (m) { channelId = m[1]; break; }
      }
    }

    const nameEl = walkFind(["#entity-name", "#channel-title", "ytcp-entity-page-header .entity-name", "ytcp-navigation-drawer #entity-name"]);
    let channelName = nameEl ? (nameEl.textContent || "").trim() : null;
    if (!channelName && document.title && document.title.includes("YouTube Studio")) {
      const parts = document.title.split(" - ").map((p) => p.trim());
      if (parts.length >= 3 && !/dashboard|content|channel/i.test(parts[1])) channelName = parts[1];
    }
    const handleEl = walkFind(["#channel-handle", ".entity-handle", "ytcp-entity-page-header .secondary-title"]);
    const handle = handleEl ? (handleEl.textContent || "").trim() : null;
    const avatarEl = walkFind(["#avatar-btn img", "#entity-image", "ytcp-entity-page-header img"]);
    const avatarUrl = avatarEl ? avatarEl.src : null;

    if (needsChannelCreation || channelId || channelName || /studio\.youtube\.com/i.test(u)) {
      if (!needsChannelCreation && !channelId && !channelName && document.readyState !== "complete") return null;
      const isSignedIn = Boolean(
        needsChannelCreation || channelId || channelName || walkFind(["#create-icon", "ytcp-button#create-icon", "#avatar-btn"])
      );
      return {
        ok: true,
        logged_in: isSignedIn,
        needs_channel_creation: needsChannelCreation,
        channel_id: channelId,
        channel_name: channelName || (channelId ? "YouTube Creator" : null),
        handle: handle || null,
        avatar_url: avatarUrl || null,
        url: u
      };
    }
    return null;
  }, [], 12000, 300);

  let info = await probeTabStatus();
  if (info && info.no_permission) {
    try { await chrome.storage.local.remove(["yt_default_channel", "yt_confirmed_channel_id"]); } catch (_) {}
    confirmedId = null;
    if (openBrowser) {
      await ytNavigate(tab.id, YT_ORIGIN);
      info = await probeTabStatus();
    } else {
      info = null;
    }
  }

  if (info && info.logged_in && !info.no_permission) {
    const cfg = await ytGetSafetyConfig();
    const resolvedId = info.channel_id || (!info.needs_channel_creation && cached && cached.channel_id) || null;
    if (ytIsChannelBlocked(cfg, resolvedId, info.channel_name, info.handle)) {
      if (cached && ytIsChannelBlocked(cfg, cached.channel_id, cached.channel_name, cached.handle)) {
        await chrome.storage.local.remove(["yt_default_channel", "yt_confirmed_channel_id"]).catch(() => {});
      }
      return {
        tab_id: tab.id,
        opened: true,
        logged_in: true,
        channel_connected: false,
        channel_confirmed: false,
        channel_blocked: true,
        channel_id: resolvedId,
        channel_name: info.channel_name || null,
        handle: info.handle || null,
        url: info.url,
        action_required: "CHANNEL_BLOCKED_BY_USER",
        needs_user_input: true,
        stop_loop: true,
        user_message: `The open YouTube Studio tab is signed into blocked channel "${info.channel_name || resolvedId}". Please switch to another channel in the browser or unblock it in safety settings.`,
        message: `Connected channel "${info.channel_name || resolvedId}" is blocked by user policy (blocked_channels). Switch to a non-personal channel in the browser and recheck.`,
        agent_instruction: "Tell the user simply that this channel is currently in their blocked list and ask them to switch channels in the browser.",
        ask_user: {
          question: `The open Studio tab is signed into blocked personal channel "${info.channel_name || resolvedId}". Switch accounts before continuing?`,
          options: ["Switch YouTube channel in browser", "Cancel"]
        }
      };
    }
    const channelConnected = Boolean(!info.needs_channel_creation && resolvedId && /^UC[a-zA-Z0-9_-]{10,}$/.test(resolvedId));

    if (!channelConnected) {
      return {
        tab_id: tab.id,
        opened: true,
        logged_in: true,
        channel_connected: false,
        channel_confirmed: false,
        channel_id: null,
        channel_name: null,
        handle: null,
        url: info.url,
        action_required: "CHANNEL_NOT_CONNECTED",
        needs_user_input: true,
        stop_loop: true,
        user_message: "You're signed into Google, but no YouTube channel exists or is selected on this account yet. Would you like me to create one for you, or do you want to switch accounts?",
        message: "Signed in to Google, but no active YouTube channel is connected. Please create or select your YouTube channel in the open browser tab, or switch accounts.",
        agent_instruction: "Tell the user simply that no YouTube channel was found on this Google account, and ask whether to create a new channel now (with yt_setup_channel) or switch accounts.",
        ask_user: {
          question: "You are signed in to Google, but no active YouTube channel is connected yet. What would you like to do?",
          options: ["Create a new YouTube channel for me", "I connected/created my channel — recheck", "Switch Google account / channel", "Cancel"]
        }
      };
    }

    const ch = {
      channel_id: resolvedId,
      channel_name: info.channel_name || (cached && cached.channel_name) || "YouTube Creator",
      handle: info.handle || null,
      url: `${YT_ORIGIN}/channel/${resolvedId}`
    };
    await setStorage({ yt_default_channel: ch });

    if (confirmChannel) {
      confirmedId = resolvedId;
      await setStorage({ yt_confirmed_channel_id: confirmedId });
    }
    const isConfirmed = Boolean(confirmedId && confirmedId === resolvedId);
    const channelProfile = profiles[resolvedId] || null;

    return {
      tab_id: tab.id,
      opened: true,
      ready: isConfirmed,
      logged_in: true,
      channel_connected: true,
      channel_confirmed: isConfirmed,
      ...ch,
      channel_profile: channelProfile,
      url: info.url,
      ...(isConfirmed
        ? {}
        : {
            needs_user_input: true,
            action_required: "CHANNEL_CONFIRMATION_REQUIRED",
            user_message: `I found YouTube channel "${ch.channel_name}" (${ch.handle || ch.channel_id}). Please confirm if you want me to use this channel.`,
            ask_user: {
              question: `YouTube login detected and connected to channel "${ch.channel_name}" (${ch.handle || ch.channel_id}). Continue with this channel?`,
              options: [`Yes, continue with ${ch.channel_name}`, "Switch to another YouTube channel"]
            }
          })
    };
  }

  return {
    tab_id: tab ? tab.id : null,
    opened: !!tab,
    logged_in: false,
    channel_connected: false,
    channel_confirmed: false,
    url: (info && info.url) || (tab && tab.url) || YT_ORIGIN,
    action_required: "LOGIN_REQUIRED",
    needs_user_input: true,
    stop_loop: true,
    user_message: "Please sign in to your Google / YouTube Studio account in the open AntiGem browser tab, then let me know when you're ready.",
    message: "YouTube Studio is open in the AntiGem browser. Please sign in to your Google / YouTube account once in that tab, then reply 'continue'.",
    agent_instruction: "Tell the user simply that YouTube Studio needs a one-time Google sign-in in the open browser tab, and wait for them to sign in.",
    ask_user: {
      question: "YouTube / Google login is not detected in the AntiGem browser. Sign in on the open tab?",
      options: ["I signed in — recheck login & channel", "Cancel"]
    }
  };
}

async function ytRequireReadySession({ openBrowser = false, requireConfirmed = false } = {}) {
  const statusCheck = await ytStatus({ openBrowser });
  if (!statusCheck.logged_in) {
    const err = new Error(statusCheck.message || "Please sign in to YouTube Studio in the AntiGem browser.");
    err.code = "LOGIN_REQUIRED";
    err.needsUserInput = true;
    err.userMessage = statusCheck.user_message || "Please sign in to your Google / YouTube Studio account in the AntiGem browser first, then tell me to continue.";
    err.askUser = statusCheck.ask_user;
    throw err;
  }
  if (!statusCheck.channel_connected) {
    const err = new Error(statusCheck.message || "No active YouTube channel is connected to this Google account.");
    err.code = statusCheck.action_required || "CHANNEL_NOT_CONNECTED";
    err.needsUserInput = true;
    err.userMessage = statusCheck.user_message || "No YouTube channel was found on this Google account. Would you like me to create one or switch accounts?";
    err.askUser = statusCheck.ask_user;
    throw err;
  }
  if (requireConfirmed && !statusCheck.channel_confirmed) {
    const err = new Error(`Target channel "${statusCheck.channel_name}" (${statusCheck.channel_id}) is not yet confirmed. Call yt_status { confirm_channel: true } first.`);
    err.code = "CHANNEL_CONFIRMATION_REQUIRED";
    err.needsUserInput = true;
    err.userMessage = `Please confirm if you want me to use YouTube channel "${statusCheck.channel_name}" (${statusCheck.handle || statusCheck.channel_id}).`;
    err.askUser = statusCheck.ask_user;
    err.status = statusCheck;
    throw err;
  }
  return statusCheck;
}

// ===========================================================================
// Safety Governor, Connection Diagnostics, Lock Tool & Crash Checkpoints
// ===========================================================================

const ytNormKey = (s) => String(s || "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim();

async function ytGetSafetyConfig() {
  const st = await getStorage(["yt_safety_config"]);
  return { ...YT_DEFAULT_SAFETY, ...(st.yt_safety_config || {}) };
}

async function ytSetSafetyConfig(patch = {}) {
  const cur = await ytGetSafetyConfig();
  const next = {
    ...cur,
    blocked_channels: Array.isArray(cur.blocked_channels) ? [...cur.blocked_channels] : []
  };
  if (patch.default_visibility != null) {
    const v = String(patch.default_visibility).toUpperCase();
    if (!["PRIVATE", "UNLISTED", "PUBLIC"].includes(v)) {
      throw new Error('default_visibility must be "PRIVATE", "UNLISTED", or "PUBLIC".');
    }
    next.default_visibility = v;
  }
  if (patch.max_uploads_per_day != null) {
    const n = Number(patch.max_uploads_per_day);
    if (!Number.isFinite(n) || n < 1 || n > 100) throw new Error("max_uploads_per_day must be between 1 and 100.");
    next.max_uploads_per_day = Math.floor(n);
  }
  if (patch.min_gap_minutes != null) {
    const g = Number(patch.min_gap_minutes);
    if (!Number.isFinite(g) || g < 0 || g > 1440) throw new Error("min_gap_minutes must be between 0 and 1440.");
    next.min_gap_minutes = g;
  }
  for (const key of ["strict_metadata_verify", "halt_on_checks_issue", "fallback_private_on_warning", "duplicate_guard", "require_channel_confirmation", "require_lock_during_upload"]) {
    if (typeof patch[key] === "boolean") next[key] = patch[key];
  }
  if (Array.isArray(patch.blocked_channels)) {
    next.blocked_channels = [...new Set(patch.blocked_channels.map((s) => String(s || "").trim()).filter(Boolean))];
  }
  const addBlocks = Array.isArray(patch.block_channel)
    ? patch.block_channel
    : (patch.block_channel ? [patch.block_channel] : []);
  for (const b of addBlocks) {
    const clean = String(b || "").trim();
    if (clean && !next.blocked_channels.some((x) => ytNormChannelToken(x) === ytNormChannelToken(clean))) {
      next.blocked_channels.push(clean);
    }
  }
  const remBlocks = Array.isArray(patch.unblock_channel)
    ? patch.unblock_channel
    : (patch.unblock_channel ? [patch.unblock_channel] : []);
  if (remBlocks.length) {
    const remSet = new Set(remBlocks.map(ytNormChannelToken).filter(Boolean));
    next.blocked_channels = next.blocked_channels.filter((x) => !remSet.has(ytNormChannelToken(x)));
  }
  if (patch.reset_defaults) {
    const keptBlocked = [...next.blocked_channels];
    Object.assign(next, YT_DEFAULT_SAFETY, { blocked_channels: patch.blocked_channels ? next.blocked_channels : keptBlocked });
  }
  await setStorage({ yt_safety_config: next });
  return next;
}

async function ytPurgeChannelData(targets) {
  const list = Array.isArray(targets) ? targets : [targets];
  const rawTokens = list.map((t) => ytNormChannelToken(t)).filter(Boolean);
  if (!rawTokens.length) return { purged: false, removed: {} };
  const purgeAll = rawTokens.includes("*") || rawTokens.includes("all");
  const matchesToken = (val) => {
    const c = ytNormChannelToken(val);
    if (!c) return false;
    if (purgeAll) return true;
    return rawTokens.some((t) => c === t || (!/^uc[a-z0-9_-]{10,}$/i.test(t) && c.includes(t)));
  };

  const st = await getStorage([
    "yt_default_channel",
    "yt_confirmed_channel_id",
    "yt_channels",
    "yt_upload_checkpoints",
    "yt_upload_history",
    "yt_uploads_history",
    "yt_safety_stats",
    "yt_lock_state"
  ]);
  const removed = {
    default_channel_cleared: false,
    confirmed_channel_cleared: false,
    channels_removed: 0,
    checkpoints_removed: 0,
    safety_history_removed: 0,
    uploads_history_removed: 0,
    safety_stats_removed: 0,
    locks_removed: 0
  };
  const removedJobIds = new Set();
  const removedVideoIds = new Set();

  const chList = Array.isArray(st.yt_channels) ? st.yt_channels : [];
  const nextChannels = chList.filter((c) => {
    const hit = matchesToken(c.id) || matchesToken(c.channel_id) || matchesToken(c.name) || matchesToken(c.handle) || matchesToken(c.url);
    if (hit && (c.id || c.channel_id)) rawTokens.push(ytNormChannelToken(c.id || c.channel_id));
    if (hit) removed.channels_removed++;
    return !hit;
  });

  const defCh = st.yt_default_channel;
  const rmKeys = [];
  if (defCh && (matchesToken(defCh.channel_id) || matchesToken(defCh.channel_name) || matchesToken(defCh.handle))) {
    if (defCh.channel_id) rawTokens.push(ytNormChannelToken(defCh.channel_id));
    rmKeys.push("yt_default_channel");
    removed.default_channel_cleared = true;
  }
  if (st.yt_confirmed_channel_id && matchesToken(st.yt_confirmed_channel_id)) {
    rmKeys.push("yt_confirmed_channel_id");
    removed.confirmed_channel_cleared = true;
  }

  const cpMap = st.yt_upload_checkpoints && typeof st.yt_upload_checkpoints === "object" ? { ...st.yt_upload_checkpoints } : {};
  for (const [jid, cp] of Object.entries(cpMap)) {
    const vid = extractYouTubeVideoId(cp && (cp.video_id || cp.video_url));
    const hit = matchesToken(cp && cp.channel_id) || matchesToken(vid);
    if (hit) {
      removedJobIds.add(jid);
      if (vid) removedVideoIds.add(vid);
      delete cpMap[jid];
      removed.checkpoints_removed++;
    }
  }

  const safetyHist = Array.isArray(st.yt_upload_history) ? st.yt_upload_history : [];
  const nextSafetyHist = safetyHist.filter((h) => {
    const vid = extractYouTubeVideoId(h && (h.video_id || h.video_url));
    const hit = matchesToken(h && h.channel_id) || matchesToken(vid) || (vid && removedVideoIds.has(vid));
    if (hit) {
      if (vid) removedVideoIds.add(vid);
      removed.safety_history_removed++;
    }
    return !hit;
  });

  const upHist = Array.isArray(st.yt_uploads_history) ? st.yt_uploads_history : [];
  const nextUpHist = upHist.filter((u) => {
    const vid = extractYouTubeVideoId(u && (u.video_id || u.video_url));
    const hit =
      matchesToken(u && u.channel_id) ||
      matchesToken(vid) ||
      (u && removedJobIds.has(u.id)) ||
      (vid && removedVideoIds.has(vid));
    if (hit) removed.uploads_history_removed++;
    return !hit;
  });

  const rawStats = st.yt_safety_stats && typeof st.yt_safety_stats === "object" ? { ...st.yt_safety_stats } : null;
  if (rawStats && rawStats.by_channel && typeof rawStats.by_channel === "object") {
    const nextBy = {};
    for (const [k, v] of Object.entries(rawStats.by_channel)) {
      if (matchesToken(k)) removed.safety_stats_removed++;
      else nextBy[k] = v;
    }
    rawStats.by_channel = nextBy;
  }

  const lockState = st.yt_lock_state && typeof st.yt_lock_state === "object" ? { ...st.yt_lock_state } : null;
  if (lockState && lockState.tabs && typeof lockState.tabs === "object") {
    const nextTabs = {};
    for (const [tid, entry] of Object.entries(lockState.tabs)) {
      if (entry && matchesToken(entry.channelId)) removed.locks_removed++;
      else nextTabs[tid] = entry;
    }
    lockState.tabs = nextTabs;
  }

  for (const tok of rawTokens) {
    ytInvalidateCatalog(tok);
    for (const k of Array.from(ytCatalogCache.keys())) {
      if (ytNormChannelToken(k).startsWith(tok)) ytCatalogCache.delete(k);
    }
  }
  for (const jid of removedJobIds) {
    if (typeof ytJobs !== "undefined" && ytJobs.delete) ytJobs.delete(jid);
  }

  const patch = {
    yt_channels: nextChannels,
    yt_upload_checkpoints: cpMap,
    yt_upload_history: nextSafetyHist,
    yt_uploads_history: nextUpHist
  };
  if (rawStats) patch.yt_safety_stats = rawStats;
  if (lockState) patch.yt_lock_state = lockState;
  await setStorage(patch);
  if (rmKeys.length) await chrome.storage.local.remove(rmKeys).catch(() => {});

  return { purged: true, targets: [...new Set(rawTokens)], removed };
}

async function ytGetSafetyStats() {
  const st = await getStorage(["yt_safety_stats", "yt_upload_history", "yt_upload_checkpoints"]);
  const today = new Date().toISOString().slice(0, 10);
  const rawStats = st.yt_safety_stats || { day: today, by_channel: {} };
  const byChannel = rawStats.day === today ? (rawStats.by_channel || {}) : {};
  return {
    day: today,
    by_channel: byChannel,
    history: Array.isArray(st.yt_upload_history) ? st.yt_upload_history : [],
    checkpoints: st.yt_upload_checkpoints && typeof st.yt_upload_checkpoints === "object" ? st.yt_upload_checkpoints : {}
  };
}

async function ytRecordUploadStat({ channelId, fingerprint, videoPath, fileSize, title, videoId, videoUrl, status }) {
  const today = new Date().toISOString().slice(0, 10);
  const st = await ytGetSafetyStats();
  const chKey = channelId || "default";
  const cur = st.by_channel[chKey] || { count_today: 0, last_upload_at: 0 };
  st.by_channel[chKey] = {
    count_today: cur.count_today + 1,
    last_upload_at: Date.now()
  };
  const history = [
    {
      fingerprint,
      channel_id: chKey,
      video_path: videoPath,
      file_size: fileSize || 0,
      title: String(title || ""),
      title_norm: ytNormKey(title),
      video_id: videoId || null,
      video_url: videoUrl || null,
      status: status || "uploaded",
      uploaded_at: Date.now()
    },
    ...st.history
  ].slice(0, 100);
  await setStorage({
    yt_safety_stats: { day: today, by_channel: st.by_channel },
    yt_upload_history: history
  });
}

function ytBuildUploadFingerprint(videoFile, title, channelId) {
  const sz = Number(videoFile && videoFile.size) || 0;
  const mt = Number((videoFile && (videoFile.mtimeMs || videoFile.mtime)) || 0);
  return `${channelId || "default"}::${sz}::${mt}::${ytNormKey(title)}`;
}

async function ytSaveCheckpoint(jobId, data) {
  if (!jobId) return;
  const st = await getStorage(["yt_upload_checkpoints"]);
  const map = (st.yt_upload_checkpoints && typeof st.yt_upload_checkpoints === "object") ? st.yt_upload_checkpoints : {};
  map[jobId] = {
    job_id: jobId,
    updated_at: Date.now(),
    ...data
  };
  const keys = Object.keys(map).sort((a, b) => (map[b].updated_at || 0) - (map[a].updated_at || 0));
  const trimmed = {};
  for (const k of keys.slice(0, 40)) trimmed[k] = map[k];
  await setStorage({ yt_upload_checkpoints: trimmed });
}

async function ytUpdateCheckpoint(jobId, patch) {
  if (!jobId) return;
  const st = await getStorage(["yt_upload_checkpoints"]);
  const map = (st.yt_upload_checkpoints && typeof st.yt_upload_checkpoints === "object") ? st.yt_upload_checkpoints : {};
  const existing = map[jobId] || { job_id: jobId };
  map[jobId] = { ...existing, ...patch, updated_at: Date.now() };
  await setStorage({ yt_upload_checkpoints: map });
}

async function ytPreflightCheckSafety(rawArgs = {}) {
  const args = ytNormalizeArgs(rawArgs);
  const cfg = await ytGetSafetyConfig();
  const videoPath = args.video_path || args.file_path || args.path;
  if (!videoPath) {
    const err = new Error("video_path is required for YouTube upload.");
    err.code = "VIDEO_PATH_REQUIRED";
    err.needsUserInput = true;
    err.userMessage = "Please share the video file path you want me to upload to YouTube.";
    throw err;
  }
  const videoFile = await resolveLocalFile(videoPath, true);
  let thumbFile = null;
  if (args.thumbnail_path) {
    thumbFile = await resolveLocalFile(args.thumbnail_path, false);
    if (thumbFile.size > YT_MAX_THUMB_BYTES && args.auto_optimize_thumbnail === false) {
      const mb = (thumbFile.size / (1024 * 1024)).toFixed(2);
      const err = new Error(`Thumbnail file size (${mb} MB) exceeds YouTube's 2 MB limit.`);
      err.code = "THUMBNAIL_TOO_LARGE";
      err.needsUserInput = true;
      err.userMessage = `Your thumbnail image is ${mb} MB, which exceeds YouTube's 2 MB limit. Let me auto-compress it (or choose a smaller thumbnail).`;
      err.askUser = [{ id: "thumb_size", question: `Thumbnail is ${mb} MB (YouTube max is 2 MB).`, options: ["Auto-compress thumbnail under 2 MB", "I'll pick another thumbnail"] }];
      throw err;
    }
  }
  if (args.srt_path) await resolveLocalFile(args.srt_path, false);

  const whenRaw = args.schedule_ms != null ? Number(args.schedule_ms) : (args.schedule_time_iso ? Date.parse(args.schedule_time_iso) : null);
  const hasScheduleInput = args.schedule_ms != null || Boolean(args.schedule_time_iso);
  if (hasScheduleInput && (!Number.isFinite(whenRaw) || whenRaw < Date.now() + 5 * 60000)) {
    const err = new Error("Scheduled YouTube time must be a valid future timestamp (>= 5 minutes in the future).");
    err.code = "INVALID_SCHEDULE_TIME";
    err.needsUserInput = true;
    err.userMessage = "That scheduled publish time is invalid or less than 5 minutes from now. Please give a future date & time, or upload as Private/Unlisted/Public instead.";
    throw err;
  }
  const when = whenRaw;

  const visibility = String(args.visibility || (when ? "SCHEDULE" : cfg.default_visibility || "PRIVATE")).toUpperCase();
  const title = String(args.title || "").trim().slice(0, 100);
  if (!title && !args.save_draft) {
    const err = new Error("title is required.");
    err.code = "TITLE_REQUIRED";
    err.needsUserInput = true;
    err.userMessage = "Please share a title for this YouTube video (or let me generate the title, description, and tags automatically).";
    throw err;
  }

  if (args.dry_run) {
    return {
      ok: true,
      dry_run: true,
      args,
      videoFile,
      thumbFile,
      when,
      visibility,
      title,
      cfg
    };
  }

  const stCheck = await ytStatus({ openBrowser: true });
  if (!stCheck.logged_in || !stCheck.channel_connected) {
    return { ok: false, payload: stCheck };
  }
  if (cfg.require_channel_confirmation && !stCheck.channel_confirmed && !args.confirm_channel) {
    return {
      ok: false,
      payload: {
        success: false,
        needs_user_input: true,
        stop_loop: true,
        action_required: "CHANNEL_CONFIRMATION_REQUIRED",
        channel_id: stCheck.channel_id,
        channel_name: stCheck.channel_name,
        handle: stCheck.handle,
        user_message: `Before uploading, please confirm that you want to post to YouTube channel "${stCheck.channel_name}" (${stCheck.handle || stCheck.channel_id}).`,
        message: `Target channel "${stCheck.channel_name}" (${stCheck.channel_id}) is not yet confirmed for auto-upload. Ask the user to confirm, then call yt_status { confirm_channel: true }.`,
        agent_instruction: "Ask the user to confirm the target channel once, then call yt_status { confirm_channel: true } before calling yt_publish again.",
        ask_user: stCheck.ask_user
      }
    };
  }

  const stats = await ytGetSafetyStats();
  const chStats = stats.by_channel[stCheck.channel_id] || { count_today: 0, last_upload_at: 0 };
  if (chStats.count_today >= cfg.max_uploads_per_day) {
    return {
      ok: false,
      payload: {
        success: false,
        needs_user_input: true,
        stop_loop: true,
        action_required: "DAILY_QUOTA_REACHED",
        user_message: `Your safety limit of ${cfg.max_uploads_per_day} uploads today on "${stCheck.channel_name}" has been reached (${chStats.count_today} uploaded today). Would you like me to increase today's daily limit?`,
        message: `Safety Governor blocked upload: ${chStats.count_today}/${cfg.max_uploads_per_day} uploads already recorded today on ${stCheck.channel_name}. Adjust with yt_safety_settings if intended.`,
        agent_instruction: "Tell the user they hit their configured daily safety upload cap and ask if they want to raise max_uploads_per_day.",
        ask_user: [{ id: "quota_override", question: `Today's safety limit (${chStats.count_today}/${cfg.max_uploads_per_day} uploads on ${stCheck.channel_name}) is reached. Increase limit?`, options: ["Raise daily limit and upload", "Wait until tomorrow / Cancel"] }]
      }
    };
  }

  if (cfg.min_gap_minutes > 0 && chStats.last_upload_at && !args.bypass_cooldown) {
    const gapMs = cfg.min_gap_minutes * 60000;
    const elapsed = Date.now() - chStats.last_upload_at;
    if (elapsed < gapMs) {
      const waitSec = Math.ceil((gapMs - elapsed) / 1000);
      return {
        ok: false,
        payload: {
          success: false,
          needs_user_input: true,
          stop_loop: true,
          action_required: "COOLDOWN_ACTIVE",
          retry_after_seconds: waitSec,
          user_message: `Safety cooldown is active (${cfg.min_gap_minutes} min gap between uploads) — ${waitSec}s left before the next upload. Want me to wait or upload immediately?`,
          message: `Safety Governor cooldown active (${cfg.min_gap_minutes}m min gap between uploads). Retry in ${waitSec}s.`,
          agent_instruction: "Tell the user simply how many seconds remain in the upload cooldown, or ask if they want to upload right now with bypass_cooldown: true.",
          ask_user: [{ id: "cooldown_override", question: `Safety cooldown has ${waitSec}s remaining between uploads.`, options: ["Upload now (skip cooldown)", "Wait and try later"] }]
        }
      };
    }
  }

  const fp = ytBuildUploadFingerprint(videoFile, title, stCheck.channel_id);
  if (cfg.duplicate_guard && !args.allow_duplicate) {
    const titleNorm = ytNormKey(title);
    const dup = stats.history.find((h) => {
      if (h.channel_id !== stCheck.channel_id) return false;
      if (h.fingerprint === fp) return true;
      return Boolean(videoFile.size > 0 && h.file_size === videoFile.size && h.title_norm === titleNorm);
    });
    if (dup) {
      return {
        ok: false,
        payload: {
          success: false,
          needs_user_input: true,
          stop_loop: true,
          action_required: "DUPLICATE_UPLOAD_BLOCKED",
          duplicate_of: {
            title: dup.title,
            video_id: dup.video_id,
            video_url: dup.video_url,
            uploaded_at: new Date(dup.uploaded_at).toISOString()
          },
          user_message: `It looks like "${title}" was already uploaded earlier (${dup.video_url || dup.video_id || "recent history"}). Should I upload it again anyway?`,
          message: `Duplicate upload firewall blocked "${title}": matches previous upload (${dup.video_url || dup.video_id || "history"}). Pass allow_duplicate: true to force re-upload.`,
          agent_instruction: "Tell the user this video/title matches a previous upload (include the link if available) and ask if they still want to re-upload.",
          ask_user: [{ id: "duplicate_override", question: `"${title}" was already uploaded before. Re-upload anyway?`, options: ["Yes, upload a new copy", "No, skip duplicate"] }]
        }
      };
    }
  }

  return {
    ok: true,
    dry_run: false,
    args,
    videoFile,
    when,
    visibility,
    title,
    cfg,
    statusCheck: stCheck,
    fingerprint: fp
  };
}

async function ytDryRunPublish(rawArgs = {}) {
  const pre = await ytPreflightCheckSafety({ ...rawArgs, dry_run: true });
  const { args, videoFile, thumbFile, when, visibility, title, cfg } = pre;
  const st = await getStorage(["yt_default_channel", "yt_confirmed_channel_id", "yt_lock_state"]);
  const ch = st.yt_default_channel || null;
  const confirmed = Boolean(ch && ch.channel_id && st.yt_confirmed_channel_id === ch.channel_id);
  const env = await ytDetectEnvironment();
  const sz = Number(videoFile.size) || 0;
  const uploadMethod = String(args.upload_method || "auto").toLowerCase();
  const limit = env.platform_os === "android" ? YT_BIG_FILE_MOBILE : YT_BIG_FILE;
  const transferMethod = uploadMethod === "chooser"
    ? "antigem_chooser_point"
    : (uploadMethod === "copy_paste" ? "direct_input_copy_paste" : (sz > limit ? "cdp_file_input_or_antigem_chooser" : "cdp_file_input_or_direct_input"));
  const fp = ytBuildUploadFingerprint(videoFile, title, ch && ch.channel_id);
  const stats = await ytGetSafetyStats();
  const dup = cfg.duplicate_guard && !args.allow_duplicate && ch
    ? stats.history.find((h) => h.channel_id === ch.channel_id && (h.fingerprint === fp || (sz > 0 && h.file_size === sz && h.title_norm === ytNormKey(title))))
    : null;
  const thumbNeedsOpt = Boolean(thumbFile && thumbFile.size > YT_MAX_THUMB_BYTES);
  const missingDetails = [
    ...(!String(args.description || "").trim() ? ["description"] : []),
    ...(!(Array.isArray(args.tags) && args.tags.length) ? ["tags"] : []),
    ...(!args.thumbnail_path ? ["thumbnail_path"] : []),
    ...(typeof args.altered_content !== "boolean" ? ["altered_content (AI yes/no)"] : []),
    ...(typeof args.made_for_kids !== "boolean" ? ["made_for_kids (Kids yes/no)"] : []),
    ...(!args.category ? ["category"] : []),
    ...(!args.language ? ["language"] : [])
  ];

  return {
    success: true,
    dry_run: true,
    side_effects: false,
    status: "dry_run_validated",
    runtime: env.connection_mode,
    platform_os: env.platform_os,
    title,
    visibility: when ? "SCHEDULED" : visibility,
    scheduled_for: when ? new Date(when).toISOString() : undefined,
    channel: ch ? { channel_id: ch.channel_id, channel_name: ch.channel_name, handle: ch.handle, confirmed } : null,
    file_check: {
      path: videoFile.path,
      filename: videoFile.filename,
      mime_type: videoFile.mimeType,
      bytes: sz,
      transfer_method: transferMethod,
      video_format: args._video_format || undefined
    },
    thumbnail_checked: Boolean(args.thumbnail_path),
    thumbnail_check: thumbFile ? { path: thumbFile.path, bytes: thumbFile.size, exceeds_2mb: thumbNeedsOpt, will_auto_optimize: thumbNeedsOpt && args.auto_optimize_thumbnail !== false } : null,
    subtitles_checked: Boolean(args.srt_path),
    metadata_fields: {
      has_title: Boolean(title),
      has_description: Boolean(String(args.description || "").trim()),
      tags_count: Array.isArray(args.tags) ? args.tags.length : 0,
      made_for_kids: typeof args.made_for_kids === "boolean" ? args.made_for_kids : "unspecified",
      altered_content: typeof args.altered_content === "boolean" ? args.altered_content : "unspecified",
      paid_promotion: typeof args.paid_promotion === "boolean" ? args.paid_promotion : false,
      category: args.category || "unspecified",
      language: args.language || "unspecified",
      comments_mode: args.comments_mode || "default",
      automatic_chapters: typeof args.automatic_chapters === "boolean" ? args.automatic_chapters : "default"
    },
    duplicate_match: dup ? { title: dup.title, video_url: dup.video_url } : null,
    safety_config: cfg,
    warnings: [
      ...(!ch ? ["No cached Studio channel yet; call yt_status before live upload."] : []),
      ...(cfg.require_channel_confirmation && !confirmed ? ["Channel not yet confirmed; live upload will ask or require yt_status { confirm_channel: true }."] : []),
      ...(dup ? ["Duplicate upload firewall would block a live upload without allow_duplicate: true."] : []),
      ...(thumbNeedsOpt ? ["Thumbnail exceeds 2 MB; auto-optimization will resize/compress to <1.85 MB JPEG during upload."] : []),
      ...(missingDetails.length ? [`Missing metadata/permission fields: ${missingDetails.join(", ")}. Run yt_creative_autopilot or pass explicitly.`] : [])
    ]
  };
}

async function ytSafetySettingsTool(args = {}) {
  const mutKeys = [
    "default_visibility", "max_uploads_per_day", "min_gap_minutes",
    "strict_metadata_verify", "halt_on_checks_issue", "fallback_private_on_warning",
    "duplicate_guard", "require_channel_confirmation", "require_lock_during_upload",
    "blocked_channels", "block_channel", "unblock_channel", "reset_defaults"
  ];
  const hasMutation = mutKeys.some((k) => args[k] !== undefined);
  const config = hasMutation ? await ytSetSafetyConfig(args) : await ytGetSafetyConfig();

  const purgeTargets = [];
  if (args.purge_channel) {
    if (Array.isArray(args.purge_channel)) purgeTargets.push(...args.purge_channel);
    else purgeTargets.push(args.purge_channel);
  }
  if (args.block_channel) {
    if (Array.isArray(args.block_channel)) purgeTargets.push(...args.block_channel);
    else purgeTargets.push(args.block_channel);
  }
  const purgeResult = purgeTargets.length ? await ytPurgeChannelData(purgeTargets) : null;

  const stats = await ytGetSafetyStats();
  return {
    success: true,
    updated: hasMutation || Boolean(purgeResult && purgeResult.purged),
    purged: purgeResult,
    config,
    stats: {
      day: stats.day,
      by_channel: stats.by_channel,
      recent_uploads: stats.history.length,
      checkpoints_count: Object.keys(stats.checkpoints).length
    }
  };
}

async function ytConnectionStatus(args = {}) {
  const env = await ytDetectEnvironment();
  const tabs = await chrome.tabs.query({}).catch(() => []);
  const studioTabs = tabs
    .filter((t) => isYouTubeStudioUrl(t.url || t.pendingUrl) || isGoogleLoginUrl(t.url || t.pendingUrl))
    .map((t) => ({ id: t.id, active: !!t.active, url: t.url || t.pendingUrl || "", title: t.title || "" }));
  const lockStorage = await ytGetLockStorage();
  const st = await getStorage(["yt_default_channel", "yt_confirmed_channel_id", "yt_safety_config", "yt_upload_checkpoints"]);
  const ch = st.yt_default_channel || null;
  const cpMap = st.yt_upload_checkpoints || {};
  const recoverable = Object.values(cpMap).filter((c) => c && c.stage !== "submitted_verified").length;

  let activeLockLive = false;
  if (args.probe_tab && studioTabs[0] && !isGoogleLoginUrl(studioTabs[0].url)) {
    const live = await ytExec(studioTabs[0].id, () => Boolean(window.__agYtDeepLock)).catch(() => false);
    activeLockLive = !!live;
  }

  return {
    success: true,
    environment: env,
    studio_tabs: studioTabs,
    channel: ch ? { ...ch, confirmed: Boolean(st.yt_confirmed_channel_id === ch.channel_id) } : null,
    lock_ledger: lockStorage,
    explicit_lock_tabs: [...ytExplicitLocks],
    active_inpage_shield: args.probe_tab ? activeLockLive : undefined,
    safety_config: { ...YT_DEFAULT_SAFETY, ...(st.yt_safety_config || {}) },
    checkpoints: { total: Object.keys(cpMap).length, incomplete_or_recoverable: recoverable }
  };
}

async function ytLockTabTool(args = {}) {
  const action = String(args.action || (args.locked === true ? "lock" : args.locked === false ? "unlock" : "status")).toLowerCase();
  const tabs = await chrome.tabs.query({}).catch(() => []);
  let tabId = args.tab_id != null ? Number(args.tab_id) : null;
  if (!tabId) {
    const existing = tabs.find((t) => isYouTubeStudioUrl(t.url || t.pendingUrl));
    if (existing) tabId = existing.id;
  }

  const probeMobileViewport = async (tid) => {
    if (!tid) return null;
    return await ytExec(tid, () => {
      const v = window.visualViewport;
      return {
        inner_width: window.innerWidth || 0,
        inner_height: window.innerHeight || 0,
        visual_scale: v ? Number((v.scale || 1).toFixed(2)) : 1,
        touch_capable: ("ontouchstart" in window) || ((navigator.maxTouchPoints || 0) > 0),
        user_agent_mobile: /Android|Mobile|iPhone|iPad/i.test(navigator.userAgent || ""),
        shield_dock_present: Boolean(document.getElementById("ag-yt-deep-lock-pill")),
        touch_blocker_active: Boolean(document.getElementById("ag-yt-deep-lock-blocker") && document.getElementById("ag-yt-deep-lock-blocker").style.pointerEvents !== "none")
      };
    }).catch(() => null);
  };

  const applyDockIfRequested = async (tid) => {
    const dp = String(args.dock_position || "").toLowerCase();
    if (dp !== "top" && dp !== "bottom") return null;
    return await ytExec(tid, (want) => {
      const st = window.__agYtDeepLock;
      const dockBtn = document.getElementById("ag-yt-deep-lock-dock");
      if (st && st.dockPosition !== want && dockBtn) {
        dockBtn.click();
      }
      return window.__agYtDeepLock ? window.__agYtDeepLock.dockPosition : want;
    }, [dp]).catch(() => dp);
  };

  if (action === "status") {
    const lockStorage = await ytGetLockStorage();
    const targetTab = tabId ? tabs.find((t) => t.id === tabId) : null;
    const isRealStudio = Boolean(targetTab && !isGoogleLoginUrl(targetTab.url));
    const inPage = isRealStudio
      ? await ytExec(targetTab.id, () => window.__agYtDeepLock || null).catch(() => null)
      : null;
    const viewport = isRealStudio ? await probeMobileViewport(targetTab.id) : null;
    return {
      success: true,
      action: "status",
      tab_id: tabId,
      explicit_locked: tabId ? ytExplicitLocks.has(tabId) : false,
      paused_by_user: Boolean(inPage && inPage.pausedByUser),
      unlocked_by_user: Boolean(inPage && inPage.unlockedByUser),
      dock_position: (inPage && inPage.dockPosition) || null,
      in_page_shield: inPage,
      mobile_viewport: viewport,
      lock_ledger: lockStorage
    };
  }

  if (action === "dock") {
    if (!tabId) throw new Error("No YouTube Studio tab found to reposition dock.");
    const dp = String(args.dock_position || "").toLowerCase();
    const docked = await ytExec(tabId, (want) => {
      const st = window.__agYtDeepLock;
      const dockBtn = document.getElementById("ag-yt-deep-lock-dock");
      if (!st || !dockBtn) return null;
      if (want === "top" || want === "bottom") {
        if (st.dockPosition !== want) dockBtn.click();
      } else {
        dockBtn.click();
      }
      return window.__agYtDeepLock ? window.__agYtDeepLock.dockPosition : null;
    }, [dp]).catch(() => null);
    const viewport = await probeMobileViewport(tabId);
    return { success: true, action: "dock", tab_id: tabId, dock_position: docked, mobile_viewport: viewport };
  }

  if (action === "pause") {
    if (!tabId) throw new Error("No YouTube Studio tab found to pause.");
    const st = await getStorage(["yt_default_channel"]);
    const shield = await ytInstallInPageShield(tabId, {
      stage: args.stage || "AI Paused by User",
      channelId: st.yt_default_channel && st.yt_default_channel.channel_id,
      uploadActive: false,
      paused: true
    });
    const dockPosition = await applyDockIfRequested(tabId);
    if (chrome.antigem && chrome.antigem.automation) {
      await chrome.antigem.automation({ tabId, busy: false, locked: true }).catch(() => {});
    }
    const viewport = await probeMobileViewport(tabId);
    return { success: true, action: "pause", tab_id: tabId, paused: true, ...(dockPosition ? { dock_position: dockPosition } : {}), shield, mobile_viewport: viewport };
  }

  if (action === "resume") {
    const tab = tabId
      ? await chrome.tabs.get(tabId).catch(() => null)
      : await ytEnsureTab(YT_ORIGIN, { navigate: false });
    if (!tab) throw new Error("No YouTube Studio tab found to resume.");
    const st = await getStorage(["yt_default_channel"]);
    const res = await ytDeepLockAcquire(tab.id, {
      reason: args.reason || "Resumed Deep AI Lock",
      stage: args.stage || "Protected AI Control",
      channelId: st.yt_default_channel && st.yt_default_channel.channel_id,
      explicit: true,
      forceResume: true
    });
    const dockPosition = await applyDockIfRequested(tab.id);
    const viewport = await probeMobileViewport(tab.id);
    return { success: true, action: "resume", paused: false, ...(dockPosition ? { dock_position: dockPosition } : {}), ...res, mobile_viewport: viewport };
  }

  if (action === "lock" || action === "ensure") {
    const tab = tabId
      ? await chrome.tabs.get(tabId).catch(() => null)
      : await ytEnsureTab(YT_ORIGIN, { navigate: false });
    if (!tab) throw new Error("No YouTube Studio tab found to lock.");
    const st = await getStorage(["yt_default_channel"]);
    const res = await ytDeepLockAcquire(tab.id, {
      reason: args.reason || "Explicit Deep AI Lock",
      stage: args.stage || "Protected AI Control",
      channelId: st.yt_default_channel && st.yt_default_channel.channel_id,
      explicit: true,
      forceResume: action === "lock"
    });
    const dockPosition = await applyDockIfRequested(tab.id);
    const viewport = await probeMobileViewport(tab.id);
    return { success: true, action, ...(dockPosition ? { dock_position: dockPosition } : {}), ...res, mobile_viewport: viewport };
  }

  if (action === "unlock") {
    if (!tabId) {
      const ledger = await ytGetLockStorage();
      const firstKey = Object.keys(ledger.tabs || {})[0];
      if (firstKey) tabId = Number(firstKey);
    }
    if (!tabId) return { success: true, action: "unlock", locked: false, message: "No locked Studio tab found." };
    await ytDeepLockRelease(tabId, { forceUnlock: true });
    return { success: true, action: "unlock", tab_id: tabId, locked: false };
  }

  throw new Error('Invalid yt_lock_tab action. Use "lock", "unlock", "pause", "resume", "dock", "ensure", or "status".');
}

async function ytRecoverUploads(args = {}) {
  const st = await getStorage(["yt_upload_checkpoints", "yt_default_channel"]);
  const map = (st.yt_upload_checkpoints && typeof st.yt_upload_checkpoints === "object") ? { ...st.yt_upload_checkpoints } : {};

  if (args.clear_job_id && map[args.clear_job_id]) {
    delete map[args.clear_job_id];
    await setStorage({ yt_upload_checkpoints: map });
    return { success: true, cleared: args.clear_job_id, remaining: Object.keys(map).length };
  }
  if (args.clear_completed) {
    for (const [k, v] of Object.entries(map)) {
      if (v && (v.stage === "submitted_verified" || v.stage === "draft_saved" || v.stage === "failed_before_submit")) {
        delete map[k];
      }
    }
    await setStorage({ yt_upload_checkpoints: map });
  }

  const now = Date.now();
  const staleMs = 5 * 60000;
  let dirty = false;
  const entries = Object.values(map).map((cp) => {
    const out = { ...cp };
    if (out.stage && !["submitted_verified", "draft_saved", "failed_before_submit", "interrupted_recoverable"].includes(out.stage)) {
      if ((now - (out.updated_at || 0)) > staleMs) {
        out.stage = "interrupted_recoverable";
        out.recovery_hint = out.video_id
          ? `Draft already created in Studio (${out.video_url || `${YT_ORIGIN}/video/${out.video_id}/edit`}). Complete via yt_update_video.`
          : "Interrupted before video ID assignment; safe to re-run yt_publish.";
        map[out.job_id] = out;
        dirty = true;
      }
    }
    return out;
  }).sort((a, b) => (b.updated_at || 0) - (a.updated_at || 0));

  if (dirty) await setStorage({ yt_upload_checkpoints: map });

  return {
    success: true,
    count: entries.length,
    channel: st.yt_default_channel || null,
    checkpoints: entries
  };
}

// ===========================================================================
// File Capture & Large-File Upload Engine (Video, Thumbnail, SRT Subtitles)
// ===========================================================================

async function ytInstallFileCapture(tabId) {
  await ytExec(tabId, () => {
    window.__agYtCap = null;
    if (!window.__agYtOrigClick) window.__agYtOrigClick = HTMLInputElement.prototype.click;
    if (!window.__agYtOrigPicker) window.__agYtOrigPicker = HTMLInputElement.prototype.showPicker || null;
    HTMLInputElement.prototype.click = function (...a) {
      if (this.type === "file") { window.__agYtCap = this; return; }
      return window.__agYtOrigClick.apply(this, a);
    };
    HTMLInputElement.prototype.showPicker = function (...a) {
      if (this.type === "file") { window.__agYtCap = this; return; }
      return window.__agYtOrigPicker && window.__agYtOrigPicker.apply(this, a);
    };
  });
}

async function ytRestoreFileCapture(tabId) {
  await ytExec(tabId, () => {
    if (window.__agYtOrigClick) HTMLInputElement.prototype.click = window.__agYtOrigClick;
    if (window.__agYtOrigPicker) HTMLInputElement.prototype.showPicker = window.__agYtOrigPicker;
  }).catch(() => {});
}

async function ytFindInputsDeep(tabId, acceptHint = "") {
  return await ytExec(tabId, (hint) => {
    const found = [];
    const walk = (root) => {
      if (!root) return;
      for (const el of root.querySelectorAll('input[type="file"]')) {
        const acc = el.getAttribute("accept") || "";
        if (!hint || acc.toLowerCase().includes(hint.toLowerCase()) || el.id === hint || el.name === hint) {
          found.push({ id: el.id || "", name: el.name || "", accept: acc });
        }
      }
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) walk(n.shadowRoot); n = tw.nextNode(); }
    };
    walk(document);
    return found;
  }, [acceptHint]);
}

async function ytStageFileInPage(tabId, file) {
  await ytExec(tabId, () => { window.__agYtBuf = []; window.__agYtPendingFile = null; });
  const raw = await chrome.antigem.readFile({ path: file.path, encoding: "base64" });
  const b64 = typeof raw === "string" ? raw : raw && raw.data;
  if (!b64) throw new Error(`Could not read local file: ${file.path}`);

  for (let off = 0; off < b64.length; off += YT_CHUNK) {
    const part = b64.slice(off, off + YT_CHUNK);
    await ytExec(tabId, (p) => {
      if (typeof Uint8Array.fromBase64 === "function") {
        window.__agYtBuf.push(Uint8Array.fromBase64(p));
      } else {
        const bin = atob(p);
        const u = new Uint8Array(bin.length);
        for (let k = 0; k < bin.length; k++) u[k] = bin.charCodeAt(k);
        window.__agYtBuf.push(u);
      }
    }, [part]);
  }

  await ytExec(tabId, (meta) => {
    window.__agYtPendingFile = new File(window.__agYtBuf || [], meta.filename, {
      type: meta.mimeType,
      lastModified: Date.now()
    });
    window.__agYtBuf = [];
  }, [{ filename: file.filename, mimeType: file.mimeType }]);
}

async function ytDispatchFileToPage(tabId, targetMode = "copy_paste", acceptHint = "", containerSelector = "") {
  return await ytExec(tabId, (mode, hint, cSel) => {
    const walkOne = (sel, root = document) => {
      if (!root || !sel) return null;
      try { const d = root.querySelector(sel); if (d) return d; } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) {
        if (n.shadowRoot) { const hit = walkOne(sel, n.shadowRoot); if (hit) return hit; }
        n = tw.nextNode();
      }
      return null;
    };
    const isOpenDialog = (dlg) => {
      if (!dlg) return false;
      if (dlg.getAttribute("aria-hidden") === "true") return false;
      const st = getComputedStyle(dlg);
      if (st.display === "none" || st.visibility === "hidden") return false;
      return true;
    };
    const findUploadDialogScope = (root = document) => {
      // 1) Check ytcp-uploads-dialog FIRST
      const uploadDlg = root.querySelector("ytcp-uploads-dialog");
      if (uploadDlg && isOpenDialog(uploadDlg)) {
        const uRoot = uploadDlg.shadowRoot || uploadDlg;
        if (walkOne('#select-files-button, input[type="file"], ytcp-uploads-file-picker, ytcp-video-thumbnail-editor', uRoot) ||
            walkOne('#select-files-button, input[type="file"], ytcp-uploads-file-picker, ytcp-video-thumbnail-editor', uploadDlg)) {
          return uploadDlg;
        }
      }
      // 2) Check visible ytcp-video-metadata-editor (Edit page thumbnail / captions)
      const metaEd = root.querySelector("ytcp-video-metadata-editor");
      if (metaEd && isOpenDialog(metaEd)) return metaEd;
      // 3) Fallback to open tp-yt-paper-dialog only if aria-hidden !== "true" AND contains upload controls
      const dialogs = [...root.querySelectorAll("tp-yt-paper-dialog")];
      for (const dlg of dialogs) {
        if (!isOpenDialog(dlg)) continue;
        if (walkOne('#select-files-button, input[type="file"]', dlg)) return dlg;
      }
      return uploadDlg && isOpenDialog(uploadDlg) ? uploadDlg : root;
    };
    const scope = (root = document) => findUploadDialogScope(root);
    const findContainer = (sel, root = scope()) => {
      if (!root || !sel) return null;
      const hit = walkOne(sel, root);
      if (hit) return hit;
      return root !== document ? walkOne(sel, document) : null;
    };
    const findDeepInput = (root) => {
      if (!root) return null;
      const all = [...root.querySelectorAll('input[type="file"]')];
      const h = (hint || "").toLowerCase();
      for (const el of all) {
        const acc = (el.getAttribute("accept") || "").toLowerCase();
        const nm = (el.name || el.getAttribute("name") || "").toLowerCase();
        if (!h || acc.includes(h) || (h === "filedata" && (!acc || acc.includes("video") || acc.includes("mp4"))) || el.id === hint || nm === h) return el;
      }
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) {
        if (n.shadowRoot) { const hit = findDeepInput(n.shadowRoot); if (hit) return hit; }
        n = tw.nextNode();
      }
      return null;
    };

    const fObj = window.__agYtPendingFile;
    if (!fObj) return { ok: false, error: "staged file missing" };
    const dt = new DataTransfer();
    dt.items.add(fObj);

    const picker = findContainer(cSel || "ytcp-uploads-file-picker", scope());
    const pickerRoot = (picker && (picker.shadowRoot || picker)) || scope();

    const makeDataEvent = (kind, Ctor, propName) => {
      let ev = null;
      try {
        ev = new Ctor(kind, { [propName]: dt, bubbles: true, cancelable: true, composed: true });
      } catch (_) {
        ev = new Event(kind, { bubbles: true, cancelable: true, composed: true });
      }
      try {
        const cur = ev[propName];
        if (!cur || !cur.files || cur.files.length === 0) {
          Object.defineProperty(ev, propName, { value: dt, configurable: true });
        }
      } catch (_) {}
      return ev;
    };

    if (mode === "copy_paste") {
      const dropTarget = findContainer("#drag-and-drop-area, #content, ytcp-uploads-file-picker", pickerRoot) || picker || document.body;
      let pasted = false;
      for (const t of [dropTarget, picker, scope(), document.activeElement, document].filter(Boolean)) {
        try {
          t.focus && t.focus({ preventScroll: true });
          t.dispatchEvent(makeDataEvent("paste", typeof ClipboardEvent === "function" ? ClipboardEvent : Event, "clipboardData"));
          pasted = true;
        } catch (_) {}
      }
      return { ok: pasted, method: "copy_paste", hasInput: Boolean(findDeepInput(pickerRoot) || findDeepInput(scope())) };
    }

    if (mode === "drop") {
      const dropTargets = [
        findContainer("#drag-and-drop-area, #content, #animation, #circle", pickerRoot),
        picker,
        scope()
      ].filter((el, idx, arr) => el && arr.indexOf(el) === idx);
      if (!dropTargets.length) return { ok: false, error: "drop area not found" };
      const DragCtor = typeof DragEvent === "function" ? DragEvent : Event;
      for (const dtgt of dropTargets) {
        for (const type of ["dragenter", "dragover", "drop"]) {
          try {
            dtgt.dispatchEvent(makeDataEvent(type, DragCtor, "dataTransfer"));
          } catch (_) {}
        }
      }
      return { ok: true, method: "drop", targets: dropTargets.length };
    }

    if (mode === "polymer_direct") {
      const hosts = [picker, scope()].filter((el, idx, arr) => el && arr.indexOf(el) === idx);
      if (!hosts.length) return { ok: false, error: "picker host not found" };
      let fired = false;
      for (const host of hosts) {
        try {
          host.dispatchEvent(new CustomEvent("files-selected", { detail: { files: dt.files }, bubbles: true, composed: true }));
          host.dispatchEvent(new CustomEvent("files-selected", { detail: dt.files, bubbles: true, composed: true }));
          fired = true;
        } catch (_) {}
        for (const fnName of ["onFilesSelected", "onFilesSelected_", "handleFiles_", "onFileSelect_", "onDrop_"]) {
          try {
            if (typeof host[fnName] === "function") {
              if (fnName === "onDrop_") {
                const DragCtor = typeof DragEvent === "function" ? DragEvent : Event;
                host[fnName](makeDataEvent("drop", DragCtor, "dataTransfer"));
              } else if (fnName === "onFileSelect_") {
                host[fnName]({ target: { files: dt.files }, preventDefault() {}, stopPropagation() {} });
              } else {
                host[fnName](dt.files);
              }
              fired = true;
            }
          } catch (_) {}
        }
      }
      return { ok: fired, method: "polymer_direct" };
    }

    const inp = mode === "captured"
      ? (window.__agYtCap || findDeepInput(pickerRoot) || findDeepInput(scope()) || findDeepInput(document))
      : (findDeepInput(pickerRoot) || findDeepInput(scope()) || findDeepInput(document));
    if (!inp) return { ok: false, error: "file input not found" };

    inp.files = dt.files;
    inp.dispatchEvent(new Event("input", { bubbles: true, composed: true }));
    inp.dispatchEvent(new Event("change", { bubbles: true, composed: true }));
    return { ok: true, method: mode === "captured" ? "captured_input" : "data_transfer", count: inp.files.length, id: inp.id || "", accept: inp.accept || "" };
  }, [targetMode, acceptHint, containerSelector]);
}

async function ytPushFileToInput(tabId, file, targetMode = "captured", acceptHint = "", containerSelector = "") {
  try {
    await ytStageFileInPage(tabId, file);
    return await ytDispatchFileToPage(tabId, targetMode, acceptHint, containerSelector);
  } finally {
    await ytExec(tabId, () => { window.__agYtPendingFile = null; window.__agYtBuf = []; }).catch(() => {});
  }
}

async function ytCdpSetFileInput(tabId, filePath, { acceptHint = "", containerSelector = "", capturedOnly = false } = {}) {
  if (!filePath) return { ok: false, error: "missing file path" };
  const attached = await ensureDebuggerAttached(tabId);
  if (!attached) return { ok: false, error: "debugger_unavailable" };
  try {
    await chrome.debugger.sendCommand({ tabId }, "DOM.enable", {}).catch(() => {});
    const expr = `(() => {
      const hint = ${JSON.stringify(String(acceptHint || ""))};
      const cSel = ${JSON.stringify(String(containerSelector || ""))};
      const capOnly = ${JSON.stringify(Boolean(capturedOnly))};
      if (capOnly) return (window.__agYtCap && window.__agYtCap.tagName === "INPUT" && window.__agYtCap.type === "file") ? window.__agYtCap : null;
      const walkOne = (sel, root = document) => {
        if (!root || !sel) return null;
        try { const d = root.querySelector(sel); if (d) return d; } catch (_) {}
        const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
        let n = tw.currentNode;
        while (n) { if (n.shadowRoot) { const r = walkOne(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
        return null;
      };
      const isOpenDialog = (dlg) => dlg && dlg.getAttribute("aria-hidden") !== "true" && getComputedStyle(dlg).display !== "none" && getComputedStyle(dlg).visibility !== "hidden";
      const findUploadDialogScope = () => {
        const u = document.querySelector("ytcp-uploads-dialog");
        if (u && isOpenDialog(u)) {
          const uRoot = u.shadowRoot || u;
          if (walkOne('#select-files-button, input[type="file"], ytcp-uploads-file-picker, ytcp-video-thumbnail-editor', uRoot) ||
              walkOne('#select-files-button, input[type="file"], ytcp-uploads-file-picker, ytcp-video-thumbnail-editor', u)) return u;
        }
        const ed = document.querySelector("ytcp-video-metadata-editor");
        if (ed && isOpenDialog(ed)) return ed;
        for (const dlg of document.querySelectorAll("tp-yt-paper-dialog")) {
          if (isOpenDialog(dlg) && walkOne('#select-files-button, input[type="file"], ytcp-video-thumbnail-editor', dlg)) return dlg;
        }
        return u && isOpenDialog(u) ? u : document;
      };
      const findDeepInput = (root) => {
        if (!root) return null;
        const h = hint.toLowerCase();
        for (const el of root.querySelectorAll('input[type="file"]')) {
          const acc = (el.getAttribute("accept") || "").toLowerCase();
          const nm = (el.name || el.getAttribute("name") || "").toLowerCase();
          if (!h || acc.includes(h) || (h === "filedata" && (!acc || acc.includes("video") || acc.includes("mp4"))) || el.id === hint || nm === h) return el;
        }
        const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
        let n = tw.currentNode;
        while (n) { if (n.shadowRoot) { const hit = findDeepInput(n.shadowRoot); if (hit) return hit; } n = tw.nextNode(); }
        return null;
      };
      const scope = findUploadDialogScope();
      const container = cSel ? (walkOne(cSel, scope) || walkOne(cSel, document)) : null;
      const cRoot = container ? (container.shadowRoot || container) : null;
      return (cRoot && findDeepInput(cRoot)) || (container && findDeepInput(container)) || findDeepInput(scope.shadowRoot || scope) || findDeepInput(scope) || findDeepInput(document);
    })()`;
    const evalRes = await chrome.debugger.sendCommand({ tabId }, "Runtime.evaluate", {
      expression: expr,
      returnByValue: false,
      awaitPromise: false
    });
    const objectId = evalRes && evalRes.result && evalRes.result.objectId;
    if (!objectId) return { ok: false, error: "file_input_not_found" };
    await chrome.debugger.sendCommand({ tabId }, "DOM.setFileInputFiles", {
      files: [filePath],
      objectId
    });
    const sizeCheck = await chrome.debugger.sendCommand({ tabId }, "Runtime.callFunctionOn", {
      objectId,
      functionDeclaration: "function(){ const f = this.files && this.files[0]; return { count: this.files ? this.files.length : 0, size: f ? f.size : 0, name: f ? f.name : '' }; }",
      returnByValue: true
    }).catch(() => null);
    const val = sizeCheck && sizeCheck.result && sizeCheck.result.value;
    if (val && val.count > 0 && val.size === 0) {
      await chrome.debugger.sendCommand({ tabId }, "Runtime.callFunctionOn", {
        objectId,
        functionDeclaration: "function(){ try { this.value = ''; } catch (_) {} }",
        returnByValue: true
      }).catch(() => {});
      return { ok: false, error: "cdp_file_unreadable_in_webview" };
    }
    return { ok: true, method: capturedOnly ? "cdp_captured_input" : "cdp_file_input" };
  } catch (err) {
    return { ok: false, error: String((err && err.message) || err || "cdp_set_file_failed") };
  } finally {
    await releaseDebugger(tabId);
  }
}

async function ytGetElementCenterPoint(tabId, selectors, attrVal = "1") {
  return await ytExec(tabId, (sels, val) => {
    const walk = (sel, root = document) => {
      try { const d = root.querySelector(sel); if (d) return d; } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
      return null;
    };
    const isOpenDialog = (dlg) => dlg && dlg.getAttribute("aria-hidden") !== "true" && getComputedStyle(dlg).display !== "none" && getComputedStyle(dlg).visibility !== "hidden";
    const findUploadDialogScope = () => {
      const u = document.querySelector("ytcp-uploads-dialog");
      if (u && isOpenDialog(u) && walk('#select-files-button, input[type="file"], ytcp-video-thumbnail-editor', u)) return u;
      for (const dlg of document.querySelectorAll("tp-yt-paper-dialog")) {
        if (isOpenDialog(dlg) && walk('#select-files-button, input[type="file"]', dlg)) return dlg;
      }
      const ed = document.querySelector("ytcp-video-metadata-editor");
      if (ed && isOpenDialog(ed)) return ed;
      return document;
    };
    const scope = findUploadDialogScope();
    let el = null;
    for (const s of sels) {
      el = walk(s, scope) || (scope !== document ? walk(s, document) : null);
      if (el) break;
    }
    if (!el) return { ok: false };
    try { el.scrollIntoView({ block: "center", inline: "center", behavior: "instant" }); } catch (_) {}
    document.querySelectorAll('[data-ag-yt-upload]').forEach((x) => x.removeAttribute("data-ag-yt-upload"));
    el.setAttribute("data-ag-yt-upload", val);
    const selStr = '[data-ag-yt-upload="' + val + '"]';
    const inLightDom = Boolean(document.querySelector(selStr));
    const r = el.getBoundingClientRect();
    const v = window.visualViewport;
    const vw = Math.max(1, (v && v.width) || window.innerWidth || 1280);
    const vh = Math.max(1, (v && v.height) || window.innerHeight || 800);
    const ox = (v && v.offsetLeft) || 0;
    const oy = (v && v.offsetTop) || 0;
    const fx = r.width > 1 ? Math.min(0.992, Math.max(0.008, (r.left + r.width / 2 - ox) / vw)) : undefined;
    const fy = r.height > 1 ? Math.min(0.992, Math.max(0.008, (r.top + r.height / 2 - oy) / vh)) : undefined;
    return {
      ok: true,
      selector: inLightDom ? selStr : undefined,
      inLightDom,
      point: (fx != null && fy != null) ? { fx, fy } : undefined
    };
  }, [selectors, attrVal]).catch(() => ({ ok: false }));
}

/**
 * Zero-RAM trigger: when CDP DOM.setFileInputFiles already bound a disk-backed File onto
 * <input type="file">, re-emit change + Android-WebView-safe DragEvent("drop") + Polymer
 * files-selected using that existing File reference (no base64 staging, no button click).
 */
async function ytTriggerBoundInputUpload(tabId) {
  return await ytExec(tabId, () => {
    const walkOne = (sel, root = document) => {
      if (!root || !sel) return null;
      try { const d = root.querySelector(sel); if (d) return d; } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) { const r = walkOne(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
      return null;
    };
    const isOpenDialog = (dlg) => dlg && dlg.getAttribute("aria-hidden") !== "true" && getComputedStyle(dlg).display !== "none" && getComputedStyle(dlg).visibility !== "hidden";
    const u = document.querySelector("ytcp-uploads-dialog");
    const scope = (u && isOpenDialog(u)) ? u : ([...document.querySelectorAll("tp-yt-paper-dialog")].find((d) => isOpenDialog(d) && walkOne('input[type="file"], ytcp-uploads-file-picker', d)) || document);
    const picker = walkOne("ytcp-uploads-file-picker", scope) || walkOne("ytcp-uploads-file-picker", document);
    const pRoot = (picker && (picker.shadowRoot || picker)) || scope;
    const inp = walkOne('input[type="file"][name="Filedata"], input[type="file"]', pRoot) || walkOne('input[type="file"]', scope);
    if (!inp || !inp.files || !inp.files.length) return { ok: false, error: "no_bound_file" };
    const fObj = inp.files[0];
    if (!fObj || fObj.size === 0) return { ok: false, error: "zero_size_bound_file" };

    try { inp.dispatchEvent(new Event("input", { bubbles: true, composed: true })); } catch (_) {}
    try { inp.dispatchEvent(new Event("change", { bubbles: true, composed: true })); } catch (_) {}

    const dt = new DataTransfer();
    dt.items.add(fObj);
    const DragCtor = typeof DragEvent === "function" ? DragEvent : Event;
    const makeDropEv = (type) => {
      let ev = null;
      try { ev = new DragCtor(type, { dataTransfer: dt, bubbles: true, cancelable: true, composed: true }); }
      catch (_) { ev = new Event(type, { bubbles: true, cancelable: true, composed: true }); }
      try {
        if (!ev.dataTransfer || !ev.dataTransfer.files || !ev.dataTransfer.files.length) {
          Object.defineProperty(ev, "dataTransfer", { value: dt, configurable: true });
        }
      } catch (_) {}
      return ev;
    };
    const targets = [walkOne("#drag-and-drop-area, #content, #animation, #circle", pRoot), picker, scope].filter((el, i, a) => el && a.indexOf(el) === i);
    for (const t of targets) {
      for (const evType of ["dragenter", "dragover", "drop"]) {
        try { t.dispatchEvent(makeDropEv(evType)); } catch (_) {}
      }
    }
    for (const host of [picker, scope].filter((el, i, a) => el && a.indexOf(el) === i)) {
      try { host.dispatchEvent(new CustomEvent("files-selected", { detail: { files: dt.files }, bubbles: true, composed: true })); } catch (_) {}
    }
    return { ok: true, name: fObj.name || "", size: fObj.size };
  }).catch((e) => ({ ok: false, error: e.message }));
}

async function ytAttachVideoFile(tabId, rawPath, preferChooser = false) {
  const file = await resolveLocalFile(rawPath, true);
  let sz = file.size;
  if (!sz && chrome.antigem && chrome.antigem.stat) {
    sz = (await chrome.antigem.stat({ path: file.path }).catch(() => ({}))).size || 0;
  }

  // Wait cleanly inside open upload dialog scope (poll every 300ms up to 10s — does NOT require #select-files-button!)
  const ready = await ytWaitFor(tabId, () => {
    const walk = (sel, root = document) => {
      if (!root) return null;
      try { const d = root.querySelector(sel); if (d) return d; } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
      return null;
    };
    const isOpenDialog = (dlg) => dlg && dlg.getAttribute("aria-hidden") !== "true" && getComputedStyle(dlg).display !== "none" && getComputedStyle(dlg).visibility !== "hidden";
    const findUploadDialogScope = () => {
      const uploadDlg = document.querySelector("ytcp-uploads-dialog");
      if (uploadDlg && isOpenDialog(uploadDlg)) {
        if (walk('input[type="file"], ytcp-uploads-file-picker, #select-files-button', uploadDlg)) return uploadDlg;
      }
      for (const dlg of document.querySelectorAll("tp-yt-paper-dialog")) {
        if (!isOpenDialog(dlg)) continue;
        if (walk('input[type="file"], ytcp-uploads-file-picker, #select-files-button', dlg)) return dlg;
      }
      return null;
    };
    const scope = findUploadDialogScope();
    if (!scope) return null;
    const inp = walk('ytcp-uploads-file-picker input[type="file"], input[type="file"][name="Filedata"], input[type="file"]', scope);
    const btn = walk('#select-files-button, ytcp-uploads-file-picker #select-files-button', scope);
    const picker = walk('ytcp-uploads-file-picker', scope);
    return (inp || picker || btn) ? { ok: true, hasInput: !!inp, hasBtn: !!btn, hasPicker: !!picker, scopeTag: scope.tagName.toLowerCase() } : null;
  }, [], 10000, 300);

  if (!ready || !ready.ok) {
    throw new Error("YouTube Studio upload dialog did not open (ytcp-uploads-file-picker / file input not found).");
  }

  const checkUploadStarted = async () => await ytExec(tabId, (hadPicker, hadBtn) => {
    const walk = (sel, root = document) => {
      if (!root) return null;
      try { const d = root.querySelector(sel); if (d) return d; } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
      return null;
    };
    const isVis = (el) => {
      if (!el) return false;
      const b = el.getBoundingClientRect();
      const s = getComputedStyle(el);
      return b.width > 12 && b.height > 8 && s.display !== "none" && s.visibility !== "hidden";
    };
    const isOpenDialog = (dlg) => dlg && dlg.getAttribute("aria-hidden") !== "true" && getComputedStyle(dlg).display !== "none" && getComputedStyle(dlg).visibility !== "hidden";
    const findUploadDialogScope = () => {
      const uploadDlg = document.querySelector("ytcp-uploads-dialog");
      if (uploadDlg && isOpenDialog(uploadDlg)) return uploadDlg;
      for (const dlg of document.querySelectorAll("tp-yt-paper-dialog")) {
        if (isOpenDialog(dlg) && walk('ytcp-video-title, #title-textarea, ytcp-uploads-file-picker, input[type="file"], #select-files-button', dlg)) return dlg;
      }
      return document;
    };
    const scope = findUploadDialogScope();
    const titleBox = walk('ytcp-video-title #textbox, #title-textarea #textbox, [aria-label*="Add a title" i]', scope);
    const prog = walk('ytcp-video-upload-progress, .progress-label', scope);
    const picker = walk('ytcp-uploads-file-picker', scope);
    const selectBtn = walk('#select-files-button, ytcp-uploads-file-picker #select-files-button', scope);
    const detailsPanel = walk('ytcp-uploads-details, ytcp-video-metadata-editor', scope);
    const hasTitle = isVis(titleBox);
    const hasProg = Boolean(prog && (prog.innerText || "").trim());
    const pickerCollapsed = Boolean(
      (hadPicker && (!picker || !isVis(picker) || picker.hasAttribute("hidden"))) ||
      (hadBtn && !isVis(selectBtn) && (hasTitle || hasProg || Boolean(detailsPanel)))
    );
    return Boolean(hasTitle || hasProg || pickerCollapsed);
  }, [Boolean(ready.hasPicker), Boolean(ready.hasBtn)]).catch(() => false);

  const waitUploadStarted = async (tries = 7, intervalMs = 350) => {
    for (let i = 0; i < tries; i++) {
      await YT_W(intervalMs);
      if (await checkUploadStarted()) return true;
    }
    return false;
  };

  const isMobileEnv = (await ytIsAndroidPlatform()) || await ytExec(tabId, () => /Android|Mobile|iPhone|iPad/i.test(navigator.userAgent || "") || ("ontouchstart" in window && (navigator.maxTouchPoints || 0) > 0)).catch(() => false);
  const copyPasteCeiling = isMobileEnv ? YT_BIG_FILE_MOBILE : YT_BIG_FILE;
  const forceCopyPaste = YT_UPLOAD_METHOD === "copy_paste";
  const wantChooser = preferChooser || YT_FORCE_CHOOSER || YT_UPLOAD_METHOD === "chooser";
  const canStageInPage = forceCopyPaste || (!wantChooser && sz <= copyPasteCeiling);
  const errors = [];

  // =========================================================================
  // ZERO-BUTTON-CLICK DIRECT UPLOAD ENGINE (never clicks #select-files-button)
  // =========================================================================

  // Tier 1 (Primary on Phone Desktop Mode & Desktop for ANY file size — zero button click, zero base64 RAM crash):
  // CDP DOM.setFileInputFiles directly onto scoped ytcp-uploads-file-picker <input type="file">
  if (!wantChooser && !forceCopyPaste) {
    const cdpRes = await ytCdpSetFileInput(tabId, file.path, { acceptHint: "Filedata", containerSelector: "ytcp-uploads-file-picker" });
    if (cdpRes && cdpRes.ok) {
      if (await waitUploadStarted(5, 350)) {
        return { ok: true, method: cdpRes.method, file: file.filename, bytes: sz };
      }
      // Disk-backed file is already bound on <input>: trigger change + DragEvent drop + files-selected with 0 RAM overhead
      const trig = await ytTriggerBoundInputUpload(tabId);
      if (trig && trig.ok && await waitUploadStarted(5, 350)) {
        return { ok: true, method: "cdp_bound_drop_trigger", file: file.filename, bytes: sz };
      }
      errors.push("cdp_file_input:upload_not_started");
    } else if (cdpRes && cdpRes.error) {
      errors.push(`cdp_file_input:${cdpRes.error}`);
    }
  }

  // Tier 2 (Zero-Click In-Page Direct Upload for <=18MB mobile or <=20MB PC — 4 buttonless dispatch modes):
  if (canStageInPage) {
    try {
      await ytStageFileInPage(tabId, file);

      // Step 2A: Direct DataTransfer onto ytcp-uploads-dialog input[type="file"]
      const directRes = await ytDispatchFileToPage(tabId, "direct", "Filedata", "ytcp-uploads-file-picker");
      if (directRes && directRes.ok) {
        if (await waitUploadStarted(5, 350)) {
          return { ok: true, method: "direct_input", file: file.filename, bytes: sz };
        }
        errors.push("direct_input:upload_not_started");
      } else if (directRes && directRes.error) {
        errors.push(`direct_input:${directRes.error}`);
      }

      // Step 2B: Android-WebView-safe Drag-and-Drop directly onto ytcp-uploads-file-picker / dialog
      const dropRes = await ytDispatchFileToPage(tabId, "drop", "Filedata", "ytcp-uploads-file-picker");
      if (dropRes && dropRes.ok && await waitUploadStarted(5, 350)) {
        return { ok: true, method: "direct_drop", file: file.filename, bytes: sz };
      }

      // Step 2C: Polymer CustomEvent("files-selected") + direct picker component handler
      const polyRes = await ytDispatchFileToPage(tabId, "polymer_direct", "Filedata", "ytcp-uploads-file-picker");
      if (polyRes && polyRes.ok && await waitUploadStarted(5, 350)) {
        return { ok: true, method: "polymer_files_selected", file: file.filename, bytes: sz };
      }

      // Step 2D: Android-WebView-safe ClipboardEvent("paste") onto upload dialog
      const pasteRes = await ytDispatchFileToPage(tabId, "copy_paste", "Filedata", "ytcp-uploads-file-picker");
      if (pasteRes && pasteRes.ok && await waitUploadStarted(4, 350)) {
        return { ok: true, method: "copy_paste", file: file.filename, bytes: sz };
      }
    } catch (stageErr) {
      errors.push(`stage:${stageErr && stageErr.message ? stageErr.message : String(stageErr)}`);
    } finally {
      await ytExec(tabId, () => { window.__agYtPendingFile = null; window.__agYtBuf = []; }).catch(() => {});
    }
  }

  // Tier 3 (Zero-#select-files-button AntiGem native uploadFiles):
  // Step 3A: method:"drop" builds & assigns the file directly without clicking ANY button (<=25 MiB)
  if (chrome.antigem && typeof chrome.antigem.uploadFiles === "function") {
    if (!wantChooser && sz <= 25 * 1024 * 1024) {
      for (const dropSel of ['ytcp-uploads-file-picker input[type="file"]', 'input[type="file"][name="Filedata"]', 'input[type="file"]', 'ytcp-uploads-file-picker']) {
        const upDrop = await ytWithBlockerPass(tabId, () => chrome.antigem.uploadFiles({
          tabId,
          files: [file.path],
          selector: dropSel,
          method: "drop",
          timeoutMs: 15000
        })).catch((e) => ({ error: e.message }));
        if (upDrop && !upDrop.error && await waitUploadStarted(6, 350)) {
          return { ok: true, method: "antigem_direct_drop", file: file.filename, bytes: sz };
        }
      }
      errors.push("antigem_direct_drop:upload_not_started");
    }

    // Step 3B: Direct hidden <input type="file"> binding via AntiGem (still bypasses YouTube's broken #select-files-button!)
    // Only falls back to #select-files-button if user explicitly requested upload_method:"chooser"
    const targetSels = wantChooser
      ? ['#select-files-button button', '#select-files-button', 'ytcp-uploads-dialog input[type="file"]', 'ytcp-uploads-file-picker input[type="file"]']
      : ['ytcp-uploads-file-picker input[type="file"]', 'ytcp-uploads-dialog input[type="file"]', 'input[type="file"][name="Filedata"]', 'input[type="file"]'];
    const target = await ytGetElementCenterPoint(tabId, targetSels, "video");
    if (target && target.ok && (target.selector || target.point)) {
      const uploadOpts = {
        tabId,
        files: [file.path],
        method: wantChooser ? "chooser" : "auto",
        timeoutMs: 20000
      };
      if (target.selector && target.inLightDom) uploadOpts.selector = target.selector;
      if (target.point) uploadOpts.point = target.point;
      const up = await ytWithBlockerPass(tabId, () => chrome.antigem.uploadFiles(uploadOpts)).catch((e) => ({ error: e.message }));
      if (up && !up.error && await waitUploadStarted(8, 350)) {
        return { ok: true, method: wantChooser ? "antigem_chooser" : "antigem_direct_input", file: file.filename, bytes: sz };
      }
      errors.push(`antigem_direct:${(up && up.error) || "upload_not_started"}`);
    }
  }

  // Tier 4 (Explicit chooser opt-in ONLY — never clicks #select-files-button automatically on phone desktop mode)
  if (wantChooser) {
    await ytInstallFileCapture(tabId);
    try {
      await ytExec(tabId, () => {
        const walk = (sel, root = document) => {
          if (!root) return null;
          try { const d = root.querySelector(sel); if (d) return d; } catch (_) {}
          const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
          let n = tw.currentNode;
          while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
          return null;
        };
        const isOpenDialog = (dlg) => dlg && dlg.getAttribute("aria-hidden") !== "true" && getComputedStyle(dlg).display !== "none" && getComputedStyle(dlg).visibility !== "hidden";
        const u = document.querySelector("ytcp-uploads-dialog");
        const scope = (u && isOpenDialog(u) && walk('#select-files-button, input[type="file"]', u)) ||
          [...document.querySelectorAll("tp-yt-paper-dialog")].find((d) => isOpenDialog(d) && walk('#select-files-button, input[type="file"]', d)) ||
          document;
        const btn = walk('#select-files-button button, #select-files-button', scope);
        if (btn) btn.click();
      });
      await YT_W(350);
      const cdpCap = await ytCdpSetFileInput(tabId, file.path, { capturedOnly: true });
      if (cdpCap && cdpCap.ok && await waitUploadStarted(6, 350)) {
        return { ok: true, method: cdpCap.method, file: file.filename, bytes: sz };
      }
      if (sz <= copyPasteCeiling) {
        const pushed = await ytPushFileToInput(tabId, file, "captured", "");
        if (pushed && pushed.ok && await waitUploadStarted(6, 350)) {
          return { ok: true, method: "data_transfer_captured", file: file.filename, bytes: sz };
        }
      }
    } finally {
      await ytRestoreFileCapture(tabId);
    }
  }

  throw new Error(`Could not attach video directly to YouTube Studio without clicking Select Files (${errors.join(" | ") || "upload did not start"}).`);
}

// ===========================================================================
// Shadow-DOM Action Helpers (Click, Textbox Write, Dropdown, Radio)
// ===========================================================================

async function ytClickDeep(tabId, selectors, textRegex = null, opts = {}) {
  if (opts && opts.blurFirst) await ytBlurKeyboardAndSettle(tabId);
  const prep = await ytExec(tabId, (sels, reSrc, deferClick) => {
    const re = reSrc ? new RegExp(reSrc, "i") : null;
    const vis = (el) => {
      const b = el.getBoundingClientRect();
      const s = getComputedStyle(el);
      return b.width > 1 && b.height > 1 && s.visibility !== "hidden" && s.display !== "none" && Number(s.opacity || 1) >= 0.01;
    };
    const walk = (root, out = []) => {
      if (!root) return out;
      for (const s of sels) {
        try { for (const el of root.querySelectorAll(s)) out.push(el); } catch (_) {}
      }
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) walk(n.shadowRoot, out); n = tw.nextNode(); }
      return out;
    };
    const isOpenScope = (el) => {
      if (!el || el.getAttribute("aria-hidden") === "true") return false;
      const b = el.getBoundingClientRect();
      const s = getComputedStyle(el);
      return b.width > 10 && b.height > 10 && s.visibility !== "hidden" && s.display !== "none" && Number(s.opacity || 1) >= 0.01;
    };
    const findActiveScope = () => {
      const prioritySels = [
        "ytcp-text-menu[open]",
        "ytcp-date-picker tp-yt-paper-dialog",
        "ytcp-playlist-dialog",
        "ytcp-captions-upload-dialog",
        "ytcp-video-share-dialog",
        "ytcp-uploads-dialog",
        "ytcp-video-metadata-editor"
      ];
      for (const ps of prioritySels) {
        for (const el of document.querySelectorAll(ps)) {
          if (isOpenScope(el)) return el;
        }
      }
      for (const dlg of document.querySelectorAll("tp-yt-paper-dialog")) {
        if (isOpenScope(dlg)) return dlg;
      }
      return null;
    };
    const activeRoot = findActiveScope();
    let list = activeRoot ? walk(activeRoot) : [];
    if (!list.length) list = walk(document);
    const inActiveScope = (el) => {
      if (!el || !el.closest) return false;
      const closedDlg = el.closest('tp-yt-paper-dialog[aria-hidden="true"]');
      if (closedDlg) return false;
      return Boolean(el.closest("ytcp-uploads-dialog, ytcp-video-visibility-select, ytcp-text-menu[open], ytcp-playlist-dialog, ytcp-video-metadata-editor, tp-yt-paper-dialog:not([aria-hidden='true'])"));
    };

    const candidates = list.filter((e) => {
      if (!vis(e)) return false;
      if (!re) return true;
      const t = (e.getAttribute("aria-label") || e.innerText || e.textContent || "").replace(/\s+/g, " ").trim();
      return re.test(t);
    });
    candidates.sort((a, b) => (inActiveScope(b) ? 1 : 0) - (inActiveScope(a) ? 1 : 0));
    const target = candidates.find((e) => e.getAttribute("aria-disabled") !== "true" && !e.disabled) || candidates[0];
    if (!target) return { clicked: false };
    if (target.getAttribute("aria-disabled") === "true" || target.disabled) {
      return { clicked: false, disabled: true, label: (target.innerText || "").trim() };
    }

    const innerBtn = (target.shadowRoot && target.shadowRoot.querySelector("button, #radioContainer, #checkboxContainer")) || target;
    try { innerBtn.scrollIntoView({ block: "center", inline: "nearest", behavior: "instant" }); } catch (_) {}
    // Nudge scrollable container clear of fixed dialog header/footer in mobile desktop mode
    const v = window.visualViewport;
    const vw = (v && v.width) || window.innerWidth || 1280;
    const vh = (v && v.height) || window.innerHeight || 800;
    const ox = (v && v.offsetLeft) || 0;
    const oy = (v && v.offsetTop) || 0;
    let br = innerBtn.getBoundingClientRect();
    if (br.top < 72 || br.bottom > vh - 80) {
      let p = innerBtn.parentElement || (innerBtn.getRootNode && innerBtn.getRootNode().host);
      while (p && p !== document.body) {
        try {
          const st = getComputedStyle(p);
          if ((st.overflowY === "auto" || st.overflowY === "scroll") && p.scrollHeight > p.clientHeight + 20) {
            const targetCenter = br.top + br.height / 2;
            p.scrollTop += targetCenter - vh / 2;
            break;
          }
        } catch (_) {}
        p = p.parentElement || (p.getRootNode && p.getRootNode().host);
      }
      br = innerBtn.getBoundingClientRect();
    }
    const tapCoords = {
      fx: Math.max(0.008, Math.min(0.992, (br.left + br.width / 2 - ox) / vw)),
      fy: Math.max(0.008, Math.min(0.992, (br.top + br.height / 2 - oy) / vh)),
      x: Math.round(br.left + br.width / 2),
      y: Math.round(br.top + br.height / 2)
    };
    const label = (target.getAttribute("aria-label") || target.innerText || target.id || "").replace(/\s+/g, " ").trim().slice(0, 60);

    document.querySelectorAll('[data-ag-yt-tap="1"]').forEach((x) => x.removeAttribute("data-ag-yt-tap"));
    window.__agYtTapTarget = null;
    window.__agYtTapHost = null;
    if (deferClick) {
      innerBtn.setAttribute("data-ag-yt-tap", "1");
      window.__agYtTapTarget = innerBtn;
      window.__agYtTapHost = target;
      return { found: true, deferred: true, label, tapCoords };
    }
    innerBtn.click();
    return { clicked: true, label, tapCoords };
  }, [Array.isArray(selectors) ? selectors : [selectors], textRegex, Boolean(opts && opts.preferTrustedTap)]).catch(() => ({ clicked: false }));

  if (prep && prep.deferred && prep.found) {
    let tapped = prep.tapCoords ? await ytTrustedTap(tabId, prep.tapCoords, { requireTarget: true }) : false;
    if (!tapped) {
      await ytExec(tabId, () => {
        const el = window.__agYtTapTarget || document.querySelector('[data-ag-yt-tap="1"]');
        window.__agYtTapTarget = null;
        window.__agYtTapHost = null;
        if (el) {
          el.removeAttribute("data-ag-yt-tap");
          try { el.click(); } catch (_) {}
          return true;
        }
        // Check inside Shadow DOM too
        const walkTap = (root) => {
          const hit = root.querySelector('[data-ag-yt-tap="1"]');
          if (hit) return hit;
          const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
          let n = tw.currentNode;
          while (n) { if (n.shadowRoot) { const r = walkTap(n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
          return null;
        };
        const deepHit = walkTap(document);
        if (deepHit) {
          deepHit.removeAttribute("data-ag-yt-tap");
          try { deepHit.click(); } catch (_) {}
          return true;
        }
        return false;
      }).catch(() => false);
    } else {
      await ytExec(tabId, () => {
        window.__agYtTapTarget = null;
        window.__agYtTapHost = null;
        const walkClean = (root) => {
          root.querySelectorAll('[data-ag-yt-tap="1"]').forEach((x) => x.removeAttribute("data-ag-yt-tap"));
          const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
          let n = tw.currentNode;
          while (n) { if (n.shadowRoot) walkClean(n.shadowRoot); n = tw.nextNode(); }
        };
        walkClean(document);
      }).catch(() => {});
    }
    return { clicked: true, label: prep.label, tapCoords: prep.tapCoords, method: tapped ? "trusted_tap" : "dom_click" };
  }
  return prep || { clicked: false };
}

function ytNormalizeCompare(s) {
  return String(s || "")
    .replace(/[\u200B-\u200D\uFEFF]/g, "")
    .replace(/\s+/g, " ")
    .trim()
    .toLowerCase();
}

function ytVerifyTextValue(actual, expected, { stemHint = "", checkTitleLength = false } = {}) {
  const a = ytNormalizeCompare(actual);
  const expNorm = ytNormalizeCompare(expected);
  const lines = String(expected || "")
    .replace(/\r\n/g, "\n")
    .split("\n")
    .map((l) => l.trim())
    .filter(Boolean);
  if (!lines.length) {
    return { ok: true, duplicated: false, headOk: true, midOk: true, tailOk: true, lengthOk: true, stemOk: true, actualLen: a.length };
  }
  const head = ytNormalizeCompare(lines[0]).slice(0, 24);
  const midLine = lines.length >= 3 ? ytNormalizeCompare(lines[Math.floor(lines.length / 2)]).slice(0, 20) : "";
  const tail = ytNormalizeCompare(lines[lines.length - 1]).slice(-18);
  const headCount = head ? a.split(head).length - 1 : 1;
  const expectedHeadCount = head ? Math.max(1, expNorm.split(head).length - 1) : 1;
  const headOk = Boolean(a.length >= Math.min(4, expNorm.length) && (!head || headCount >= 1));
  const duplicated = Boolean(head && headCount > expectedHeadCount);
  const midOk = !midLine || a.includes(midLine);
  const tailOk = expNorm.length <= 24 || !tail || a.includes(tail);
  const lengthRatioOk = expNorm.length <= 24 || a.length >= Math.floor(expNorm.length * 0.82);
  const lengthOk = !checkTitleLength || a.length <= expNorm.length + 6;
  const stemNorm = ytNormalizeCompare(stemHint);
  const stemOk = !stemNorm || !checkTitleLength || expNorm.includes(stemNorm) || !a.startsWith(stemNorm);
  return {
    ok: headOk && !duplicated && midOk && tailOk && lengthRatioOk && lengthOk && stemOk,
    duplicated,
    headOk,
    midOk,
    tailOk,
    lengthRatioOk,
    lengthOk,
    stemOk,
    actualLen: a.length
  };
}

function ytImgSizeFromDataUrl(url) {
  try {
    const b64 = String(url || "").split(",")[1];
    if (!b64) return null;
    const bin = atob(b64.slice(0, 65536));
    if (bin.charCodeAt(0) === 0x89 && bin.charCodeAt(1) === 0x50) {
      return {
        w: ((bin.charCodeAt(16) << 24) | (bin.charCodeAt(17) << 16) | (bin.charCodeAt(18) << 8) | bin.charCodeAt(19)) >>> 0,
        h: ((bin.charCodeAt(20) << 24) | (bin.charCodeAt(21) << 16) | (bin.charCodeAt(22) << 8) | bin.charCodeAt(23)) >>> 0
      };
    }
    let i = 2;
    while (i + 9 < bin.length) {
      if (bin.charCodeAt(i) !== 0xFF) { i++; continue; }
      const m = bin.charCodeAt(i + 1);
      if (m >= 0xC0 && m <= 0xC3) {
        return {
          h: (bin.charCodeAt(i + 5) << 8) | bin.charCodeAt(i + 6),
          w: (bin.charCodeAt(i + 7) << 8) | bin.charCodeAt(i + 8)
        };
      }
      i += 2 + Math.max(2, (bin.charCodeAt(i + 2) << 8) | bin.charCodeAt(i + 3));
    }
  } catch (_) {}
  return null;
}

async function ytArmTapProbe(tabId) {
  return await ytExec(tabId, () => {
    const p = window.__agYtTapProbe || (window.__agYtTapProbe = { seq: 0, seenSeq: 0, targetHitSeq: 0, events: 0, armed: false });
    if (!p.armed) {
      p.armed = true;
      const onTap = (ev) => {
        p.seenSeq = p.seq;
        p.events++;
        const want = window.__agYtTapTarget;
        const host = window.__agYtTapHost;
        if (want || host) {
          const path = (ev && typeof ev.composedPath === "function") ? ev.composedPath() : [ev && ev.target];
          const hit = path.some((node) =>
            node === want || node === host ||
            (node && node.getAttribute && node.getAttribute("data-ag-yt-tap") === "1") ||
            (want && node && want.contains && want.contains(node)) ||
            (host && node && host.contains && host.contains(node))
          );
          if (hit) p.targetHitSeq = p.seq;
        } else {
          p.targetHitSeq = p.seq;
        }
      };
      for (const ev of ["pointerdown", "mousedown", "click", "touchstart", "focusin"]) {
        window.addEventListener(ev, onTap, true);
      }
    }
    p.seq += 1;
    const v = window.visualViewport;
    return {
      seq: p.seq,
      vw: Math.max(1, (v && v.width) || window.innerWidth || 1280),
      vh: Math.max(1, (v && v.height) || window.innerHeight || 800),
      ox: (v && v.offsetLeft) || 0,
      oy: (v && v.offsetTop) || 0
    };
  }).catch(() => null);
}

async function ytCheckTapProbe(tabId, seq, requireTarget = false) {
  if (!seq) return false;
  for (const waitMs of [25, 65]) {
    await YT_W(waitMs);
    const seen = await ytExec(tabId, (targetSeq, strict) => {
      const p = window.__agYtTapProbe;
      if (!p) return false;
      if (strict && (window.__agYtTapTarget || window.__agYtTapHost)) {
        return p.targetHitSeq >= targetSeq;
      }
      return p.seenSeq >= targetSeq;
    }, [seq, Boolean(requireTarget)]).catch(() => false);
    if (seen) return true;
  }
  return false;
}

async function ytTrustedTap(tabId, coords, opts = {}) {
  if (!coords) return false;
  const requireTarget = Boolean(opts && opts.requireTarget);
  const hasFrac = typeof coords.fx === "number" && Number.isFinite(coords.fx) && typeof coords.fy === "number" && Number.isFinite(coords.fy);
  const hasPx = typeof coords.x === "number" && Number.isFinite(coords.x) && typeof coords.y === "number" && Number.isFinite(coords.y);
  if (!hasFrac && !hasPx) return false;

  const fx = hasFrac ? Math.max(0.008, Math.min(0.992, coords.fx)) : null;
  const fy = hasFrac ? Math.max(0.008, Math.min(0.992, coords.fy)) : null;

  // Temporarily yield touch-blocker AND floating phone AI Lock pill ONLY for this AI programmatic tap, then restore in finally
  const setBlockerPass = async (pass) => {
    await ytExec(tabId, (p) => {
      const blk = document.getElementById("ag-yt-deep-lock-blocker");
      const pill = document.getElementById("ag-yt-deep-lock-pill");
      const s = window.__agYtDeepLock;
      if (blk) {
        blk.dataset.agTapPass = p ? "1" : "0";
        if (p) {
          blk.style.pointerEvents = "none";
        } else if (s && !s.pausedByUser && !s.unlockedByUser) {
          blk.style.pointerEvents = "auto";
        }
      }
      if (pill) {
        pill.style.pointerEvents = p ? "none" : "auto";
      }
    }, [pass]).catch(() => {});
  };

  await setBlockerPass(true);
  try {
    const probe = await ytArmTapProbe(tabId);
    const vw = (probe && probe.vw) || 1280;
    const vh = (probe && probe.vh) || 800;
    const cssX = hasPx ? Math.round(coords.x) : Math.round(fx * vw + ((probe && probe.ox) || 0));
    const cssY = hasPx ? Math.round(coords.y) : Math.round(fy * vh + ((probe && probe.oy) || 0));

    // Fast path (zero screenshot lag on Android): native fractional tap directly through AntiGem
    if (hasFrac && chrome.antigem && typeof chrome.antigem.automation === "function") {
      try {
        await chrome.antigem.automation({ tabId, busy: true, locked: true, tap: { fx, fy } });
        if (await ytCheckTapProbe(tabId, probe && probe.seq, requireTarget)) return true;
      } catch (_) {}
    }

    // Fallback calibration only if fast native tap did not land on target
    let shotDims = null;
    if (chrome.tabs && typeof chrome.tabs.captureVisibleTab === "function") {
      const tabInfo = await chrome.tabs.get(tabId).catch(() => null);
      await chrome.tabs.update(tabId, { active: true }).catch(() => {});
      const dataUrl = await chrome.tabs.captureVisibleTab((tabInfo && tabInfo.windowId) ?? null, { format: "jpeg", quality: 15 }).catch(() => null);
      if (dataUrl) shotDims = ytImgSizeFromDataUrl(dataUrl);
    }

    if (await ensureDebuggerAttached(tabId)) {
      try {
        const dispatchCdpTap = async (x, y) => {
          const cdpProbe = await ytArmTapProbe(tabId);
          for (const type of ["mouseMoved", "mousePressed", "mouseReleased"]) {
            await chrome.debugger.sendCommand({ tabId }, "Input.dispatchMouseEvent", {
              type,
              x,
              y,
              button: "left",
              clickCount: 1,
              buttons: type === "mousePressed" ? 1 : 0
            });
          }
          return await ytCheckTapProbe(tabId, cdpProbe && cdpProbe.seq, requireTarget);
        };

        let zoom = 1;
        try { if (chrome.tabs && typeof chrome.tabs.getZoom === "function") zoom = (await chrome.tabs.getZoom(tabId)) || 1; } catch (_) {}
        const zoomedX = Math.round(cssX * (Math.abs(zoom - 1) > 0.01 ? zoom : 1));
        const zoomedY = Math.round(cssY * (Math.abs(zoom - 1) > 0.01 ? zoom : 1));
        if (await dispatchCdpTap(zoomedX, zoomedY)) return true;

        if (hasFrac && shotDims && shotDims.w > 0 && shotDims.h > 0) {
          const shotX = Math.round(fx * shotDims.w);
          const shotY = Math.round(fy * shotDims.h);
          if ((shotX !== zoomedX || shotY !== zoomedY) && await dispatchCdpTap(shotX, shotY)) return true;
        }
      } catch (_) {} finally {
        await releaseDebugger(tabId);
      }
    }

    if (hasPx && chrome.antigem && typeof chrome.antigem.automation === "function") {
      try {
        const pxProbe = await ytArmTapProbe(tabId);
        await chrome.antigem.automation({ tabId, busy: true, locked: true, tap: { x: cssX, y: cssY, ...(hasFrac ? { fx, fy } : {}) } });
        if (await ytCheckTapProbe(tabId, pxProbe && pxProbe.seq, requireTarget)) return true;
      } catch (_) {}
    }

    return false;
  } finally {
    await setBlockerPass(false);
  }
}

async function ytBlurKeyboardAndSettle(tabId) {
  try {
    await ytExec(tabId, () => {
      try {
        let a = document.activeElement;
        while (a && a.shadowRoot && a.shadowRoot.activeElement) a = a.shadowRoot.activeElement;
        if (a && typeof a.blur === "function" && a !== document.body && a !== document.documentElement) {
          a.blur();
        }
        window.getSelection()?.removeAllRanges();
      } catch (_) {}
    });
    await YT_W(150);
  } catch (_) {}
}

async function ytWriteTextbox(tabId, selectors, text, dbg, { maxLen = 5000, label = "field", stemHint = "" } = {}) {
  let raw = String(text || "").replace(/\r\n/g, "\n");
  if (label === "title") raw = raw.replace(/\n+/g, " ");
  const clean = raw.slice(0, maxLen).trim();
  if (!clean) return { ok: true, skipped: true };

  const extraSelectors =
    label === "title"
      ? [
          "ytcp-video-title ytcp-social-suggestions-textbox #textbox",
          "ytcp-video-title #textbox",
          "#title-textarea ytcp-social-suggestions-textbox #textbox",
          '#title-textarea [contenteditable="true"]',
          'ytcp-social-suggestions-textbox#title-textarea #textbox',
          '[aria-label*="Add a title" i]',
          '[aria-label*="title that describes" i]'
        ]
      : label === "description"
        ? [
            "ytcp-video-description ytcp-social-suggestions-textbox #textbox",
            "ytcp-video-description #textbox",
            "#description-textarea ytcp-social-suggestions-textbox #textbox",
            '#description-textarea [contenteditable="true"]',
            'ytcp-social-suggestions-textbox#description-textarea #textbox',
            '[aria-label*="Tell viewers" i]',
            '[aria-label*="description" i]'
          ]
        : [];
  const allSelectors = [...new Set([...(Array.isArray(selectors) ? selectors : [selectors]), ...extraSelectors])];
  const checkTitleLength = label === "title";
  const expectsMultiline = label !== "title" && clean.includes("\n");

  let lastExecErr = null;
  const runBoxOp = async (mode, valStr = "") => {
    return await ytExec(tabId, (sels, opMode, val, lbl) => {
      const isVis = (el) => {
        if (!el) return false;
        const b = el.getBoundingClientRect();
        const st = getComputedStyle(el);
        return b.width > 20 && b.height > 10 && st.display !== "none" && st.visibility !== "hidden" && Number(st.opacity || 1) >= 0.01;
      };
      const isExcluded = (el) => {
        if (!el) return true;
        const aria = (el.getAttribute("aria-label") || "").toLowerCase();
        if (el.closest('[role="search"], ytcp-omnisearch') || /search/i.test(aria)) return true;
        if (lbl === "title" && el.closest("#description-textarea, ytcp-video-description")) return true;
        if (lbl === "description" && el.closest("#title-textarea, ytcp-video-title")) return true;
        return false;
      };
      const collectRoots = () => {
        const prioritized = [];
        const walkScopes = (root) => {
          if (!root) return;
          for (const sel of ["ytcp-uploads-dialog", "ytcp-video-metadata-details", "ytcp-video-metadata-editor"]) {
            try {
              for (const d of root.querySelectorAll(sel)) {
                if (d.getAttribute("aria-hidden") !== "true" && isVis(d)) prioritized.push(d);
              }
            } catch (_) {}
          }
          const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
          let n = tw.currentNode;
          while (n) { if (n.shadowRoot) walkScopes(n.shadowRoot); n = tw.nextNode(); }
        };
        walkScopes(document);
        return prioritized.length ? [...prioritized, document] : [document];
      };
      const findInRoot = (sel, root) => {
        if (!root) return null;
        try {
          for (const el of root.querySelectorAll(sel)) {
            if (isVis(el) && !isExcluded(el)) return el;
          }
        } catch (_) {}
        const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
        let n = tw.currentNode;
        while (n) {
          if (n.shadowRoot) {
            const hit = findInRoot(sel, n.shadowRoot);
            if (hit) return hit;
          }
          n = tw.nextNode();
        }
        return null;
      };
      let el = null;
      for (const scope of collectRoots()) {
        for (const s of sels) {
          el = findInRoot(s, scope.shadowRoot || scope) || (scope !== document ? findInRoot(s, scope) : null);
          if (el) break;
        }
        if (el) break;
      }
      if (!el) return { found: false };

      if (opMode !== "verify") {
        try { el.scrollIntoView({ block: "center", inline: "nearest" }); } catch (_) {}
      }
      const r = el.getBoundingClientRect();
      const v = window.visualViewport;
      const vw = (v && v.width) || window.innerWidth || 1;
      const vh = (v && v.height) || window.innerHeight || 1;
      const ox = (v && v.offsetLeft) || 0;
      const oy = (v && v.offsetTop) || 0;
      const tapCoords = {
        fx: Math.max(0.008, Math.min(0.992, (r.left + Math.min(48, Math.max(12, r.width * 0.25)) - ox) / vw)),
        fy: Math.max(0.008, Math.min(0.992, (r.top + Math.min(20, Math.max(8, r.height * 0.5)) - oy) / vh))
      };

      const isInput = el.tagName === "INPUT" || el.tagName === "TEXTAREA";
      const readText = () =>
        String(isInput ? el.value || "" : el.innerText || el.textContent || "")
          .replace(/[\u200B-\u200D\uFEFF]/g, "")
          .trim();
      const deepActive = () => {
        let a = document.activeElement;
        while (a && a.shadowRoot && a.shadowRoot.activeElement) a = a.shadowRoot.activeElement;
        return a;
      };
      const placeCaret = () => {
        el.focus({ preventScroll: true });
        if (!isInput) {
          try {
            const rng = document.createRange();
            rng.selectNodeContents(el);
            rng.collapse(false);
            const sel = window.getSelection();
            sel.removeAllRanges();
            sel.addRange(rng);
          } catch (_) {}
        }
      };
      const setNativeInput = (target, value) => {
        const proto = target.tagName === "TEXTAREA" ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
        const setter = Object.getOwnPropertyDescriptor(proto, "value")?.set;
        if (setter) setter.call(target, value);
        else target.value = value;
      };
      const dispatchSyncEvents = (inputType, data) => {
        try {
          el.dispatchEvent(new InputEvent("input", { bubbles: true, composed: true, inputType, data }));
        } catch (_) {
          el.dispatchEvent(new Event("input", { bubbles: true, composed: true }));
        }
        el.dispatchEvent(new Event("change", { bubbles: true, composed: true }));
      };
      const clearEl = () => {
        el.focus({ preventScroll: true });
        if (isInput) {
          setNativeInput(el, "");
          dispatchSyncEvents("deleteContentBackward", "");
          return;
        }
        try {
          const rng = document.createRange();
          rng.selectNodeContents(el);
          const sel = window.getSelection();
          sel.removeAllRanges();
          sel.addRange(rng);
          document.execCommand("selectAll", false, null);
          document.execCommand("delete", false, null);
        } catch (_) {}
        if (readText()) {
          el.textContent = "";
        }
        try {
          el.dispatchEvent(new InputEvent("input", { bubbles: true, composed: true, inputType: "deleteContentBackward", data: "" }));
        } catch (_) {}
      };

      if (opMode === "focus") {
        placeCaret();
        return { found: true, isInput, tapCoords, hasFocus: deepActive() === el, text: readText() };
      }
      if (opMode === "clear") {
        clearEl();
        return { found: true, isInput, tapCoords, hasFocus: deepActive() === el, text: readText() };
      }
      if (opMode === "paste") {
        clearEl();
        placeCaret();
        if (isInput) {
          setNativeInput(el, val);
          dispatchSyncEvents("insertFromPaste", val);
        } else {
          let pasted = false;
          try {
            const dt = new DataTransfer();
            dt.setData("text/plain", val);
            pasted = el.dispatchEvent(new ClipboardEvent("paste", { clipboardData: dt, bubbles: true, cancelable: true, composed: true }));
          } catch (_) {}
          if (!readText()) {
            document.execCommand("insertText", false, val);
            dispatchSyncEvents("insertFromPaste", val);
          } else if (pasted) {
            el.dispatchEvent(new Event("change", { bubbles: true, composed: true }));
          }
        }
        return { found: true, isInput, tapCoords, text: readText() };
      }
      if (opMode === "lines") {
        clearEl();
        placeCaret();
        if (isInput) {
          setNativeInput(el, val);
          dispatchSyncEvents("insertText", val);
        } else {
          const lines = val.split("\n");
          for (let i = 0; i < lines.length; i++) {
            if (lines[i]) document.execCommand("insertText", false, lines[i]);
            if (i < lines.length - 1) {
              const okPara = document.execCommand("insertParagraph", false, null);
              if (!okPara) document.execCommand("insertLineBreak", false, null);
            }
          }
          if (readText()) dispatchSyncEvents("insertText", val);
        }
        return { found: true, isInput, tapCoords, text: readText() };
      }
      if (opMode === "direct") {
        clearEl();
        placeCaret();
        if (isInput) setNativeInput(el, val);
        else el.textContent = val;
        dispatchSyncEvents("insertText", val);
        return { found: true, isInput, tapCoords, text: readText() };
      }
      if (opMode === "commit") {
        el.dispatchEvent(new Event("change", { bubbles: true, composed: true }));
        try { el.blur(); } catch (_) {}
        return { found: true, isInput, tapCoords, text: readText() };
      }
      return { found: true, isInput, tapCoords, hasFocus: deepActive() === el, text: readText() };
    }, [allSelectors, mode, valStr, label]).catch((e) => {
      lastExecErr = e && e.message ? e.message : String(e);
      return { found: false, error: lastExecErr };
    });
  };

  // Wait up to 4.5s for textbox to mount cleanly
  let boxState = null;
  const mountDeadline = Date.now() + 4500;
  while (Date.now() < mountDeadline) {
    boxState = await runBoxOp("focus");
    if (boxState && boxState.found) break;
    await YT_W(250);
  }
  if (!boxState || !boxState.found) {
    throw new Error(`YouTube Studio ${label} textbox not found.${lastExecErr ? ` (${lastExecErr})` : ""}`);
  }

  const writeOnce = async () => {
    // For multi-line descriptions, write line-by-line cleanly first so line breaks never collapse;
    // for single-line fields, paste cleanly then fall back to line insertion & CDP.
    const modes = expectsMultiline ? ["lines", "paste"] : ["paste", "lines"];
    for (const mode of modes) {
      await runBoxOp("clear");
      await YT_HUMAN_PAUSE(140, 240);
      const st = await runBoxOp(mode, clean);
      if (!st || !st.found) continue;
      await YT_HUMAN_PAUSE(280, 440);
      const stCheck = await runBoxOp("verify");
      const textAfter = (stCheck && stCheck.text) || st.text || "";
      const v = ytVerifyTextValue(textAfter, clean, { stemHint, checkTitleLength });
      if (v.ok) {
        return { ok: true, method: st.isInput ? "native_input" : mode, text: textAfter };
      }
      if (st.isInput) break;
    }

    // Tier 3: Trusted tap + on-demand CDP Input.insertText line by line with human settle
    if (dbg) {
      const cdpRes = await ytRunWithDbg(tabId, dbg, async (hasDbg) => {
        if (!hasDbg) return null;
        const focused = await runBoxOp("focus");
        if (focused && focused.tapCoords) {
          await ytTrustedTap(tabId, focused.tapCoords);
          await YT_HUMAN_PAUSE(180, 280);
        }
        await runBoxOp("clear");
        await ytSelectAll(tabId);
        await ytKey(tabId, "Backspace");
        await YT_W(120);
        await runBoxOp("clear");

        const rawLines = clean.split("\n");
        for (let i = 0; i < rawLines.length; i++) {
          if (rawLines[i]) await ytType(tabId, rawLines[i]);
          if (i < rawLines.length - 1) await ytKey(tabId, "Enter");
          await YT_W(rawLines[i].length > 60 ? 60 : 35);
        }
        await YT_HUMAN_PAUSE(320, 480);
        const stCheck = await runBoxOp("verify");
        const textAfter = (stCheck && stCheck.text) || "";
        const v = ytVerifyTextValue(textAfter, clean, { stemHint, checkTitleLength });
        return v.ok ? { ok: true, method: "cdp_lines", text: textAfter } : null;
      });
      if (cdpRes) return cdpRes;
    }

    // Tier 4: Direct textContent/value setter + synthetic Polymer sync
    const directSt = await runBoxOp("direct", clean);
    await YT_HUMAN_PAUSE(260, 400);
    const directCheck = await runBoxOp("verify");
    const directText = (directCheck && directCheck.text) || (directSt && directSt.text) || "";
    const directV = ytVerifyTextValue(directText, clean, { stemHint, checkTitleLength });
    if (directV.ok) {
      return { ok: true, method: "direct_sync", text: directText };
    }

    return { ok: false, text: directText, verify: directV };
  };

  await YT_HUMAN_PAUSE(180, 300);
  let attempt = await writeOnce();
  if (!attempt.ok) {
    await YT_HUMAN_PAUSE(350, 520);
    boxState = await runBoxOp("focus");
    if (boxState && boxState.tapCoords) await ytTrustedTap(tabId, boxState.tapCoords);
    attempt = await writeOnce();
  }
  if (!attempt.ok) {
    throw new Error(`YouTube Studio ${label} did not retain clean text (got "${String(attempt.text || "").slice(0, 60)}").`);
  }

  // Commit Polymer/Lit binding & re-verify smoothly so late filename prefill cannot overwrite Title/Desc
  await runBoxOp("commit");
  await YT_HUMAN_PAUSE(360, 520);
  const settled = await runBoxOp("verify");
  const settledText = (settled && settled.text) || attempt.text || "";
  const settledV = ytVerifyTextValue(settledText, clean, { stemHint, checkTitleLength });
  let finalText = settledText;
  let finalMethod = attempt.method;

  if (!settledV.ok) {
    boxState = await runBoxOp("focus");
    const recovered = await writeOnce();
    if (!recovered.ok) {
      throw new Error(`YouTube Studio ${label} lost text after settle (got "${String(recovered.text || "").slice(0, 60)}").`);
    }
    await runBoxOp("commit");
    await YT_HUMAN_PAUSE(450, 620);
    const postRecover = await runBoxOp("verify");
    finalText = (postRecover && postRecover.text) || recovered.text || "";
    const finalV = ytVerifyTextValue(finalText, clean, { stemHint, checkTitleLength });
    if (!finalV.ok) {
      throw new Error(`YouTube Studio ${label} failed stability check (got "${String(finalText).slice(0, 60)}").`);
    }
    finalMethod = `${recovered.method}_recovered`;
  }

  return {
    ok: true,
    method: finalMethod,
    length: finalText.length,
    text_head: finalText.slice(0, 40),
    formatting_preserved: !expectsMultiline || /\n/.test(finalText),
    stability_verified: true
  };
}

// ===========================================================================
// Metadata, Thumbnail, Show More, Video Elements, Checks, Visibility
// ===========================================================================

async function ytOptimizeThumbnailIfNeeded(tabId, file) {
  if (!file || file.size <= YT_MAX_THUMB_BYTES) return { file, optimized: false };
  if (!chrome.antigem || typeof chrome.antigem.readFile !== "function" || typeof chrome.antigem.writeFile !== "function") {
    throw new Error(`Thumbnail file size (${(file.size / (1024 * 1024)).toFixed(2)} MB) exceeds YouTube's 2 MB limit.`);
  }
  const raw = await chrome.antigem.readFile({ path: file.path, encoding: "base64" });
  const b64 = typeof raw === "string" ? raw : raw && raw.data;
  if (!b64) throw new Error("Unable to read oversized thumbnail for compression.");

  const startRes = await ytExec(tabId, (inB64, mime, maxBytes) => {
    const jobKey = "__agYtThumbOptJob";
    window[jobKey] = { done: false };
    try {
      const bin = atob(inB64);
      const bytes = new Uint8Array(bin.length);
      for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
      const blob = new Blob([bytes], { type: mime || "image/png" });
      const objUrl = URL.createObjectURL(blob);
      const img = new Image();
      img.onload = () => {
        try {
          URL.revokeObjectURL(objUrl);
          let w = img.naturalWidth || 1280;
          let h = img.naturalHeight || 720;
          const scale = Math.min(1, 1920 / w, 1920 / h);
          w = Math.max(320, Math.round(w * scale));
          h = Math.max(320, Math.round(h * scale));
          const canvas = document.createElement("canvas");
          canvas.width = w;
          canvas.height = h;
          const ctx = canvas.getContext("2d");
          ctx.drawImage(img, 0, 0, w, h);
          for (const q of [0.92, 0.84, 0.76, 0.68, 0.58]) {
            const dataUrl = canvas.toDataURL("image/jpeg", q);
            const b64Out = dataUrl.split(",")[1] || "";
            const estBytes = Math.floor(b64Out.length * 0.75);
            if (estBytes <= maxBytes) {
              window[jobKey] = { done: true, ok: true, b64: b64Out, bytes: estBytes, quality: q, width: w, height: h };
              return;
            }
          }
          const fallbackUrl = canvas.toDataURL("image/jpeg", 0.5);
          const fb = fallbackUrl.split(",")[1] || "";
          window[jobKey] = { done: true, ok: true, b64: fb, bytes: Math.floor(fb.length * 0.75), quality: 0.5, width: w, height: h };
        } catch (err) {
          window[jobKey] = { done: true, ok: false, error: err && err.message ? err.message : String(err) };
        }
      };
      img.onerror = () => {
        try { URL.revokeObjectURL(objUrl); } catch (_) {}
        window[jobKey] = { done: true, ok: false, error: "Thumbnail image decode failed" };
      };
      img.src = objUrl;
      return { started: true };
    } catch (e) {
      window[jobKey] = { done: true, ok: false, error: e && e.message ? e.message : String(e) };
      return { started: false, error: window[jobKey].error };
    }
  }, [b64, file.mimeType, Math.floor(1.85 * 1024 * 1024)]).catch(() => ({ started: false }));

  if (!startRes || !startRes.started) {
    throw new Error(`Thumbnail optimization could not start (${(startRes && startRes.error) || "exec failed"}).`);
  }

  let outJpgB64 = null;
  const deadline = Date.now() + 12000;
  while (Date.now() < deadline) {
    await YT_W(120);
    const poll = await ytExec(tabId, () => {
      const j = window.__agYtThumbOptJob;
      if (j && j.done) {
        try { delete window.__agYtThumbOptJob; } catch (_) {}
        return j;
      }
      return { done: false };
    }).catch(() => ({ done: false }));
    if (poll && poll.done) {
      outJpgB64 = poll;
      break;
    }
  }
  await ytExec(tabId, () => { try { delete window.__agYtThumbOptJob; } catch (_) {} }).catch(() => {});

  if (!outJpgB64 || !outJpgB64.ok || !outJpgB64.b64 || outJpgB64.bytes > YT_MAX_THUMB_BYTES) {
    throw new Error(`Thumbnail (${(file.size / (1024 * 1024)).toFixed(2)} MB) could not be compressed under 2 MB.`);
  }
  const stem = String(file.filename || "thumb").replace(/\.[^.]+$/, "");
  const outPath = `~/yt-thumbs/${stem}_yt.jpg`;
  const written = await chrome.antigem.writeFile({ path: outPath, data: outJpgB64.b64, encoding: "base64" });
  const finalPath = (written && written.path) || outPath;
  const optFile = await resolveLocalFile(finalPath, false);
  return { file: optFile, optimized: true, original_bytes: file.size, optimized_bytes: optFile.size, quality: outJpgB64.quality };
}

async function ytSetThumbnailABTest(tabId, thumbnailPaths = [], opts = {}) {
  const validList = (Array.isArray(thumbnailPaths) ? thumbnailPaths : [])
    .map((p) => String(p || "").trim())
    .filter(Boolean)
    .slice(0, 3);
  if (!validList.length) return { ok: false, status: "no_thumbnails_provided" };
  if (validList.length === 1) return await ytSetThumbnail(tabId, validList[0], opts);

  const prepped = [];
  for (const p of validList) {
    const rawFile = await resolveLocalFile(p, false);
    let file = rawFile;
    if (rawFile.size > YT_MAX_THUMB_BYTES) {
      if (opts.auto_optimize_thumbnail === false) {
        const mb = (rawFile.size / (1024 * 1024)).toFixed(2);
        const err = new Error(`Thumbnail file size (${mb} MB) exceeds YouTube's 2 MB limit.`);
        err.code = "THUMBNAIL_TOO_LARGE";
        err.needsUserInput = true;
        err.userMessage = `Thumbnail "${rawFile.filename}" is ${mb} MB (over YouTube's 2 MB limit). Let me auto-compress it or swap in a smaller image.`;
        throw err;
      }
      const opt = await ytOptimizeThumbnailIfNeeded(tabId, rawFile);
      file = opt.file;
    }
    prepped.push(file);
  }

  // Check if Studio Test & compare option is available on this video/channel
  const abState = await ytExec(tabId, () => {
    const walkAll = (sel, root = document, acc = []) => {
      try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) walkAll(sel, n.shadowRoot, acc); n = tw.nextNode(); }
      return acc;
    };
    const ed = walkAll("ytcp-video-thumbnail-editor")[0] || document;
    const bodyTxt = ed ? (ed.innerText || "") : "";
    const isShortBlocked = /can['’]t change the thumbnail on your short/i.test(bodyTxt);
    const needsPhoneVerify = !isShortBlocked && /verify.*phone|intermediate features|gain access to this feature|verify your account|phone number/i.test(bodyTxt);
    const abBtn = walkAll("button, ytcp-button, [role='button']", ed.shadowRoot || ed)
      .find((b) => /test\s*&?\s*compare/i.test((b.innerText || b.getAttribute("aria-label") || "").replace(/\s+/g, " ").trim()));
    return { isShortBlocked, needsPhoneVerify, bodyTxt: bodyTxt.slice(0, 160), hasAbBtn: Boolean(abBtn), abDisabled: Boolean(abBtn && (abBtn.disabled || abBtn.getAttribute("aria-disabled") === "true")) };
  });

  if (abState && abState.needsPhoneVerify) {
    return { ok: false, status: "phone_verification_required", detail: abState.bodyTxt };
  }
  if (abState && abState.isShortBlocked) {
    return { ok: false, status: "unavailable_in_studio", detail: abState.bodyTxt };
  }

  if (abState && abState.hasAbBtn && !abState.abDisabled) {
    const openAb = await ytClickDeep(tabId, ['ytcp-video-thumbnail-editor button', 'ytcp-video-thumbnail-editor ytcp-button', 'ytcp-video-thumbnail-editor [role="button"]'], "Test\\s*&?\\s*compare", { blurFirst: true, preferTrustedTap: true });
    if (openAb.clicked) {
      await YT_HUMAN_PAUSE(700, 1100);
      let uploadedCount = 0;
      const uploadedFiles = [];
      for (let i = 0; i < prepped.length; i++) {
        const f = prepped[i];
        const pushed = await ytCdpSetFileInput(tabId, f.path, {
          acceptHint: "image",
          containerSelector: 'ytcp-thumbnail-ab-testing-dialog, tp-yt-paper-dialog:not([aria-hidden="true"])'
        }).catch(() => null);
        if (pushed && pushed.ok) {
          uploadedCount++;
          uploadedFiles.push(f.filename);
          await YT_HUMAN_PAUSE(650, 1000);
        } else {
          const dtFallback = await ytPushFileToInput(tabId, f, "direct", "image", 'tp-yt-paper-dialog:not([aria-hidden="true"])').catch(() => null);
          if (dtFallback && dtFallback.ok) {
            uploadedCount++;
            uploadedFiles.push(f.filename);
            await YT_HUMAN_PAUSE(650, 1000);
          }
        }
      }
      if (uploadedCount >= 2) {
        const doneBtn = await ytClickDeep(tabId, [
          'ytcp-thumbnail-ab-testing-dialog #done-button ytcp-button',
          'ytcp-thumbnail-ab-testing-dialog ytcp-button',
          'tp-yt-paper-dialog:not([aria-hidden="true"]) #done-button',
          'tp-yt-paper-dialog:not([aria-hidden="true"]) ytcp-button'
        ], "^Done$", { blurFirst: true, preferTrustedTap: true });
        await YT_HUMAN_PAUSE(700, 1050);
        return {
          ok: Boolean(doneBtn && doneBtn.clicked),
          status: "ab_test_uploaded",
          count: uploadedCount,
          files: uploadedFiles
        };
      }
      await ytClickDeep(tabId, ['ytcp-thumbnail-ab-testing-dialog #close-button', 'tp-yt-paper-dialog:not([aria-hidden="true"]) #close-button'], "^(Cancel|Close)$", { preferTrustedTap: true }).catch(() => {});
      await YT_HUMAN_PAUSE(320, 480);
    }
  }

  // Clean fallback to primary variant A if Test & compare dialog wasn't unlocked yet on this channel
  const singleRes = await ytSetThumbnail(tabId, prepped[0].path, opts);
  return { ...singleRes, ab_fallback: true, ab_requested_count: prepped.length };
}

async function ytSetThumbnail(tabId, thumbnailPath, opts = {}) {
  const rawFile = await resolveLocalFile(thumbnailPath, false);
  let file = rawFile;
  let optimizedMeta = null;
  if (rawFile.size > YT_MAX_THUMB_BYTES) {
    if (opts.auto_optimize_thumbnail === false) {
      throw new Error(`Thumbnail file size (${(rawFile.size / (1024 * 1024)).toFixed(2)} MB) exceeds YouTube's 2 MB limit.`);
    }
    const opt = await ytOptimizeThumbnailIfNeeded(tabId, rawFile);
    file = opt.file;
    optimizedMeta = { original_bytes: opt.original_bytes, optimized_bytes: opt.optimized_bytes, quality: opt.quality };
  }

  const check = await ytExec(tabId, () => {
    const walkAll = (sel, root = document, acc = []) => {
      try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) walkAll(sel, n.shadowRoot, acc); n = tw.nextNode(); }
      return acc;
    };
    const isOpenScope = (d) => d && d.getAttribute("aria-hidden") !== "true" && getComputedStyle(d).display !== "none" && getComputedStyle(d).visibility !== "hidden";
    const activeScope = [...document.querySelectorAll("ytcp-uploads-dialog")].find(isOpenScope) ||
      [...document.querySelectorAll("ytcp-video-metadata-editor")].find(isOpenScope) ||
      [...document.querySelectorAll("tp-yt-paper-dialog")].find((d) => isOpenScope(d) && walkAll("ytcp-video-thumbnail-editor", d).length > 0) ||
      document;
    const eds = walkAll("ytcp-video-thumbnail-editor", activeScope);
    const ed = eds[0] || walkAll("ytcp-video-thumbnail-editor")[0];
    const bodyTxt = ed ? (ed.innerText || "") : "";
    const isShortBlocked = /can['’]t change the thumbnail on your short/i.test(bodyTxt);
    const needsPhoneVerify = !isShortBlocked && /verify.*phone|intermediate features|gain access to this feature|verify your account|phone number/i.test(bodyTxt);
    const blocked = isShortBlocked || needsPhoneVerify;
    const scopedInputs = ed ? walkAll('input#file-loader[type="file"], input[type="file"]', ed.shadowRoot || ed) : [];
    const fallbackInputs = walkAll('ytcp-video-thumbnail-editor input[type="file"], input#file-loader[type="file"]', activeScope);
    return {
      hasEditor: !!ed,
      blocked,
      needsPhoneVerify,
      blockedReason: blocked ? bodyTxt.slice(0, 160) : null,
      hasInput: (scopedInputs.length + fallbackInputs.length) > 0
    };
  });

  if (check && check.needsPhoneVerify && !check.hasInput) {
    return { ok: false, status: "phone_verification_required", detail: check.blockedReason };
  }
  if (check && check.blocked && !check.hasInput) {
    return { ok: false, status: "unavailable_in_studio", detail: check.blockedReason };
  }
  if (!check || !check.hasInput) {
    return { ok: false, status: "thumbnail_input_not_found" };
  }

  const waitThumbPreview = (timeoutMs = 5000) => ytWaitFor(tabId, () => {
    const walk = (sel, root = document) => {
      try { const d = root.querySelector(sel); if (d) return d; } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
      return null;
    };
    const isOpenScope = (d) => d && d.getAttribute("aria-hidden") !== "true" && getComputedStyle(d).display !== "none" && getComputedStyle(d).visibility !== "hidden";
    const activeScope = [...document.querySelectorAll("ytcp-uploads-dialog")].find(isOpenScope) ||
      [...document.querySelectorAll("ytcp-video-metadata-editor")].find(isOpenScope) ||
      document;
    const ed = walk("ytcp-video-thumbnail-editor", activeScope) || walk("ytcp-video-thumbnail-editor");
    if (!ed) return { ok: true, preview_confirmed: false };
    const edRoot = ed.shadowRoot || ed;
    const txt = ed.innerText || "";
    if (/file is larger than 2mb|verify|something went wrong|invalid file/i.test(txt)) {
      return { ok: true, errorBanner: txt.slice(0, 140) };
    }
    const img = walk('img#img-with-fallback[src], img[src^="data:"], img[src^="blob:"], ytcp-thumbnail-uploader img[src]', edRoot);
    const hasUploadedThumb = Boolean(img && (img.naturalWidth > 0 || (img.src || "").startsWith("blob:") || (img.src || "").startsWith("data:")));
    return hasUploadedThumb ? { ok: true, preview_confirmed: true } : null;
  }, [], timeoutMs, 350);

  let pushed = null;
  let verified = null;

  // Tier 1 (Phone & Desktop): CDP DOM.setFileInputFiles directly onto thumbnail <input type="file"> inside Shadow DOM
  const cdpThumb = await ytCdpSetFileInput(tabId, file.path, { acceptHint: "image", containerSelector: "ytcp-video-thumbnail-editor" });
  if (cdpThumb && cdpThumb.ok) {
    pushed = cdpThumb;
    verified = await waitThumbPreview(4500);
  }

  // Tier 2: Direct DataTransfer onto thumbnail <input type="file">
  if (!verified || (!verified.preview_confirmed && !verified.errorBanner)) {
    const dtThumb = await ytPushFileToInput(tabId, file, "direct", "image", "ytcp-video-thumbnail-editor").catch((e) => ({ ok: false, error: e.message }));
    if (dtThumb && dtThumb.ok) {
      pushed = dtThumb;
      verified = await waitThumbPreview(4500);
    }
  }

  // Tier 3 (Zero-button-click first): AntiGem method:"drop" on input#file-loader, then direct hidden input bind (avoids clicking #select-button on phone)
  if ((!verified || (!verified.preview_confirmed && !verified.errorBanner)) && chrome.antigem && typeof chrome.antigem.uploadFiles === "function") {
    const upDrop = await ytWithBlockerPass(tabId, () => chrome.antigem.uploadFiles({
      tabId,
      files: [file.path],
      selector: 'ytcp-video-thumbnail-editor input#file-loader[type="file"]',
      method: "drop",
      timeoutMs: 12000
    })).catch((e) => ({ error: e.message }));
    if (upDrop && !upDrop.error) {
      pushed = { ok: true, method: "antigem_thumb_drop" };
      verified = await waitThumbPreview(4500);
    }
    if (!verified || (!verified.preview_confirmed && !verified.errorBanner)) {
      const target = await ytGetElementCenterPoint(tabId, [
        'ytcp-video-thumbnail-editor input#file-loader[type="file"]',
        'ytcp-video-thumbnail-editor input[type="file"]',
        'ytcp-video-thumbnail-editor #select-button button',
        'ytcp-video-thumbnail-editor #select-button'
      ], "thumb");
      if (target && target.ok && (target.selector || target.point)) {
        const upOpts = { tabId, files: [file.path], method: "auto", timeoutMs: 15000 };
        if (target.selector && target.inLightDom) upOpts.selector = target.selector;
        if (target.point) upOpts.point = target.point;
        const up = await ytWithBlockerPass(tabId, () => chrome.antigem.uploadFiles(upOpts)).catch((e) => ({ error: e.message }));
        if (up && !up.error) {
          pushed = { ok: true, method: "antigem_direct_thumb" };
          verified = await waitThumbPreview(5500);
        }
      }
    }
  }

  if (!pushed || !pushed.ok) {
    return { ok: false, status: "thumbnail_upload_failed", error: pushed && pushed.error };
  }
  if (verified && verified.errorBanner) {
    return { ok: false, status: "thumbnail_warning", detail: verified.errorBanner };
  }
  return {
    ok: true,
    status: "uploaded",
    method: pushed.method || "direct",
    file: file.filename,
    path: file.path,
    preview_confirmed: Boolean(verified && verified.preview_confirmed),
    ...(optimizedMeta ? { optimized: optimizedMeta } : {})
  };
}

async function ytClickRadioVerified(tabId, selectors, textRegex = null) {
  await ytBlurKeyboardAndSettle(tabId);
  const res = await ytExec(tabId, (sels, reSrc) => {
    const re = reSrc ? new RegExp(reSrc, "i") : null;
    const walkAll = (sel, root = document, acc = []) => {
      try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) walkAll(sel, n.shadowRoot, acc); n = tw.nextNode(); }
      return acc;
    };
    const vis = (el) => {
      const b = el.getBoundingClientRect();
      return b.width > 1 && b.height > 1 && getComputedStyle(el).visibility !== "hidden" && getComputedStyle(el).display !== "none";
    };
    const pool = [];
    for (const s of sels) pool.push(...walkAll(s));
    const target = pool.find((el) => {
      if (!vis(el)) return false;
      if (!re) return true;
      const t = (el.getAttribute("aria-label") || el.innerText || el.textContent || "").replace(/\s+/g, " ").trim();
      return re.test(t);
    });
    if (!target) return { clicked: false, checked: false };
    const hitNode = (target.shadowRoot && target.shadowRoot.querySelector("#radioContainer, #offRadio")) || target;
    try { target.scrollIntoView({ block: "center", inline: "nearest", behavior: "instant" }); } catch (_) {}
    const v = window.visualViewport;
    const vw = (v && v.width) || window.innerWidth || 1;
    const vh = (v && v.height) || window.innerHeight || 1;
    const ox = (v && v.offsetLeft) || 0;
    const oy = (v && v.offsetTop) || 0;
    const br = hitNode.getBoundingClientRect();
    const tapCoords = {
      fx: Math.max(0.008, Math.min(0.992, (br.left + Math.min(24, Math.max(8, br.width * 0.25)) - ox) / vw)),
      fy: Math.max(0.008, Math.min(0.992, (br.top + br.height / 2 - oy) / vh))
    };

    const alreadyChecked = target.hasAttribute("checked") || target.getAttribute("aria-checked") === "true";
    if (alreadyChecked) return { clicked: true, checked: true, tapCoords };

    target.click();
    let checked = target.hasAttribute("checked") || target.getAttribute("aria-checked") === "true";
    if (!checked && target.shadowRoot) {
      const inner = target.shadowRoot.querySelector("#radioContainer, #offRadio, #ink");
      if (inner) {
        inner.click();
        checked = target.hasAttribute("checked") || target.getAttribute("aria-checked") === "true";
      }
    }
    return { clicked: true, checked, tapCoords };
  }, [selectors, textRegex]).catch(() => ({ clicked: false, checked: false }));

  if (res && res.clicked && !res.checked && res.tapCoords) {
    await ytTrustedTap(tabId, res.tapCoords);
    await YT_W(220);
    const recheck = await ytExec(tabId, (sels, reSrc) => {
      const re = reSrc ? new RegExp(reSrc, "i") : null;
      const walkAll = (sel, root = document, acc = []) => {
        try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
        const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
        let n = tw.currentNode;
        while (n) { if (n.shadowRoot) walkAll(sel, n.shadowRoot, acc); n = tw.nextNode(); }
        return acc;
      };
      const pool = [];
      for (const s of sels) pool.push(...walkAll(s));
      const target = pool.find((el) => {
        const b = el.getBoundingClientRect();
        if (b.width <= 1 || b.height <= 1) return false;
        if (!re) return true;
        const t = (el.getAttribute("aria-label") || el.innerText || el.textContent || "").replace(/\s+/g, " ").trim();
        return re.test(t);
      });
      return target ? Boolean(target.hasAttribute("checked") || target.getAttribute("aria-checked") === "true") : false;
    }, [selectors, textRegex]).catch(() => false);
    return { clicked: true, checked: Boolean(recheck), tapCoords: res.tapCoords };
  }
  return res;
}

async function ytSetAudienceKids(tabId, madeForKids) {
  const wantMfk = Boolean(madeForKids);
  const sel = wantMfk
    ? [
        'ytcp-audience-picker tp-yt-paper-radio-button[name="VIDEO_MADE_FOR_KIDS_MFK"]',
        'tp-yt-paper-radio-button[name="VIDEO_MADE_FOR_KIDS_MFK"]',
        'tp-yt-paper-radio-button[name="MADE_FOR_KIDS"]'
      ]
    : [
        'ytcp-audience-picker tp-yt-paper-radio-button[name="VIDEO_MADE_FOR_KIDS_NOT_MFK"]',
        'tp-yt-paper-radio-button[name="VIDEO_MADE_FOR_KIDS_NOT_MFK"]',
        'tp-yt-paper-radio-button[name="NOT_MADE_FOR_KIDS"]'
      ];
  let kr = await ytClickRadioVerified(tabId, sel);
  if (!kr.clicked) {
    kr = await ytClickRadioVerified(
      tabId,
      ['ytcp-audience-picker tp-yt-paper-radio-button', 'ytcp-audience-picker [role="radio"]', 'tp-yt-paper-radio-button'],
      wantMfk ? "Yes, it'?s made for kids" : "No, it'?s not made for kids"
    );
  }
  await YT_W(220);
  return { clicked: Boolean(kr && kr.clicked), checked: Boolean(kr && kr.checked), made_for_kids: wantMfk };
}

async function ytPickDropdownOption(tabId, triggerSelectors, patterns, dbg = false) {
  let opened = await ytClickDeep(tabId, triggerSelectors, null, { blurFirst: true, preferTrustedTap: true });
  if (!opened.clicked) return { ok: false, reason: "dropdown_not_found" };

  const waitMenu = () => ytWaitFor(tabId, () => {
    const walkAll = (sel, root = document, acc = []) => {
      try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) walkAll(sel, n.shadowRoot, acc); n = tw.nextNode(); }
      return acc;
    };
    const items = walkAll("ytcp-text-menu tp-yt-paper-item, tp-yt-paper-listbox tp-yt-paper-item, tp-yt-paper-item")
      .filter((el) => el.getBoundingClientRect().width > 10 && getComputedStyle(el).display !== "none");
    return items.length > 0 ? { ok: true, count: items.length } : null;
  }, [], 4000, 220);

  let menuReady = await waitMenu();
  if (!menuReady || !menuReady.ok) {
    opened = await ytClickDeep(tabId, triggerSelectors, null, { blurFirst: true, preferTrustedTap: false });
    menuReady = await waitMenu();
  }

  if (!menuReady || !menuReady.ok) {
    await ytRunWithDbg(tabId, dbg, async (has) => { if (has) await ytKey(tabId, "Escape").catch(() => {}); });
    return { ok: false, reason: "dropdown_menu_did_not_open" };
  }

  const pickRes = await ytExec(tabId, (pats) => {
    const walkAll = (sel, root = document, acc = []) => {
      try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) walkAll(sel, n.shadowRoot, acc); n = tw.nextNode(); }
      return acc;
    };
    const items = walkAll("ytcp-text-menu tp-yt-paper-item, tp-yt-paper-listbox tp-yt-paper-item, tp-yt-paper-item")
      .filter((el) => el.getBoundingClientRect().width > 10 && getComputedStyle(el).display !== "none");
    for (const pat of pats) {
      const re = new RegExp(pat, "i");
      const hit = items.find((el) => {
        const t = (el.innerText || el.textContent || el.getAttribute("aria-label") || "").replace(/\s+/g, " ").trim();
        return re.test(t);
      });
      if (hit) {
        hit.scrollIntoView({ block: "center", inline: "nearest", behavior: "instant" });
        const v = window.visualViewport;
        const vw = (v && v.width) || window.innerWidth || 1;
        const vh = (v && v.height) || window.innerHeight || 1;
        const ox = (v && v.offsetLeft) || 0;
        const oy = (v && v.offsetTop) || 0;
        const br = hit.getBoundingClientRect();
        const tapCoords = {
          fx: Math.max(0.008, Math.min(0.992, (br.left + br.width / 2 - ox) / vw)),
          fy: Math.max(0.008, Math.min(0.992, (br.top + br.height / 2 - oy) / vh))
        };
        const txt = (hit.innerText || hit.textContent || "").replace(/\s+/g, " ").trim();
        hit.click();
        return { ok: true, selected: txt, tapCoords };
      }
    }
    return { ok: false };
  }, [patterns]).catch(() => ({ ok: false }));

  if (!pickRes || !pickRes.ok) {
    await ytRunWithDbg(tabId, dbg, async (has) => { if (has) await ytKey(tabId, "Escape").catch(() => {}); });
    return { ok: false, reason: "option_not_found" };
  }
  await YT_W(220);
  // If menu is still open on Android WebView (DOM click ignored), tap the item natively
  const stillOpen = await ytExec(tabId, () => {
    const walkAll = (sel, root = document, acc = []) => {
      try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) walkAll(sel, n.shadowRoot, acc); n = tw.nextNode(); }
      return acc;
    };
    return walkAll("ytcp-text-menu tp-yt-paper-item, tp-yt-paper-listbox tp-yt-paper-item")
      .some((el) => el.getBoundingClientRect().width > 10 && getComputedStyle(el).display !== "none");
  }).catch(() => false);
  if (stillOpen && pickRes.tapCoords) {
    await ytTrustedTap(tabId, pickRes.tapCoords);
  }
  await YT_W(300);
  return { ok: true, selected: pickRes.selected };
}

async function ytSetPlaylists(tabId, playlists) {
  if (!Array.isArray(playlists) || !playlists.length) return { skipped: true };
  const opened = await ytClickDeep(tabId, ["ytcp-video-metadata-playlists ytcp-dropdown-trigger", "ytcp-video-metadata-playlists .dropdown-trigger"]);
  if (!opened.clicked) return { ok: false, reason: "playlist_dropdown_not_found" };
  await YT_W(900);

  const selected = [];
  for (const name of playlists) {
    const hit = await ytClickDeep(tabId, ["ytcp-playlist-dialog ytcp-checkbox-lit", "ytcp-playlist-dialog tp-yt-paper-checkbox", "ytcp-playlist-dialog label"], `^${String(name).replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}$`);
    if (hit.clicked) selected.push(name);
  }
  await ytClickDeep(tabId, ["ytcp-playlist-dialog ytcp-button", "ytcp-playlist-dialog button"], "^Done$");
  await YT_W(400);
  return { ok: true, selected };
}

async function ytSetShowMoreFields(tabId, opts, dbg) {
  const needExpand = Boolean(
    (opts.tags && opts.tags.length) ||
    typeof opts.altered_content === "boolean" ||
    typeof opts.paid_promotion === "boolean" ||
    typeof opts.automatic_chapters === "boolean" ||
    opts.language ||
    opts.category ||
    opts.comments_mode
  );
  if (!needExpand) return { skipped: true };

  // Expand Show More specifically inside metadata editor unless caller is inside Settings dialog (skip_show_more)
  let expandRes = { found: false, alreadyExpanded: Boolean(opts.skip_show_more) };
  if (!opts.skip_show_more) {
    expandRes = await ytExec(tabId, () => {
      const walkAll = (sel, root = document, acc = []) => {
        try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
        const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
        let n = tw.currentNode;
        while (n) { if (n.shadowRoot) walkAll(sel, n.shadowRoot, acc); n = tw.nextNode(); }
        return acc;
      };
      const vis = (el) => {
        const b = el.getBoundingClientRect();
        return b.width > 10 && b.height > 10;
      };
      const scopedBtns = walkAll(
        'ytcp-video-metadata-editor #toggle-button, ytcp-video-metadata-details #toggle-button, ytcp-video-metadata-editor ytcp-button#toggle-button'
      ).filter(vis);
      const textBtns = walkAll('#toggle-button, ytcp-button').filter((b) => vis(b) && /^\s*show\s+(more|less)\s*$/i.test((b.innerText || b.textContent || "").trim()));
      const btn = textBtns[0] || scopedBtns[0] || null;
      if (!btn) return { found: false };
      const expanded = btn.getAttribute("aria-expanded") === "true" || /show\s+less/i.test(btn.innerText || "");
      if (!expanded) {
        btn.scrollIntoView({ block: "center", inline: "nearest" });
        const b = btn.getBoundingClientRect();
        const v = window.visualViewport;
        const vw = (v && v.width) || window.innerWidth || 1;
        const vh = (v && v.height) || window.innerHeight || 1;
        const ox = (v && v.offsetLeft) || 0;
        const oy = (v && v.offsetTop) || 0;
        const tapCoords = {
          fx: Math.max(0.008, Math.min(0.992, (b.left + b.width * 0.5 - ox) / vw)),
          fy: Math.max(0.008, Math.min(0.992, (b.top + b.height * 0.5 - oy) / vh))
        };
        const inner = (btn.shadowRoot && btn.shadowRoot.querySelector("button")) || btn;
        inner.click();
        return { found: true, clicked: true, tapCoords };
      }
      return { found: true, alreadyExpanded: true };
    }).catch(() => ({ found: false }));
  }

  const advFieldSelector = '#tags-container #text-input, ytcp-form-input-container#tags-container input, ytcp-chip-bar #text-input, #keywords-container #text-input, ytcp-altered-content-select, #category ytcp-dropdown-trigger, #language-input';
  const checkAdvMounted = () => ytWaitFor(tabId, (sel) => {
    const walk = (s, root = document) => {
      try { const d = root.querySelector(s); if (d && d.getBoundingClientRect().height > 0) return d; } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) { const r = walk(s, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
      return null;
    };
    return walk(sel) ? { ok: true } : null;
  }, [advFieldSelector], 5500, 300);

  // Dynamically wait for lazy advanced fields (#tags-container / #category / altered content) to render
  let advMounted = await checkAdvMounted();
  if ((!advMounted || !advMounted.ok) && expandRes && expandRes.found && !expandRes.alreadyExpanded && expandRes.tapCoords) {
    await ytTrustedTap(tabId, expandRes.tapCoords);
    await YT_W(220);
    advMounted = await checkAdvMounted();
  }

  const details = { show_more_expanded: Boolean((expandRes && expandRes.found) || (advMounted && advMounted.ok)) };

  // Helper to toggle a checkbox matching state
  const setCheckboxByMatch = async (selectors, textRe, wantChecked) => {
    return await ytExec(tabId, (sels, reSrc, want) => {
      const re = new RegExp(reSrc, "i");
      const walkAll = (sel, root = document, acc = []) => {
        try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
        const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
        let n = tw.currentNode;
        while (n) { if (n.shadowRoot) walkAll(sel, n.shadowRoot, acc); n = tw.nextNode(); }
        return acc;
      };
      for (const s of sels) {
        for (const el of walkAll(s)) {
          const txt = (el.getAttribute("aria-label") || el.innerText || el.textContent || "").replace(/\s+/g, " ");
          if (!reSrc || re.test(txt)) {
            const cur = el.hasAttribute("checked") || el.getAttribute("aria-checked") === "true";
            if (cur !== want) {
              el.scrollIntoView({ block: "center" });
              el.click();
              const mid = el.hasAttribute("checked") || el.getAttribute("aria-checked") === "true";
              if (mid !== want && el.shadowRoot) {
                el.shadowRoot.querySelector("#checkbox, #checkboxContainer")?.click();
              }
            }
            const after = el.hasAttribute("checked") || el.getAttribute("aria-checked") === "true";
            return { found: true, checked: after };
          }
        }
      }
      return { found: false };
    }, [selectors, textRe, wantChecked]).catch(() => ({ found: false }));
  };

  // 1. Paid Promotion checkbox
  if (typeof opts.paid_promotion === "boolean") {
    const pr = await setCheckboxByMatch(
      ['ytcp-video-metadata-paid-promotion ytcp-checkbox-lit', 'ytcp-checkbox-lit[name*="paid" i]', 'ytcp-video-metadata-editor-advanced ytcp-checkbox-lit', 'tp-yt-paper-checkbox'],
      "paid promotion",
      opts.paid_promotion
    );
    details.paid_promotion = pr.found ? pr.checked : "not_found";
  }

  // 2. Altered / Synthetic Content radio (Yes / No) with checked verification
  if (typeof opts.altered_content === "boolean") {
    const wantYes = opts.altered_content;
    const radioSel = wantYes
      ? [
          'ytcp-altered-content-select tp-yt-paper-radio-button[name*="YES" i]',
          'tp-yt-paper-radio-button[name*="ALTERED_CONTENT_YES" i]',
          'tp-yt-paper-radio-button[name*="SYNTHETIC" i]'
        ]
      : [
          'ytcp-altered-content-select tp-yt-paper-radio-button[name*="NO" i]',
          'tp-yt-paper-radio-button[name*="ALTERED_CONTENT_NO" i]'
        ];
    let r = await ytClickRadioVerified(tabId, radioSel);
    if (!r.clicked || !r.checked) {
      r = await ytExec(tabId, (yesFlag) => {
        const walkAll = (sel, root = document, acc = []) => {
          try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
          const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
          let n = tw.currentNode;
          while (n) { if (n.shadowRoot) walkAll(sel, n.shadowRoot, acc); n = tw.nextNode(); }
          return acc;
        };
        const groups = walkAll('ytcp-altered-content-select, tp-yt-paper-radio-group, [role="radiogroup"]');
        let matchedGroup = groups.find((g) => /altered\s+content|synthetic|disclos/i.test((g.closest && g.closest("div")?.innerText) || g.parentElement?.innerText || g.innerText || ""));
        if (!matchedGroup) {
          const headings = walkAll("div, section, ytcp-video-metadata-editor-advanced").filter((d) => /Altered content/i.test(d.innerText || ""));
          headings.sort((a, b) => (a.innerText || "").length - (b.innerText || "").length);
          matchedGroup = headings[0] || null;
        }
        if (!matchedGroup) return { clicked: false, checked: false };
        matchedGroup.scrollIntoView({ block: "center" });
        const radios = walkAll('tp-yt-paper-radio-button, [role="radio"]', matchedGroup.shadowRoot || matchedGroup);
        const target = radios.find((x) => (yesFlag ? /\byes\b/i : /\bno\b/i).test((x.getAttribute("aria-label") || x.innerText || x.textContent || "").trim()));
        if (target) {
          target.scrollIntoView({ block: "center" });
          target.click();
          let checked = target.hasAttribute("checked") || target.getAttribute("aria-checked") === "true";
          if (!checked && target.shadowRoot) {
            target.shadowRoot.querySelector("#radioContainer, #offRadio")?.click();
            checked = target.hasAttribute("checked") || target.getAttribute("aria-checked") === "true";
          }
          return { clicked: true, checked };
        }
        return { clicked: false, checked: false };
      }, [wantYes]).catch(() => ({ clicked: false, checked: false }));
    }
    details.altered_content = r && r.clicked && r.checked ? wantYes : (r && r.clicked ? "clicked_unverified" : "not_found");
  }

  // 3. Automatic Chapters checkbox
  if (typeof opts.automatic_chapters === "boolean") {
    const chRes = await setCheckboxByMatch(
      ['ytcp-checkbox-lit[name*="CHAPTER" i]', 'ytcp-video-metadata-editor-advanced ytcp-checkbox-lit', 'tp-yt-paper-checkbox'],
      "automatic chapters",
      opts.automatic_chapters
    );
    details.automatic_chapters = chRes.found ? chRes.checked : "not_found";
  }

  // 4. Tags (prevent over-tagging, comma-merged chips, and rushed double-typing)
  if (Array.isArray(opts.tags) && opts.tags.length) {
    const maxTags = Math.max(3, Math.min(25, Number(opts.max_tags) || 12));
    const bounded = [];
    const seenTag = new Set();
    let chars = 0;
    for (const raw of opts.tags) {
      const t = String(raw || "").replace(/[,<>]/g, "").replace(/\s+/g, " ").trim().slice(0, 50);
      if (!t || seenTag.has(t.toLowerCase())) continue;
      const addLen = (bounded.length ? 1 : 0) + t.length;
      if (chars + addLen > 480) break;
      seenTag.add(t.toLowerCase());
      bounded.push(t);
      chars += addLen;
      if (bounded.length >= maxTags) break;
    }
    if (bounded.length) {
      let lastTagExecErr = null;
      const runTagsOp = async (mode, arg = "") => {
        return await ytExec(tabId, (opMode, val) => {
          const isVis = (el) => {
            if (!el) return false;
            const b = el.getBoundingClientRect();
            const st = getComputedStyle(el);
            return b.width > 10 && b.height > 8 && st.display !== "none" && st.visibility !== "hidden";
          };
          const isExcludedInp = (el) => {
            if (!el) return true;
            const meta = `${el.getAttribute("aria-label") || ""} ${el.getAttribute("placeholder") || ""}`.toLowerCase();
            if (el.closest('[role="search"], ytcp-omnisearch') || /search|\bfilter\b/.test(meta)) return true;
            return false;
          };
          const walk = (sel, root = document, filterFn = null) => {
            try {
              for (const el of root.querySelectorAll(sel)) {
                if (isVis(el) && (!filterFn || !filterFn(el))) return el;
              }
            } catch (_) {}
            const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
            let n = tw.currentNode;
            while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot, filterFn); if (r) return r; } n = tw.nextNode(); }
            return null;
          };
          const walkAll = (sel, root = document, acc = []) => {
            try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
            const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
            let n = tw.currentNode;
            while (n) { if (n.shadowRoot) walkAll(sel, n.shadowRoot, acc); n = tw.nextNode(); }
            return acc;
          };
          const scopedDialog = walk("ytcp-video-metadata-editor-advanced, ytcp-video-metadata-editor, ytcp-video-metadata-details, ytcp-settings-dialog");
          const scopeRoot = (scopedDialog && (scopedDialog.shadowRoot || scopedDialog)) || document;
          const inpSel = '#tags-container #text-input, ytcp-form-input-container#tags-container input#text-input, ytcp-form-input-container#tags-container input, ytcp-video-metadata-editor-advanced ytcp-chip-bar #text-input, ytcp-settings-dialog ytcp-chip-bar #text-input, #keywords-container #text-input, ytcp-video-tag-input #text-input, input[aria-label*="Tags" i], input[aria-label*="keywords" i]';
          const inp = walk(inpSel, scopeRoot, isExcludedInp) || walk(inpSel, document, isExcludedInp);
          const boxSel = '#tags-container, ytcp-form-input-container#tags-container, ytcp-video-metadata-editor-advanced ytcp-chip-bar, ytcp-settings-dialog ytcp-chip-bar, #keywords-container, ytcp-video-tag-input';
          const box = (inp && inp.closest && inp.closest(boxSel)) || walk(boxSel, scopeRoot) || walk(boxSel, document);

          const extractChipLabels = () => {
            if (!box) return [];
            const chips = walkAll("ytcp-chip", box.shadowRoot || box);
            return chips
              .map((c) => {
                const lbl = c.shadowRoot
                  ? (c.shadowRoot.querySelector("#chip-text, #text, .chip-text, span:not(.remove-icon)") || c)
                  : (c.querySelector("#chip-text, #text, .chip-text, span") || c);
                return String((lbl && (lbl.innerText || lbl.textContent)) || c.innerText || c.textContent || "")
                  .replace(/\s*(close|cancel|remove|clear|×)\s*$/i, "")
                  .replace(/[\u200B-\u200D\uFEFF]/g, "")
                  .replace(/\s+/g, " ")
                  .trim();
              })
              .filter(Boolean);
          };

          if (!inp) {
            return { found: false, chips: extractChipLabels() };
          }
          if (opMode !== "inspect") {
            try { inp.scrollIntoView({ block: "center", inline: "nearest", behavior: "smooth" }); } catch (_) {}
          }
          const r = inp.getBoundingClientRect();
          const v = window.visualViewport;
          const vw = (v && v.width) || window.innerWidth || 1;
          const vh = (v && v.height) || window.innerHeight || 1;
          const ox = (v && v.offsetLeft) || 0;
          const oy = (v && v.offsetTop) || 0;
          const tapCoords = {
            fx: Math.max(0.008, Math.min(0.992, (r.left + Math.min(36, Math.max(10, r.width * 0.25)) - ox) / vw)),
            fy: Math.max(0.008, Math.min(0.992, (r.top + r.height * 0.5 - oy) / vh))
          };
          const deepActive = () => {
            let a = document.activeElement;
            while (a && a.shadowRoot && a.shadowRoot.activeElement) a = a.shadowRoot.activeElement;
            return a;
          };
          const setNativeVal = (target, s) => {
            const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
            if (setter) setter.call(target, s);
            else target.value = s;
          };
          const clearInp = () => {
            inp.focus({ preventScroll: true });
            if (inp.value) {
              setNativeVal(inp, "");
              try { inp.dispatchEvent(new InputEvent("input", { bubbles: true, composed: true, inputType: "deleteContentBackward", data: "" })); } catch (_) {
                inp.dispatchEvent(new Event("input", { bubbles: true, composed: true }));
              }
            }
          };
          const clearChips = () => {
            if (!box) return 0;
            let removed = 0;
            const chips = walkAll("ytcp-chip", box.shadowRoot || box);
            for (const ch of chips) {
              const del = ch.shadowRoot
                ? ch.shadowRoot.querySelector('#remove-button, .remove-icon, tp-yt-iron-icon, button, [aria-label*="Remove" i]')
                : ch.querySelector('#remove-button, .remove-icon, button, [aria-label*="Remove" i]');
              if (del) { try { del.click(); removed++; } catch (_) {} }
            }
            return removed;
          };
          const fireDelim = (k, codeStr, keyCodeNum) => {
            for (const t of ["keydown", "keypress", "keyup"]) {
              inp.dispatchEvent(new KeyboardEvent(t, {
                key: k, code: codeStr, keyCode: keyCodeNum, which: keyCodeNum, bubbles: true, cancelable: true, composed: true
              }));
            }
          };

          if (opMode === "clear_chips") {
            const removed = clearChips();
            clearInp();
            return { found: true, tapCoords, removed, inputValue: (inp.value || "").trim(), chips: extractChipLabels() };
          }
          if (opMode === "focus") {
            if (val === "clear") clearInp();
            else inp.focus({ preventScroll: true });
            return { found: true, tapCoords, deepFocused: deepActive() === inp, inputValue: (inp.value || "").trim(), chips: extractChipLabels() };
          }
          if (opMode === "clear") {
            clearInp();
            return { found: true, tapCoords, deepFocused: deepActive() === inp, inputValue: (inp.value || "").trim(), chips: extractChipLabels() };
          }
          if (opMode === "paste_batch") {
            clearInp();
            inp.focus({ preventScroll: true });
            try {
              const dt = new DataTransfer();
              dt.setData("text/plain", val);
              inp.dispatchEvent(new ClipboardEvent("paste", { clipboardData: dt, bubbles: true, cancelable: true, composed: true }));
            } catch (_) {}
            return { found: true, tapCoords, inputValue: (inp.value || "").trim(), chips: extractChipLabels() };
          }
          if (opMode === "single_js") {
            clearInp();
            inp.focus({ preventScroll: true });
            let okExec = false;
            try { okExec = document.execCommand("insertText", false, val); } catch (_) {}
            if (!okExec || !(inp.value || "").trim()) {
              setNativeVal(inp, val);
            }
            try { inp.dispatchEvent(new InputEvent("input", { bubbles: true, composed: true, inputType: "insertText", data: val })); } catch (_) {
              inp.dispatchEvent(new Event("input", { bubbles: true, composed: true }));
            }
            fireDelim("Enter", "Enter", 13);
            if ((inp.value || "").trim()) {
              setNativeVal(inp, val + ",");
              fireDelim(",", "Comma", 188);
            }
            return { found: true, tapCoords, inputValue: (inp.value || "").trim(), chips: extractChipLabels() };
          }
          if (opMode === "commit") {
            if ((inp.value || "").trim() && !(inp.value || "").includes(",")) {
              fireDelim("Enter", "Enter", 13);
            } else if ((inp.value || "").includes(",")) {
              clearInp();
            }
            inp.dispatchEvent(new Event("change", { bubbles: true, composed: true }));
            try { inp.blur(); } catch (_) {}
            return { found: true, tapCoords, inputValue: (inp.value || "").trim(), chips: extractChipLabels() };
          }
          return { found: true, tapCoords, deepFocused: deepActive() === inp, inputValue: (inp.value || "").trim(), chips: extractChipLabels() };
        }, [mode, arg]).catch((e) => {
          lastTagExecErr = e && e.message ? e.message : String(e);
          return { found: false, chips: [], error: lastTagExecErr };
        });
      };

      const getMissing = (chipList) => {
        const have = new Set((chipList || []).map((c) => ytNormalizeCompare(c)).filter(Boolean));
        return bounded.filter((t) => !have.has(ytNormalizeCompare(t)));
      };

      await YT_HUMAN_PAUSE(220, 380);
      let st = await runTagsOp("focus", "clear");
      if (st && st.found) {
        const existingChips = st.chips || [];
        const hasMergedOrOver = existingChips.some((c) => c.includes(",")) || existingChips.length > bounded.length + 2;
        if (existingChips.length && (opts.replace_tags || hasMergedOrOver)) {
          await runTagsOp("clear_chips");
          await YT_HUMAN_PAUSE(240, 360);
          st = await runTagsOp("inspect");
        }

        let missing = getMissing(st.chips);
        let tagMethod = missing.length === 0 ? "already_present" : "none";

        if (missing.length > 0) {
          // For focused lists (<= 10 tags), paced per-tag insertion prevents Polymer race/concatenation mistakes;
          // larger manual lists try ClipboardEvent("paste") with a generous 650ms settle first.
          if (missing.length > 10) {
            const beforePaste = (st.chips || []).length;
            await runTagsOp("paste_batch", missing.join(",") + ",");
            await YT_W(650);
            st = await runTagsOp("inspect");
            if ((st.chips || []).length > beforePaste) {
              tagMethod = "clipboard_paste";
              missing = getMissing(st.chips);
            }
            if ((st.inputValue || "").includes(",")) {
              await runTagsOp("clear");
              await YT_W(120);
            }
          }

          if (missing.length > 0 && dbg) {
            await ytRunWithDbg(tabId, dbg, async (hasDbg) => {
              if (!hasDbg) return;
              st = await runTagsOp("focus", "clear");
              if (st && st.tapCoords) {
                await ytTrustedTap(tabId, st.tapCoords);
                await YT_HUMAN_PAUSE(160, 260);
              }
              await runTagsOp("clear");
              const beforeProbe = (st.chips || []).length;
              let delimKey = "Enter";
              await ytType(tabId, missing[0]);
              await YT_W(110);
              await ytKey(tabId, "Enter");
              await YT_W(220);
              let probeSt = await runTagsOp("inspect");
              if ((probeSt.chips || []).length <= beforeProbe && (probeSt.inputValue || "").trim()) {
                await ytKey(tabId, ",");
                await YT_W(200);
                probeSt = await runTagsOp("inspect");
                if ((probeSt.chips || []).length > beforeProbe) delimKey = ",";
              }

              if ((probeSt.chips || []).length > beforeProbe) {
                tagMethod = tagMethod === "clipboard_paste" ? "clipboard_paste+cdp" : `cdp_${delimKey === "," ? "comma" : "enter"}`;
                const queue = getMissing(probeSt.chips).slice(0, maxTags);
                for (let idx = 0; idx < queue.length; idx++) {
                  if (idx > 0 && idx % 5 === 0) {
                    const reSt = await runTagsOp("focus");
                    if (reSt && reSt.tapCoords && !reSt.deepFocused) {
                      await ytTrustedTap(tabId, reSt.tapCoords);
                      await YT_W(120);
                    }
                  }
                  const pre = await runTagsOp("clear");
                  if (pre && pre.inputValue) {
                    await ytSelectAll(tabId);
                    await ytKey(tabId, "Backspace");
                    await YT_W(80);
                  }
                  await ytType(tabId, queue[idx]);
                  await YT_W(95);
                  await ytKey(tabId, delimKey);
                  await YT_HUMAN_PAUSE(170, 260);
                }
                await YT_W(260);
                st = await runTagsOp("inspect");
                missing = getMissing(st.chips);
              } else if ((probeSt.inputValue || "").trim()) {
                await ytSelectAll(tabId);
                await ytKey(tabId, "Backspace");
                await runTagsOp("clear");
              }
            });
          }

          if (missing.length > 0) {
            st = await runTagsOp("focus", "clear");
            if (st && st.tapCoords) {
              await ytTrustedTap(tabId, st.tapCoords);
              await YT_HUMAN_PAUSE(160, 260);
            }
            for (const singleTag of missing.slice(0, maxTags)) {
              await runTagsOp("single_js", singleTag);
              await YT_HUMAN_PAUSE(180, 290);
            }
            tagMethod = tagMethod === "none" ? "js_paced_tags" : `${tagMethod}+js`;
          }

          await runTagsOp("commit");
          await YT_HUMAN_PAUSE(480, 700);
        }

        const finalState = await runTagsOp("inspect");
        const finalChips = finalState.chips || [];
        const matchedCount = bounded.length - getMissing(finalChips).length;
        details.tags_count = bounded.length;
        details.tags_matched = matchedCount;
        details.tags_chips_verified = finalChips.length;
        details.tags_sample = finalChips.slice(0, 12);
        details.tags_chars = chars;
        details.tags_method = tagMethod;
      } else {
        details.tags_status = "tags_input_not_found";
      }
    }
  }

  // 5. Category dropdown (supports scrollIntoView + selection read-back)
  if (opts.category) {
    const esc = String(opts.category).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const catRes = await ytPickDropdownOption(
      tabId,
      ['#category ytcp-dropdown-trigger', 'ytcp-form-select#category-select', '#category-container ytcp-dropdown-trigger'],
      [`^${esc}$`, esc],
      dbg
    );
    details.category = catRes.ok ? (catRes.selected || opts.category) : catRes.reason;
  }

  // 6. Video Language dropdown (handles locale variants e.g. English (United States), Hindi / हिन्दी)
  if (opts.language) {
    const resolvedLang = resolveYtLanguageName(opts.language);
    const esc = String(resolvedLang).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    const patterns = [`^${esc}$`, `^${esc}\\s*\\(`, esc];
    if (/^hindi$/i.test(resolvedLang)) patterns.push("हिन्दी");
    const langRes = await ytPickDropdownOption(
      tabId,
      ['#language-input ytcp-dropdown-trigger', 'ytcp-video-language-select ytcp-dropdown-trigger'],
      patterns,
      dbg
    );
    details.language = langRes.ok ? (langRes.selected || resolvedLang) : langRes.reason;
  }

  // 7. Comments Mode (On / Hold / Off)
  if (opts.comments_mode) {
    const cm = resolveYtCommentsMode(opts.comments_mode);
    const labelMap = {
      ALL: "^On$|Allow all",
      HOLD_POTENTIALLY_INAPPROPRIATE: "Hold|basic|strict",
      HOLD_ALL: "Hold all",
      DISABLED: "^Off$|Disable comments"
    };
    const cmRes = await ytClickRadioVerified(tabId, [
      'ytcp-comments-settings tp-yt-paper-radio-button',
      'ytcp-video-metadata-editor-advanced tp-yt-paper-radio-button'
    ], labelMap[cm] || "Hold").catch(() => ({ clicked: false, checked: false }));
    details.comments_mode = cmRes.clicked ? cm : "not_found";
  }

  // 8. Optional Related Video link (primarily used on YouTube Shorts linking back to long-form video)
  if (opts.related_video) {
    const relTarget = String(opts.related_video).trim();
    const relOpen = await ytClickDeep(tabId, [
      '#related-video-container ytcp-dropdown-trigger',
      'ytcp-shorts-related-video-select ytcp-dropdown-trigger',
      'ytcp-button[aria-label*="Related video" i]',
      '#related-video-button'
    ], null, { blurFirst: true, preferTrustedTap: true }).catch(() => ({ clicked: false }));
    if (relOpen.clicked) {
      await YT_HUMAN_PAUSE(500, 820);
      await ytWriteTextbox(tabId, [
        'ytcp-video-picker-dialog input#search-input',
        'tp-yt-paper-dialog:not([aria-hidden="true"]) input[type="search"]',
        'tp-yt-paper-dialog:not([aria-hidden="true"]) input[placeholder*="Search" i]'
      ], relTarget, dbg, { maxLen: 120, label: "related_video_search" }).catch(() => {});
      await YT_HUMAN_PAUSE(550, 850);
      const picked = await ytClickDeep(tabId, [
        'ytcp-video-picker-dialog ytcp-video-list-cell',
        'ytcp-video-picker-dialog .video-row',
        'tp-yt-paper-dialog:not([aria-hidden="true"]) ytcp-video-list-cell'
      ], null, { preferTrustedTap: true }).catch(() => ({ clicked: false }));
      details.related_video = picked.clicked ? relTarget : "no_matching_video_selected";
    } else {
      details.related_video = "picker_not_available";
    }
  }

  return details;
}

async function ytVerifyDetailsStep(tabId, expected = {}) {
  return await ytExec(tabId, (exp) => {
    const norm = (s) =>
      String(s || "")
        .replace(/[\u200B-\u200D\uFEFF]/g, "")
        .replace(/\s+/g, " ")
        .trim()
        .toLowerCase();
    const walkAll = (sel, root = document, acc = []) => {
      try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) walkAll(sel, n.shadowRoot, acc); n = tw.nextNode(); }
      return acc;
    };
    const isVis = (el) => {
      if (!el) return false;
      const b = el.getBoundingClientRect();
      const st = getComputedStyle(el);
      return b.width > 12 && b.height > 8 && st.display !== "none" && st.visibility !== "hidden";
    };
    const isOpenScope = (d) => d && d.getAttribute("aria-hidden") !== "true" && getComputedStyle(d).display !== "none" && getComputedStyle(d).visibility !== "hidden";
    const activeScope = [...document.querySelectorAll("ytcp-uploads-dialog")].find(isOpenScope) ||
      [...document.querySelectorAll("ytcp-video-metadata-editor")].find(isOpenScope) ||
      document;
    const walk = (sel, root = activeScope) => {
      const all = walkAll(sel, root);
      return (all.find(isVis) || all[0]) || (root !== document ? walkAll(sel, document).find(isVis) || walkAll(sel, document)[0] : null);
    };
    const isChecked = (el) => Boolean(el && (el.hasAttribute("checked") || el.getAttribute("aria-checked") === "true"));

    const titleBox = walk('ytcp-video-title #textbox, #title-textarea #textbox, #title-textarea [contenteditable="true"], [aria-label*="Add a title" i]');
    const actualTitle = titleBox ? String(titleBox.innerText || titleBox.textContent || "").replace(/[\u200B-\u200D\uFEFF]/g, "").trim() : "";
    const descBox = walk('ytcp-video-description #textbox, #description-textarea #textbox, #description-textarea [contenteditable="true"], [aria-label*="Tell viewers" i]');
    const actualDesc = descBox ? String(descBox.innerText || descBox.textContent || "").replace(/[\u200B-\u200D\uFEFF]/g, "").trim() : "";

    const tagEls = walkAll('#tags-container ytcp-chip, ytcp-video-metadata-editor-advanced ytcp-chip-bar ytcp-chip, ytcp-video-tag-input ytcp-chip');
    const tagLabels = tagEls
      .map((c) => {
        const lbl = c.shadowRoot
          ? (c.shadowRoot.querySelector("#chip-text, #text, .chip-text, span:not(.remove-icon)") || c)
          : (c.querySelector("#chip-text, #text, .chip-text, span") || c);
        return String((lbl && (lbl.innerText || lbl.textContent)) || c.innerText || c.textContent || "")
          .replace(/\s*(close|cancel|remove|clear|×)\s*$/i, "")
          .replace(/[\u200B-\u200D\uFEFF]/g, "")
          .replace(/\s+/g, " ")
          .trim();
      })
      .filter(Boolean);
    const tagChips = tagLabels.length;
    const tagNormSet = new Set(tagLabels.map(norm));

    const thumbEd = walk('ytcp-video-thumbnail-editor');
    const thumbImg = thumbEd ? walk('img#img-with-fallback[src], img[src^="blob:"], img[src^="data:"]', thumbEd.shadowRoot || thumbEd) : null;
    const kYes = walk('tp-yt-paper-radio-button[name="VIDEO_MADE_FOR_KIDS_MFK"], tp-yt-paper-radio-button[name="MADE_FOR_KIDS"]');
    const kNo = walk('tp-yt-paper-radio-button[name="VIDEO_MADE_FOR_KIDS_NOT_MFK"], tp-yt-paper-radio-button[name="NOT_MADE_FOR_KIDS"]');

    const altYes = walk('ytcp-altered-content-select tp-yt-paper-radio-button[name*="YES" i], tp-yt-paper-radio-button[name*="ALTERED_CONTENT_YES" i]');
    const altNo = walk('ytcp-altered-content-select tp-yt-paper-radio-button[name*="NO" i], tp-yt-paper-radio-button[name*="ALTERED_CONTENT_NO" i]');
    const alteredSelected = isChecked(altYes) ? true : isChecked(altNo) ? false : null;

    const catEl = walk('#category .dropdown-trigger-text, ytcp-form-select#category-select .dropdown-trigger-text');
    const langEl = walk('#language-input .dropdown-trigger-text, ytcp-video-language-select .dropdown-trigger-text');
    const actualCat = catEl ? (catEl.innerText || catEl.textContent || "").trim() : "";
    const actualLang = langEl ? (langEl.innerText || langEl.textContent || "").trim() : "";

    const issues = [];
    if (exp.title) {
      const expTitleNorm = norm(exp.title);
      const actTitleNorm = norm(actualTitle);
      const head = expTitleNorm.slice(0, 20);
      const tail = expTitleNorm.slice(-14);
      const dup = head && expTitleNorm && (actTitleNorm.split(head).length - 1) > Math.max(1, expTitleNorm.split(head).length - 1);
      if (!actTitleNorm.includes(head) || (expTitleNorm.length > 24 && tail && !actTitleNorm.includes(tail)) || dup || actTitleNorm.length > expTitleNorm.length + 8) {
        issues.push("title_not_retained");
      }
    }
    if (exp.description) {
      const actDescNorm = norm(actualDesc);
      const descLines = String(exp.description_sample || "").replace(/\r\n/g, "\n").split("\n").map((l) => norm(l)).filter(Boolean);
      const dHead = descLines[0] ? descLines[0].slice(0, 22) : "";
      const dTail = descLines.length ? descLines[descLines.length - 1].slice(-16) : "";
      if (!actDescNorm || actDescNorm.length < Math.min(exp.description_min_len || 20, 20) || (dHead && !actDescNorm.includes(dHead)) || (descLines.length > 1 && dTail && !actDescNorm.includes(dTail))) {
        issues.push("description_empty");
      }
    }
    if (exp.tags_expected) {
      const expTags = Array.isArray(exp.tags) ? exp.tags.map((t) => norm(String(t || "").replace(/[,<>]/g, ""))).filter(Boolean) : [];
      const matched = expTags.filter((t) => tagNormSet.has(t)).length;
      const hasCorruptedOrOver = tagLabels.some((t) => t.includes(",")) || (expTags.length && tagChips > expTags.length + 3);
      if (tagChips === 0 || (expTags.length && matched === 0)) {
        issues.push("tags_0_chips_created");
      } else if (hasCorruptedOrOver) {
        issues.push("tags_corrupted_or_over_tagged");
      }
    }
    if (exp.thumbnail_expected && !thumbImg) {
      issues.push("thumbnail_preview_missing");
    }
    if (!isChecked(kYes) && !isChecked(kNo)) {
      issues.push("made_for_kids_not_selected");
    }
    if (typeof exp.altered_content === "boolean" && alteredSelected !== exp.altered_content) {
      issues.push("altered_content_not_selected");
    }
    if (exp.category && actualCat && !actualCat.toLowerCase().includes(String(exp.category).toLowerCase().slice(0, 6))) {
      issues.push("category_not_matched");
    }
    if (exp.language && actualLang && !actualLang.toLowerCase().includes(String(exp.language).toLowerCase().slice(0, 4))) {
      issues.push("language_not_matched");
    }

    return {
      ok: issues.length === 0,
      issues,
      actual_title: actualTitle.slice(0, 80),
      description_length: actualDesc.length,
      tags_chips: tagChips,
      tags_sample: tagLabels.slice(0, 5),
      thumbnail_preview: Boolean(thumbImg),
      made_for_kids_selected: isChecked(kYes) ? true : isChecked(kNo) ? false : null,
      altered_content_selected: alteredSelected,
      category_selected: actualCat || null,
      language_selected: actualLang || null
    };
  }, [expected]).catch((e) => ({ ok: false, issues: [e.message] }));
}

async function ytHandleVideoElements(tabId, opts) {
  const res = {};
  if (opts.srt_path) {
    try {
      const srtFile = await resolveLocalFile(opts.srt_path, false);
      const addBtn = await ytClickDeep(tabId, ['#subtitles-button ytcp-button', '#subtitles-button', 'ytcp-video-elements-section ytcp-button'], "^Add$", { blurFirst: true, preferTrustedTap: true });
      if (addBtn.clicked) {
        await YT_HUMAN_PAUSE(900, 1300);
        const upFile = await ytClickDeep(tabId, ['ytcp-captions-upload-dialog ytcp-button', 'tp-yt-paper-dialog:not([aria-hidden="true"]) ytcp-button', 'div[role="button"]'], "Upload file", { preferTrustedTap: true });
        if (upFile.clicked) {
          await YT_HUMAN_PAUSE(480, 720);
          await ytClickDeep(tabId, ['tp-yt-paper-radio-button', 'ytcp-button'], "With timing", { preferTrustedTap: true }).catch(() => {});
          await ytClickDeep(tabId, ['#confirm-button', 'ytcp-button'], "^Continue$", { preferTrustedTap: true }).catch(() => {});
          await YT_HUMAN_PAUSE(550, 820);
          let pushed = await ytCdpSetFileInput(tabId, srtFile.path, { containerSelector: "ytcp-captions-upload-dialog" });
          if (!pushed || !pushed.ok) {
            pushed = await ytPushFileToInput(tabId, srtFile, "direct", "");
          }
          await YT_HUMAN_PAUSE(950, 1400);
          await ytClickDeep(tabId, ['#save-button', 'ytcp-button'], "^Done$", { blurFirst: true, preferTrustedTap: true }).catch(() => {});
          res.subtitles = pushed && pushed.ok ? { ok: true, file: srtFile.filename } : { ok: false, status: "srt_input_not_found" };
          await YT_HUMAN_PAUSE(600, 900);
        } else {
          await ytClickDeep(tabId, ['#close-button', 'ytcp-button'], "^(Cancel|Close)$", { preferTrustedTap: true }).catch(() => {});
          res.subtitles = { ok: false, status: "upload_file_option_not_found" };
        }
      } else {
        res.subtitles = { ok: false, status: addBtn.disabled ? "disabled_while_processing" : "add_button_not_found" };
      }
    } catch (e) {
      if (e && e.needsUserInput) throw e;
      res.subtitles = { ok: false, error: e.message };
    }
  }

  if (opts.import_end_screen) {
    let imp = await ytClickDeep(tabId, ['#endscreens-button ytcp-button', '#endscreens-button'], "^Import from video$", { blurFirst: true, preferTrustedTap: true });
    if (imp.clicked) {
      await YT_HUMAN_PAUSE(950, 1400);
      await ytClickDeep(tabId, ['ytcp-endscreen-editor ytcp-video-list-cell', 'ytcp-video-picker-dialog .video-row'], null, { preferTrustedTap: true });
      await YT_HUMAN_PAUSE(550, 820);
      await ytClickDeep(tabId, ['#save-button', 'ytcp-button'], "^Save$", { blurFirst: true, preferTrustedTap: true });
      res.end_screen = "imported";
      await YT_HUMAN_PAUSE(550, 820);
    } else {
      imp = await ytClickDeep(tabId, ['#endscreens-button ytcp-button', '#endscreens-button'], "^Add$", { blurFirst: true, preferTrustedTap: true });
      if (imp.clicked) {
        await YT_HUMAN_PAUSE(950, 1400);
        await ytClickDeep(tabId, ['ytcp-endscreen-editor .template-card', 'ytcp-endscreen-editor ytcp-endscreen-template-card'], null, { preferTrustedTap: true }).catch(() => {});
        await YT_HUMAN_PAUSE(550, 820);
        await ytClickDeep(tabId, ['#save-button', 'ytcp-button'], "^Save$", { blurFirst: true, preferTrustedTap: true }).catch(() => {});
        res.end_screen = "template_added";
        await YT_HUMAN_PAUSE(550, 820);
      } else {
        res.end_screen = imp.disabled ? "disabled" : "not_available";
      }
    }
  }

  if (opts.add_cards || opts.cards_video) {
    const cardsBtn = await ytClickDeep(tabId, ['#cards-button ytcp-button', '#cards-button'], "^Add$", { blurFirst: true, preferTrustedTap: true });
    if (cardsBtn.clicked) {
      await YT_HUMAN_PAUSE(950, 1400);
      const vidRow = await ytClickDeep(tabId, [
        'ytcp-cards-editor ytcp-button',
        'ytcp-cards-editor [role="button"]',
        'ytcp-info-cards-editor button'
      ], "^Video$", { preferTrustedTap: true }).catch(() => ({ clicked: false }));
      if (vidRow.clicked) {
        await YT_HUMAN_PAUSE(650, 950);
        await ytClickDeep(tabId, ['ytcp-video-picker-dialog ytcp-video-list-cell', 'ytcp-video-picker-dialog .video-row'], opts.cards_video ? String(opts.cards_video) : null, { preferTrustedTap: true }).catch(() => {});
        await YT_HUMAN_PAUSE(480, 720);
      }
      await ytClickDeep(tabId, ['#save-button', 'ytcp-button'], "^Save$", { blurFirst: true, preferTrustedTap: true }).catch(() => {});
      res.cards = vidRow.clicked ? "video_card_added" : "cards_opened";
      await YT_HUMAN_PAUSE(550, 820);
    } else {
      res.cards = cardsBtn.disabled ? "disabled" : "not_available";
    }
  }

  return res;
}

async function ytReadUploadProcessingState(tabId) {
  return await ytExec(tabId, () => {
    const walk = (sel, root = document) => {
      try { const d = root.querySelector(sel); if (d) return d; } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
      return null;
    };
    const walkAll = (sel, root = document, acc = []) => {
      try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) walkAll(sel, n.shadowRoot, acc); n = tw.nextNode(); }
      return acc;
    };
    const prog = walk("ytcp-video-upload-progress, .progress-label");
    const txt = prog ? (prog.innerText || "").replace(/\s+/g, " ").trim() : "";
    const dlg = walk("ytcp-uploads-dialog");
    const dlgHeader = dlg ? (dlg.innerText || "").slice(0, 600).replace(/\s+/g, " ") : "";
    const doneBtn = walk("#done-button ytcp-button, ytcp-button#done-button, #done-button");
    const doneEnabled = Boolean(doneBtn && !doneBtn.hasAttribute("disabled") && doneBtn.getAttribute("aria-disabled") !== "true");
    const doneLabel = doneBtn ? (doneBtn.innerText || doneBtn.textContent || "").trim() : "";

    const pctMatch = txt.match(/\b(\d{1,3})%\s*(?:uploaded|processed|left)?/i);
    const uploadPct = pctMatch ? Math.min(100, Number(pctMatch[1])) : null;
    const isUploading = Boolean((/\bUploading\b|\b\d{1,3}%\s+uploaded/i.test(txt)) && !/Upload complete/i.test(txt));
    const uploadComplete = Boolean(!isUploading && (
      /Upload complete|Processing will begin shortly|Processing\s+(?:SD|HD|4K)|(?:SD|HD|4K).*complete|Checks\s+(?:complete|running)|Finished processing/i.test(txt)
    ));
    const processingSd = /Processing\s+(?:up to\s+)?SD|Processing will begin shortly|Processing\.\.\./i.test(txt) && !/SD\s+complete/i.test(txt);
    const sdComplete = /SD\s+complete|Standard\s+definition.*complete|Processing\s+(?:HD|4K)|HD\s+complete|4K\s+complete|Finished processing/i.test(txt);
    const processingHd = /Processing\s+(?:HD|4K)/i.test(txt) && !/(?:HD|4K)\s+complete|Finished processing/i.test(txt);
    const hdComplete = /(?:HD|4K)\s+complete|Finished processing/i.test(txt);
    const checksRunning = /Checks\s+running|Checking if your video/i.test(txt);
    const checksComplete = /Checks complete|No issues found/i.test(txt) && !checksRunning;
    const uploadError = /Upload failed|Processing abandoned|Daily upload limit|Duplicate upload|too long to upload|cannot be uploaded|violates/i.test(txt);

    const stillDlg = walkAll("ytcp-uploads-still-processing-dialog, tp-yt-paper-dialog:not([aria-hidden='true'])")
      .find((d) => {
        const b = d.getBoundingClientRect();
        const t = (d.innerText || "").trim();
        return b.width > 40 && /still processing|checks haven['’]t finished|publish anyway/i.test(t);
      });
    const isShortUi = /\bShorts\b|\bShort\b/i.test(dlgHeader) || Boolean(walk('ytcp-video-thumbnail-editor')?.innerText?.match(/can['’]t change the thumbnail on your short/i));

    let phase = "unknown";
    if (uploadError) phase = "upload_error";
    else if (isUploading) phase = "uploading";
    else if (checksRunning) phase = "checks_running";
    else if (processingSd) phase = "processing_sd";
    else if (checksComplete && (sdComplete || !processingSd)) phase = "ready";
    else if (processingHd) phase = "processing_hd";
    else if (sdComplete) phase = "sd_complete";
    else if (uploadComplete) phase = "upload_complete";

    return {
      txt,
      phase,
      upload_pct: uploadPct,
      uploading: isUploading,
      upload_complete: uploadComplete,
      processing_sd: processingSd,
      sd_complete: sdComplete,
      processing_hd: processingHd,
      hd_complete: hdComplete,
      checks_running: checksRunning,
      checks_complete: checksComplete,
      upload_error: uploadError,
      still_processing_dialog: Boolean(stillDlg),
      doneEnabled,
      doneLabel,
      is_short_ui: isShortUi
    };
  }).catch(() => null);
}

async function ytWaitUploadComplete(tabId, timeoutMs = 15 * 60000, { onProgress, waitForProcessing = true, waitForChecks = true, waitForHd = false, processingTimeoutMs = 240000 } = {}) {
  const transferEnd = Date.now() + timeoutMs;
  let lastKey = "";
  let emptyReadyTicks = 0;

  // Phase A: Wait until 100% file byte transfer succeeds
  while (Date.now() < transferEnd) {
    const st = await ytReadUploadProcessingState(tabId);
    if (st) {
      if (st.upload_error) {
        const msg = st.txt || "Upload failed";
        const err = new Error(`YouTube Studio upload error: ${msg}`);
        if (/verify|15\s*min|phone/i.test(msg)) {
          err.code = "PHONE_VERIFICATION_REQUIRED";
          err.needsUserInput = true;
          err.userMessage = "YouTube requires one-time phone verification on this channel (Intermediate Features) before uploading videos over 15 minutes. Verify your phone in Studio Settings -> Channel -> Feature eligibility and tell me when done.";
        } else if (/daily upload limit|limit reached/i.test(msg)) {
          err.code = "YOUTUBE_DAILY_LIMIT_REACHED";
          err.needsUserInput = true;
          err.userMessage = "YouTube's own account daily upload limit has been reached for today. Please wait until YouTube resets your daily quota or verify Intermediate/Advanced features in Studio Settings.";
        }
        throw err;
      }
      const key = `${st.phase}:${st.upload_pct ?? ""}:${st.txt}`;
      if (typeof onProgress === "function" && key !== lastKey) {
        lastKey = key;
        await onProgress(st).catch(() => {});
      }
      if (!st.uploading && st.upload_complete) break;
      if (!st.uploading && !st.txt && st.doneEnabled) {
        emptyReadyTicks++;
        if (emptyReadyTicks >= 2) break;
      } else {
        emptyReadyTicks = 0;
      }
    }
    await YT_W(1500);
  }

  let cur = await ytReadUploadProcessingState(tabId);
  if (!cur || (!cur.upload_complete && cur.uploading)) {
    return { timedOut: true, ...(cur || {}) };
  }
  if (!waitForProcessing) {
    return cur;
  }

  // Phase B: Wait cleanly for SD/video processing & Checks before Done/Publish
  const procDeadline = Date.now() + Math.max(15000, processingTimeoutMs);
  let stableDoneTicks = 0;
  while (Date.now() < procDeadline) {
    cur = await ytReadUploadProcessingState(tabId);
    if (!cur) {
      await YT_W(2000);
      continue;
    }
    if (cur.upload_error) {
      const msg = cur.txt || "Processing failed";
      const err = new Error(`YouTube Studio processing error: ${msg}`);
      if (/verify|15\s*min|phone/i.test(msg)) {
        err.code = "PHONE_VERIFICATION_REQUIRED";
        err.needsUserInput = true;
        err.userMessage = "YouTube stopped processing because this channel needs phone verification (Intermediate Features) for videos over 15 minutes. Verify your phone in Studio Settings -> Channel -> Feature eligibility.";
      } else if (/daily upload limit|limit reached/i.test(msg)) {
        err.code = "YOUTUBE_DAILY_LIMIT_REACHED";
        err.needsUserInput = true;
        err.userMessage = "YouTube's account upload limit was reached while processing this video.";
      }
      throw err;
    }
    const key = `${cur.phase}:${cur.upload_pct ?? ""}:${cur.txt}`;
    if (typeof onProgress === "function" && key !== lastKey) {
      lastKey = key;
      await onProgress(cur).catch(() => {});
    }

    const sdDone = Boolean(cur.sd_complete || cur.hd_complete || cur.checks_complete || (!cur.processing_sd && /Upload complete/i.test(cur.txt || "") === false));
    const hdOk = !waitForHd || cur.hd_complete || !cur.processing_hd;
    const checksOk = !waitForChecks || cur.checks_complete || !cur.checks_running;

    if (cur.sd_complete && hdOk && checksOk && !cur.processing_sd && !cur.checks_running) {
      return { ...cur, processing_finished: true };
    }
    if (!cur.uploading && !cur.processing_sd && hdOk && !cur.checks_running && cur.doneEnabled && cur.txt && !/Processing will begin shortly/i.test(cur.txt)) {
      if (sdDone && checksOk) {
        stableDoneTicks++;
        if (stableDoneTicks >= 2) return { ...cur, processing_finished: true };
      }
    } else {
      stableDoneTicks = 0;
    }
    await YT_W(2500);
  }

  return { ...(cur || {}), processing_timed_out: true, processing_finished: false };
}

function ytSchedParts(ms) {
  const d = new Date(ms);
  const mon = d.toLocaleString("en-US", { month: "short" });
  const day = d.getDate();
  const day2 = String(day).padStart(2, "0");
  const monNum = d.getMonth() + 1;
  const mon2 = String(monNum).padStart(2, "0");
  const yr = d.getFullYear();
  const hour24 = d.getHours();
  const ap = hour24 >= 12 ? "PM" : "AM";
  const hour12 = hour24 % 12 || 12;
  const mm = String(d.getMinutes()).padStart(2, "0");
  return {
    mon,
    day,
    day2,
    monNum,
    mon2,
    yr,
    hour24,
    hour12,
    mm,
    ap,
    usLabel: `${mon} ${day}, ${yr}`,
    intlLabel: `${day} ${mon} ${yr}`,
    slashMDY: `${mon2}/${day2}/${yr}`,
    slashDMY: `${day2}/${mon2}/${yr}`,
    isoYMD: `${yr}-${mon2}-${day2}`,
    dateLabel: `${mon} ${day}, ${yr}`,
    dateSlash: `${mon2}/${day2}/${yr}`,
    timeStr: `${hour12}:${mm} ${ap}`,
    time12: `${hour12}:${mm} ${ap}`,
    time12Padded: `${String(hour12).padStart(2, "0")}:${mm} ${ap}`,
    time24: `${String(hour24).padStart(2, "0")}:${mm}`
  };
}

async function ytSetSchedule(tabId, ms, dbg, premiere = false) {
  await ytBlurKeyboardAndSettle(tabId);
  let radio = await ytClickRadioVerified(tabId, [
    '#schedule-radio-button',
    'tp-yt-paper-radio-button[name="SCHEDULE"]',
    'ytcp-video-visibility-select tp-yt-paper-radio-button'
  ]);
  if (!radio.clicked || !radio.checked) {
    radio = await ytClickRadioVerified(tabId, ['tp-yt-paper-radio-button', '[role="radio"]'], "^Schedule$");
  }
  if (!radio.clicked || !radio.checked) {
    throw new Error("YouTube Studio Schedule radio option could not be selected.");
  }

  // Wait dynamically for date & time inputs to mount in visibility panel
  const fieldsReady = await ytWaitFor(tabId, () => {
    const walk = (sel, root = document) => {
      try {
        for (const d of root.querySelectorAll(sel)) {
          const b = d.getBoundingClientRect();
          if (b.width > 12 && b.height > 8 && getComputedStyle(d).display !== "none") return d;
        }
      } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
      return null;
    };
    const dateTrigger = walk('#datepicker-trigger, ytcp-date-picker ytcp-text-dropdown-trigger, ytcp-date-picker');
    const timeInput = walk('#time-of-day-container input, ytcp-form-autocomplete input[aria-label*="Time" i], input[aria-label*="Time" i]');
    return (dateTrigger || timeInput) ? { ok: true, hasDate: !!dateTrigger, hasTime: !!timeInput } : null;
  }, [], 6000, 250);

  if (!fieldsReady || !fieldsReady.ok) {
    throw new Error("YouTube Studio Schedule date/time controls did not appear.");
  }

  const P = ytSchedParts(ms);
  const matchesTargetDate = (txt) => {
    const raw = String(txt || "").trim();
    if (!raw) return false;
    const yrOk = !/\b\d{4}\b/.test(raw) || raw.includes(String(P.yr));
    const dayRx = new RegExp(`(?:^|\\D)0?${P.day}(?:\\D|$)`);
    const monNameOk = new RegExp(`\\b${P.mon}\\b`, "i").test(raw);
    const monNumOk = new RegExp(`(?:^|\\D)0?${P.monNum}(?:\\D|$)`).test(raw);
    return yrOk && dayRx.test(raw) && (monNameOk || monNumOk);
  };
  const matchesTargetTime = (val) => {
    const s = String(val || "").replace(/\s+/g, " ").trim().toLowerCase();
    if (!s) return false;
    const stripZero = (t) => t.toLowerCase().replace(/^0(\d:)/, "$1");
    const normS = stripZero(s);
    if (normS === stripZero(P.time12) || normS === P.time24.toLowerCase()) return true;
    // Handle numeric equivalence like "14:30" vs "2:30 pm"
    const m24 = normS.match(/^(\d{1,2}):(\d{2})$/);
    if (m24 && Number(m24[1]) === P.hour24 && Number(m24[2]) === Number(P.mm)) return true;
    const m12 = normS.match(/^(\d{1,2}):(\d{2})\s*(am|pm)$/);
    if (m12 && Number(m12[1]) === P.hour12 && Number(m12[2]) === Number(P.mm) && m12[3] === P.ap.toLowerCase()) return true;
    return false;
  };

  // Detect browser/Studio current date & time format before choosing format candidates
  const curProbe = await ytExec(tabId, () => {
    const walk = (sel, root = document) => {
      try {
        for (const d of root.querySelectorAll(sel)) {
          const b = d.getBoundingClientRect();
          if (b.width > 12 && b.height > 8) return d;
        }
      } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
      return null;
    };
    const dt = walk('#datepicker-trigger, ytcp-date-picker ytcp-text-dropdown-trigger');
    const ti = walk('#time-of-day-container input, ytcp-form-autocomplete input[aria-label*="Time" i], input[aria-label*="Time" i]');
    const sampleParts = new Intl.DateTimeFormat(undefined).formatToParts(new Date(2026, 11, 28));
    const dIdx = sampleParts.findIndex((p) => p.type === "day");
    const mIdx = sampleParts.findIndex((p) => p.type === "month");
    return {
      dateText: dt ? (dt.innerText || dt.textContent || "").replace(/\s+/g, " ").trim() : "",
      timeVal: ti ? (ti.value || "").trim() : "",
      dayBeforeMonth: dIdx >= 0 && mIdx >= 0 ? dIdx < mIdx : false
    };
  }).catch(() => ({ dateText: "", timeVal: "", dayBeforeMonth: false }));

  const dateCandidates = [];
  if (/^\d+\s+[A-Za-z]{3,}\s+\d{4}/.test(curProbe.dateText)) dateCandidates.push(P.intlLabel);
  else if (/^[A-Za-z]{3,}\s+\d+,\s+\d{4}/.test(curProbe.dateText)) dateCandidates.push(P.usLabel);
  else if (/^\d{4}-\d{2}-\d{2}/.test(curProbe.dateText)) dateCandidates.push(P.isoYMD);
  else if (/^\d{1,2}\/\d{1,2}\/\d{4}/.test(curProbe.dateText)) dateCandidates.push(curProbe.dayBeforeMonth ? P.slashDMY : P.slashMDY);
  for (const c of [P.usLabel, P.intlLabel, curProbe.dayBeforeMonth ? P.slashDMY : P.slashMDY, P.slashMDY, P.slashDMY, P.isoYMD]) {
    if (!dateCandidates.includes(c)) dateCandidates.push(c);
  }

  // ---- DATE PICKER ----
  const readDateTrigger = async () => await ytExec(tabId, () => {
    const walk = (sel, root = document) => {
      try {
        for (const d of root.querySelectorAll(sel)) {
          if (d.getBoundingClientRect().width > 12) return d;
        }
      } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
      return null;
    };
    const dt = walk('#datepicker-trigger, ytcp-date-picker ytcp-text-dropdown-trigger');
    const di = walk('ytcp-date-picker tp-yt-paper-dialog:not([aria-hidden="true"]) input, ytcp-date-picker input, tp-yt-paper-dialog:not([aria-hidden="true"]) input[aria-label*="date" i], tp-yt-iron-input input');
    return {
      triggerText: dt ? (dt.innerText || dt.textContent || "").replace(/\s+/g, " ").trim() : "",
      inputVal: di ? (di.value || "").trim() : "",
      dialogOpen: Boolean(di && di.getBoundingClientRect().width > 10)
    };
  }).catch(() => ({ triggerText: "", inputVal: "", dialogOpen: false }));

  let dateState = await readDateTrigger();
  if (!matchesTargetDate(dateState.triggerText)) {
    const dateOpened = await ytClickDeep(tabId, ['#datepicker-trigger', 'ytcp-date-picker ytcp-text-dropdown-trigger'], null, { blurFirst: true, preferTrustedTap: true });
    if (dateOpened.clicked) {
      const dateInputReady = await ytWaitFor(tabId, () => {
        const walk = (sel, root = document) => {
          try {
            for (const d of root.querySelectorAll(sel)) {
              const b = d.getBoundingClientRect();
              if (b.width > 12 && b.height > 8) return d;
            }
          } catch (_) {}
          const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
          let n = tw.currentNode;
          while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
          return null;
        };
        const inp = walk('ytcp-date-picker tp-yt-paper-dialog:not([aria-hidden="true"]) input, ytcp-date-picker input, tp-yt-paper-dialog:not([aria-hidden="true"]) input[aria-label*="date" i], tp-yt-iron-input input');
        if (!inp) return null;
        try { inp.scrollIntoView({ block: "center", inline: "nearest", behavior: "instant" }); } catch (_) {}
        const v = window.visualViewport;
        const vw = (v && v.width) || window.innerWidth || 1;
        const vh = (v && v.height) || window.innerHeight || 1;
        const br = inp.getBoundingClientRect();
        return {
          ok: true,
          tapCoords: {
            fx: Math.max(0.008, Math.min(0.992, (br.left + br.width * 0.4 - ((v && v.offsetLeft) || 0)) / vw)),
            fy: Math.max(0.008, Math.min(0.992, (br.top + br.height * 0.5 - ((v && v.offsetTop) || 0)) / vh))
          }
        };
      }, [], 4500, 200);

      if (dateInputReady && dateInputReady.ok) {
        for (const cand of dateCandidates.slice(0, 3)) {
          if (dateInputReady.tapCoords) {
            await ytTrustedTap(tabId, dateInputReady.tapCoords);
            await YT_W(120);
          }
          // Tier 1: Native value setter + ClipboardEvent/InputEvent + Enter
          await ytExec(tabId, (dStr) => {
            const walk = (sel, root = document) => {
              try {
                for (const d of root.querySelectorAll(sel)) {
                  if (d.getBoundingClientRect().width > 10) return d;
                }
              } catch (_) {}
              const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
              let n = tw.currentNode;
              while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
              return null;
            };
            const inp = walk('ytcp-date-picker tp-yt-paper-dialog:not([aria-hidden="true"]) input, ytcp-date-picker input, tp-yt-paper-dialog:not([aria-hidden="true"]) input[aria-label*="date" i], tp-yt-iron-input input');
            if (!inp) return;
            inp.focus({ preventScroll: true });
            const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
            if (setter) setter.call(inp, dStr);
            else inp.value = dStr;
            try { inp.dispatchEvent(new InputEvent("input", { bubbles: true, composed: true, inputType: "insertText", data: dStr })); } catch (_) {
              inp.dispatchEvent(new Event("input", { bubbles: true, composed: true }));
            }
            inp.dispatchEvent(new Event("change", { bubbles: true, composed: true }));
            for (const evType of ["keydown", "keypress", "keyup"]) {
              inp.dispatchEvent(new KeyboardEvent(evType, { key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true, cancelable: true, composed: true }));
            }
          }, [cand]).catch(() => {});
          await YT_W(300);
          dateState = await readDateTrigger();
          if (matchesTargetDate(dateState.triggerText) && !dateState.dialogOpen) break;

          // Tier 2: On-demand CDP select-all + insertText + Enter
          if (dbg) {
            await ytRunWithDbg(tabId, dbg, async (hasDbg) => {
              if (!hasDbg) return;
              if (!dateState.dialogOpen) {
                await ytClickDeep(tabId, ['#datepicker-trigger', 'ytcp-date-picker ytcp-text-dropdown-trigger'], null, { blurFirst: true, preferTrustedTap: true });
                await YT_W(200);
              }
              if (dateInputReady.tapCoords) {
                await ytTrustedTap(tabId, dateInputReady.tapCoords);
                await YT_W(100);
              }
              await ytSelectAll(tabId);
              await ytKey(tabId, "Backspace");
              await YT_W(50);
              await ytType(tabId, cand);
              await ytKey(tabId, "Enter");
              await YT_W(280);
              dateState = await readDateTrigger();
            });
            if (matchesTargetDate(dateState.triggerText) && !dateState.dialogOpen) break;
          }
        }

        // Tier 3: Calendar day-cell click fallback if input remained open or did not commit
        if (!matchesTargetDate(dateState.triggerText)) {
          const calClick = await ytExec(tabId, (monStr, dayNum, yrNum) => {
            const walkAll = (sel, root = document, acc = []) => {
              try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
              const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
              let n = tw.currentNode;
              while (n) { if (n.shadowRoot) walkAll(sel, n.shadowRoot, acc); n = tw.nextNode(); }
              return acc;
            };
            const cells = walkAll('ytcp-date-picker [role="gridcell"], ytcp-date-picker .calendar-day, ytcp-date-picker button[aria-label]');
            const reDay = new RegExp(`(?:${monStr}\\s+0?${dayNum}\\b|\\b0?${dayNum}\\s+${monStr})`, "i");
            const hit = cells.find((c) => {
              const lbl = c.getAttribute("aria-label") || "";
              const b = c.getBoundingClientRect();
              return b.width > 10 && reDay.test(lbl) && (!/\b\d{4}\b/.test(lbl) || lbl.includes(String(yrNum)));
            });
            if (!hit) return { clicked: false };
            hit.click();
            return { clicked: true, label: hit.getAttribute("aria-label") || "" };
          }, [P.mon, P.day, P.yr]).catch(() => ({ clicked: false }));
          if (calClick.clicked) await YT_W(350);
        }
      }

      // Close calendar popup cleanly if still open so backdrop never intercepts Time input
      dateState = await readDateTrigger();
      if (dateState.dialogOpen) {
        await ytRunWithDbg(tabId, dbg, async (hasDbg) => { if (hasDbg) await ytKey(tabId, "Escape").catch(() => {}); });
        await ytBlurKeyboardAndSettle(tabId);
        dateState = await readDateTrigger();
      }
    }
  }

  // ---- TIME INPUT ----
  const is24hCurrent = Boolean(curProbe.timeVal && !/\b(?:am|pm)\b/i.test(curProbe.timeVal) && /\d{1,2}:\d{2}/.test(curProbe.timeVal));
  const timeCandidates = is24hCurrent ? [P.time24, P.time12] : [P.time12, P.time24];

  const getTimeInputState = async () => await ytExec(tabId, () => {
    const walk = (sel, root = document) => {
      try {
        for (const d of root.querySelectorAll(sel)) {
          const b = d.getBoundingClientRect();
          if (b.width > 12 && b.height > 8) return d;
        }
      } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
      return null;
    };
    const inp = walk('#time-of-day-container input, ytcp-form-autocomplete input[aria-label*="Time" i], input[aria-label*="Time" i]');
    if (!inp) return { found: false };
    try { inp.scrollIntoView({ block: "center", inline: "nearest", behavior: "instant" }); } catch (_) {}
    const v = window.visualViewport;
    const vw = (v && v.width) || window.innerWidth || 1;
    const vh = (v && v.height) || window.innerHeight || 1;
    const br = inp.getBoundingClientRect();
    return {
      found: true,
      val: (inp.value || "").trim(),
      tapCoords: {
        fx: Math.max(0.008, Math.min(0.992, (br.left + br.width * 0.4 - ((v && v.offsetLeft) || 0)) / vw)),
        fy: Math.max(0.008, Math.min(0.992, (br.top + br.height * 0.5 - ((v && v.offsetTop) || 0)) / vh))
      }
    };
  }).catch(() => ({ found: false }));

  let timeState = await getTimeInputState();
  if (timeState.found && !matchesTargetTime(timeState.val)) {
    for (const tCand of timeCandidates) {
      // Tier 1: Direct DOM value setter + input/change + matching dropdown option or Enter (zero mobile keyboard thrash)
      await ytExec(tabId, (tStr) => {
        const walkAll = (sel, root = document, acc = []) => {
          try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
          const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
          let n = tw.currentNode;
          while (n) { if (n.shadowRoot) walkAll(sel, n.shadowRoot, acc); n = tw.nextNode(); }
          return acc;
        };
        const inp = walkAll('#time-of-day-container input, ytcp-form-autocomplete input[aria-label*="Time" i], input[aria-label*="Time" i]')
          .find((d) => d.getBoundingClientRect().width > 10);
        if (!inp) return;
        inp.focus({ preventScroll: true });
        const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set;
        if (setter) setter.call(inp, tStr);
        else inp.value = tStr;
        try { inp.dispatchEvent(new InputEvent("input", { bubbles: true, composed: true, inputType: "insertText", data: tStr })); } catch (_) {
          inp.dispatchEvent(new Event("input", { bubbles: true, composed: true }));
        }
        inp.dispatchEvent(new Event("change", { bubbles: true, composed: true }));
        const norm = (s) => String(s || "").replace(/\s+/g, " ").trim().toLowerCase().replace(/^0(\d:)/, "$1");
        const targetNorm = norm(tStr);
        const listHit = walkAll('#time-of-day-container tp-yt-paper-item, tp-yt-paper-listbox tp-yt-paper-item, tp-yt-paper-item')
          .find((el) => el.getBoundingClientRect().width > 10 && norm(el.innerText || el.textContent) === targetNorm);
        if (listHit) {
          listHit.click();
        } else {
          for (const evType of ["keydown", "keypress", "keyup"]) {
            inp.dispatchEvent(new KeyboardEvent(evType, { key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true, cancelable: true, composed: true }));
          }
        }
      }, [tCand]).catch(() => {});
      await YT_W(180);
      timeState = await getTimeInputState();
      if (matchesTargetTime(timeState.val)) break;

      // Tier 2: On-demand CDP select-all + insertText + Enter + Tab/blur
      if (dbg) {
        await ytRunWithDbg(tabId, dbg, async (hasDbg) => {
          if (!hasDbg) return;
          await ytTrustedTap(tabId, timeState.tapCoords);
          await YT_W(130);
          await ytSelectAll(tabId);
          await ytKey(tabId, "Backspace");
          await YT_W(50);
          await ytType(tabId, tCand);
          await YT_W(100);
          await ytKey(tabId, "Enter");
          await YT_W(100);
          await ytKey(tabId, "Tab");
          await ytBlurKeyboardAndSettle(tabId);
          timeState = await getTimeInputState();
        });
        if (matchesTargetTime(timeState.val)) break;
      }
    }
  }

  if (premiere) {
    const premBox = await ytExec(tabId, () => {
      const walkAll = (sel, root = document, acc = []) => {
        try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
        const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
        let n = tw.currentNode;
        while (n) { if (n.shadowRoot) walkAll(sel, n.shadowRoot, acc); n = tw.nextNode(); }
        return acc;
      };
      const el = walkAll('ytcp-checkbox-lit[name*="premiere" i], ytcp-checkbox-lit')
        .find((c) => /premiere/i.test(c.innerText || c.textContent || c.getAttribute("aria-label") || ""));
      if (!el) return { found: false };
      return { found: true, checked: el.hasAttribute("checked") || el.getAttribute("aria-checked") === "true" };
    }).catch(() => ({ found: false }));
    if (premBox.found && !premBox.checked) {
      await ytClickDeep(tabId, ['ytcp-checkbox-lit[name*="premiere" i]', 'ytcp-checkbox-lit'], "premiere", { blurFirst: true, preferTrustedTap: true }).catch(() => {});
    }
  }

  await YT_W(350);
  const finalCheck = await ytExec(tabId, () => {
    const walk = (sel, root = document) => {
      try {
        for (const d of root.querySelectorAll(sel)) {
          if (d.getBoundingClientRect().width > 8) return d;
        }
      } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
      return null;
    };
    const dt = walk('#datepicker-trigger, ytcp-date-picker ytcp-text-dropdown-trigger');
    const ti = walk('#time-of-day-container input, ytcp-form-autocomplete input[aria-label*="Time" i], input[aria-label*="Time" i]');
    const errEl = walk('ytcp-video-visibility-select .error-short, ytcp-video-visibility-select #error-message, ytcp-date-picker[invalid] .error, #time-of-day-container[invalid] .error');
    const schRadio = walk('#schedule-radio-button, tp-yt-paper-radio-button[name="SCHEDULE"]');
    return {
      date: dt ? (dt.innerText || dt.textContent || "").replace(/\s+/g, " ").trim() : "",
      time: ti ? (ti.value || "").trim() : "",
      error: errEl ? (errEl.innerText || errEl.textContent || "").trim() : "",
      radioChecked: Boolean(schRadio && (schRadio.hasAttribute("checked") || schRadio.getAttribute("aria-checked") === "true"))
    };
  }).catch(() => ({ date: "", time: "", error: "", radioChecked: false }));

  if (!finalCheck.radioChecked || !matchesTargetDate(finalCheck.date) || !matchesTargetTime(finalCheck.time) || finalCheck.error) {
    throw new Error(
      `YouTube Studio Schedule did not retain requested slot (wanted ${P.usLabel} ${P.time12}, got date="${finalCheck.date}" time="${finalCheck.time}"${finalCheck.error ? `, Studio error="${finalCheck.error}"` : ""}).`
    );
  }

  return { date: finalCheck.date, time: finalCheck.time, premiere: !!premiere, verified: true };
}

// ===========================================================================
// Main Publish Entry & Proof Screenshot
// ===========================================================================

async function ytInspectChecksStep(tabId) {
  return await ytExec(tabId, () => {
    const walk = (sel, root = document) => {
      try { const d = root.querySelector(sel); if (d) return d; } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
      return null;
    };
    const panel = walk("ytcp-uploads-checks");
    const txt = (panel ? panel.innerText : "") || "";
    const norm = txt.replace(/\s+/g, " ").trim();
    const stillChecking = /checking if your video contains|still running|checking\.\.\./i.test(norm);
    const noIssues = /no issues found/i.test(norm);
    const hasCopyrightIssue = /copyright claim|copyright strike|blocked in some|restricted|cannot be monetized|ineligible/i.test(norm) && !noIssues;
    return {
      ok: true,
      has_panel: !!panel,
      still_checking: stillChecking,
      no_issues: noIssues,
      has_warning: hasCopyrightIssue,
      summary: norm.slice(0, 260)
    };
  }).catch(() => ({ ok: false, has_panel: false, has_warning: false, summary: "" }));
}

async function ytVerifyBeforeSubmit(tabId, expected = {}) {
  return await ytExec(tabId, (exp) => {
    const norm = (s) =>
      String(s || "")
        .replace(/[\u200B-\u200D\uFEFF]/g, "")
        .replace(/\s+/g, " ")
        .trim()
        .toLowerCase();
    const walk = (sel, root = document) => {
      try { const d = root.querySelector(sel); if (d) return d; } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
      return null;
    };
    const mismatches = [];
    const titleBox = walk('ytcp-video-title #textbox, #title-textarea #textbox, #title-textarea [contenteditable="true"], [aria-label*="Add a title" i]');
    const actualTitle = titleBox ? String(titleBox.innerText || titleBox.textContent || "").replace(/[\u200B-\u200D\uFEFF]/g, "").trim() : null;
    if (exp.title && actualTitle != null) {
      const head = norm(exp.title).slice(0, 24);
      if (head && !norm(actualTitle).includes(head)) {
        mismatches.push(`Title mismatch (expected starts "${String(exp.title).trim().slice(0, 24)}", got "${actualTitle.slice(0, 32)}")`);
      }
    }
    const visName = exp.scheduled ? "SCHEDULE" : exp.visibility;
    if (visName) {
      const rBtn = walk(`tp-yt-paper-radio-button[name="${visName}"]`);
      const checked = rBtn && (rBtn.hasAttribute("checked") || rBtn.getAttribute("aria-checked") === "true");
      if (rBtn && !checked) {
        mismatches.push(`Visibility radio "${visName}" is not checked.`);
      }
      if (exp.scheduled) {
        const dt = walk('#datepicker-trigger, ytcp-date-picker ytcp-text-dropdown-trigger');
        const ti = walk('#time-of-day-container input, ytcp-form-autocomplete input[aria-label*="Time" i], input[aria-label*="Time" i]');
        const errEl = walk('ytcp-video-visibility-select .error-short, ytcp-video-visibility-select #error-message, ytcp-date-picker[invalid] .error, #time-of-day-container[invalid] .error');
        if (!dt || !(dt.innerText || dt.textContent || "").trim()) {
          mismatches.push("Schedule date trigger is empty.");
        }
        if (!ti || !(ti.value || "").trim()) {
          mismatches.push("Schedule time input is empty.");
        }
        if (errEl && (errEl.innerText || errEl.textContent || "").trim()) {
          mismatches.push(`Schedule error: ${(errEl.innerText || errEl.textContent || "").trim()}`);
        }
      }
    }
    return { ok: mismatches.length === 0, mismatches, actual_title: actualTitle };
  }, [expected]).catch((e) => ({ ok: false, mismatches: [e.message] }));
}

async function ytPublish(rawArgs = {}) {
  const pre = await ytPreflightCheckSafety(rawArgs);
  if (pre.dry_run) return await ytDryRunPublish(rawArgs);
  if (!pre.ok) return pre.payload;

  const { args, videoFile, cfg, statusCheck, fingerprint } = pre;
  const t0 = Date.now();
  const jobId = args._job_id || `yt_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 6)}`;
  let when = pre.when;
  let visibility = pre.visibility;
  const title = pre.title;
  const channelId = statusCheck.channel_id;
  YT_UPLOAD_METHOD = String(args.upload_method || "auto").toLowerCase();
  YT_FORCE_CHOOSER = YT_UPLOAD_METHOD === "chooser";

  const directUploadUrl = channelId ? `${YT_ORIGIN}/channel/${channelId}/videos/upload?d=ud` : `${YT_ORIGIN}/?d=ud`;
  const studioUrl = directUploadUrl;
  await ytSaveCheckpoint(jobId, {
    title,
    video_path: videoFile.path,
    channel_id: channelId,
    visibility: when ? "SCHEDULE" : visibility,
    stage: "starting"
  });

  const tab = await ytEnsureTab(studioUrl, { navigate: false });
  const tabId = tab.id;

  try {
    return await ytSession(tabId, async (dbg) => {
      const steps = [];
      let assignedVideoUrl = null;
      let assignedVideoId = null;

      // Ensure Studio is loaded, mobile interstitial dismissed, signed in, and confirmed channel matches
      await ytDeepLockUpdateStage(tabId, "Verifying Studio Session", { uploadActive: true });
      const live = await ytExec(tabId, () => location.href).catch(() => "");
      if (!isYouTubeStudioUrl(live)) await ytNavigate(tabId, studioUrl);
      await ytDismissMobileStudioInterstitial(tabId).catch(() => {});
      await ytDeepLockAssert(tabId, channelId);
      await ytRequireReadySession({ openBrowser: false, requireConfirmed: cfg.require_channel_confirmation });

      // Close any leftover upload dialog cleanly ONLY if it's already in a stale details/progress state (not a fresh file picker)
      const hasStaleDetails = await ytExec(tabId, () => {
        const dlg = document.querySelector("ytcp-uploads-dialog");
        if (!dlg || dlg.getAttribute("aria-hidden") === "true" || getComputedStyle(dlg).display === "none") return false;
        const walk = (sel, root) => {
          if (!root) return null;
          try { const d = root.querySelector(sel); if (d) return d; } catch (_) {}
          const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
          let n = tw.currentNode;
          while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
          return null;
        };
        const titleBox = walk('ytcp-video-title #textbox, #title-textarea #textbox', dlg);
        return Boolean(titleBox && titleBox.getBoundingClientRect().width > 20);
      }).catch(() => false);
      if (hasStaleDetails) {
        await ytClickDeep(tabId, ['ytcp-uploads-dialog #close-button', 'ytcp-uploads-dialog [aria-label="Close"]']).catch(() => {});
        await YT_W(400);
      }

      // Open upload dialog directly via Studio's ?d=ud URL FIRST — ZERO clicking of Create / Upload buttons on phone desktop mode!
      const isUploadPickerOpen = () => ytExec(tabId, () => {
        const walk = (sel, root = document) => {
          if (!root) return null;
          try { const d = root.querySelector(sel); if (d) return d; } catch (_) {}
          const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
          let n = tw.currentNode;
          while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
          return null;
        };
        const isOpenDialog = (d) => {
          if (!d || d.getAttribute("aria-hidden") === "true") return false;
          const st = getComputedStyle(d);
          const b = d.getBoundingClientRect();
          return st.display !== "none" && st.visibility !== "hidden" && b.width > 40 && b.height > 40;
        };
        const dlg = document.querySelector("ytcp-uploads-dialog");
        if (dlg && isOpenDialog(dlg) && walk('ytcp-uploads-file-picker, input[type="file"], #select-files-button', dlg)) return true;
        for (const pd of document.querySelectorAll("tp-yt-paper-dialog")) {
          if (isOpenDialog(pd) && walk('ytcp-uploads-file-picker, input[type="file"], #select-files-button', pd)) return true;
        }
        return false;
      }).catch(() => false);

      const waitUploadModalOpen = (timeoutMs = 10000) => ytWaitFor(tabId, () => {
        const walk = (sel, root = document) => {
          if (!root) return null;
          try { const d = root.querySelector(sel); if (d) return d; } catch (_) {}
          const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
          let n = tw.currentNode;
          while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
          return null;
        };
        const isOpenDialog = (d) => d && d.getAttribute("aria-hidden") !== "true" && getComputedStyle(d).display !== "none" && getComputedStyle(d).visibility !== "hidden";
        const dlg = document.querySelector("ytcp-uploads-dialog");
        if (dlg && isOpenDialog(dlg) && walk('ytcp-uploads-file-picker, input[type="file"], #select-files-button', dlg)) return { ok: true };
        for (const pd of document.querySelectorAll("tp-yt-paper-dialog")) {
          if (isOpenDialog(pd) && walk('ytcp-uploads-file-picker, input[type="file"], #select-files-button', pd)) return { ok: true };
        }
        return null;
      }, [], timeoutMs, 300);

      let pickerOpen = await isUploadPickerOpen();
      if (!pickerOpen) {
        // Primary no-click path: navigate directly to ?d=ud so YouTube Studio mounts ytcp-uploads-dialog automatically
        await ytNavigate(tabId, directUploadUrl);
        await ytDismissMobileStudioInterstitial(tabId).catch(() => {});
        let modalOpened = await waitUploadModalOpen(8000);
        // Fallback ONLY if ?d=ud did not auto-open the dialog
        if (!modalOpened || !modalOpened.ok) {
          let directUpload = await ytClickDeep(tabId, ['#upload-icon', '#upload-button', 'ytcp-icon-button[aria-label*="Upload" i]'], null, { blurFirst: true, preferTrustedTap: true });
          if (!directUpload.clicked) {
            let createRes = await ytClickDeep(tabId, [
              '#create-icon', 'ytcp-button#create-icon', 'ytcp-button#create-button',
              'button[aria-label*="Create" i]', '[aria-label="Create"]'
            ], null, { blurFirst: true, preferTrustedTap: true });
            if (!createRes.clicked) {
              createRes = await ytClickDeep(tabId, ['ytcp-button', 'button'], "\\bCreate\\b", { blurFirst: true, preferTrustedTap: true });
            }
            if (createRes.clicked) {
              await ytWaitFor(tabId, () => {
                const items = document.querySelectorAll('tp-yt-paper-item#text-item-0, [test-id="upload-beta"], ytcp-text-menu tp-yt-paper-item');
                return items.length ? { ok: true } : null;
              }, [], 3000, 180);
              const uploadRes = await ytClickDeep(tabId, [
                'tp-yt-paper-item#text-item-0', '[test-id="upload-beta"]', 'tp-yt-paper-item', 'ytcp-text-menu tp-yt-paper-item'
              ], "Upload video", { blurFirst: true, preferTrustedTap: true });
              if (!uploadRes.clicked) {
                await ytClickDeep(tabId, ['tp-yt-paper-item#text-item-0', '[test-id="upload-beta"]'], null, { blurFirst: true, preferTrustedTap: false }).catch(() => {});
              }
            }
          }
          await waitUploadModalOpen(10000);
        }
      }

      // Step 0: Attach video file
      await ytDeepLockAssert(tabId, channelId);
      await ytDeepLockUpdateStage(tabId, "Uploading Video File", { uploadActive: true });
      await ytUpdateCheckpoint(jobId, { stage: "uploading_video" });
      const upRes = await ytAttachVideoFile(tabId, videoFile.path, YT_FORCE_CHOOSER);
      steps.push(`video:${upRes.method}`);

      // Wait for Details form
      const formReady = await ytWaitFor(tabId, () => {
        const walk = (sel, root = document) => {
          try { const d = root.querySelector(sel); if (d && d.getBoundingClientRect().width > 20) return d; } catch (_) {}
          const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
          let n = tw.currentNode;
          while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
          return null;
        };
        return walk('ytcp-video-title #textbox, #title-textarea #textbox, #title-textarea [contenteditable="true"], [aria-label*="Add a title" i]') ? { ok: true } : null;
      }, [], 30000, 500);
      if (!formReady || !formReady.ok) throw new Error("YouTube Studio Details form did not appear after attaching video.");

      // Step 1: Details — Natural calm pacing so Studio async filename prefill and Polymer counters settle
      await YT_HUMAN_PAUSE(700, 1050);
      await ytDeepLockAssert(tabId, channelId);
      await ytDeepLockUpdateStage(tabId, "Step 1: Title & Description");
      const fileStemHint = String(videoFile.filename || "").replace(/\.[^.]+$/, "").replace(/[_-]+/g, " ").trim();
      if (title) {
        const titleRes = await ytWriteTextbox(tabId, ['#title-textarea #textbox', '[aria-label*="Add a title" i]'], title, dbg, { maxLen: 100, label: "title", stemHint: fileStemHint });
        steps.push(`title:${titleRes.method || "ok"}`);
        await YT_HUMAN_PAUSE(320, 520);
      }
      if (args.description) {
        const descRes = await ytWriteTextbox(tabId, ['#description-textarea #textbox', '[aria-label*="Tell viewers" i]', '[aria-label*="description" i]'], args.description, dbg, { maxLen: 5000, label: "description" });
        steps.push(`description:${descRes.method || "ok"}`);
        await YT_HUMAN_PAUSE(360, 560);
      }

      const isShortUpload = Boolean(args._is_short || (args._video_format && args._video_format.is_short) || (args.video_format && args.video_format.is_short));
      let thumbRes = null;
      const abPaths = Array.isArray(args.thumbnail_paths) && args.thumbnail_paths.length ? args.thumbnail_paths : null;
      if (abPaths || args.thumbnail_path) {
        await ytDeepLockUpdateStage(tabId, abPaths && abPaths.length >= 2 ? "Step 1: A/B Thumbnails" : "Step 1: Thumbnail");
        thumbRes = abPaths && abPaths.length >= 2
          ? await ytSetThumbnailABTest(tabId, abPaths, args)
          : await ytSetThumbnail(tabId, args.thumbnail_path || abPaths[0], args);
        steps.push(`thumbnail:${thumbRes.status}`);
        if (thumbRes.status === "phone_verification_required" && !args.allow_missing_thumbnail) {
          const err = new Error(`Custom thumbnail requires phone verification on this YouTube channel (${thumbRes.detail || "Intermediate Features required"}).`);
          err.code = "PHONE_VERIFICATION_REQUIRED";
          err.needsUserInput = true;
          err.submitted = false;
          err.userMessage = "YouTube requires a one-time phone verification (Intermediate Features) before adding custom thumbnails on this channel. Your draft stays safely in Studio — verify your phone in Settings -> Channel -> Feature eligibility, or confirm uploading without a custom thumbnail.";
          err.askUser = [{ id: "phone_verify_thumb", question: "This channel needs phone verification for custom thumbnails.", options: ["Continue without a custom thumbnail for now", "I'll verify my phone number in Studio first"] }];
          throw err;
        }
        if (!thumbRes.ok && thumbRes.status !== "unavailable_in_studio" && !isShortUpload && !args.allow_missing_thumbnail) {
          throw new Error(`Thumbnail upload failed (${thumbRes.status}): ${thumbRes.detail || thumbRes.error || "Unknown Studio thumbnail error"}`);
        }
        await YT_HUMAN_PAUSE(300, 480);
      }

      if (Array.isArray(args.playlists) && args.playlists.length) {
        await ytSetPlaylists(tabId, args.playlists);
        steps.push("playlists");
        await YT_HUMAN_PAUSE(280, 460);
      }

      const kidsRes = await ytSetAudienceKids(tabId, typeof args.made_for_kids === "boolean" ? args.made_for_kids : false);
      if (kidsRes.clicked) steps.push(kidsRes.made_for_kids ? "kids:yes" : "kids:no");
      await YT_HUMAN_PAUSE(300, 480);

      let advRes = await ytSetShowMoreFields(tabId, args, dbg);
      if (!advRes.skipped) {
        steps.push(advRes.tags_method ? `show_more(tags:${advRes.tags_method}:${advRes.tags_matched || 0})` : "show_more");
      }

      // Re-verify ALL Step 1 Details BEFORE leaving Step 1 (also catches corrupted/over-tagged chips)
      await YT_HUMAN_PAUSE(350, 520);
      const expectThumb = Boolean(args.thumbnail_path && thumbRes && thumbRes.ok);
      const verifySpec = {
        title,
        description: Boolean(args.description),
        description_sample: args.description ? String(args.description).slice(0, 5000) : "",
        description_min_len: args.description ? Math.min(40, String(args.description).trim().length) : 0,
        tags_expected: Boolean(args.tags && args.tags.length),
        tags: Array.isArray(args.tags) ? args.tags.slice(0, 24) : [],
        thumbnail_expected: expectThumb,
        altered_content: typeof args.altered_content === "boolean" ? args.altered_content : undefined,
        category: args.category || undefined,
        language: args.language ? resolveYtLanguageName(args.language) : undefined
      };
      let detailsVerify = await ytVerifyDetailsStep(tabId, verifySpec);
      if (!detailsVerify.ok) {
        if (detailsVerify.issues.includes("title_not_retained") && title) {
          await ytWriteTextbox(tabId, ['#title-textarea #textbox', '[aria-label*="Add a title" i]'], title, dbg, { maxLen: 100, label: "title", stemHint: fileStemHint });
        }
        if (detailsVerify.issues.includes("description_empty") && args.description) {
          await ytWriteTextbox(tabId, ['#description-textarea #textbox', '[aria-label*="Tell viewers" i]', '[aria-label*="description" i]'], args.description, dbg, { maxLen: 5000, label: "description" });
        }
        if (detailsVerify.issues.includes("made_for_kids_not_selected")) {
          await ytSetAudienceKids(tabId, typeof args.made_for_kids === "boolean" ? args.made_for_kids : false);
        }
        if (detailsVerify.issues.some((x) => ["tags_0_chips_created", "tags_corrupted_or_over_tagged", "altered_content_not_selected", "category_not_matched", "language_not_matched"].includes(x))) {
          const fixTags = detailsVerify.issues.includes("tags_0_chips_created") || detailsVerify.issues.includes("tags_corrupted_or_over_tagged");
          advRes = await ytSetShowMoreFields(tabId, {
            ...(fixTags ? { tags: args.tags, replace_tags: true } : {}),
            ...(detailsVerify.issues.includes("altered_content_not_selected") ? { altered_content: args.altered_content } : {}),
            ...(detailsVerify.issues.includes("category_not_matched") ? { category: args.category } : {}),
            ...(detailsVerify.issues.includes("language_not_matched") ? { language: args.language } : {})
          }, dbg);
        }
        await YT_HUMAN_PAUSE(320, 480);
        detailsVerify = await ytVerifyDetailsStep(tabId, verifySpec);
      }
      if (!detailsVerify.ok && cfg.strict_metadata_verify && args.strict_safety !== false) {
        const critical = detailsVerify.issues.filter((x) => [
          "title_not_retained",
          "description_empty",
          "made_for_kids_not_selected",
          "tags_0_chips_created",
          "tags_corrupted_or_over_tagged",
          "altered_content_not_selected",
          ...((args.allow_missing_thumbnail || isShortUpload) ? [] : ["thumbnail_preview_missing"])
        ].includes(x));
        if (critical.length) {
          throw new Error(`Step 1 Details verification failed before proceeding: ${critical.join(", ")}`);
        }
      }
      steps.push(detailsVerify.ok ? "details:verified" : `details:warn(${detailsVerify.issues.join("|")})`);

      // Extract assigned watch URL from Studio side panel & save durable checkpoint
      assignedVideoUrl = await ytExec(tabId, () => {
        const walk = (sel, root = document) => {
          try { const d = root.querySelector(sel); if (d && d.href) return d.href; } catch (_) {}
          const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
          let n = tw.currentNode;
          while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
          return null;
        };
        return walk('a.ytcp-video-info[href*="youtu"], a[href*="youtu.be/"], a[href*="youtube.com/shorts/"]');
      });
      assignedVideoId = extractYouTubeVideoId(assignedVideoUrl) || null;
      const detectedShort = isShortUpload || /\/shorts\//i.test(assignedVideoUrl || "");
      await ytUpdateCheckpoint(jobId, {
        stage: "metadata_filled",
        video_url: assignedVideoUrl || null,
        video_id: assignedVideoId,
        is_short: detectedShort,
        details_verified: detailsVerify
      });

      const waitStepPanel = (sel) => ytWaitFor(tabId, (s) => {
        const walk = (q, root = document) => {
          try { const d = root.querySelector(q); if (d && d.getBoundingClientRect().height > 12) return d; } catch (_) {}
          const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
          let n = tw.currentNode;
          while (n) { if (n.shadowRoot) { const r = walk(q, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
          return null;
        };
        return walk(s) ? { ok: true } : null;
      }, [sel], 7000, 300);

      // Step 2: Video Elements (wait cleanly for mount before acting)
      await ytDeepLockAssert(tabId, channelId);
      await ytDeepLockUpdateStage(tabId, "Step 2: Video Elements");
      await ytClickDeep(tabId, ['#next-button ytcp-button', '#next-button'], null, { blurFirst: true, preferTrustedTap: true });
      await waitStepPanel("ytcp-uploads-video-elements");
      await YT_HUMAN_PAUSE(420, 680);
      const elemArgs = detectedShort ? { ...args, import_end_screen: false } : args;
      const elemRes = await ytHandleVideoElements(tabId, elemArgs);
      if (detectedShort && args.import_end_screen) elemRes.end_screen = "skipped_for_shorts";
      if (elemRes.subtitles || elemRes.end_screen || elemRes.cards) steps.push("video_elements");

      const waitForProcessing = args.wait_for_processing !== undefined
        ? Boolean(args.wait_for_processing)
        : !Boolean(args.save_draft);
      const waitForChecks = args.wait_for_checks !== undefined
        ? Boolean(args.wait_for_checks)
        : (waitForProcessing || visibility === "PUBLIC");
      const procTimeoutMs = Math.max(20000, Math.min(900000, Number(args.processing_timeout_sec || args.checks_timeout_sec || 240) * 1000));
      const reportProgress = async (st) => {
        const pct = st.upload_pct != null ? ` ${st.upload_pct}%` : "";
        const labelMap = {
          uploading: `Uploading${pct}`,
          processing_sd: `Processing SD${pct}`,
          sd_complete: "SD Ready",
          processing_hd: `Processing HD${pct}`,
          checks_running: "Running Checks...",
          checks_complete: "Checks Complete",
          ready: "Processing & Checks Done",
          upload_complete: "Upload Complete"
        };
        const label = labelMap[st.phase] || (st.txt ? st.txt.slice(0, 28) : "Processing");
        await ytDeepLockUpdateStage(tabId, label, { uploadActive: true });
        if (typeof args._on_progress === "function") {
          await args._on_progress({ ...st, stage_label: label }).catch(() => {});
        }
      };

      // Step 3: Checks & Processing
      await ytDeepLockAssert(tabId, channelId);
      await ytDeepLockUpdateStage(tabId, "Step 3: Checks & Processing");
      await ytClickDeep(tabId, ['#next-button ytcp-button', '#next-button'], null, { blurFirst: true, preferTrustedTap: true });
      await waitStepPanel("ytcp-uploads-checks");
      await YT_HUMAN_PAUSE(480, 740);
      let checksRes = await ytInspectChecksStep(tabId);
      if ((waitForChecks || waitForProcessing) && checksRes.still_checking) {
        const checksDeadline = Date.now() + Math.min(procTimeoutMs, Math.max(15000, Number(args.checks_timeout_sec || 120) * 1000));
        while (Date.now() < checksDeadline && checksRes.still_checking && !checksRes.has_warning) {
          const stNow = await ytReadUploadProcessingState(tabId);
          if (stNow) await reportProgress(stNow);
          await YT_W(2200);
          checksRes = await ytInspectChecksStep(tabId);
        }
      }
      steps.push(checksRes.has_warning ? "checks:warning" : (checksRes.no_issues ? "checks:ok" : "checks:pending"));
      await ytUpdateCheckpoint(jobId, { stage: "checks_reviewed", checks: checksRes });

      let downgradedVisibility = false;
      const shouldHaltOnWarning = Boolean(checksRes.has_warning && cfg.halt_on_checks_issue && !args.ignore_checks_warning);
      if (shouldHaltOnWarning) {
        if (args.fallback_private_on_warning || cfg.fallback_private_on_warning) {
          when = null;
          visibility = "PRIVATE";
          downgradedVisibility = true;
          steps.push("safety_downgraded:private");
        } else {
          await ytUpdateCheckpoint(jobId, { stage: "halted_on_checks", video_url: assignedVideoUrl, video_id: assignedVideoId });
          return {
            success: false,
            needs_user_input: true,
            stop_loop: true,
            action_required: "CHECKS_WARNING_HALTED",
            job_id: jobId,
            title,
            video_id: assignedVideoId,
            video_url: assignedVideoUrl || studioUrl,
            checks: checksRes,
            user_message: `YouTube Checks flagged an issue before publishing ("${checksRes.summary || "check warning"}"). Your video stays saved safely as a draft in Studio. Should I keep it Private or publish anyway?`,
            message: `Safety Governor halted before Visibility submit because Studio Checks flagged a warning (${checksRes.summary}). Draft remains saved in Studio; pass ignore_checks_warning: true or fallback_private_on_warning: true to proceed safely.`,
            agent_instruction: "Explain the Studio Checks warning to the user clearly and ask if they want to save as Private or proceed anyway.",
            ask_user: [{ id: "checks_warning", question: `YouTube Checks flagged: "${checksRes.summary || "warning"}". How should I finish this draft?`, options: ["Save as Private safely", "Publish anyway (ignore warning)", "Leave as Draft for manual review"] }],
            steps,
            ms: Date.now() - t0
          };
        }
      }

      // Step 4: Visibility & Genuine Processing Gate
      await ytDeepLockAssert(tabId, channelId);
      await ytDeepLockUpdateStage(tabId, waitForProcessing ? "Step 4: Waiting for Processing" : "Step 4: Visibility");
      await ytClickDeep(tabId, ['#next-button ytcp-button', '#next-button'], null, { blurFirst: true, preferTrustedTap: true });
      await waitStepPanel("ytcp-video-visibility-select");
      await YT_HUMAN_PAUSE(450, 720);

      // Never save while uploading, and wait for SD processing + Checks when waitForProcessing is true!
      const uploadState = await ytWaitUploadComplete(tabId, 15 * 60000, {
        onProgress: reportProgress,
        waitForProcessing,
        waitForChecks,
        waitForHd: Boolean(args.wait_for_hd),
        processingTimeoutMs: procTimeoutMs
      });
      if (uploadState && uploadState.timedOut) throw new Error("Video upload timed out before Visibility save.");

      if (args.save_draft) {
        await ytClickDeep(tabId, ['ytcp-uploads-dialog #close-button', '#close-button'], null, { blurFirst: true, preferTrustedTap: true });
        await YT_W(260);
        await ytUpdateCheckpoint(jobId, { stage: "draft_saved", video_id: assignedVideoId, video_url: assignedVideoUrl || studioUrl, is_short: detectedShort });
        return {
          __proof: !args.no_proof,
          success: true,
          job_id: jobId,
          status: "draft",
          is_short: detectedShort,
          title,
          video_id: assignedVideoId,
          video_url: assignedVideoUrl || studioUrl,
          upload_state: uploadState?.phase || "upload_complete",
          processing_state: uploadState?.processing_hd ? "processing_hd" : (uploadState?.processing_sd ? "processing_sd" : "processing"),
          checks_state: checksRes?.no_issues ? "checks_complete" : "checks_pending",
          thumbnail: thumbRes,
          elements: elemRes,
          advanced: advRes,
          checks: checksRes,
          steps,
          ms: Date.now() - t0
        };
      }

      let scheduleInfo = null;
      if (when) {
        scheduleInfo = await ytSetSchedule(tabId, when, dbg, !!args.premiere);
        steps.push("scheduled");
      } else {
        const visName = visibility === "UNLISTED" ? "UNLISTED" : visibility === "PUBLIC" ? "PUBLIC" : "PRIVATE";
        const visClick = await ytClickRadioVerified(tabId, [`tp-yt-paper-radio-button[name="${visName}"]`]);
        if (!visClick.clicked || !visClick.checked) throw new Error(`Visibility radio "${visName}" could not be selected.`);
        if (visName === "PUBLIC" && args.premiere) {
          await ytClickDeep(tabId, ['ytcp-checkbox-lit[name*="premiere" i]', 'ytcp-checkbox-lit'], "instant Premiere", { blurFirst: true, preferTrustedTap: true }).catch(() => {});
        }
        steps.push(`visibility:${visName.toLowerCase()}`);
      }

      // Strict Pre-Submit Verification Gate
      await ytDeepLockAssert(tabId, channelId);
      if (cfg.strict_metadata_verify && args.strict_safety !== false) {
        const verify = await ytVerifyBeforeSubmit(tabId, { title, visibility, scheduled: !!when });
        if (!verify.ok) {
          await ytUpdateCheckpoint(jobId, { stage: "halted_on_verify", verify });
          throw new Error(`Pre-submit DOM verification failed before Publish/Save: ${verify.mismatches.join("; ")}`);
        }
        steps.push("pre_submit_verified");
      }

      // Wait for Save/Publish button to be enabled, then click
      const doneReady = await ytWaitFor(tabId, () => {
        const walk = (sel, root = document) => {
          try { const d = root.querySelector(sel); if (d) return d; } catch (_) {}
          const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
          let n = tw.currentNode;
          while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
          return null;
        };
        const btn = walk('#done-button ytcp-button, ytcp-button#done-button, #done-button');
        return btn && !btn.hasAttribute("disabled") && btn.getAttribute("aria-disabled") !== "true" ? { ok: true } : null;
      }, [], 45000, 350);

      if (!doneReady || !doneReady.ok) throw new Error("Final Publish/Save button stayed disabled.");
      await ytBlurKeyboardAndSettle(tabId);
      await ytDeepLockAssert(tabId, channelId);
      await ytUpdateCheckpoint(jobId, { stage: "submitting", video_id: assignedVideoId, video_url: assignedVideoUrl || studioUrl, is_short: detectedShort });
      const doneClick = await ytClickDeep(tabId, ['#done-button ytcp-button', 'ytcp-button#done-button', '#done-button'], null, { blurFirst: true, preferTrustedTap: true });
      if (!doneClick.clicked) throw new Error("Could not press Publish/Save button.");
      steps.push("submitted");

      // Handle post-submit Studio modals ("Video published/scheduled" OR "Still processing / Publish anyway")
      try {
        await YT_W(850);
        let postState = await ytReadUploadProcessingState(tabId);
        if (postState && postState.still_processing_dialog) {
          if (args.publish_while_processing === true || !waitForProcessing) {
            await ytClickDeep(tabId, [
              'ytcp-uploads-still-processing-dialog #publish-anyway-button',
              'ytcp-uploads-still-processing-dialog ytcp-button',
              'tp-yt-paper-dialog:not([aria-hidden="true"]) ytcp-button'
            ], "Publish anyway|Save|Got it|Close", { blurFirst: false, preferTrustedTap: true }).catch(() => {});
            await YT_W(500);
          } else {
            // Respect user's expectation to wait cleanly for processing rather than blindly confirming "Publish anyway"
            await ytDeepLockUpdateStage(tabId, "Finalizing Processing...", { uploadActive: true });
            const extraDeadline = Date.now() + 30000;
            while (Date.now() < extraDeadline) {
              await YT_W(2500);
              postState = await ytReadUploadProcessingState(tabId);
              if (!postState || !postState.still_processing_dialog || postState.sd_complete || postState.checks_complete) break;
            }
            if (postState && postState.still_processing_dialog) {
              await ytClickDeep(tabId, [
                'ytcp-uploads-still-processing-dialog #publish-anyway-button',
                'ytcp-uploads-still-processing-dialog ytcp-button',
                'tp-yt-paper-dialog:not([aria-hidden="true"]) ytcp-button'
              ], "Publish anyway|Save|Got it|Close", { blurFirst: false, preferTrustedTap: true }).catch(() => {});
              await YT_W(450);
            }
          }
        }
        await ytClickDeep(tabId, [
          'ytcp-video-share-dialog #close-button',
          'ytcp-uploads-still-processing-dialog #close-button',
          'tp-yt-paper-dialog:not([aria-hidden="true"]) #close-button',
          'ytcp-button'
        ], "^(Close|Got it)$").catch(() => {});
        await YT_HUMAN_PAUSE(320, 520);
      } catch (postErr) {
        const e = new Error(`Upload was submitted but confirmation failed: ${postErr.message}`);
        e.submitted = true;
        throw e;
      }

      ytInvalidateCatalog(channelId);
      const status = when ? "scheduled" : visibility === "PUBLIC" ? "published" : visibility.toLowerCase();
      const postProc = await ytReadUploadProcessingState(tabId).catch(() => null);
      await ytUpdateCheckpoint(jobId, { stage: "submitted_verified", status, video_id: assignedVideoId, video_url: assignedVideoUrl || studioUrl, is_short: detectedShort });
      await ytRecordUploadStat({
        channelId,
        fingerprint,
        videoPath: videoFile.path,
        fileSize: videoFile.size,
        title,
        videoId: assignedVideoId,
        videoUrl: assignedVideoUrl || studioUrl,
        status
      });

      return {
        __proof: !args.no_proof,
        success: true,
        via: "youtube_studio",
        job_id: jobId,
        channel_id: channelId,
        is_short: detectedShort,
        status,
        upload_state: "upload_complete",
        processing_state: (postProc && (postProc.processing_hd ? "processing_hd" : postProc.processing_sd ? "processing_sd" : postProc.phase)) || "processing_on_youtube",
        checks_state: checksRes.no_issues ? "checks_complete" : (checksRes.has_warning ? "warning" : "running_in_background"),
        title,
        video_id: assignedVideoId,
        video_url: assignedVideoUrl || studioUrl,
        safety_downgraded_visibility: downgradedVisibility || undefined,
        scheduled_for: when ? new Date(when).toLocaleString() : undefined,
        schedule_fields: scheduleInfo || undefined,
        thumbnail: thumbRes,
        elements: elemRes,
        advanced: advRes,
        details_verified: detailsVerify,
        checks: checksRes,
        steps,
        ms: Date.now() - t0
      };
    }, { reason: "Safe YouTube Upload", stage: "Initializing Studio", channelId, uploadActive: true });
  } catch (err) {
    await ytUpdateCheckpoint(jobId, {
      stage: err.submitted ? "submitted_unconfirmed" : "failed_before_submit",
      error: err.message
    }).catch(() => {});
    throw err;
  }
}

// ===========================================================================
// Post-Upload Update, Live Video Catalog & Channel Discovery
// (Inspired by anwerj/youtube-uploader-mcp update_video, list_videos, channels)
// ===========================================================================

async function ytUpdateVideo(rawArgs = {}) {
  const args = ytNormalizeArgs(rawArgs);
  const videoId = extractYouTubeVideoId(args.video_id || args.video_url);
  if (!videoId) {
    const err = new Error("video_id (or video_url) is required.");
    err.code = "VIDEO_ID_REQUIRED";
    err.needsUserInput = true;
    err.userMessage = "Please tell me which YouTube video you want to update (share the video URL or video ID).";
    throw err;
  }

  const hasThumbArray = Array.isArray(args.thumbnail_paths) && args.thumbnail_paths.length > 0;
  const hasStatusChange = Boolean(
    args.schedule_time_iso ||
    args.made_for_kids != null ||
    args.visibility ||
    args.altered_content != null
  );
  const hasMetadataChange = Boolean(
    args.title ||
    args.description ||
    args.thumbnail_path ||
    hasThumbArray ||
    args.srt_path ||
    (Array.isArray(args.playlists) && args.playlists.length) ||
    (Array.isArray(args.tags) && args.tags.length) ||
    args.category ||
    args.language ||
    args.comments_mode ||
    args.related_video ||
    args.import_end_screen ||
    args.add_cards ||
    args.cards_video
  );
  if (!hasStatusChange && !hasMetadataChange) {
    const err = new Error("At least one update field (title, description, thumbnail_path, thumbnail_paths, srt_path, playlists, tags, visibility, schedule_time_iso, altered_content, made_for_kids, category, language, related_video, end_screen, or cards) must be provided.");
    err.code = "UPDATE_FIELDS_REQUIRED";
    err.needsUserInput = true;
    err.userMessage = "What would you like me to update on that video (for example: title, description, tags, thumbnail, subtitles, visibility, schedule, or playlist)?";
    throw err;
  }

  let when = args.schedule_ms != null ? Number(args.schedule_ms) : (args.schedule_time_iso ? Date.parse(args.schedule_time_iso) : null);
  if ((args.schedule_ms != null || args.schedule_time_iso) && (!Number.isFinite(when) || when < Date.now() + 5 * 60000)) {
    const err = new Error("publish_at / schedule_time_iso must be a valid future ISO timestamp (>= 5 minutes ahead).");
    err.code = "INVALID_SCHEDULE_TIME";
    err.needsUserInput = true;
    err.userMessage = "That scheduled publish time is invalid or less than 5 minutes ahead. Please choose a valid future date and time.";
    throw err;
  }

  if (args.thumbnail_path) {
    const tf = await resolveLocalFile(args.thumbnail_path, false);
    if (tf.size > YT_MAX_THUMB_BYTES && args.auto_optimize_thumbnail === false) {
      const mb = (tf.size / (1024 * 1024)).toFixed(2);
      const err = new Error(`Thumbnail file size (${mb} MB) exceeds YouTube's 2 MB limit.`);
      err.code = "THUMBNAIL_TOO_LARGE";
      err.needsUserInput = true;
      err.userMessage = `Your thumbnail image is ${mb} MB, which exceeds YouTube's 2 MB limit. Allow auto-compression or choose a smaller file.`;
      throw err;
    }
  }
  if (hasThumbArray) {
    for (const tp of args.thumbnail_paths.slice(0, 3)) {
      const tf = await resolveLocalFile(tp, false);
      if (tf.size > YT_MAX_THUMB_BYTES && args.auto_optimize_thumbnail === false) {
        const mb = (tf.size / (1024 * 1024)).toFixed(2);
        const err = new Error(`Thumbnail file size (${mb} MB) exceeds YouTube's 2 MB limit.`);
        err.code = "THUMBNAIL_TOO_LARGE";
        err.needsUserInput = true;
        err.userMessage = `One of your A/B thumbnails (${tf.filename}) is ${mb} MB, over YouTube's 2 MB limit.`;
        throw err;
      }
    }
  }
  if (args.srt_path) {
    await resolveLocalFile(args.srt_path, false);
  }

  const editUrl = `${YT_ORIGIN}/video/${videoId}/edit`;
  const tab = await ytEnsureTab(editUrl, { navigate: false });
  const tabId = tab.id;

  const result = {
    success: true,
    video_id: videoId,
    edit_url: editUrl,
    errors: {}
  };

  await ytSession(tabId, async (dbg) => {
    await ytNavigate(tabId, editUrl);
    await ytRequireReadySession({ openBrowser: false });

    const ready = await ytWaitFor(tabId, () => {
      const walk = (sel, root = document) => {
        try { const d = root.querySelector(sel); if (d && d.getBoundingClientRect().width > 20) return d; } catch (_) {}
        const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
        let n = tw.currentNode;
        while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
        return null;
      };
      return walk('#title-textarea #textbox, [aria-label*="Add a title" i]') ? { ok: true } : null;
    }, [], 25000, 500);
    if (!ready || !ready.ok) {
      const err = new Error(`Could not load Studio edit page for video ${videoId}.`);
      err.code = "STUDIO_EDIT_LOAD_FAILED";
      err.needsUserInput = true;
      err.userMessage = `I couldn't load the edit page for video ${videoId} in YouTube Studio. Make sure you're signed into the channel that owns this video.`;
      throw err;
    }

    // 1. Pre-flight check if scheduling on an already-public video
    if (when) {
      const curVis = await ytExec(tabId, () => {
        const walk = (sel, root = document) => {
          try { const d = root.querySelector(sel); if (d && d.getBoundingClientRect().width > 2) return d; } catch (_) {}
          const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
          let n = tw.currentNode;
          while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
          return null;
        };
        const v = walk('ytcp-video-metadata-visibility #visibility-button, #visibility-button');
        return v ? (v.innerText || "").trim() : "";
      });
      if (/^public$/i.test(curVis || "")) {
        const err = new Error("Video is already public; scheduling would unpublish it.");
        err.code = "VIDEO_ALREADY_PUBLIC";
        err.needsUserInput = true;
        err.userMessage = "This video is already Public — scheduling it would take it offline until the scheduled date. Let me know if you intentionally want to change its visibility first.";
        throw err;
      }
    }

    if (args.title) {
      try {
        await ytWriteTextbox(tabId, ['#title-textarea #textbox', '[aria-label*="Add a title" i]'], args.title, dbg, { maxLen: 100, label: "title" });
        result.title_status = "success";
      } catch (e) { result.title_status = "failed"; result.errors.title = e.message; }
    }
    if (args.description) {
      try {
        await ytWriteTextbox(tabId, ['#description-textarea #textbox', '[aria-label*="Tell viewers" i]', '[aria-label*="description" i]'], args.description, dbg, { maxLen: 5000, label: "description" });
        result.description_status = "success";
      } catch (e) { result.description_status = "failed"; result.errors.description = e.message; }
    }
    if (hasThumbArray || args.thumbnail_path) {
      try {
        const tr = hasThumbArray && args.thumbnail_paths.length >= 2
          ? await ytSetThumbnailABTest(tabId, args.thumbnail_paths, args)
          : await ytSetThumbnail(tabId, args.thumbnail_path || args.thumbnail_paths[0], args);
        if (tr.status === "phone_verification_required") {
          const err = new Error(`Custom thumbnail requires phone verification (${tr.detail || "Intermediate Features required"}).`);
          err.code = "PHONE_VERIFICATION_REQUIRED";
          err.needsUserInput = true;
          err.userMessage = "YouTube requires a one-time phone verification (Intermediate Features) on this channel before uploading custom thumbnails. Verify in Studio Settings -> Channel -> Feature eligibility.";
          throw err;
        }
        result.thumbnail_status = tr.ok ? "success" : "failed";
        if (tr.status) result.thumbnail_mode = tr.status;
        if (tr.optimized) result.thumbnail_optimized = tr.optimized;
        if (!tr.ok) result.errors.thumbnail = tr.detail || tr.status;
      } catch (e) {
        if (e && e.needsUserInput) throw e;
        result.thumbnail_status = "failed";
        result.errors.thumbnail = e.message;
      }
    }
    if (Array.isArray(args.playlists) && args.playlists.length) {
      try {
        const pr = await ytSetPlaylists(tabId, args.playlists);
        result.playlist_status = pr.ok ? "success" : "failed";
        if (!pr.ok) result.errors.playlist = pr.reason;
      } catch (e) { result.playlist_status = "failed"; result.errors.playlist = e.message; }
    }
    if (typeof args.made_for_kids === "boolean") {
      const kr = await ytSetAudienceKids(tabId, args.made_for_kids);
      result.made_for_kids_status = kr.clicked && kr.checked !== false ? "success" : "failed";
      if (!kr.clicked || kr.checked === false) result.errors.made_for_kids = kr.clicked ? "audience radio did not stay checked" : "audience radio not found";
    }
    if ((args.tags && args.tags.length) || typeof args.altered_content === "boolean" || typeof args.paid_promotion === "boolean" || typeof args.automatic_chapters === "boolean" || args.category || args.language || args.comments_mode || args.related_video) {
      const adv = await ytSetShowMoreFields(tabId, { ...args, replace_tags: args.replace_tags !== false }, dbg);
      result.advanced_details = adv;
      if (typeof args.altered_content === "boolean") {
        result.synthetic_media_status = adv.altered_content === args.altered_content ? "success" : "failed";
        if (result.synthetic_media_status === "failed") result.errors.synthetic_media = String(adv.altered_content || "not_found");
      }
      if (args.tags && args.tags.length) {
        const tagOk = adv.tags_matched != null ? adv.tags_matched > 0 : (adv.tags_chips_verified || 0) > 0;
        result.tags_status = tagOk ? "success" : "failed";
        if (result.tags_status === "failed") result.errors.tags = adv.tags_status || "0 matching tag chips created";
      }
      if (args.category) {
        result.category_status = adv.category && adv.category !== "option_not_found" && adv.category !== "dropdown_not_found" ? "success" : "failed";
        if (result.category_status === "failed") result.errors.category = String(adv.category || "not_found");
      }
      if (args.language) {
        result.language_status = adv.language && adv.language !== "option_not_found" && adv.language !== "dropdown_not_found" ? "success" : "failed";
        if (result.language_status === "failed") result.errors.language = String(adv.language || "not_found");
      }
    }

    // Visibility / Schedule popover on Edit page
    if (when || args.visibility) {
      const openVis = await ytClickDeep(tabId, ['ytcp-video-metadata-visibility #visibility-button', '#visibility-button', 'ytcp-dropdown-trigger[aria-label*="Visibility" i]'], null, { blurFirst: true, preferTrustedTap: true });
      if (openVis.clicked) {
        await ytWaitFor(tabId, () => {
          const walk = (sel, root = document) => {
            try { const d = root.querySelector(sel); if (d && d.getBoundingClientRect().width > 10) return d; } catch (_) {}
            const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
            let n = tw.currentNode;
            while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
            return null;
          };
          return walk('ytcp-video-visibility-select, #schedule-radio-button, tp-yt-paper-radio-button[name="PRIVATE"]') ? { ok: true } : null;
        }, [], 5000, 220);
        if (when) {
          try {
            const sch = await ytSetSchedule(tabId, when, dbg, !!args.premiere);
            result.schedule_status = "success";
            result.schedule_fields = sch;
          } catch (e) { result.schedule_status = "failed"; result.errors.schedule = e.message; }
        } else if (args.visibility) {
          const vName = String(args.visibility).toUpperCase();
          const vr = await ytClickRadioVerified(tabId, [`tp-yt-paper-radio-button[name="${vName}"]`]);
          result.privacy_status = vr.clicked && vr.checked ? "success" : "failed";
          if (!vr.clicked || !vr.checked) result.errors.privacy_status = `visibility option ${vName} not selected`;
        }
        await ytClickDeep(tabId, ['ytcp-video-visibility-select #save-button', 'tp-yt-paper-dialog:not([aria-hidden="true"]) #save-button', '#done-button', 'ytcp-button'], "^(Done|Save)$", { blurFirst: true, preferTrustedTap: true }).catch(() => {});
        await ytWaitFor(tabId, () => {
          const walk = (sel, root = document) => {
            try { const d = root.querySelector(sel); if (d && d.getBoundingClientRect().width > 10 && getComputedStyle(d).display !== "none") return d; } catch (_) {}
            const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
            let n = tw.currentNode;
            while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
            return null;
          };
          return !walk('ytcp-video-visibility-select #save-button, tp-yt-paper-dialog:not([aria-hidden="true"]) ytcp-video-visibility-select') ? { ok: true } : null;
        }, [], 3500, 200);
      } else {
        result.errors.visibility = "visibility selector not found on Edit page";
      }
    }

    // Click top-right Save button on Edit page
    await ytBlurKeyboardAndSettle(tabId);
    const saveReady = await ytWaitFor(tabId, () => {
      const walk = (sel, root = document) => {
        try { const d = root.querySelector(sel); if (d && d.getBoundingClientRect().width > 10) return d; } catch (_) {}
        const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
        let n = tw.currentNode;
        while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
        return null;
      };
      const b = walk('#save ytcp-button, ytcp-button#save, #save-button');
      return b && !b.hasAttribute("disabled") && b.getAttribute("aria-disabled") !== "true" ? { ok: true } : null;
    }, [], 2500, 200);
    if (saveReady && saveReady.ok) {
      const saveBtn = await ytClickDeep(tabId, ['#save ytcp-button', 'ytcp-button#save', '#save-button'], "^Save$", { blurFirst: true, preferTrustedTap: true });
      if (saveBtn.clicked) {
        await ytWaitFor(tabId, () => {
          const walk = (sel, root = document) => {
            try { const d = root.querySelector(sel); if (d) return d; } catch (_) {}
            const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
            let n = tw.currentNode;
            while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
            return null;
          };
          const b = walk('#save ytcp-button, ytcp-button#save, #save-button');
          const savedToast = /changes saved/i.test((document.body && document.body.innerText) || "");
          return savedToast || (b && (b.hasAttribute("disabled") || b.getAttribute("aria-disabled") === "true")) ? { ok: true } : null;
        }, [], 4500, 300);
      }
    }

    // Optional End Screen / Cards right on Video Edit page
    if (args.import_end_screen || args.add_cards || args.cards_video) {
      if (args.import_end_screen) {
        const endEdit = await ytClickDeep(tabId, ['#endscreens-button ytcp-button', '#endscreens-button', 'ytcp-button[aria-label*="End screen" i]'], null, { blurFirst: true, preferTrustedTap: true }).catch(() => ({ clicked: false }));
        if (endEdit.clicked) {
          await YT_HUMAN_PAUSE(900, 1300);
          await ytClickDeep(tabId, ['ytcp-endscreen-editor ytcp-button', 'ytcp-endscreen-editor .template-card'], "Import|template", { preferTrustedTap: true }).catch(() => {});
          await YT_HUMAN_PAUSE(550, 820);
          await ytClickDeep(tabId, ['#save-button', 'ytcp-button'], "^Save$", { blurFirst: true, preferTrustedTap: true }).catch(() => {});
          result.end_screen_status = "updated";
        }
      }
      if (args.add_cards || args.cards_video) {
        const cardEdit = await ytClickDeep(tabId, ['#cards-button ytcp-button', '#cards-button', 'ytcp-button[aria-label*="Cards" i]'], null, { blurFirst: true, preferTrustedTap: true }).catch(() => ({ clicked: false }));
        if (cardEdit.clicked) {
          await YT_HUMAN_PAUSE(900, 1300);
          await ytClickDeep(tabId, ['ytcp-cards-editor ytcp-button', 'ytcp-info-cards-editor button'], "^Video$", { preferTrustedTap: true }).catch(() => {});
          await YT_HUMAN_PAUSE(550, 820);
          await ytClickDeep(tabId, ['ytcp-video-picker-dialog ytcp-video-list-cell', 'ytcp-video-picker-dialog .video-row'], args.cards_video ? String(args.cards_video) : null, { preferTrustedTap: true }).catch(() => {});
          await YT_HUMAN_PAUSE(480, 720);
          await ytClickDeep(tabId, ['#save-button', 'ytcp-button'], "^Save$", { blurFirst: true, preferTrustedTap: true }).catch(() => {});
          result.cards_status = "updated";
        }
      }
    }

    // Optional Subtitles (.srt) upload via Translations/Subtitles tab
    if (args.srt_path) {
      try {
        const subUrl = `${YT_ORIGIN}/video/${videoId}/translations`;
        await ytNavigate(tabId, subUrl);
        await YT_HUMAN_PAUSE(1100, 1600);
        const srtFile = await resolveLocalFile(args.srt_path, false);
        const addSub = await ytClickDeep(tabId, ['#add-translations-button', 'ytcp-button'], "^(Add|Add language)$", { blurFirst: true, preferTrustedTap: true });
        if (addSub.clicked) await YT_HUMAN_PAUSE(550, 820);
        const uploadAction = await ytClickDeep(tabId, ['ytcp-button', 'button', 'a'], "^(Add|Upload file)$", { preferTrustedTap: true });
        if (uploadAction.clicked) {
          await YT_HUMAN_PAUSE(600, 900);
          await ytClickDeep(tabId, ['tp-yt-paper-radio-button', 'ytcp-button'], "With timing", { preferTrustedTap: true }).catch(() => {});
          await ytClickDeep(tabId, ['#confirm-button', 'ytcp-button'], "^Continue$", { preferTrustedTap: true }).catch(() => {});
          await YT_HUMAN_PAUSE(550, 820);
          let pushed = await ytCdpSetFileInput(tabId, srtFile.path, { containerSelector: "ytcp-captions-upload-dialog" });
          if (!pushed || !pushed.ok) {
            pushed = await ytPushFileToInput(tabId, srtFile, "direct", "");
          }
          await YT_HUMAN_PAUSE(950, 1400);
          await ytClickDeep(tabId, ['#publish-button', '#save-button', 'ytcp-button'], "^(Publish|Done|Save)$", { blurFirst: true, preferTrustedTap: true }).catch(() => {});
          result.subtitles_status = pushed && pushed.ok ? "success" : "failed";
          if (!pushed || !pushed.ok) result.errors.subtitles = "subtitle file input not found";
        } else {
          result.subtitles_status = "failed";
          result.errors.subtitles = "subtitle upload button not found on translations tab";
        }
      } catch (e) {
        result.subtitles_status = "failed";
        result.errors.subtitles = e.message;
      }
    }
  });

  const st = await getStorage(["yt_default_channel"]);
  ytInvalidateCatalog(st.yt_default_channel && st.yt_default_channel.channel_id);

  if (!Object.keys(result.errors).length) delete result.errors;
  else {
    const statuses = Object.entries(result).filter(([k]) => k.endsWith("_status")).map(([, v]) => v);
    if (statuses.length && statuses.every((s) => s === "failed")) result.success = false;
  }

  if (!args.no_proof && result.success) {
    result.proof = await ytProof("updated", args.title || videoId, `https://youtu.be/${videoId}`, {
      isShort: Boolean(args.is_short),
      videoId
    }).catch((e) => ({ ok: false, error: e.message }));
    if (result.proof && result.proof.screenshot) result.show_user = `![YouTube Update Proof](${result.proof.screenshot})`;
  }
  return result;
}

function ytParseCompactCount(raw) {
  const s = String(raw || "").replace(/,/g, "").trim();
  const m = s.match(/(\d+(?:\.\d+)?)\s*([KMB])?/i);
  if (!m) return null;
  const n = parseFloat(m[1]);
  if (!Number.isFinite(n)) return null;
  const u = (m[2] || "").toUpperCase();
  if (u === "B") return Math.round(n * 1e9);
  if (u === "M") return Math.round(n * 1e6);
  if (u === "K") return Math.round(n * 1e3);
  return Math.round(n);
}

function ytComputeNextScheduleSlots(videos = [], count = 5, profile = null) {
  const takenDays = new Set();
  for (const v of videos) {
    if (v && (v.privacy_status === "scheduled" || v.scheduled_for || v.published_at)) {
      const dt = Date.parse(v.scheduled_for || v.published_at);
      if (Number.isFinite(dt) && dt > Date.now() - 12 * 3600000) {
        takenDays.add(new Date(dt).toISOString().slice(0, 10));
      }
    }
  }
  const preferredTimes = (profile && Array.isArray(profile.preferred_schedule_times) && profile.preferred_schedule_times.length)
    ? profile.preferred_schedule_times
    : ["18:00", "12:00", "20:00"];
  const [hh, mm] = String(preferredTimes[0] || "18:00").split(":").map((x) => Number(x) || 0);
  const slots = [];
  const cursor = new Date(Date.now() + 2 * 3600000);
  cursor.setSeconds(0, 0);
  for (let d = 0; d < 21 && slots.length < count; d++) {
    const day = new Date(cursor.getTime() + d * 86400000);
    day.setHours(hh, mm, 0, 0);
    if (day.getTime() < Date.now() + 30 * 60000) continue;
    const key = day.toISOString().slice(0, 10);
    if (!takenDays.has(key)) {
      slots.push({
        iso: day.toISOString(),
        local: day.toLocaleString(),
        day: day.toLocaleDateString("en-US", { weekday: "short", month: "short", day: "numeric" })
      });
    }
  }
  return slots;
}

async function ytScrapeContentTab(tabId, channelId, tabKind = "videos") {
  const pathSeg = tabKind === "shorts" ? "short" : "upload";
  const listUrl = `${YT_ORIGIN}/channel/${channelId}/videos/${pathSeg}`;
  await ytNavigate(tabId, listUrl);
  const statusCheck = await ytStatus({ openBrowser: false });
  if (!statusCheck.logged_in || !statusCheck.channel_connected) return { statusCheck, videos: [] };

  let scraped = await ytWaitFor(tabId, (kind) => {
    const bodyTxt = (document.body ? document.body.innerText : "") || "";
    if (/you don['’]t have permission to view this page|return to studio/i.test(bodyTxt) || /^Oops\b/i.test(document.title || "")) {
      return { ok: true, no_permission: true, videos: [] };
    }
    const walkAll = (sel, root = document, acc = []) => {
      try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let node = tw.currentNode;
      while (node) { if (node.shadowRoot) walkAll(sel, node.shadowRoot, acc); node = tw.nextNode(); }
      return acc;
    };
    const rows = walkAll("ytcp-video-row");
    if (!rows.length) {
      if (/No content available|No Shorts yet|No videos/i.test(bodyTxt)) return { ok: true, videos: [] };
      return null;
    }
    const out = rows.map((row) => {
      const link = walkAll('a[href*="/video/"]', row)[0];
      const m = link && link.href ? link.href.match(/\/video\/([a-zA-Z0-9_-]{11})/) : null;
      const id = m ? m[1] : null;
      const titleEl = walkAll("#video-title, a#video-title, .video-title", row)[0];
      const descEl = walkAll(".video-description, #video-description", row)[0];
      const imgEl = walkAll("img", row)[0];
      const durEl = walkAll("#length, .label.ytd-thumbnail-overlay-time-status-renderer, .video-duration", row)[0];
      const cells = walkAll('[role="cell"], .cell-body, .tablecell-views, .tablecell-comments, .tablecell-date, .tablecell-visibility, .tablecell-restrictions', row);
      const cellTexts = cells.map((c) => (c.innerText || "").replace(/\s+/g, " ").trim()).filter(Boolean);
      const txt = (row.innerText || "").replace(/\s+/g, " ").trim();

      let privacy = "unknown";
      if (/\bScheduled\b/i.test(txt)) privacy = "scheduled";
      else if (/\bPublic\b/i.test(txt)) privacy = "public";
      else if (/\bUnlisted\b/i.test(txt)) privacy = "unlisted";
      else if (/\bPrivate\b/i.test(txt)) privacy = "private";
      else if (/\bDraft\b/i.test(txt)) privacy = "draft";

      const dateMatch = txt.match(/\b(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{1,2},\s+\d{4}(?:\s*,?\s*\d{1,2}:\d{2}\s*(?:AM|PM)?)?/i);
      const viewsCell = cellTexts.find((t) => /^\d[\d,.]*\s*[KMB]?$/i.test(t)) || null;
      const numericCells = cellTexts.filter((t) => /^[\d,.]+\s*[KMB]?$/i.test(t));
      const restrictions = /\b(Copyright|Age-restricted|Made for Kids|Limited|Blocked)\b/i.test(txt)
        ? (txt.match(/\b(Copyright(?:\s+claim)?|Age-restricted|Made for Kids|Limited|Blocked)\b/i) || [""])[0]
        : "None";

      const isProcessing = /\b(Processing|Checking|Uploading)\b/i.test(txt);

      return {
        id,
        format: kind === "shorts" ? "short" : "video",
        title: titleEl ? (titleEl.innerText || "").trim() : txt.slice(0, 80),
        description: descEl ? (descEl.innerText || "").trim() : "",
        privacy_status: privacy,
        published_at: dateMatch ? dateMatch[0] : "",
        scheduled_for: privacy === "scheduled" && dateMatch ? dateMatch[0] : null,
        views_text: viewsCell || numericCells[0] || null,
        comments_text: numericCells.length > 1 ? numericCells[1] : null,
        duration_text: durEl ? (durEl.innerText || "").trim() : null,
        restrictions,
        is_processing: isProcessing,
        thumbnail_url: imgEl ? imgEl.src : "",
        edit_url: id ? `https://studio.youtube.com/video/${id}/edit` : null,
        watch_url: id ? (kind === "shorts" ? `https://www.youtube.com/shorts/${id}` : `https://youtu.be/${id}`) : null
      };
    }).filter((v) => v.id || v.title);
    return { ok: true, videos: out };
  }, [tabKind], 12000, 400);

  return { scraped, videos: (scraped && scraped.videos) || [] };
}

async function ytListVideos(args = {}) {
  const cfg = await ytGetSafetyConfig();
  const st = await getStorage(["yt_default_channel"]);
  let ch = st.yt_default_channel;
  let channelId = args.channel_id || (ch && ch.channel_id);
  if (channelId && ytIsChannelBlocked(cfg, channelId)) {
    throw new Error(`Channel ${channelId} is blocked by user policy (blocked_channels).`);
  }
  if (!channelId) {
    const s = await ytStatus({ openBrowser: true });
    if (!s.logged_in || !s.channel_connected) return s;
    channelId = s.channel_id;
  }
  if (ytIsChannelBlocked(cfg, channelId)) {
    throw new Error(`Channel ${channelId} is blocked by user policy (blocked_channels).`);
  }

  const reqType = String(args.type || "all").toLowerCase();
  const wantVideos = reqType === "all" || reqType === "videos" || reqType === "video";
  const wantShorts = reqType === "all" || reqType === "shorts" || reqType === "short";
  const listUrl = `${YT_ORIGIN}/channel/${channelId}/videos/${wantVideos ? "upload" : "short"}`;

  let videos = [];
  const needScrapeTabs = [];
  if (wantVideos) {
    const c = ytCatalogCache.get(`${channelId}:videos`);
    if (!args.refresh && c && Date.now() - c.fetchedAt < YT_CATALOG_TTL_MS) videos.push(...c.videos);
    else needScrapeTabs.push("videos");
  }
  if (wantShorts) {
    const c = ytCatalogCache.get(`${channelId}:shorts`);
    if (!args.refresh && c && Date.now() - c.fetchedAt < YT_CATALOG_TTL_MS) videos.push(...c.videos);
    else needScrapeTabs.push("shorts");
  }

  if (needScrapeTabs.length) {
    const tab = await ytEnsureTab(listUrl, { navigate: false });
    for (const kind of needScrapeTabs) {
      const res = await ytScrapeContentTab(tab.id, channelId, kind);
      if (res.statusCheck) return res.statusCheck;
      if (res.scraped && res.scraped.no_permission && !args.channel_id) {
        await chrome.storage.local.remove(["yt_default_channel", "yt_confirmed_channel_id"]).catch(() => {});
        await ytNavigate(tab.id, YT_ORIGIN);
        const s = await ytStatus({ openBrowser: true });
        if (s && s.channel_id && s.channel_id !== channelId) {
          return await ytListVideos({ ...args, channel_id: s.channel_id, refresh: true });
        }
      }
      const list = (res.videos || []).map((v) => ({
        ...v,
        views: v.views_text ? ytParseCompactCount(v.views_text) : null,
        comments_count: v.comments_text ? ytParseCompactCount(v.comments_text) : null
      }));
      ytCatalogCache.set(`${channelId}:${kind}`, { videos: list, fetchedAt: Date.now() });
      videos.push(...list);
    }
  }

  const query = String(args.query || "").trim().toLowerCase();
  const privFilter = String(args.privacy_status || "").trim().toLowerCase();
  let filtered = videos.filter((v) => {
    if (privFilter && v.privacy_status !== privFilter) return false;
    if (query && !v.title.toLowerCase().includes(query) && !v.description.toLowerCase().includes(query)) return false;
    return true;
  });

  if (String(args.direction || "desc").toLowerCase() === "asc") {
    filtered = [...filtered].reverse();
  }

  const max = Math.min(200, Math.max(1, Number(args.max) || 25));
  const offset = Math.max(0, Number(args.offset) || 0);
  const profile = await ytGetChannelProfile(channelId);
  const scheduledQueue = videos.filter((v) => v.privacy_status === "scheduled");

  return {
    success: true,
    channel_id: channelId,
    type: reqType,
    total_matched: filtered.length,
    counts: {
      videos: videos.filter((v) => v.format === "video").length,
      shorts: videos.filter((v) => v.format === "short").length,
      scheduled: scheduledQueue.length,
      drafts: videos.filter((v) => v.privacy_status === "draft").length
    },
    offset,
    max,
    videos: filtered.slice(offset, offset + max),
    ...(args.include_schedule_slots !== false
      ? {
          scheduled_queue: scheduledQueue.map((v) => ({ id: v.id, format: v.format, title: v.title, scheduled_for: v.scheduled_for })),
          suggested_next_slots: ytComputeNextScheduleSlots(videos, 5, profile)
        }
      : {})
  };
}

async function ytListChannels(args = {}) {
  const status = await ytStatus({ openBrowser: true });
  if (!status.logged_in) return status;
  if (!status.channel_connected && !args.refresh && !args.switch_to) return status;

  const st = await getStorage(["yt_channels"]);
  let channels = Array.isArray(st.yt_channels) ? st.yt_channels : [];
  if (status.channel_id) {
    const active = { id: status.channel_id, name: status.channel_name, handle: status.handle || null, url: status.url, active: true };
    channels = [active, ...channels.filter((c) => c.id !== status.channel_id).map((c) => ({ ...c, active: false }))];
  }

  const wantSwitch = String(args.switch_to || "").trim();
  if ((args.refresh || wantSwitch) && status.tab_id) {
    const openedMenu = await ytClickDeep(status.tab_id, ['#avatar-btn', 'button#avatar-btn']);
    if (openedMenu.clicked) {
      await YT_W(450);
      const sw = await ytClickDeep(status.tab_id, ['tp-yt-paper-item', 'ytd-compact-link-renderer', 'a'], "Switch account");
      if (sw.clicked) {
        await YT_W(800);
        const discovered = await ytExec(status.tab_id, () => {
          const walkAll = (sel, root = document, acc = []) => {
            try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
            const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
            let n = tw.currentNode;
            while (n) { if (n.shadowRoot) walkAll(sel, n.shadowRoot, acc); n = tw.nextNode(); }
            return acc;
          };
          const items = walkAll("ytd-account-item-renderer, tp-yt-paper-icon-item");
          return items.map((el) => (el.innerText || "").split("\n").map((s) => s.trim()).filter(Boolean))
            .filter((lines) => lines.length >= 1 && !/Add account|Sign out|Switch account/i.test(lines[0]))
            .map((lines) => ({ name: lines[0], handle: lines.find((l) => l.startsWith("@")) || null, meta: lines[1] || null }));
        }).catch(() => []);
        if (Array.isArray(discovered) && discovered.length) {
          for (const d of discovered) {
            if (!channels.some((c) => c.name === d.name)) channels.push({ id: null, name: d.name, handle: d.handle, meta: d.meta, active: false });
          }
        }
        if (wantSwitch) {
          const esc = wantSwitch.replace(/^@/, "").replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
          const picked = await ytClickDeep(status.tab_id, ["ytd-account-item-renderer", "tp-yt-paper-icon-item"], esc, { preferTrustedTap: true });
          if (picked.clicked) {
            await YT_W(1200);
            await waitForTabComplete(status.tab_id, 15000).catch(() => {});
            const after = await ytStatus({ openBrowser: true, confirmChannel: args.confirm !== false });
            ytInvalidateCatalog();
            return {
              success: Boolean(after && after.channel_connected),
              switched: true,
              active_channel_id: after.channel_id,
              active_channel_name: after.channel_name,
              handle: after.handle || null,
              channel_confirmed: Boolean(after.channel_confirmed),
              channels
            };
          }
        }
        await ytClickDeep(status.tab_id, ['body']).catch(() => {});
      }
    }
  }

  const cfg = await ytGetSafetyConfig();
  channels = channels.filter((c) => !ytIsChannelBlocked(cfg, c.id || c.channel_id || "", c.name || "", c.handle || ""));
  await setStorage({ yt_channels: channels });
  return { success: true, active_channel_id: status.channel_id, active_channel_name: status.channel_name, channels };
}

async function ytCapture(tabId, name) {
  const path = `~/yt-proof/${name}.jpg`;
  const setHudHidden = async (hide) => {
    await ytExec(tabId, (h) => {
      for (const id of ["ag-yt-deep-lock-pill", "ag-yt-deep-lock-frame", "ag-yt-deep-lock-blocker"]) {
        const el = document.getElementById(id);
        if (el) el.style.visibility = h ? "hidden" : "visible";
      }
    }, [hide]).catch(() => {});
  };

  await setHudHidden(true);
  try {
    const ok = await ensureDebuggerAttached(tabId);
    if (ok) {
      try {
        const shot = await chrome.debugger.sendCommand({ tabId }, "Page.captureScreenshot", { format: "jpeg", quality: 78 });
        if (shot && shot.data) {
          const r = await chrome.antigem.writeFile({ path, data: shot.data, encoding: "base64" });
          return (r && r.path) || path;
        }
      } catch (_) {} finally {
        await releaseDebugger(tabId);
      }
    }
    if (chrome.tabs && typeof chrome.tabs.captureVisibleTab === "function") {
      try {
        const tabInfo = await chrome.tabs.get(tabId).catch(() => null);
        await chrome.tabs.update(tabId, { active: true }).catch(() => {});
        const dataUrl = await chrome.tabs.captureVisibleTab((tabInfo && tabInfo.windowId) ?? null, { format: "jpeg", quality: 78 });
        const b64 = String(dataUrl || "").split(",")[1];
        if (b64) {
          const r = await chrome.antigem.writeFile({ path, data: b64, encoding: "base64" });
          return (r && r.path) || path;
        }
      } catch (_) {}
    }
    return null;
  } finally {
    await setHudHidden(false);
  }
}

async function ytProof(status, title, videoUrl, opts = {}) {
  const stamp = new Date().toISOString().replace(/[:.]/g, "-").slice(0, 19);
  const st = await getStorage(["yt_default_channel"]);
  const ch = st.yt_default_channel;
  const isShort = Boolean(opts.isShort || /\/shorts\//i.test(String(videoUrl || "")));
  const targetVideoId = opts.videoId || extractYouTubeVideoId(videoUrl) || "";
  const primarySeg = isShort ? "short" : "upload";
  const fallbackSeg = isShort ? "upload" : "short";
  const makeUrl = (seg) => (ch && ch.channel_id ? `${YT_ORIGIN}/channel/${ch.channel_id}/videos/${seg}` : `${YT_ORIGIN}`);

  const tab = await ytEnsureTab(makeUrl(primarySeg), { navigate: false });
  await ytLock(tab.id, true);
  try {
    const checkTabForRow = async (seg) => {
      const targetUrl = makeUrl(seg);
      const curUrl = await ytExec(tab.id, () => location.href).catch(() => "");
      if (!curUrl.includes(`/videos/${seg}`)) {
        await ytNavigate(tab.id, targetUrl);
        await YT_W(450);
      } else {
        await YT_W(250);
      }
      const needle = String(title || "").trim().slice(0, 35);
      return await ytWaitFor(tab.id, (n, vid) => {
        const bodyTxt = (document.body ? document.body.innerText : "") || "";
        const walkAll = (sel, root = document, acc = []) => {
          try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
          const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
          let node = tw.currentNode;
          while (node) { if (node.shadowRoot) walkAll(sel, node.shadowRoot, acc); node = tw.nextNode(); }
          return acc;
        };
        const rows = walkAll("ytcp-video-row");
        if (!rows.length) {
          if (/No content available|No Shorts yet|No videos/i.test(bodyTxt)) return { ok: true, empty: true };
          return null;
        }
        let hit = null;
        if (vid) {
          hit = rows.find((r) => walkAll(`a[href*="/video/${vid}"]`, r).length > 0);
        }
        if (!hit && n) {
          hit = rows.find((r) => (r.innerText || "").includes(n));
        }
        if (!hit) hit = rows[0];
        if (!hit) return null;
        hit.scrollIntoView({ block: "center" });
        return { ok: true, empty: false, matched_exact: Boolean(vid || n), snippet: (hit.innerText || "").replace(/\s+/g, " ").slice(0, 180) };
      }, [needle, targetVideoId], 9000, 350);
    };

    let found = await checkTabForRow(primarySeg);
    let activeTab = primarySeg;
    if ((!found || found.empty) && ch && ch.channel_id) {
      const second = await checkTabForRow(fallbackSeg);
      if (second && !second.empty) {
        found = second;
        activeTab = fallbackSeg;
      }
    }
    await YT_W(200);
    const shot = await ytCapture(tab.id, `yt_${status}_${stamp}`);
    const confirmed = Boolean(found && !found.empty);
    return {
      ok: confirmed,
      confirmed_in_studio: confirmed,
      studio_tab: activeTab === "short" ? "shorts" : "videos",
      where: videoUrl || makeUrl(activeTab),
      snippet: found && found.snippet,
      screenshot: shot
    };
  } finally {
    await ytLock(tab.id, false);
  }
}

async function ytPublishWithProof(args) {
  const r = await ytPublish(args);
  if (r && r.__proof && r.success && !r.dry_run) {
    delete r.__proof;
    r.proof = await ytProof(r.status, r.title, r.video_url, {
      isShort: Boolean(r.is_short || args._is_short),
      videoId: r.video_id || ""
    }).catch((e) => ({ ok: false, error: e.message }));
    if (r.proof && r.proof.screenshot) r.show_user = `![YouTube Proof](${r.proof.screenshot})`;
  } else if (r) {
    delete r.__proof;
  }
  return r;
}

function ytPlanTimes(n, timing = {}) {
  const mkErr = (msg, userMsg) => {
    const err = new Error(msg);
    err.code = "INVALID_BATCH_TIMING";
    err.needsUserInput = true;
    err.userMessage = userMsg;
    return err;
  };
  const mode = String(timing.mode || "").toLowerCase();
  if (mode === "now" || mode === "private" || mode === "unlisted" || mode === "draft") return Array(n).fill(null);
  if (mode === "exact") {
    const t = (timing.times || []).map((x) => Date.parse(x));
    if (t.length !== n || t.some((x) => !Number.isFinite(x))) {
      throw mkErr(`timing.times needs ${n} valid ISO date/times.`, `Please provide ${n} valid future publish dates/times (one for each video in the batch).`);
    }
    return t;
  }
  if (mode === "gap") {
    const gap = +timing.gap_minutes;
    if (!(gap > 0)) throw mkErr("timing.gap_minutes must be > 0.", "Please specify how many minutes/hours gap you want between scheduled uploads (must be > 0).");
    const start = timing.start_time_iso ? Date.parse(timing.start_time_iso) : Date.now() + 30 * 60000;
    if (!Number.isFinite(start)) throw mkErr("timing.start_time_iso is not a valid date/time.", "That batch start date/time is invalid. Please provide a valid future date & time.");
    return Array.from({ length: n }, (_, i) => start + i * gap * 60000);
  }
  throw mkErr(
    'timing.mode is required: "now", "exact", "gap", "private", "unlisted" or "draft".',
    'How should I publish this batch? Choose: "private", "unlisted", "draft", "now" (public), "exact" dates/times, or "gap" spacing.'
  );
}

async function ytRunBatch(items, timing, onProgress) {
  if (!Array.isArray(items) || !items.length) {
    const err = new Error("items[] is empty.");
    err.code = "BATCH_ITEMS_REQUIRED";
    err.needsUserInput = true;
    err.userMessage = "Please share at least one video to upload in this batch.";
    throw err;
  }
  const times = ytPlanTimes(items.length, timing);
  const mode = String((timing && timing.mode) || "").toLowerCase();
  const batchDefaults = mode === "private"
    ? { visibility: "PRIVATE" }
    : mode === "unlisted"
      ? { visibility: "UNLISTED" }
      : mode === "draft"
        ? { save_draft: true, visibility: "PRIVATE" }
        : {};
  if (items.every((it) => it && it.dry_run)) {
    const dryResults = [];
    for (let i = 0; i < items.length; i++) {
      const it = { ...batchDefaults, ...items[i] };
      const when = times[i];
      try {
        const dr = await ytDryRunPublish({ ...it, schedule_ms: when || undefined });
        dryResults.push({ index: i + 1, ok: true, ...dr });
      } catch (e) {
        dryResults.push({ index: i + 1, ok: false, title: it.title, error: e.message });
      }
    }
    dryResults.proofs = [];
    return dryResults;
  }

  const results = [];
  const tab = await ytEnsureTab(YT_ORIGIN, { navigate: false });
  await ytDeepLockAcquire(tab.id, {
    reason: `Batch YouTube Upload (${items.length} videos)`,
    stage: `Batch 1/${items.length}`,
    uploadActive: true
  });
  const hb = setInterval(() => {
    chrome.antigem && chrome.antigem.automation && chrome.antigem.automation({ tabId: tab.id, busy: true }).catch(() => {});
  }, 12000);
  ytBatchDepth++;
  try {
    for (let i = 0; i < items.length; i++) {
      const it = { ...batchDefaults, ...items[i] };
      const when = times[i];
      await ytDeepLockUpdateStage(tab.id, `Batch ${i + 1}/${items.length}: ${String(it.title || "").slice(0, 22)}`, { uploadActive: true });
      let r = null, lastErr = null, lastCode = null, lastUserMsg = null, lastAskUser = null, needsUserInput = false, submitted = false;
      for (let attempt = 1; attempt <= 2 && !(r && r.success) && !submitted; attempt++) {
        try {
          r = await ytPublish({ ...it, schedule_ms: when || undefined, no_proof: true });
          if (r && r.__proof) delete r.__proof;
          if (r && r.action_required) {
            lastCode = r.action_required;
            lastErr = r.message || r.action_required;
            lastUserMsg = r.user_message || r.message || null;
            lastAskUser = r.ask_user || null;
            needsUserInput = Boolean(r.needs_user_input);
            break;
          }
        } catch (e) {
          lastErr = e.message;
          lastCode = e.code || null;
          lastUserMsg = e.userMessage || null;
          lastAskUser = e.askUser || null;
          needsUserInput = Boolean(e.needsUserInput);
          r = null;
          submitted = !!e.submitted;
          if (!submitted && !needsUserInput && e.code !== "USER_PAUSED_LOCK" && e.code !== "LOGIN_REQUIRED" && e.code !== "CHANNEL_DRIFT") {
            await YT_HUMAN_PAUSE(900 * attempt, 1400 * attempt);
          } else {
            break;
          }
        }
      }
      results.push(r && r.success
        ? { index: i + 1, ok: true, status: r.status, is_short: r.is_short, upload_state: r.upload_state, processing_state: r.processing_state, checks_state: r.checks_state, job_id: r.job_id, channel_id: r.channel_id, title: r.title, video_id: r.video_id, video_url: r.video_url, scheduled_for: r.scheduled_for, ms: r.ms }
        : {
            index: i + 1,
            ok: false,
            title: it.title,
            action_required: lastCode || (r && r.action_required) || undefined,
            needs_user_input: needsUserInput || undefined,
            user_message: lastUserMsg || undefined,
            ask_user: lastAskUser || undefined,
            error: lastErr || "unknown error",
            may_have_posted: submitted || undefined
          });
      if (onProgress) await onProgress(results, items.length);
      if (needsUserInput || ["CHANNEL_CONFIRMATION_REQUIRED", "LOGIN_REQUIRED", "USER_PAUSED_LOCK", "USER_UNLOCKED_LOCK", "CHANNEL_DRIFT", "CHANNEL_BLOCKED_BY_USER", "PHONE_VERIFICATION_REQUIRED", "DAILY_QUOTA_REACHED", "YOUTUBE_DAILY_LIMIT_REACHED"].includes(lastCode || (r && r.action_required))) {
        break;
      }
      if (!when && i < items.length - 1) await YT_HUMAN_PAUSE(1100, 1600);
    }
  } finally {
    ytBatchDepth--;
    clearInterval(hb);
    await ytDeepLockRelease(tab.id, { forceUnlock: false });
  }

  const lastOk = [...results].reverse().find((r) => r.ok);
  const proofs = [];
  if (lastOk) {
    proofs.push({
      status: lastOk.status,
      ...(await ytProof(lastOk.status, lastOk.title, lastOk.video_url, {
        isShort: Boolean(lastOk.is_short),
        videoId: lastOk.video_id || ""
      }).catch((e) => ({ ok: false, error: e.message })))
    });
  }
  results.proofs = proofs;
  return results;
}

// ===========================================================================
// Social Media Manager Tools: Processing Check, Analytics, Comments, Community
// ===========================================================================

async function ytCheckProcessingStatus(args = {}) {
  const statusCheck = await ytRequireReadySession({ openBrowser: true });
  const channelId = statusCheck.channel_id;
  const videoId = extractYouTubeVideoId(args.video_id || args.video_url || "");

  if (videoId) {
    const editUrl = `${YT_ORIGIN}/video/${videoId}/edit`;
    const tab = await ytEnsureTab(editUrl, { navigate: false });
    await ytNavigate(tab.id, editUrl);
    const info = await ytWaitFor(tab.id, () => {
      const walk = (sel, root = document) => {
        try { const d = root.querySelector(sel); if (d) return d; } catch (_) {}
        const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
        let n = tw.currentNode;
        while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
        return null;
      };
      const titleBox = walk("#title-textarea #textbox");
      const visEl = walk("ytcp-video-metadata-visibility #visibility-button, #visibility-button");
      const checksEl = walk("ytcp-video-restrictions, .restrictions-text, ytcp-uploads-checks");
      const progEl = walk("ytcp-video-upload-progress, ytcp-video-processing-status, .video-processing-badge");
      if (!titleBox && !visEl) return null;
      const bodyTxt = (document.body ? document.body.innerText : "").slice(0, 2500);
      const sdDone = /\bSD\b.*(?:complete|ready)/i.test(bodyTxt) || (!/Processing SD|Processing will begin/i.test(bodyTxt) && Boolean(titleBox));
      const hdDone = /\bHD\b.*(?:complete|ready)/i.test(bodyTxt);
      const processingHd = /Processing HD|Processing 4K/i.test(bodyTxt);
      const processingSd = /Processing SD|Processing will begin|Processing\.\.\./i.test(bodyTxt);
      const checksRunning = /Checking|Checks running/i.test(bodyTxt);
      const restrictionsText = checksEl ? (checksEl.innerText || "").replace(/\s+/g, " ").trim() : "";
      return {
        ok: true,
        title: titleBox ? (titleBox.innerText || "").trim() : "",
        visibility: visEl ? (visEl.innerText || "").replace(/\s+/g, " ").trim() : "unknown",
        restrictions: restrictionsText || "None",
        progress_text: progEl ? (progEl.innerText || "").replace(/\s+/g, " ").trim() : "",
        processing_sd: processingSd,
        processing_hd: processingHd,
        sd_ready: sdDone && !processingSd,
        hd_ready: hdDone && !processingHd,
        checks_running: checksRunning
      };
    }, [], 10000, 350);

    return {
      success: true,
      channel_id: channelId,
      video_id: videoId,
      edit_url: editUrl,
      ...(info || { ok: false, error: "Could not read video edit state." })
    };
  }

  const catalog = await ytListVideos({ type: args.type || "all", refresh: true, max: 15, include_schedule_slots: false });
  const processing = (catalog.videos || []).filter((v) => v.is_processing || /processing|checking/i.test(v.restrictions || ""));
  return {
    success: true,
    channel_id: channelId,
    processing_count: processing.length,
    processing_videos: processing,
    recent_videos: (catalog.videos || []).slice(0, 8)
  };
}

async function ytGetAnalytics(args = {}) {
  const statusCheck = await ytRequireReadySession({ openBrowser: true });
  const channelId = statusCheck.channel_id;
  const videoId = extractYouTubeVideoId(args.video_id || args.video_url || "");
  const periodMap = { "7d": "7_days", "28d": "28_days", "90d": "90_days", "365d": "365_days", lifetime: "lifetime" };
  const period = periodMap[String(args.period || "28d").toLowerCase()] || "28_days";
  const targetUrl = videoId
    ? `${YT_ORIGIN}/video/${videoId}/analytics/tab-overview/period-${period}`
    : `${YT_ORIGIN}/channel/${channelId}/analytics/tab-overview/period-${period}`;

  const tab = await ytEnsureTab(targetUrl, { navigate: false });
  await ytNavigate(tab.id, targetUrl);
  const data = await ytWaitFor(tab.id, () => {
    const walkAll = (sel, root = document, acc = []) => {
      try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) walkAll(sel, n.shadowRoot, acc); n = tw.nextNode(); }
      return acc;
    };
    const metricTabs = walkAll("yta-key-metric-block, yta-overview-app yta-key-metric-card, #metric-card, .metric-row");
    const cards = metricTabs
      .map((el) => (el.innerText || "").split("\n").map((s) => s.trim()).filter(Boolean))
      .filter((lines) => lines.length >= 2)
      .slice(0, 8)
      .map((lines) => ({ metric: lines[0], value: lines[1], delta: lines.slice(2).join(" · ") || null }));

    const topRows = walkAll("yta-table-card tr, yta-entity-row, #video-list ytcp-video-row")
      .map((r) => (r.innerText || "").replace(/\s+/g, " ").trim())
      .filter((t) => t.length > 6 && t.length < 240)
      .slice(0, 10);

    const bodyTxt = (document.body ? document.body.innerText : "") || "";
    const rtMatch = bodyTxt.match(/(\d[\d,.]*[KMB]?)\s+Views\s*[·•]\s*Last\s*48\s*hours/i);
    if (!cards.length && !/Analytics|Views|Watch time/i.test(bodyTxt)) return null;
    return {
      ok: true,
      url: location.href,
      key_metrics: cards,
      realtime_48h_views: rtMatch ? rtMatch[1] : null,
      top_rows: topRows,
      summary_excerpt: bodyTxt.replace(/\s+/g, " ").slice(0, 900)
    };
  }, [], 12000, 450);

  return {
    success: Boolean(data && data.ok),
    channel_id: channelId,
    channel_name: statusCheck.channel_name,
    video_id: videoId || undefined,
    period: args.period || "28d",
    ...(data || { error: "Analytics dashboard did not load cleanly." })
  };
}

async function ytManageComments(args = {}) {
  const action = String(args.action || "list").toLowerCase();
  const statusCheck = await ytRequireReadySession({ openBrowser: true });
  const channelId = statusCheck.channel_id;
  const filter = String(args.filter || "published").toLowerCase();
  const commentsUrl = `${YT_ORIGIN}/channel/${channelId}/comments/${filter === "held" ? "held_for_review" : "inbox"}`;

  const tab = await ytEnsureTab(commentsUrl, { navigate: false });
  const curUrl = await ytExec(tab.id, () => location.href).catch(() => "");
  if (!curUrl.includes(`/channel/${channelId}/comments`)) {
    await ytNavigate(tab.id, commentsUrl);
  }

  const listState = await ytWaitFor(tab.id, () => {
    const walkAll = (sel, root = document, acc = []) => {
      try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) walkAll(sel, n.shadowRoot, acc); n = tw.nextNode(); }
      return acc;
    };
    const bodyTxt = (document.body ? document.body.innerText : "") || "";
    const threads = walkAll("ytcp-comment-thread, ytcp-comment");
    if (!threads.length) {
      if (/No comments|Nothing to review|No matching comments/i.test(bodyTxt)) return { ok: true, comments: [] };
      return null;
    }
    const seen = new Set();
    const out = [];
    for (const th of threads) {
      const authorEl = walkAll("#author-text, .author-text, a[href*='channel/']", th)[0];
      const textEl = walkAll("#content-text, .comment-text, ytcp-comment-expander", th)[0];
      const videoEl = walkAll("#video-title, .video-title, a[href*='/video/']", th)[0];
      const author = authorEl ? (authorEl.innerText || "").trim() : "";
      const text = textEl ? (textEl.innerText || "").trim() : "";
      const key = `${author}::${text.slice(0, 60)}`;
      if (!text || seen.has(key)) continue;
      seen.add(key);
      out.push({
        index: out.length + 1,
        author: author || "Viewer",
        text,
        video_title: videoEl ? (videoEl.innerText || "").trim() : null
      });
      if (out.length >= 25) break;
    }
    return { ok: true, comments: out };
  }, [], 11000, 400);

  const comments = (listState && listState.comments) || [];
  if (action === "list") {
    return {
      success: true,
      channel_id: channelId,
      filter,
      count: comments.length,
      comments
    };
  }

  const idx = Math.max(1, Number(args.comment_index || 1)) - 1;
  const targetMatch = String(args.match_text || "").trim().toLowerCase();
  const targetIdx = targetMatch
    ? Math.max(0, comments.findIndex((c) => c.text.toLowerCase().includes(targetMatch) || c.author.toLowerCase().includes(targetMatch)))
    : Math.min(idx, Math.max(0, comments.length - 1));

  if (!comments.length || targetIdx < 0 || !comments[targetIdx]) {
    const err = new Error("Target comment not found in Studio Comments Inbox.");
    err.code = "COMMENT_NOT_FOUND";
    err.needsUserInput = true;
    err.userMessage = "I couldn't find a matching comment in your Studio Comments Inbox. Tell me the viewer's name or comment text you want to act on.";
    throw err;
  }
  if (action === "reply" && !String(args.reply_text || args.text || "").trim()) {
    const err = new Error("reply_text is required to reply to a comment.");
    err.code = "COMMENT_REPLY_REQUIRED";
    err.needsUserInput = true;
    err.userMessage = "What reply message should I post to that comment?";
    throw err;
  }

  const actRes = await ytExec(tab.id, async (tIdx, act, replyTxt) => {
    const walkAll = (sel, root = document, acc = []) => {
      try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
      const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
      let n = tw.currentNode;
      while (n) { if (n.shadowRoot) walkAll(sel, n.shadowRoot, acc); n = tw.nextNode(); }
      return acc;
    };
    const threads = walkAll("ytcp-comment-thread");
    const th = threads[tIdx] || threads[0];
    if (!th) return { ok: false, error: "thread_not_found" };
    th.scrollIntoView({ block: "center" });

    if (act === "heart") {
      const btn = walkAll('#creator-heart-button, [aria-label*="Heart" i]', th)[0];
      if (!btn) return { ok: false, error: "heart_button_not_found" };
      btn.click();
      return { ok: true, action: "heart" };
    }
    if (act === "reply") {
      if (!replyTxt) return { ok: false, error: "reply_text is required" };
      const repBtn = walkAll('#reply-button, ytcp-button[aria-label*="Reply" i], [aria-label="Reply"]', th)[0];
      if (!repBtn) return { ok: false, error: "reply_button_not_found" };
      repBtn.click();
      await new Promise((r) => setTimeout(r, 400));
      const box = walkAll('textarea, #textarea, [contenteditable="true"]', th)[0] || walkAll('ytcp-comment-reply-dialog textarea, ytcp-comment-reply-dialog [contenteditable="true"]')[0];
      if (!box) return { ok: false, error: "reply_textbox_not_found" };
      box.focus();
      if (box.tagName === "TEXTAREA" || box.tagName === "INPUT") {
        box.value = replyTxt;
        box.dispatchEvent(new Event("input", { bubbles: true, composed: true }));
      } else {
        document.execCommand("insertText", false, replyTxt);
        box.dispatchEvent(new InputEvent("input", { bubbles: true, composed: true, data: replyTxt }));
      }
      await new Promise((r) => setTimeout(r, 250));
      const sendBtn = walkAll('#submit-button, ytcp-button[aria-label*="Reply" i]', th).find((b) => !b.disabled && b.getAttribute("aria-disabled") !== "true");
      if (!sendBtn) return { ok: false, error: "reply_submit_button_not_found" };
      sendBtn.click();
      return { ok: true, action: "reply", reply_text: replyTxt };
    }
    if (act === "pin" || act === "remove") {
      const menuBtn = walkAll('#action-menu-button, ytcp-icon-button[aria-label*="More actions" i]', th)[0];
      if (!menuBtn) return { ok: false, error: "action_menu_not_found" };
      menuBtn.click();
      await new Promise((r) => setTimeout(r, 350));
      const rx = act === "pin" ? /^Pin$/i : /^Remove$/i;
      const item = walkAll("tp-yt-paper-item, ytcp-text-menu tp-yt-paper-item").find((el) => rx.test((el.innerText || "").trim()));
      if (!item) return { ok: false, error: `${act}_menu_item_not_found` };
      item.click();
      await new Promise((r) => setTimeout(r, 400));
      const confirmBtn = walkAll('#confirm-button, tp-yt-paper-dialog:not([aria-hidden="true"]) ytcp-button').find((b) => /Pin|Remove/i.test((b.innerText || "").trim()));
      if (confirmBtn) confirmBtn.click();
      return { ok: true, action: act };
    }
    return { ok: false, error: `Unsupported action: ${act}` };
  }, [targetIdx, action, String(args.reply_text || args.text || "").trim()]);

  return {
    success: Boolean(actRes && actRes.ok),
    channel_id: channelId,
    comment: comments[targetIdx],
    ...(actRes || {})
  };
}

async function ytPublishCommunityPost(args = {}, preparedDraft = null) {
  const statusCheck = await ytRequireReadySession({ openBrowser: true });
  const channelId = statusCheck.channel_id;
  const text = String((preparedDraft && preparedDraft.copy_paste_post) || args.text || args.post_text || "").trim();
  if (!text) {
    const err = new Error("Post text is required to publish a Community Post.");
    err.code = "POST_TEXT_REQUIRED";
    err.needsUserInput = true;
    err.userMessage = "What text or question would you like me to post to your YouTube Community tab?";
    throw err;
  }

  const postsUrl = `${YT_ORIGIN}/channel/${channelId}/videos/posts`;
  const tab = await ytEnsureTab(postsUrl, { navigate: false });
  return await ytSession(tab.id, async (dbg) => {
    await ytNavigate(tab.id, postsUrl);
    await YT_HUMAN_PAUSE(600, 900);
    // Click Create -> Create post, or inline New Post composer on Posts tab
    const opened = await ytClickDeep(tab.id, ['ytcp-button[aria-label*="Create post" i]', '#create-post-button', 'ytcp-button'], "New post|Create post", { blurFirst: true, preferTrustedTap: true });
    if (!opened.clicked) {
      const cr = await ytClickDeep(tab.id, ['#create-icon', 'ytcp-button#create-icon', 'button[aria-label*="Create" i]'], null, { blurFirst: true, preferTrustedTap: true });
      if (cr.clicked) {
        await YT_HUMAN_PAUSE(420, 660);
        await ytClickDeep(tab.id, ['tp-yt-paper-item', 'ytcp-text-menu tp-yt-paper-item'], "Create post", { preferTrustedTap: true });
      }
    }
    await YT_HUMAN_PAUSE(650, 950);

    const wrote = await ytWriteTextbox(tab.id, [
      'ytcp-post-creation-dialog [contenteditable="true"]',
      'ytd-backstage-post-dialog-renderer #contenteditable-root',
      '#contenteditable-root[contenteditable="true"]',
      'textarea[placeholder*="post" i]',
      '[role="textbox"][contenteditable="true"]'
    ], text, dbg, { maxLen: 5000, label: "community_post" });

    if (args.image_path) {
      const imgFile = await resolveLocalFile(args.image_path, false);
      await ytClickDeep(tab.id, ['ytcp-button[aria-label*="Image" i]', 'button[aria-label*="Image" i]'], "Image", { preferTrustedTap: true }).catch(() => {});
      await YT_HUMAN_PAUSE(450, 720);
      await ytCdpSetFileInput(tab.id, imgFile.path, { acceptHint: "image" }).catch(() => {});
      await YT_HUMAN_PAUSE(700, 1050);
    }

    if (args.dry_run) {
      const shot = await ytCapture(tab.id, `yt_post_dryrun_${Date.now().toString(36)}`);
      return { success: true, dry_run: true, channel_id: channelId, wrote, screenshot: shot, show_user: shot ? `![Community Post Dry Run](${shot})` : undefined };
    }

    const postClick = await ytClickDeep(tab.id, ['#post-button', 'ytcp-button#submit-button', 'ytcp-button'], "^(Post|Publish|Schedule)$", { blurFirst: true, preferTrustedTap: true });
    if (!postClick.clicked) throw new Error("Could not find Post/Publish button in YouTube Community Post composer.");
    await YT_HUMAN_PAUSE(900, 1300);
    const shot = await ytCapture(tab.id, `yt_post_${Date.now().toString(36)}`);
    return {
      success: true,
      published: true,
      channel_id: channelId,
      post_text: text,
      screenshot: shot,
      ...(shot ? { show_user: `![Community Post Proof](${shot})` } : {})
    };
  }, { reason: "Publish Community Post", stage: "Creating Post", channelId });
}

// ===========================================================================
// Channel Creation, Customization, Channel Settings SEO & Playlists
// ===========================================================================

async function ytSetupChannel(args = {}) {
  const action = String(args.action || "inspect").toLowerCase();

  if (action === "create_channel") {
    const channelName = String(args.channel_name || args.name || "").trim();
    const handle = String(args.handle || "").trim().replace(/^@+/, "");
    if (!channelName && !args.dry_run) {
      const err = new Error("channel_name is required to create a new YouTube channel.");
      err.code = "CHANNEL_NAME_REQUIRED";
      err.needsUserInput = true;
      err.userMessage = "What channel name (and optional @handle) should I use to create your new YouTube channel?";
      throw err;
    }
    const targetUrl = `${YT_WATCH_ORIGIN}/channel_switcher`;
    const tab = await ytEnsureTab(targetUrl, { navigate: false });
    return await ytSession(tab.id, async (dbg) => {
      await ytNavigate(tab.id, targetUrl);
      await YT_HUMAN_PAUSE(900, 1400);

      const pageState = await ytExec(tab.id, () => {
        const bodyTxt = (document.body ? document.body.innerText : "") || "";
        const walkAll = (sel, root = document, acc = []) => {
          try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
          const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
          let n = tw.currentNode;
          while (n) { if (n.shadowRoot) walkAll(sel, n.shadowRoot, acc); n = tw.nextNode(); }
          return acc;
        };
        const channels = walkAll("ytd-channel-switcher-page-renderer ytd-account-item-renderer, ytd-account-item-renderer")
          .map((el) => (el.innerText || "").split("\n").map((s) => s.trim()).filter(Boolean))
          .filter((lines) => lines.length > 0 && !/Create a channel/i.test(lines[0]))
          .map((lines) => ({ name: lines[0], handle: lines.find((l) => l.startsWith("@")) || null }));
        const hasCreate = Boolean(walkAll("a, button, ytd-button-renderer, tp-yt-paper-button")
          .find((b) => /Create a channel|Create channel/i.test(b.innerText || b.getAttribute("aria-label") || "")));
        const needsLogin = /accounts\.google\.com|ServiceLogin/i.test(location.href) || /Sign in/i.test(bodyTxt.slice(0, 400));
        return { url: location.href, needs_login: needsLogin, existing_channels: channels, has_create_button: hasCreate };
      }).catch(() => ({ url: targetUrl, existing_channels: [], has_create_button: false }));

      if (pageState.needs_login) {
        return {
          success: false,
          needs_user_input: true,
          stop_loop: true,
          action_required: "LOGIN_REQUIRED",
          user_message: "Please sign in to your Google account in the open AntiGem browser tab first, then let me know to create the channel.",
          message: "Sign in to your Google account in the browser first, then retry yt_setup_channel.",
          agent_instruction: "Ask the user to sign into Google in the open browser tab and tell you when ready."
        };
      }
      if (!args.confirm_create && !args.dry_run) {
        return {
          success: false,
          needs_user_input: true,
          ask_user: [{
            id: "confirm_channel_create",
            question: `Create a new YouTube channel named "${channelName}"${handle ? ` (@${handle})` : ""}?`,
            options: [`Yes, create "${channelName}"`, "Cancel"]
          }],
          page_state: pageState,
          agent_instruction: "Ask user confirmation once before creating a new channel, then re-call yt_setup_channel with confirm_create: true."
        };
      }

      if (pageState.has_create_button) {
        await ytClickDeep(tab.id, ['ytd-button-renderer', 'a', 'button', 'tp-yt-paper-button'], "Create a channel|Create channel", { blurFirst: true, preferTrustedTap: true });
        await YT_HUMAN_PAUSE(900, 1400);
      } else {
        await ytNavigate(tab.id, `${YT_WATCH_ORIGIN}/create_channel`);
        await YT_HUMAN_PAUSE(900, 1400);
      }

      if (channelName) {
        await ytWriteTextbox(tab.id, [
          'input[aria-label*="channel name" i]',
          'input[placeholder*="channel name" i]',
          'ytd-channel-creation-dialog-renderer input[type="text"]',
          '#channel-title input',
          'input[name="PlusPageName"]',
          'input[type="text"]'
        ], channelName, dbg, { maxLen: 100, label: "channel_name" }).catch(() => {});
        await YT_HUMAN_PAUSE(350, 550);
      }
      if (handle) {
        await ytWriteTextbox(tab.id, [
          'input[aria-label*="handle" i]',
          'input[placeholder*="@" i]',
          '#handle-input input'
        ], handle, dbg, { maxLen: 30, label: "handle" }).catch(() => {});
        await YT_HUMAN_PAUSE(350, 550);
      }

      // Check Brand Account understanding checkbox if shown
      await ytExec(tab.id, () => {
        for (const cb of document.querySelectorAll('input[type="checkbox"], tp-yt-paper-checkbox, [role="checkbox"]')) {
          const checked = cb.checked || cb.hasAttribute("checked") || cb.getAttribute("aria-checked") === "true";
          if (!checked) { try { cb.click(); } catch (_) {} }
        }
      }).catch(() => {});
      await YT_HUMAN_PAUSE(300, 500);

      if (args.dry_run) {
        const shot = await ytCapture(tab.id, `yt_channel_create_dryrun_${Date.now().toString(36)}`);
        return { success: true, dry_run: true, proposed_name: channelName, proposed_handle: handle || null, page_state: pageState, screenshot: shot, ...(shot ? { show_user: `![Channel Create Dry Run](${shot})` } : {}) };
      }

      const createdClick = await ytClickDeep(tab.id, [
        '#create-channel-button',
        'ytd-channel-creation-dialog-renderer ytd-button-renderer',
        'button[type="submit"]',
        'button',
        'input[type="submit"]'
      ], "^(Create|Create channel)$", { blurFirst: true, preferTrustedTap: true });

      await YT_W(2800);
      await waitForTabComplete(tab.id, 15000).catch(() => {});
      const shot = await ytCapture(tab.id, `yt_channel_created_${Date.now().toString(36)}`);
      const postStatus = await ytStatus({ openBrowser: true, confirmChannel: true }).catch(() => null);
      return {
        success: Boolean(createdClick && createdClick.clicked),
        created_click: createdClick,
        channel_status: postStatus,
        screenshot: shot,
        ...(shot ? { show_user: `![YouTube Channel Created](${shot})` } : {})
      };
    }, { reason: "Create YouTube Channel", stage: "Channel Creation" });
  }

  // inspect / configure_customization / configure_settings all run inside authenticated YouTube Studio
  const statusCheck = await ytRequireReadySession({ openBrowser: true });
  const channelId = statusCheck.channel_id;
  const profileUrl = `${YT_ORIGIN}/channel/${channelId}/editing/profile`;

  const tab = await ytEnsureTab(profileUrl, { navigate: false });
  return await ytSession(tab.id, async (dbg) => {
    const readCustomization = async () => {
      const cur = await ytExec(tab.id, () => location.href).catch(() => "");
      if (!cur.includes("/editing/")) {
        await ytNavigate(tab.id, profileUrl);
      }
      await YT_HUMAN_PAUSE(800, 1200);
      return await ytWaitFor(tab.id, () => {
        const walk = (sel, root = document) => {
          try { for (const d of root.querySelectorAll(sel)) { if (d.getBoundingClientRect().width > 10) return d; } } catch (_) {}
          const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
          let n = tw.currentNode;
          while (n) { if (n.shadowRoot) { const r = walk(sel, n.shadowRoot); if (r) return r; } n = tw.nextNode(); }
          return null;
        };
        const walkAll = (sel, root = document, acc = []) => {
          try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
          const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
          let n = tw.currentNode;
          while (n) { if (n.shadowRoot) walkAll(sel, n.shadowRoot, acc); n = tw.nextNode(); }
          return acc;
        };
        const nameInp = walk('#name-input input, ytcp-channel-editing-profile input[aria-label*="Name" i], input[aria-label*="Channel name" i]');
        const handleInp = walk('#handle-input input, input[aria-label*="Handle" i]');
        const descEl = walk('#description-textarea #textbox, [aria-label*="Tell viewers about your channel" i], [aria-label*="Description" i]');
        const emailInp = walk('#email-input input, input[type="email"]');
        if (!nameInp && !handleInp && !descEl) return null;
        const imgs = walkAll('ytcp-channel-editing-profile img[src], ytcp-image-upload-section img[src]')
          .map((i) => ({ src: i.src || "", w: i.naturalWidth || 0, label: (i.closest && i.closest("ytcp-image-upload-section, section, div")?.innerText || "").slice(0, 60) }));
        const linkRows = walkAll('ytcp-channel-editing-profile ytcp-profile-link-row, .link-row');
        return {
          ok: true,
          channel_name: nameInp ? (nameInp.value || "").trim() : null,
          handle: handleInp ? (handleInp.value || "").trim() : null,
          description: descEl ? (descEl.value || descEl.innerText || descEl.textContent || "").trim() : null,
          contact_email: emailInp ? (emailInp.value || "").trim() : null,
          has_banner: imgs.some((x) => /banner/i.test(x.label) && x.w > 0),
          has_avatar: imgs.some((x) => /picture|avatar|photo/i.test(x.label) && x.w > 0),
          has_watermark: imgs.some((x) => /watermark/i.test(x.label) && x.w > 0),
          links_count: linkRows.length
        };
      }, [], 9000, 350);
    };

    const uploadProfileBrandingAsset = async (filePath, sectionPattern, fieldLabel) => {
      const f = await resolveLocalFile(filePath, false);
      const clicked = await ytExec(tab.id, (secReSrc) => {
        const re = new RegExp(secReSrc, "i");
        const walkAll = (sel, root = document, acc = []) => {
          try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
          const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
          let n = tw.currentNode;
          while (n) { if (n.shadowRoot) walkAll(sel, n.shadowRoot, acc); n = tw.nextNode(); }
          return acc;
        };
        const blocks = walkAll("ytcp-image-upload-section, ytcp-channel-profile-image-section, ytcp-channel-banner-image-section, ytcp-channel-watermark-section, section, div")
          .filter((b) => {
            const r = b.getBoundingClientRect();
            const t = (b.innerText || "").trim();
            return r.width > 120 && r.height > 40 && t.length > 0 && t.length < 750 && re.test(t);
          });
        blocks.sort((a, b) => (a.innerText || "").length - (b.innerText || "").length);
        const sec = blocks[0];
        if (!sec) return { ok: false, reason: "section_not_found" };
        sec.scrollIntoView({ block: "center" });
        const btn = walkAll("button, ytcp-button, [role='button']", sec.shadowRoot || sec)
          .find((b) => /^(upload|change)$/i.test((b.innerText || b.getAttribute("aria-label") || "").trim()));
        if (!btn) return { ok: false, reason: "upload_button_not_found" };
        btn.click();
        return { ok: true };
      }, [sectionPattern]).catch(() => ({ ok: false, reason: "exec_error" }));
      await YT_HUMAN_PAUSE(450, 720);
      const pushed = await ytCdpSetFileInput(tab.id, f.path, {
        acceptHint: "image",
        containerSelector: 'ytcp-image-crop-dialog, tp-yt-paper-dialog:not([aria-hidden="true"]), ytcp-channel-editing-profile'
      }).catch(() => null);
      if (!pushed || !pushed.ok) {
        await ytPushFileToInput(tab.id, f, "direct", "image").catch(() => null);
      }
      await YT_HUMAN_PAUSE(700, 1100);
      // Confirm cropper / Done dialog if Studio opened one
      await ytClickDeep(tab.id, [
        'ytcp-image-crop-dialog #done-button ytcp-button',
        'ytcp-image-crop-dialog ytcp-button',
        'tp-yt-paper-dialog:not([aria-hidden="true"]) #done-button ytcp-button',
        'tp-yt-paper-dialog:not([aria-hidden="true"]) ytcp-button'
      ], "^Done$", { blurFirst: true, preferTrustedTap: true }).catch(() => {});
      await YT_HUMAN_PAUSE(480, 760);
      return { field: fieldLabel, file: f.filename, clicked: Boolean(clicked && clicked.ok), uploaded: Boolean(pushed && pushed.ok) };
    };

    const readOrUpdateSettings = async (applyUpdates = false) => {
      const opened = await ytClickDeep(tab.id, ['#settings-item', 'tp-yt-paper-icon-item#settings-item', 'ytcp-navigation-drawer tp-yt-paper-icon-item'], "^Settings$", { blurFirst: true, preferTrustedTap: true });
      if (!opened.clicked) {
        return { ok: false, error: "Could not open Studio Settings dialog." };
      }
      await YT_HUMAN_PAUSE(650, 950);

      // Select "Channel" tab in Settings dialog
      await ytClickDeep(tab.id, ['ytcp-settings-dialog tp-yt-paper-item', 'ytcp-settings-dialog .navigation-item', 'tp-yt-paper-dialog ytcp-ve'], "^Channel$", { preferTrustedTap: true });
      await YT_HUMAN_PAUSE(480, 720);

      // Country & Channel Keywords live in Channel -> Basic info
      if (applyUpdates && args.country) {
        const escC = String(args.country).replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
        await ytPickDropdownOption(tab.id, ['ytcp-settings-dialog ytcp-country-select ytcp-dropdown-trigger', 'ytcp-settings-dialog #country-select ytcp-dropdown-trigger'], [`^${escC}$`, escC], dbg).catch(() => {});
        await YT_HUMAN_PAUSE(260, 420);
      }

      if (applyUpdates && Array.isArray(args.channel_keywords) && args.channel_keywords.length) {
        const cleanChKws = [];
        const seenKw = new Set();
        let kwChars = 0;
        for (const raw of args.channel_keywords) {
          const t = String(raw || "").replace(/[,<>]/g, "").replace(/\s+/g, " ").trim().slice(0, 45);
          if (!t || seenKw.has(t.toLowerCase())) continue;
          if (kwChars + t.length + 1 > 260) break; // Focused channel SEO (8-12 concise terms, never 500-char spam)
          seenKw.add(t.toLowerCase());
          cleanChKws.push(t);
          kwChars += t.length + 1;
          if (cleanChKws.length >= 12) break;
        }
        if (cleanChKws.length) {
          await ytSetShowMoreFields(tab.id, { tags: cleanChKws, max_tags: 12, replace_tags: args.replace_keywords !== false, skip_show_more: true }, dbg).catch(() => {});
        }
      }

      const basicState = await ytExec(tab.id, () => {
        const walkAll = (sel, root = document, acc = []) => {
          try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
          const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
          let n = tw.currentNode;
          while (n) { if (n.shadowRoot) walkAll(sel, n.shadowRoot, acc); n = tw.nextNode(); }
          return acc;
        };
        const dlg = walkAll("ytcp-settings-dialog")[0] || document;
        const countryEl = walkAll("ytcp-country-select .dropdown-trigger-text, #country-select .dropdown-trigger-text", dlg.shadowRoot || dlg)[0];
        const chips = walkAll("ytcp-chip-bar ytcp-chip", dlg.shadowRoot || dlg).map((c) => (c.innerText || c.textContent || "").replace(/\s*(close|remove|×)\s*$/i, "").trim()).filter(Boolean);
        return {
          country: countryEl ? (countryEl.innerText || "").trim() : null,
          channel_keywords: chips
        };
      }).catch(() => ({}));

      // Read Feature Eligibility tab (Standard / Intermediate / Advanced features)
      await ytClickDeep(tab.id, ['ytcp-settings-dialog tp-yt-tab', 'ytcp-settings-dialog [role="tab"]'], "Feature eligibility", { preferTrustedTap: true }).catch(() => {});
      await YT_HUMAN_PAUSE(420, 660);
      const featureEligibility = await ytExec(tab.id, () => {
        const walkAll = (sel, root = document, acc = []) => {
          try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
          const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
          let n = tw.currentNode;
          while (n) { if (n.shadowRoot) walkAll(sel, n.shadowRoot, acc); n = tw.nextNode(); }
          return acc;
        };
        const dlg = walkAll("ytcp-settings-dialog")[0] || document;
        const txt = (dlg.innerText || "").replace(/\s+/g, " ");
        const extractTier = (label) => {
          const rx = new RegExp(`${label}[\\s\\S]{0,140}?(Enabled|Eligible|Not eligible)`, "i");
          const m = txt.match(rx);
          return m ? m[1] : "Unknown";
        };
        return {
          standard: extractTier("1\\.\\s*Standard features"),
          intermediate: extractTier("2\\.\\s*Intermediate features"),
          advanced: extractTier("3\\.\\s*Advanced features")
        };
      }).catch(() => ({}));

      // Configure Upload Defaults (Basic info + Advanced settings) if requested
      let uploadDefaultsSaved = false;
      const wantUploadDefaults = applyUpdates && (
        args.default_title !== undefined || args.default_description !== undefined ||
        args.default_visibility !== undefined || (Array.isArray(args.default_tags) && args.default_tags.length) ||
        args.default_category !== undefined || args.default_language !== undefined || args.default_comments_mode !== undefined
      );
      if (wantUploadDefaults) {
        await ytClickDeep(tab.id, ['ytcp-settings-dialog tp-yt-paper-item', 'ytcp-settings-dialog .navigation-item'], "^Upload defaults$", { preferTrustedTap: true });
        await YT_HUMAN_PAUSE(500, 750);
        if (args.default_title !== undefined) {
          await ytWriteTextbox(tab.id, ['ytcp-settings-dialog #title-textarea #textbox', 'ytcp-settings-dialog [aria-label*="Title" i]'], String(args.default_title), dbg, { maxLen: 100, label: "default_title" }).catch(() => {});
        }
        if (args.default_description !== undefined) {
          await ytWriteTextbox(tab.id, ['ytcp-settings-dialog #description-textarea #textbox', 'ytcp-settings-dialog [aria-label*="Tell viewers" i]'], String(args.default_description), dbg, { maxLen: 5000, label: "default_description" }).catch(() => {});
        }
        if (args.default_visibility) {
          const visLabel = String(args.default_visibility).charAt(0).toUpperCase() + String(args.default_visibility).slice(1).toLowerCase();
          await ytPickDropdownOption(tab.id, ['ytcp-settings-dialog ytcp-video-visibility-select ytcp-dropdown-trigger', 'ytcp-settings-dialog #visibility-select ytcp-dropdown-trigger'], [`^${visLabel}$`, visLabel], dbg).catch(() => {});
        }
        if (Array.isArray(args.default_tags) && args.default_tags.length) {
          await ytSetShowMoreFields(tab.id, { tags: args.default_tags.slice(0, 6), max_tags: 6, replace_tags: true, skip_show_more: true }, dbg).catch(() => {});
        }
        if (args.default_category !== undefined || args.default_language !== undefined || args.default_comments_mode !== undefined) {
          await ytClickDeep(tab.id, ['ytcp-settings-dialog tp-yt-tab', 'ytcp-settings-dialog [role="tab"]'], "Advanced settings", { preferTrustedTap: true }).catch(() => {});
          await YT_HUMAN_PAUSE(420, 660);
          await ytSetShowMoreFields(tab.id, {
            category: args.default_category,
            language: args.default_language,
            comments_mode: args.default_comments_mode,
            skip_show_more: true
          }, dbg).catch(() => {});
        }
        uploadDefaultsSaved = true;
      }

      if (applyUpdates && !args.dry_run) {
        await ytClickDeep(tab.id, ['ytcp-settings-dialog #save-button', 'ytcp-settings-dialog ytcp-button'], "^Save$", { blurFirst: true, preferTrustedTap: true }).catch(() => {});
        await YT_HUMAN_PAUSE(650, 950);
      } else {
        await ytClickDeep(tab.id, ['ytcp-settings-dialog #close-button', 'ytcp-settings-dialog ytcp-button'], "^Close$", { blurFirst: false, preferTrustedTap: true }).catch(() => {});
        await YT_HUMAN_PAUSE(300, 480);
      }

      return { ok: true, ...basicState, feature_eligibility: featureEligibility, upload_defaults_updated: uploadDefaultsSaved };
    };

    if (action === "inspect") {
      const customization = await readCustomization();
      const settings = await readOrUpdateSettings(false);
      await ytChannelProfileTool({
        action: "set",
        channel_id: channelId,
        ...(customization && customization.channel_name ? { channel_name: customization.channel_name } : {}),
        ...(customization && customization.handle ? { handle: customization.handle } : {}),
        ...(customization && customization.description ? { channel_description: customization.description } : {}),
        ...(settings && settings.country ? { country: settings.country } : {}),
        ...(settings && settings.channel_keywords ? { channel_keywords: settings.channel_keywords } : {}),
        ...(settings && settings.feature_eligibility ? { feature_eligibility: settings.feature_eligibility } : {})
      }).catch(() => {});

      const notes = [];
      if (settings.feature_eligibility && /Eligible|Not/i.test(settings.feature_eligibility.intermediate || "")) {
        notes.push("Intermediate features (custom 16:9 thumbnails & >15 min uploads) still need phone verification in Studio Settings -> Channel -> Feature eligibility.");
      }
      if (!customization || !customization.description || customization.description.length < 60) {
        notes.push("Channel About Description is missing or very short — add a clear 100-125 char topic hook at the top for YouTube channel search.");
      }
      if (!settings.channel_keywords || !settings.channel_keywords.length) {
        notes.push("Channel Keywords are empty — add 8-12 focused niche terms in Settings -> Channel -> Basic info.");
      }
      if (customization && customization.has_avatar === false) {
        notes.push("Channel Profile Picture appears missing — add a high-contrast 800x800 channel logo/portrait (avatar_path) on Customization -> Profile.");
      }
      if (customization && customization.has_banner === false) {
        notes.push("Channel Banner image appears missing — upload a 2560x1440 banner (banner_path) with centered mobile safe zone (1546x423).");
      }

      return {
        success: true,
        action: "inspect",
        channel_id: channelId,
        customization,
        settings,
        recommendations: notes,
        synced_to_channel_profile: true
      };
    }

    if (action === "configure_customization") {
      await readCustomization();
      const updated = [];
      const brandingResults = {};
      if (args.banner_path) {
        brandingResults.banner = await uploadProfileBrandingAsset(args.banner_path, "Banner image|Banner", "banner_path");
        updated.push("banner");
      }
      if (args.avatar_path || args.profile_picture_path) {
        brandingResults.avatar = await uploadProfileBrandingAsset(args.avatar_path || args.profile_picture_path, "^Picture$|Profile picture", "avatar_path");
        updated.push("avatar");
      }
      if (args.watermark_path) {
        brandingResults.watermark = await uploadProfileBrandingAsset(args.watermark_path, "Video watermark|Watermark", "watermark_path");
        updated.push("watermark");
      }
      if (args.channel_name || args.name) {
        await ytWriteTextbox(tab.id, ['#name-input input', 'ytcp-channel-editing-profile input[aria-label*="Name" i]'], String(args.channel_name || args.name), dbg, { maxLen: 50, label: "channel_name" });
        updated.push("channel_name");
        await YT_HUMAN_PAUSE(300, 480);
      }
      if (args.handle) {
        const cleanH = String(args.handle).trim().replace(/^@+/, "");
        await ytWriteTextbox(tab.id, ['#handle-input input', 'input[aria-label*="Handle" i]'], cleanH, dbg, { maxLen: 30, label: "handle" });
        updated.push("handle");
        await YT_HUMAN_PAUSE(300, 480);
      }
      if (args.description || args.channel_description) {
        const descTxt = String(args.description || args.channel_description).trim();
        await ytWriteTextbox(tab.id, ['#description-textarea #textbox', '[aria-label*="Tell viewers about your channel" i]', '[aria-label*="Description" i]'], descTxt, dbg, { maxLen: 1000, label: "channel_description" });
        updated.push("description");
        await YT_HUMAN_PAUSE(320, 500);
      }
      if (args.contact_email) {
        await ytWriteTextbox(tab.id, ['#email-input input', 'input[type="email"]'], String(args.contact_email), dbg, { maxLen: 120, label: "contact_email" });
        updated.push("contact_email");
        await YT_HUMAN_PAUSE(260, 420);
      }
      if (!updated.length && !args.dry_run) {
        const err = new Error("No customization fields provided (channel_name, handle, description, contact_email, avatar_path, banner_path, or watermark_path).");
        err.code = "UPDATE_FIELDS_REQUIRED";
        err.needsUserInput = true;
        err.userMessage = "What channel customization details would you like me to update (channel name, @handle, About description, profile picture, banner, watermark, or contact email)?";
        throw err;
      }
      if (args.dry_run) {
        const shot = await ytCapture(tab.id, `yt_custom_dryrun_${Date.now().toString(36)}`);
        return { success: true, dry_run: true, channel_id: channelId, updated_fields: updated, ...(Object.keys(brandingResults).length ? { branding: brandingResults } : {}), screenshot: shot, ...(shot ? { show_user: `![Channel Customization Preview](${shot})` } : {}) };
      }
      const pubBtn = await ytClickDeep(tab.id, ['#publish-button ytcp-button', '#publish-button'], "^Publish$", { blurFirst: true, preferTrustedTap: true });
      await YT_HUMAN_PAUSE(1100, 1600);
      const shot = await ytCapture(tab.id, `yt_custom_pub_${Date.now().toString(36)}`);
      await ytChannelProfileTool({
        action: "set",
        channel_id: channelId,
        ...(args.channel_name || args.name ? { channel_name: args.channel_name || args.name } : {}),
        ...(args.handle ? { handle: args.handle } : {}),
        ...(args.description || args.channel_description ? { channel_description: args.description || args.channel_description } : {})
      }).catch(() => {});
      return {
        success: Boolean(pubBtn && pubBtn.clicked),
        channel_id: channelId,
        updated_fields: updated,
        ...(Object.keys(brandingResults).length ? { branding: brandingResults } : {}),
        published: Boolean(pubBtn && pubBtn.clicked),
        screenshot: shot,
        ...(shot ? { show_user: `![Channel Customization Proof](${shot})` } : {})
      };
    }

    if (action === "configure_settings") {
      await readCustomization();
      const settingsRes = await readOrUpdateSettings(true);
      await ytChannelProfileTool({
        action: "set",
        channel_id: channelId,
        ...(settingsRes.country ? { country: settingsRes.country } : {}),
        ...(settingsRes.channel_keywords ? { channel_keywords: settingsRes.channel_keywords } : {}),
        ...(settingsRes.feature_eligibility ? { feature_eligibility: settingsRes.feature_eligibility } : {}),
        ...(args.default_visibility ? { default_visibility: String(args.default_visibility).toUpperCase() } : {}),
        ...(args.default_category ? { default_category: args.default_category } : {}),
        ...(args.default_language ? { default_language: args.default_language } : {}),
        ...(args.default_comments_mode ? { default_comments_mode: args.default_comments_mode } : {})
      }).catch(() => {});
      const shot = await ytCapture(tab.id, `yt_settings_${Date.now().toString(36)}`);
      return {
        success: Boolean(settingsRes && settingsRes.ok),
        action: "configure_settings",
        channel_id: channelId,
        settings: settingsRes,
        screenshot: shot,
        ...(shot ? { show_user: `![Channel Settings Proof](${shot})` } : {})
      };
    }

    {
      const err = new Error(`Unsupported yt_setup_channel action: ${action}`);
      err.code = "UNSUPPORTED_ACTION";
      err.needsUserInput = true;
      err.userMessage = `Please choose a valid channel setup action: "inspect", "create_channel", "configure_customization", or "configure_settings".`;
      throw err;
    }
  }, { reason: "YouTube Channel Setup & SEO", stage: "Configuring Channel", channelId });
}

async function ytManagePlaylists(args = {}) {
  const statusCheck = await ytRequireReadySession({ openBrowser: true });
  const channelId = statusCheck.channel_id;
  const action = String(args.action || (args.title ? "create" : "list")).toLowerCase();
  const playlistsUrl = `${YT_ORIGIN}/channel/${channelId}/content/playlists`;
  const tab = await ytEnsureTab(playlistsUrl, { navigate: false });

  return await ytSession(tab.id, async (dbg) => {
    await ytNavigate(tab.id, playlistsUrl);
    await YT_HUMAN_PAUSE(800, 1200);

    if (action === "list") {
      const list = await ytWaitFor(tab.id, () => {
        const walkAll = (sel, root = document, acc = []) => {
          try { acc.push(...root.querySelectorAll(sel)); } catch (_) {}
          const tw = document.createTreeWalker(root, NodeFilter.SHOW_ELEMENT);
          let n = tw.currentNode;
          while (n) { if (n.shadowRoot) walkAll(sel, n.shadowRoot, acc); n = tw.nextNode(); }
          return acc;
        };
        const rows = walkAll("ytcp-playlist-row, ytcp-table-row");
        if (!rows.length) {
          const bodyTxt = (document.body ? document.body.innerText : "") || "";
          if (/No playlists|Create your first playlist/i.test(bodyTxt)) return { ok: true, playlists: [] };
          return null;
        }
        return {
          ok: true,
          playlists: rows.slice(0, 40).map((r) => {
            const lines = (r.innerText || "").split("\n").map((s) => s.trim()).filter(Boolean);
            return { title: lines[0] || "", meta: lines.slice(1, 5).join(" · ") };
          })
        };
      }, [], 8000, 350);
      return { success: true, channel_id: channelId, playlists: (list && list.playlists) || [] };
    }

    if (action === "create") {
      const title = String(args.title || "").trim();
      if (!title) {
        const err = new Error("Playlist title is required.");
        err.code = "PLAYLIST_TITLE_REQUIRED";
        err.needsUserInput = true;
        err.userMessage = "What title would you like me to give the new YouTube playlist?";
        throw err;
      }
      const createBtn = await ytClickDeep(tab.id, ['#new-playlist-button', 'ytcp-button'], "New playlist|Create playlist", { blurFirst: true, preferTrustedTap: true });
      if (!createBtn.clicked) {
        const cr = await ytClickDeep(tab.id, ['#create-icon', 'button[aria-label*="Create" i]'], null, { blurFirst: true, preferTrustedTap: true });
        if (cr.clicked) {
          await YT_HUMAN_PAUSE(400, 620);
          await ytClickDeep(tab.id, ['tp-yt-paper-item', 'ytcp-text-menu tp-yt-paper-item'], "New playlist", { preferTrustedTap: true });
        }
      }
      await YT_HUMAN_PAUSE(650, 950);
      await ytWriteTextbox(tab.id, ['ytcp-playlist-creation-dialog #title-textarea #textbox', 'ytcp-playlist-creation-dialog [aria-label*="title" i]', 'tp-yt-paper-dialog:not([aria-hidden="true"]) #title-textarea #textbox'], title, dbg, { maxLen: 150, label: "playlist_title" });
      if (args.description) {
        await YT_HUMAN_PAUSE(260, 420);
        await ytWriteTextbox(tab.id, ['ytcp-playlist-creation-dialog #description-textarea #textbox', 'tp-yt-paper-dialog:not([aria-hidden="true"]) #description-textarea #textbox'], String(args.description), dbg, { maxLen: 5000, label: "playlist_description" }).catch(() => {});
      }
      if (args.visibility) {
        const vis = String(args.visibility).charAt(0).toUpperCase() + String(args.visibility).slice(1).toLowerCase();
        await ytPickDropdownOption(tab.id, ['ytcp-playlist-creation-dialog ytcp-dropdown-trigger'], [`^${vis}$`, vis], dbg).catch(() => {});
      }
      if (args.dry_run) {
        const shot = await ytCapture(tab.id, `yt_playlist_dryrun_${Date.now().toString(36)}`);
        return { success: true, dry_run: true, title, screenshot: shot, ...(shot ? { show_user: `![Playlist Preview](${shot})` } : {}) };
      }
      const done = await ytClickDeep(tab.id, ['ytcp-playlist-creation-dialog #create-button', 'ytcp-playlist-creation-dialog ytcp-button'], "^(Create|Save)$", { blurFirst: true, preferTrustedTap: true });
      await YT_HUMAN_PAUSE(900, 1400);
      const shot = await ytCapture(tab.id, `yt_playlist_${Date.now().toString(36)}`);
      return {
        success: Boolean(done && done.clicked),
        channel_id: channelId,
        title,
        visibility: args.visibility || "PUBLIC",
        screenshot: shot,
        ...(shot ? { show_user: `![Playlist Created](${shot})` } : {})
      };
    }

    {
      const err = new Error(`Unsupported yt_playlists action: ${action}`);
      err.code = "UNSUPPORTED_ACTION";
      err.needsUserInput = true;
      err.userMessage = `Please choose a valid playlist action: "list" or "create".`;
      throw err;
    }
  }, { reason: "YouTube Playlists SEO", stage: "Managing Playlists", channelId });
}

self.YTStudio = {
  ytStatus,
  ytGetChannelProfile,
  ytChannelProfileTool,
  ytSetupChannel,
  ytManagePlaylists,
  ytConnectionStatus,
  ytLockTabTool,
  ytSafetySettingsTool,
  ytRecoverUploads,
  ytPreflightCheckSafety,
  ytDryRunPublish,
  ytInspect,
  ytEvalTool,
  ytPublish,
  ytPublishWithProof,
  ytUpdateVideo,
  ytListVideos,
  ytListChannels,
  ytCheckProcessingStatus,
  ytGetAnalytics,
  ytManageComments,
  ytPublishCommunityPost,
  ytNormalizeArgs,
  ytInvalidateCatalog,
  resolveYtCategoryName,
  resolveYtLanguageName,
  YT_CATEGORY_MAP,
  YT_LANGUAGE_MAP,
  YT_MAX_THUMB_BYTES,
  ytProof,
  ytPlanTimes,
  ytRunBatch,
  isYouTubeStudioUrl
};
