/**
 * Direct Instagram Web Automation Engine (www.instagram.com) for instagram-automation (v1.1.0)
 *
 * Pre-Trained for Desktop, Phone-in-Desktop-Mode, and Mobile WebView inside AntiGem.
 * Strictly limited to user's OWN content publishing, cover uploads, SEO metadata (Alt Text,
 * Location, Collaborators), post editing, comment replies on own posts, and profile/insights reading.
 *
 * ZERO prohibited automation (no follow/unfollow, no auto-liking feeds, no cold DM bots, no scraping).
 *
 * Loaded by worker.js via importScripts("ig-web.js").
 * Relies on worker.js helpers: sleep, humanPause, getStorage, setStorage, waitForTabComplete,
 * resolveLocalFile, ensureDebuggerAttached, releaseDebugger, isVideoPath, IG_RESTRICTION_RE.
 */
(function (global) {
  "use strict";

  const IG_ORIGIN = "https://www.instagram.com";
  const IG_HOME_URL = `${IG_ORIGIN}/`;
  const IG_CHUNK = 1024 * 1024; // 1 MiB base64 chunk (Android IPC safe)
  const IG_BIG_FILE = 18 * 1024 * 1024; // >18 MiB uses CDP or AntiGem native chooser

  function isInstagramUrl(u) {
    return /^https?:\/\/(www\.|m\.)?instagram\.com(\/|$)/i.test(String(u || ""));
  }

  async function igExec(tabId, func, args = []) {
    const [r] = await chrome.scripting.executeScript({ world: "MAIN", target: { tabId }, func, args });
    return r ? r.result : undefined;
  }

  // Installs a lightweight, natural human pointer/tap helper once per page (never fires robotic 0,0 clicks!)
  async function igEnsureHumanHelpers(tabId) {
    await igExec(tabId, () => {
      if (typeof window.__agHumanTap === "function") return true;
      window.__agHumanTap = function (el) {
        if (!el) return false;
        try {
          const r0 = el.getBoundingClientRect();
          const vh = window.innerHeight || 800;
          if (r0.top < 36 || r0.bottom > vh - 36) {
            el.scrollIntoView({ behavior: "instant", block: "center", inline: "nearest" });
          }
          const r = el.getBoundingClientRect();
          const cx = Math.round(r.left + r.width * (0.3 + Math.random() * 0.4));
          const cy = Math.round(r.top + r.height * (0.32 + Math.random() * 0.36));
          const isTouch = "ontouchstart" in window || (navigator.maxTouchPoints || 0) > 0;
          const common = { bubbles: true, cancelable: true, composed: true, clientX: cx, clientY: cy, view: window };
          if (typeof PointerEvent === "function") {
            const pCommon = { ...common, pointerId: 1, isPrimary: true, pointerType: isTouch ? "touch" : "mouse", width: isTouch ? 18 : 1, height: isTouch ? 18 : 1 };
            el.dispatchEvent(new PointerEvent("pointerover", pCommon));
            el.dispatchEvent(new PointerEvent("pointerdown", { ...pCommon, buttons: 1, pressure: 0.5 }));
          }
          if (typeof MouseEvent === "function") {
            el.dispatchEvent(new MouseEvent("mouseover", common));
            el.dispatchEvent(new MouseEvent("mousedown", { ...common, buttons: 1 }));
          }
          if (typeof el.focus === "function") try { el.focus({ preventScroll: true }); } catch (_) {}
          if (typeof PointerEvent === "function") {
            const pCommon = { ...common, pointerId: 1, isPrimary: true, pointerType: isTouch ? "touch" : "mouse" };
            el.dispatchEvent(new PointerEvent("pointerup", pCommon));
          }
          if (typeof MouseEvent === "function") {
            el.dispatchEvent(new MouseEvent("mouseup", common));
          }
          el.click();
          return true;
        } catch (_) {
          try { el.click(); return true; } catch (__) { return false; }
        }
      };
      return true;
    }).catch(() => {});
  }

  async function igWaitFor(tabId, func, args = [], timeoutMs = 15000, every = 450) {
    const end = Date.now() + timeoutMs;
    let last = null;
    while (Date.now() < end) {
      last = await igExec(tabId, func, args).catch(() => null);
      if (last && (last === true || last.ok)) return last;
      await sleep(every);
    }
    return last || null;
  }

  const igCdp = (tabId, method, params = {}) => chrome.debugger.sendCommand({ tabId }, method, params);

  async function igKey(tabId, key) {
    const map = { Enter: [13, "\r"], Tab: [9, ""], Escape: [27, ""], Backspace: [8, ""] };
    const [code, text] = map[key] || [0, ""];
    await igCdp(tabId, "Input.dispatchKeyEvent", {
      type: "keyDown", key, code: key, windowsVirtualKeyCode: code, nativeVirtualKeyCode: code, text: text || undefined
    });
    await igCdp(tabId, "Input.dispatchKeyEvent", {
      type: "keyUp", key, code: key, windowsVirtualKeyCode: code, nativeVirtualKeyCode: code
    });
  }

  let _igCachedAndroid = null;
  async function igIsAndroidPlatform() {
    if (_igCachedAndroid !== null) return _igCachedAndroid;
    try {
      if (chrome.runtime && typeof chrome.runtime.getPlatformInfo === "function") {
        const pi = await chrome.runtime.getPlatformInfo().catch(() => null);
        if (pi && pi.os) {
          _igCachedAndroid = String(pi.os).toLowerCase() === "android";
          return _igCachedAndroid;
        }
      }
    } catch (_) {}
    _igCachedAndroid = /Android/i.test((typeof navigator !== "undefined" && navigator.userAgent) || "");
    return _igCachedAndroid;
  }

  // ==========================================================================
  // 1. Phone Deep AI Screen Lock HUD (Pause / Resume / Dock / Unlock + SPA Guard)
  // ==========================================================================

  async function igInstallShield(tabId, { stage = "Instagram Guard Active", uploadActive = false, paused = null } = {}) {
    const tab = await chrome.tabs.get(tabId).catch(() => null);
    if (!tab || /\/accounts\/login|\/challenge\//i.test(tab.url || "")) return { skipped: "auth_or_challenge" };
    const isMobileHost = await igIsAndroidPlatform();
    return await igExec(tabId, (opts) => {
      if (document.querySelector('input[type="password"],input[name="pass"],input[name="password"]')) {
        return { skipped: "login_form_visible" };
      }
      const touchCapable = "ontouchstart" in window || (navigator.maxTouchPoints || 0) > 0;
      const uaMobile = /Android|Mobile|iPhone|iPad/i.test(navigator.userAgent || "");
      const vw = window.innerWidth || 1024;
      const isMobile = Boolean(opts.isMobileHost) || vw < 760 || uaMobile || touchCapable;
      const isPhoneDesktopMode = isMobile && vw >= 760;
      const hudScale = isPhoneDesktopMode ? Math.min(1.45, Math.max(1.15, vw / 700)) : 1;

      const state = window.__agIgDeepLock || {
        pausedByUser: false,
        unlockedByUser: false,
        dockPosition: isPhoneDesktopMode ? "top" : "bottom",
        uploadActive: false,
        stage: opts.stage
      };
      state.stage = opts.stage || state.stage;
      if (typeof opts.uploadActive === "boolean") state.uploadActive = opts.uploadActive;
      if (typeof opts.paused === "boolean") {
        state.pausedByUser = opts.paused;
        if (!opts.paused) state.unlockedByUser = false;
      }
      state.lastHeartbeatAt = Date.now();
      window.__agIgDeepLock = state;

      let blocker = document.getElementById("ag-ig-lock-blocker");
      if (!blocker && document.documentElement) {
        blocker = document.createElement("div");
        blocker.id = "ag-ig-lock-blocker";
        blocker.style.cssText = "position:fixed;inset:0;z-index:2147483644;background:rgba(15,23,42,0.02);pointer-events:auto;touch-action:none;overscroll-behavior:none;-webkit-user-select:none;user-select:none;";
        const swallow = (ev) => {
          const s = window.__agIgDeepLock;
          if (!s || s.pausedByUser || s.unlockedByUser || blocker.dataset.agTapPass === "1") return;
          if (ev && ev.cancelable) ev.preventDefault();
          if (ev) ev.stopPropagation();
        };
        for (const evt of ["touchstart", "touchmove", "touchend", "pointerdown", "pointerup", "mousedown", "click", "wheel"]) {
          blocker.addEventListener(evt, swallow, { passive: false, capture: true });
        }
        document.documentElement.appendChild(blocker);
      }

      let frame = document.getElementById("ag-ig-lock-frame");
      if (!frame && document.documentElement) {
        frame = document.createElement("div");
        frame.id = "ag-ig-lock-frame";
        frame.style.cssText = `position:fixed;inset:0;pointer-events:none;z-index:2147483645;border:${Math.max(1.5, Math.round(1.5 * hudScale))}px solid rgba(225,48,108,0.42);box-sizing:border-box;transition:border-color 0.25s;`;
        document.documentElement.appendChild(frame);
      }

      const applyPos = (el, pos) => {
        if (!el) return;
        const sc = Math.min(1.45, hudScale);
        if (pos === "top") { el.style.bottom = "auto"; el.style.top = `${Math.round(8 * sc)}px`; }
        else { el.style.top = "auto"; el.style.bottom = `${Math.round(12 * sc)}px`; }
        el.style.left = "50%";
        el.style.maxWidth = `${Math.floor(92 / sc)}vw`;
        el.style.transform = `translateX(-50%) scale(${sc.toFixed(2)})`;
        el.style.transformOrigin = pos === "top" ? "top center" : "bottom center";
      };

      const sync = () => {
        const s = window.__agIgDeepLock;
        const lbl = document.getElementById("ag-ig-lock-text");
        const pauseBtn = document.getElementById("ag-ig-lock-pause");
        const fr = document.getElementById("ag-ig-lock-frame");
        const blk = document.getElementById("ag-ig-lock-blocker");
        if (!s) return;
        if (s.unlockedByUser) {
          if (lbl) lbl.textContent = "Unlocked";
          if (fr) fr.style.borderColor = "rgba(148,163,184,0.35)";
          if (blk) { blk.style.pointerEvents = "none"; blk.style.touchAction = "auto"; }
        } else if (s.pausedByUser) {
          if (lbl) lbl.textContent = "Paused · Tap Resume";
          if (pauseBtn) { pauseBtn.textContent = "Resume"; pauseBtn.style.background = "#10b981"; }
          if (fr) fr.style.borderColor = "rgba(250,204,21,0.65)";
          if (blk) { blk.style.pointerEvents = "none"; blk.style.touchAction = "auto"; }
        } else {
          if (lbl) lbl.textContent = `Instagram · ${s.stage}`;
          if (pauseBtn) { pauseBtn.textContent = "Pause"; pauseBtn.style.background = "#e1306c"; }
          if (fr) fr.style.borderColor = "rgba(225,48,108,0.55)";
          if (blk && blk.dataset.agTapPass !== "1") { blk.style.pointerEvents = "auto"; blk.style.touchAction = "none"; }
        }
      };

      const bindTap = (el, fn) => {
        if (!el || el.__agBound) return;
        el.__agBound = true;
        let last = 0;
        const run = (e) => {
          if (e && e.cancelable) e.preventDefault();
          if (e) e.stopPropagation();
          const now = Date.now();
          if (now - last < 240) return;
          last = now;
          fn();
        };
        el.addEventListener("pointerup", run, { passive: false });
        el.addEventListener("touchend", run, { passive: false });
        el.addEventListener("click", run, { passive: false });
      };

      let pill = document.getElementById("ag-ig-lock-pill");
      if (!pill && document.documentElement) {
        pill = document.createElement("div");
        pill.id = "ag-ig-lock-pill";
        pill.style.cssText = `position:fixed;z-index:2147483647;display:flex;align-items:center;gap:${isMobile ? 6 : 8}px;max-width:94vw;padding:6px 12px;border-radius:999px;background:rgba(15,23,42,0.92);color:#fff;font:600 12px/1.2 -apple-system,BlinkMacSystemFont,Segoe UI,Roboto,sans-serif;box-shadow:0 8px 24px rgba(0,0,0,0.35);border:1px solid rgba(255,255,255,0.18);pointer-events:auto;touch-action:manipulation;user-select:none;`;
        applyPos(pill, state.dockPosition);

        const dot = document.createElement("span");
        dot.style.cssText = "width:7px;height:7px;border-radius:999px;background:linear-gradient(135deg,#fdcd41,#e1306c,#5c3cda);flex:0 0 auto;";

        const txt = document.createElement("span");
        txt.id = "ag-ig-lock-text";
        txt.style.cssText = "white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:44vw;";

        const pauseBtn = document.createElement("button");
        pauseBtn.id = "ag-ig-lock-pause";
        pauseBtn.type = "button";
        pauseBtn.style.cssText = "background:#e1306c;color:#fff;border:0;border-radius:999px;padding:5px 10px;font:600 11px/1.1 inherit;cursor:pointer;flex:0 0 auto;";
        bindTap(pauseBtn, () => {
          const s = window.__agIgDeepLock;
          if (!s) return;
          s.pausedByUser = !s.pausedByUser;
          sync();
        });

        const dockBtn = document.createElement("button");
        dockBtn.id = "ag-ig-lock-dock";
        dockBtn.type = "button";
        dockBtn.textContent = "⇅";
        dockBtn.style.cssText = "background:rgba(255,255,255,0.16);color:#e2e8f0;border:0;border-radius:999px;padding:5px 8px;font:600 11px/1.1 inherit;cursor:pointer;flex:0 0 auto;";
        bindTap(dockBtn, () => {
          const s = window.__agIgDeepLock;
          if (!s) return;
          s.dockPosition = s.dockPosition === "bottom" ? "top" : "bottom";
          applyPos(pill, s.dockPosition);
        });

        const unlockBtn = document.createElement("button");
        unlockBtn.id = "ag-ig-lock-unlock";
        unlockBtn.type = "button";
        unlockBtn.textContent = "Unlock";
        unlockBtn.style.cssText = "background:rgba(255,255,255,0.16);color:#fca5a5;border:0;border-radius:999px;padding:5px 9px;font:600 11px/1.1 inherit;cursor:pointer;flex:0 0 auto;";
        bindTap(unlockBtn, () => {
          if (window.__agIgDeepLock) {
            window.__agIgDeepLock.pausedByUser = true;
            window.__agIgDeepLock.unlockedByUser = true;
            window.__agIgDeepLock.uploadActive = false;
          }
          try { window.__agIgShieldObs && window.__agIgShieldObs.disconnect(); } catch (_) {}
          document.getElementById("ag-ig-lock-blocker")?.remove();
          document.getElementById("ag-ig-lock-frame")?.remove();
          document.getElementById("ag-ig-lock-pill")?.remove();
        });

        pill.appendChild(dot);
        pill.appendChild(txt);
        pill.appendChild(pauseBtn);
        pill.appendChild(dockBtn);
        pill.appendChild(unlockBtn);
        document.documentElement.appendChild(pill);
      } else if (pill) {
        applyPos(pill, state.dockPosition);
      }
      sync();

      if (!window.__agIgShieldObs && typeof MutationObserver === "function" && document.documentElement) {
        try {
          window.__agIgShieldObs = new MutationObserver(() => {
            const s = window.__agIgDeepLock;
            if (!s || s.unlockedByUser) return;
            if (blocker && !blocker.isConnected) document.documentElement.appendChild(blocker);
            if (frame && !frame.isConnected) document.documentElement.appendChild(frame);
            if (pill && !pill.isConnected) document.documentElement.appendChild(pill);
          });
          window.__agIgShieldObs.observe(document.documentElement, { childList: true });
        } catch (_) {}
      }

      return { ok: true, pausedByUser: state.pausedByUser, unlockedByUser: state.unlockedByUser, stage: state.stage };
    }, [{ stage, uploadActive, paused, isMobileHost }]).catch((e) => ({ ok: false, error: e.message }));
  }

  async function igRemoveShield(tabId) {
    await igExec(tabId, () => {
      if (window.__agIgDeepLock) {
        window.__agIgDeepLock.uploadActive = false;
        window.__agIgDeepLock.pausedByUser = false;
        window.__agIgDeepLock.unlockedByUser = false;
      }
      try { window.__agIgShieldObs && window.__agIgShieldObs.disconnect(); } catch (_) {}
      document.getElementById("ag-ig-lock-blocker")?.remove();
      document.getElementById("ag-ig-lock-frame")?.remove();
      document.getElementById("ag-ig-lock-pill")?.remove();
    }).catch(() => {});
  }

  async function igAssertNotUserPaused(tabId) {
    const st = await igExec(tabId, () => {
      const s = window.__agIgDeepLock;
      return s ? { paused: !!s.pausedByUser, unlocked: !!s.unlockedByUser } : { paused: false, unlocked: false };
    }).catch(() => ({ paused: false, unlocked: false }));
    if (st && (st.paused || st.unlocked)) {
      const err = new Error(st.unlocked ? "You unlocked the Instagram automation controls on screen." : "You paused the Instagram automation on screen.");
      err.code = st.unlocked ? "USER_UNLOCKED_LOCK" : "USER_PAUSED_LOCK";
      throw err;
    }
  }

  async function igWithBlockerPass(tabId, fn) {
    const setPass = (val) =>
      igExec(tabId, (v) => {
        const blk = document.getElementById("ag-ig-lock-blocker");
        if (blk) {
          blk.dataset.agTapPass = v ? "1" : "0";
          blk.style.pointerEvents = v ? "none" : "auto";
        }
      }, [val]).catch(() => {});
    await setPass(true);
    try {
      return await fn();
    } finally {
      await setPass(false);
    }
  }

  async function igSession(tabId, stage, fn) {
    try {
      if (chrome.antigem && chrome.antigem.automation) {
        await chrome.antigem.automation({ tabId, busy: true, locked: true });
      }
    } catch (_) {}
    await igInstallShield(tabId, { stage, uploadActive: true, paused: false });
    const hb = setInterval(() => {
      if (chrome.antigem && chrome.antigem.automation) {
        chrome.antigem.automation({ tabId, busy: true }).catch(() => {});
      }
    }, 12000);
    try {
      return await fn();
    } finally {
      clearInterval(hb);
      await igRemoveShield(tabId);
      try {
        if (chrome.antigem && chrome.antigem.automation) {
          await chrome.antigem.automation({ tabId, locked: false, busy: false });
        }
      } catch (_) {}
    }
  }

  // ==========================================================================
  // 2. Tab Management, Login / @Username Detection & Restriction Firewall
  // ==========================================================================

  async function igEnsureTab({ targetUrl = IG_HOME_URL, activate = true, forceNavigate = false } = {}) {
    let tab = null;
    const tabs = await chrome.tabs.query({}).catch(() => []);
    tab = tabs.find((t) => isInstagramUrl(t.url || t.pendingUrl));
    if (!tab) {
      tab = await chrome.tabs.create({ url: targetUrl, active: activate });
      await waitForTabComplete(tab.id, 25000).catch(() => {});
      await humanPause(900, 1400);
      return await chrome.tabs.get(tab.id).catch(() => tab);
    }
    if (activate && !tab.active) tab = await chrome.tabs.update(tab.id, { active: true });
    if (forceNavigate && targetUrl && tab.url !== targetUrl) {
      await chrome.tabs.update(tab.id, { url: targetUrl, active: activate });
      await waitForTabComplete(tab.id, 25000).catch(() => {});
      await humanPause(900, 1400);
    }
    return await chrome.tabs.get(tab.id).catch(() => tab);
  }

  async function igDismissBenignPopups(tabId) {
    await igEnsureHumanHelpers(tabId);
    await igExec(tabId, () => {
      const tap = (el) => (typeof window.__agHumanTap === "function" ? window.__agHumanTap(el) : el.click());
      const dialogs = [...document.querySelectorAll('div[role="dialog"]')].filter((d) => d.getBoundingClientRect().width > 40);
      for (const d of dialogs) {
        const txt = (d.innerText || "").toLowerCase();
        if (/turn on notifications|save your login info|get the instagram app|use the app/i.test(txt)) {
          const btn = [...d.querySelectorAll('button,div[role="button"]')].find((b) =>
            /^(not now|cancel|maybe later|close)$/i.test((b.innerText || b.getAttribute("aria-label") || "").trim())
          );
          if (btn) tap(btn);
        } else if (/allow (all |essential and optional )?cookies|use of cookies/i.test(txt)) {
          const btn = [...d.querySelectorAll('button,div[role="button"]')].find((b) =>
            /allow all cookies|allow essential|accept all/i.test((b.innerText || b.getAttribute("aria-label") || "").trim())
          );
          if (btn) tap(btn);
        } else if (/video posts are now shared as reels|introducing reels|try posting as a reel/i.test(txt)) {
          const btn = [...d.querySelectorAll('button,div[role="button"]')].find((b) =>
            /^(ok|got it|continue)$/i.test((b.innerText || b.getAttribute("aria-label") || "").trim())
          );
          if (btn) tap(btn);
        }
      }
    }).catch(() => {});
  }

  async function igScanRestriction(tabId) {
    const data = await igExec(tabId, () => {
      const u = location.href;
      const body = ((document.body && document.body.innerText) || "").slice(0, 12000);
      const dialogs = [...document.querySelectorAll('[role="dialog"],[role="alert"],[role="alertdialog"]')]
        .filter((e) => e.getBoundingClientRect().width > 10)
        .map((e) => e.innerText || "")
        .join("\n");
      return { url: u, text: dialogs + "\n" + body };
    }).catch(() => ({ url: "", text: "" }));

    if (/\/challenge\/|\/accounts\/suspended\/|\/accounts\/disabled\//i.test(data.url || "")) {
      return `Instagram security/challenge page detected (${data.url})`;
    }
    const m = typeof IG_RESTRICTION_RE !== "undefined" ? IG_RESTRICTION_RE.exec(data.text || "") : null;
    if (m) return `Instagram warning detected: "${m[0]}"`;
    return null;
  }

  async function igCheckLogin({ openIfMissing = true, activateOnLoginNeeded = true } = {}) {
    let tab = null;
    const tabs = await chrome.tabs.query({}).catch(() => []);
    tab = tabs.find((t) => isInstagramUrl(t.url || t.pendingUrl));

    if (!tab && openIfMissing) {
      tab = await igEnsureTab({ targetUrl: IG_HOME_URL, activate: activateOnLoginNeeded });
    }
    if (!tab) {
      return {
        logged_in: false,
        opened: false,
        username: null,
        action_required: "LOGIN_REQUIRED",
        user_message: "Instagram is not open yet. Call ig_open_browser or open instagram.com in AntiGem and sign in once."
      };
    }

    await igDismissBenignPopups(tab.id);

    // Check cookies (ds_user_id is Instagram's logged-in user cookie)
    let hasSessionCookie = false;
    try {
      if (chrome.cookies && chrome.cookies.get) {
        const c = await chrome.cookies.get({ url: IG_HOME_URL, name: "ds_user_id" }).catch(() => null);
        hasSessionCookie = Boolean(c && c.value);
      }
    } catch (_) {}

    const pageState = await igExec(tab.id, () => {
      const u = location.href;
      const onLogin = /\/accounts\/login|\/accounts\/emailsignup/i.test(u) || Boolean(document.querySelector('input[name="username"],input[name="password"],input[name="email"],input[name="pass"],input[type="password"]'));
      const onChallenge = /\/challenge\/|\/accounts\/suspended\//i.test(u);
      const hasCreateBtn = Boolean(
        document.querySelector('svg[aria-label="New post"], svg[aria-label="Create"], a[aria-label="New post"], [aria-label="Create"]') ||
        [...document.querySelectorAll('a,div[role="button"],span')].some((el) => /^(Create|New post)$/i.test((el.innerText || "").trim()))
      );
      const hasNav = Boolean(document.querySelector('svg[aria-label="Home"], svg[aria-label="Direct"], svg[aria-label="Reels"], nav'));

      // Extract @username from the Profile navigation link (never guesses reserved routes)
      const reserved = new Set(["", "explore", "reels", "direct", "accounts", "stories", "create", "p", "reel", "tv", "about", "legal", "developer", "nametag", "challenge"]);
      let username = null;
      const profileLinks = [...document.querySelectorAll('a[href^="/"]')];
      for (const a of profileLinks) {
        const txt = (a.innerText || a.getAttribute("aria-label") || "").trim();
        const hasImg = Boolean(a.querySelector('img[alt*="profile picture" i]'));
        if (/^profile$/i.test(txt) || hasImg) {
          const seg = (a.getAttribute("href") || "").replace(/^\/+|\/+$/g, "").split("/")[0];
          if (seg && !reserved.has(seg.toLowerCase()) && /^[a-zA-Z0-9._]{1,30}$/.test(seg)) {
            username = seg;
            break;
          }
        }
      }
      if (!username) {
        const img = document.querySelector('img[alt$="\'s profile picture"], img[alt*="profile picture" i]');
        if (img && img.alt) {
          const m = img.alt.match(/^([a-zA-Z0-9._]{1,30})(?:'s)?\s+profile picture/i);
          if (m && !reserved.has(m[1].toLowerCase())) username = m[1];
        }
      }
      return { url: u, onLogin, onChallenge, hasCreateBtn, hasNav, username };
    }).catch(() => ({ url: tab.url || "", onLogin: false, onChallenge: false, hasCreateBtn: false, hasNav: false, username: null }));

    const restriction = await igScanRestriction(tab.id);
    const loggedIn = !pageState.onLogin && !pageState.onChallenge && (hasSessionCookie || pageState.hasCreateBtn || Boolean(pageState.username));

    if (loggedIn && pageState.username) {
      await setStorage({ ig_logged_username: pageState.username, ig_login_verified_at: Date.now() });
    } else if (loggedIn) {
      await setStorage({ ig_login_verified_at: Date.now() });
    }

    const stored = await getStorage(["ig_logged_username"]);
    const username = pageState.username || (loggedIn ? stored.ig_logged_username || null : null);

    if (pageState.onChallenge || restriction) {
      return {
        logged_in: false,
        checkpoint_required: true,
        restriction_detected: restriction || "Instagram security verification required",
        active_tab_id: tab.id,
        url: pageState.url,
        action_required: "META_ACCOUNT_RESTRICTION_DETECTED",
        needs_user_input: true,
        stop_loop: true,
        user_message: `Instagram showed a security check or restriction (${restriction || pageState.url}). Please open the AntiGem browser tab, review Account Status manually, and wait before resuming automation.`
      };
    }

    if (!loggedIn) {
      if (activateOnLoginNeeded) {
        await chrome.tabs.update(tab.id, { active: true }).catch(() => {});
      }
      return {
        logged_in: false,
        opened: true,
        active_tab_id: tab.id,
        url: pageState.url,
        username: null,
        action_required: "LOGIN_REQUIRED",
        needs_user_input: true,
        stop_loop: true,
        user_message: "Please sign in to your Instagram account once in the open AntiGem browser tab, then reply 'continue'."
      };
    }

    return {
      logged_in: true,
      opened: true,
      active_tab_id: tab.id,
      url: pageState.url,
      username: username ? `@${username.replace(/^@/, "")}` : null,
      raw_username: username ? username.replace(/^@/, "") : null,
      has_create_button: Boolean(pageState.hasCreateBtn)
    };
  }

  // ==========================================================================
  // 3. 3-Tier Bulletproof File Binding Inside Instagram Web Dialogs
  // ==========================================================================

  async function igCaptureScreenshot(tabId, name) {
    const ok = await ensureDebuggerAttached(tabId);
    if (!ok) return null;
    try {
      const shot = await chrome.debugger.sendCommand({ tabId }, "Page.captureScreenshot", { format: "jpeg", quality: 76 });
      if (!shot || !shot.data) return null;
      const path = `~/ig-proof/${name}.jpg`;
      const r = await chrome.antigem.writeFile({ path, data: shot.data, encoding: "base64" });
      return (r && r.path) || path;
    } catch (_) {
      return null;
    } finally {
      await releaseDebugger(tabId);
    }
  }

  async function igBindFilesToInput(tabId, files, { inputExpr = null, preferDialog = true, coverOnly = false } = {}) {
    const filePaths = files.map((f) => f.path).filter(Boolean);
    if (!filePaths.length) return { ok: false, error: "no_file_paths" };

    let totalBytes = 0;
    for (const f of files) {
      let sz = f.size || 0;
      if (!sz && chrome.antigem && chrome.antigem.stat) {
        sz = (await chrome.antigem.stat({ path: f.path }).catch(() => ({}))).size || 0;
      }
      totalBytes += sz;
    }

    // Tier 1: CDP DOM.setFileInputFiles (works for ANY video/photo size, Android & Desktop, zero base64 crash!)
    const expr = inputExpr || (coverOnly
      ? `(() => {
          const dlg = [...document.querySelectorAll('div[role="dialog"]')].pop() || document;
          const all = [...dlg.querySelectorAll('input[type="file"]')];
          return all.find(i => /image/i.test(i.accept || "") && !/video/i.test(i.accept || "")) || all[all.length - 1] || null;
        })()`
      : `(() => {
          const dlg = ${preferDialog ? "[...document.querySelectorAll('div[role=\"dialog\"]')].pop() || document" : "document"};
          const all = [...dlg.querySelectorAll('input[type="file"]')];
          return all.find(i => i.multiple || /image|video/i.test(i.accept || "")) || all[all.length - 1] || null;
        })()`);

    const attached = await ensureDebuggerAttached(tabId);
    if (attached) {
      try {
        await igCdp(tabId, "DOM.enable", {}).catch(() => {});
        const evalObj = await igCdp(tabId, "Runtime.evaluate", { expression: expr, returnByValue: false });
        const objectId = evalObj && evalObj.result && evalObj.result.objectId;
        if (objectId) {
          const metaRes = await igCdp(tabId, "Runtime.callFunctionOn", {
            objectId,
            functionDeclaration: "function(){ return { multiple: Boolean(this.multiple), accept: this.accept || '' }; }",
            returnByValue: true
          }).catch(() => null);
          const meta = (metaRes && metaRes.result && metaRes.result.value) || {};
          const bindPaths = meta.multiple ? filePaths : [filePaths[0]];
          await igCdp(tabId, "DOM.setFileInputFiles", { objectId, files: bindPaths });
          const check = await igCdp(tabId, "Runtime.callFunctionOn", {
            objectId,
            functionDeclaration: "function(){ const f = this.files && this.files[0]; const cnt = this.files ? this.files.length : 0; const sz = f ? f.size : 0; if (cnt > 0 && sz > 0 && !this.isConnected) { try { this.dispatchEvent(new Event('input', { bubbles: true, composed: true })); this.dispatchEvent(new Event('change', { bubbles: true, composed: true })); } catch (_) {} } return { count: cnt, size: sz }; }",
            returnByValue: true
          }).catch(() => null);
          const val = check && check.result && check.result.value;
          if (val && val.count > 0 && val.size > 0) {
            return { ok: true, method: "cdp_dom_set_files", count: val.count, multiple: Boolean(meta.multiple) };
          }
          if (val && val.count > 0 && val.size === 0) {
            await igCdp(tabId, "Runtime.callFunctionOn", {
              objectId,
              functionDeclaration: "function(){ try { this.value = ''; } catch (_) {} }",
              returnByValue: true
            }).catch(() => {});
          }
        }
      } catch (_) {}
      finally {
        await releaseDebugger(tabId);
      }
    }

    // Tier 2: AntiGem native uploadFiles (handles large videos cleanly on Android WebView!)
    if (chrome.antigem && typeof chrome.antigem.uploadFiles === "function") {
      const sel = coverOnly
        ? 'div[role="dialog"] input[type="file"][accept*="image"]'
        : 'div[role="dialog"] input[type="file"]';
      const up = await igWithBlockerPass(tabId, () =>
        chrome.antigem.uploadFiles({ tabId, files: filePaths, selector: sel, method: "auto", timeoutMs: 18000 })
      ).catch((e) => ({ error: e.message }));
      if (up && !up.error) {
        return { ok: true, method: `antigem_${up.method || "auto"}`, count: filePaths.length };
      }
    }

    // Tier 3: 1 MiB chunked base64 DataTransfer (<=18 MiB fallback)
    if (totalBytes <= IG_BIG_FILE && chrome.antigem && typeof chrome.antigem.readFile === "function") {
      await igExec(tabId, () => { window.__agIgBuf = []; });
      for (let i = 0; i < files.length; i++) {
        const raw = await chrome.antigem.readFile({ path: files[i].path, encoding: "base64" });
        const b64 = typeof raw === "string" ? raw : raw && raw.data;
        if (!b64) continue;
        for (let off = 0; off < b64.length; off += IG_CHUNK) {
          const part = b64.slice(off, off + IG_CHUNK);
          await igExec(tabId, (idx, p) => {
            const bin = atob(p);
            const u = new Uint8Array(bin.length);
            for (let k = 0; k < bin.length; k++) u[k] = bin.charCodeAt(k);
            (window.__agIgBuf[idx] = window.__agIgBuf[idx] || []).push(u);
          }, [i, part]);
        }
      }
      const pushed = await igExec(tabId, (meta, isCover) => {
        const dlg = [...document.querySelectorAll('div[role="dialog"]')].pop() || document;
        const all = [...dlg.querySelectorAll('input[type="file"]')];
        const inp = isCover
          ? (window.__agIgCoverInp || all.find((i) => /image/i.test(i.accept || "") && !/video/i.test(i.accept || "")) || all[all.length - 1])
          : (all.find((i) => i.multiple || /image|video/i.test(i.accept || "")) || all[all.length - 1]);
        if (!inp) return { ok: false, error: "no_file_input_found" };
        const dt = new DataTransfer();
        meta.forEach((m, i) => dt.items.add(new File(window.__agIgBuf[i] || [], m.filename, { type: m.mimeType, lastModified: Date.now() })));
        window.__agIgBuf = [];
        const pick = inp.multiple ? dt.files : (() => { const d = new DataTransfer(); d.items.add(dt.files[0]); return d.files; })();
        inp.files = pick;
        inp.dispatchEvent(new Event("input", { bubbles: true, composed: true }));
        inp.dispatchEvent(new Event("change", { bubbles: true, composed: true }));
        return { ok: true, method: "chunked_datatransfer", count: inp.files.length };
      }, [files.map((f) => ({ filename: f.filename, mimeType: f.mimeType })), coverOnly]);
      if (pushed && pushed.ok) return pushed;
    }

    return { ok: false, error: "all_upload_tiers_failed" };
  }

  // ==========================================================================
  // 4. Instagram Web Create Modal Steps (Open -> Media -> Crop -> Cover -> Caption/SEO -> Share)
  // ==========================================================================

  async function igOpenCreateModal(tabId) {
    await igEnsureHumanHelpers(tabId);
    // Check if Create dialog is already open on the initial file-picker step
    const dlgState = await igExec(tabId, () => {
      const dlgs = [...document.querySelectorAll('div[role="dialog"]')].filter((d) => d.getBoundingClientRect().width > 80);
      const picker = dlgs.find((d) => /create new post|drag photos and videos|select from computer/i.test(d.innerText || "") && Boolean(d.querySelector('input[type="file"]')));
      if (picker) return { status: "ready" };
      const stale = dlgs.find((d) => /crop|edit|create new (post|reel)|share/i.test(d.innerText || ""));
      return stale ? { status: "stale" } : { status: "none" };
    });
    if (dlgState && dlgState.status === "ready") return { ok: true, already_open: true };

    // Self-heal stale half-open Create modal from an earlier dry_run / cancelled upload!
    if (dlgState && dlgState.status === "stale") {
      await igExec(tabId, () => {
        const tap = (el) => (typeof window.__agHumanTap === "function" ? window.__agHumanTap(el) : el.click());
        const closeSvg = document.querySelector('svg[aria-label="Close"]');
        if (closeSvg) tap(closeSvg.closest('button,div[role="button"]') || closeSvg.parentElement);
      }).catch(() => {});
      await humanPause(260, 440);
      await igExec(tabId, () => {
        const tap = (el) => (typeof window.__agHumanTap === "function" ? window.__agHumanTap(el) : el.click());
        const discard = [...document.querySelectorAll('div[role="dialog"] button, div[role="dialog"] div[role="button"]')].find((b) =>
          /^Discard$/i.test((b.innerText || "").trim())
        );
        if (discard) tap(discard);
      }).catch(() => {});
      await humanPause(260, 440);
    }

    for (let attempt = 0; attempt < 5; attempt++) {
      await igDismissBenignPopups(tabId);
      const clicked = await igExec(tabId, () => {
        const tap = (el) => (typeof window.__agHumanTap === "function" ? window.__agHumanTap(el) : el.click());
        const vis = (el) => {
          const r = el.getBoundingClientRect();
          return r.width > 4 && r.height > 4 && getComputedStyle(el).visibility !== "hidden";
        };
        // Primary: Works on Desktop, Phone Desktop Mode (980px collapsed icon-only rail), & Mobile nav!
        const svg = [...document.querySelectorAll('svg[aria-label="New post"], svg[aria-label="Create"], svg[aria-label="New Post"]')].find(vis);
        if (svg) {
          const btn = svg.closest('a,button,div[role="button"]') || svg.parentElement;
          if (btn) { tap(btn); return { clicked: true, via: svg.getAttribute("aria-label") }; }
        }
        // Secondary: direct /create/ link or aria-label on nav control
        const ariaBtn = [...document.querySelectorAll('a[href*="/create"], [aria-label="New post"], [aria-label="Create"]')].find(vis);
        if (ariaBtn) {
          tap(ariaBtn);
          return { clicked: true, via: "aria_create" };
        }
        // Fallback: text label "Create" or "New post" in nav/sidebar
        const navEl = [...document.querySelectorAll('a,button,div[role="button"],span')].filter(vis).find((el) =>
          /^(Create|New post)$/i.test((el.innerText || el.getAttribute("aria-label") || "").trim())
        );
        if (navEl) {
          const btn = navEl.closest('a,button,div[role="button"]') || navEl;
          tap(btn);
          return { clicked: true, via: "text_create" };
        }
        return { clicked: false };
      });

      if (clicked && clicked.clicked) {
        await humanPause(240, 420);
        // If clicking "Create" opened a sub-menu (Post / Live video / Ad / AI), tap "Post"
        await igExec(tabId, () => {
          const tap = (el) => (typeof window.__agHumanTap === "function" ? window.__agHumanTap(el) : el.click());
          const items = [...document.querySelectorAll('div[role="menuitem"],a[role="link"],button,div[role="button"],span')].filter((el) => {
            const r = el.getBoundingClientRect();
            return r.width > 10 && r.height > 10 && /^(Post|Create post)$/i.test((el.innerText || "").trim());
          });
          const pick = items.find((el) => !el.closest("article") && !el.closest("header"));
          if (pick) { tap(pick.closest('a,button,div[role="button"],div[role="menuitem"]') || pick); return true; }
          return false;
        }).catch(() => {});

        const opened = await igWaitFor(tabId, () => {
          const dlg = [...document.querySelectorAll('div[role="dialog"]')].find((d) =>
            /create new post|select from computer|drag photos|crop/i.test(d.innerText || "") || Boolean(d.querySelector('input[type="file"]'))
          );
          return dlg ? { ok: true } : null;
        }, [], 7000, 220);
        if (opened && opened.ok) return { ok: true, via: clicked.via };
      }
      await humanPause(350, 620);
    }
    throw new Error("Could not open Instagram's 'Create new post' modal. Make sure instagram.com is in Desktop layout (or Phone Desktop Mode) and refresh the tab.");
  }

  async function igClickDialogHeaderButton(tabId, labelRegex) {
    await igEnsureHumanHelpers(tabId);
    return await igExec(tabId, (src) => {
      const tap = (el) => (typeof window.__agHumanTap === "function" ? window.__agHumanTap(el) : el.click());
      const re = new RegExp(src, "i");
      const dlgs = [...document.querySelectorAll('div[role="dialog"]')].filter((d) => d.getBoundingClientRect().width > 80);
      const dlg = dlgs[dlgs.length - 1] || document;
      const btns = [...dlg.querySelectorAll('div[role="button"],button')].filter((b) => {
        const r = b.getBoundingClientRect();
        return r.width > 4 && r.height > 4 && b.getAttribute("aria-disabled") !== "true" && !b.disabled;
      });
      // Header action buttons (Next / Share / Done) sit near the top-right of the Create dialog
      const matches = btns.filter((b) => re.test((b.innerText || b.getAttribute("aria-label") || "").trim()));
      matches.sort((a, b) => a.getBoundingClientRect().top - b.getBoundingClientRect().top);
      const pick = matches[0];
      if (!pick) return { clicked: false };
      tap(pick);
      return { clicked: true, label: (pick.innerText || "").trim() };
    }, [labelRegex]);
  }

  async function igSelectAspectCrop(tabId, aspectCrop = "original") {
    await igEnsureHumanHelpers(tabId);
    const mode = String(aspectCrop || "original").toLowerCase();
    const labelMap = {
      original: "^Original$",
      "9:16": "^(9:16|Original)$",
      "4:5": "^4:5$",
      portrait: "^4:5$",
      "1:1": "^1:1$",
      square: "^1:1$",
      "16:9": "^16:9$",
      landscape: "^16:9$"
    };
    const wantRe = labelMap[mode] || "^Original$";

    // Tap "Select crop" icon button inside Create modal
    const openedCrop = await igExec(tabId, () => {
      const tap = (el) => (typeof window.__agHumanTap === "function" ? window.__agHumanTap(el) : el.click());
      const dlg = [...document.querySelectorAll('div[role="dialog"]')].pop() || document;
      const svg = dlg.querySelector('svg[aria-label="Select crop"], svg[aria-label*="crop" i]');
      const btn = svg ? (svg.closest('button,div[role="button"]') || svg.parentElement) : [...dlg.querySelectorAll('button,div[role="button"]')].find((b) => /select crop/i.test(b.getAttribute("aria-label") || ""));
      if (!btn) return false;
      tap(btn);
      return true;
    }).catch(() => false);

    if (!openedCrop) return { applied: false, reason: "crop_control_not_shown" };
    await humanPause(220, 400);

    const picked = await igExec(tabId, (src) => {
      const tap = (el) => (typeof window.__agHumanTap === "function" ? window.__agHumanTap(el) : el.click());
      const re = new RegExp(src, "i");
      const dlg = [...document.querySelectorAll('div[role="dialog"]')].pop() || document;
      const btns = [...dlg.querySelectorAll('button,div[role="button"],span')].filter((b) => {
        const r = b.getBoundingClientRect();
        return r.width > 4 && r.height > 4 && re.test((b.innerText || b.getAttribute("aria-label") || "").trim());
      });
      const hit = btns[0];
      if (!hit) return false;
      tap(hit.closest('button,div[role="button"]') || hit);
      return true;
    }, [wantRe]).catch(() => false);

    await humanPause(180, 320);
    return { applied: Boolean(picked), mode };
  }

  async function igUploadReelCover(tabId, coverPath) {
    const coverFile = await resolveLocalFile(coverPath, false);

    // Wait briefly for the Cover photo section to mount on Instagram's Reel Edit step
    const hasCoverSection = await igWaitFor(tabId, () => {
      const dlg = [...document.querySelectorAll('div[role="dialog"]')].pop() || document;
      const txt = dlg.innerText || "";
      return /cover photo|select from computer|trim|sound/i.test(txt) ? { ok: true } : null;
    }, [], 12000, 500);

    if (!hasCoverSection) {
      return { ok: false, applied: false, status: "cover_panel_not_visible" };
    }

    // Install click interceptor so clicking "Select from computer" captures the exact cover <input type="file">
    await igExec(tabId, () => {
      window.__agIgCoverInp = null;
      if (!window.__agIgOrigInpClick) window.__agIgOrigInpClick = HTMLInputElement.prototype.click;
      HTMLInputElement.prototype.click = function (...a) {
        if (this.type === "file") { window.__agIgCoverInp = this; return; }
        return window.__agIgOrigInpClick.apply(this, a);
      };
    });

    try {
      // Ensure "Cover photo" tab is active if Instagram split Cover/Trim into tabs
      await igEnsureHumanHelpers(tabId);
      await igExec(tabId, () => {
        const tap = (el) => (typeof window.__agHumanTap === "function" ? window.__agHumanTap(el) : el.click());
        const dlg = [...document.querySelectorAll('div[role="dialog"]')].pop() || document;
        const tab = [...dlg.querySelectorAll('[role="tab"],button,div[role="button"]')].find((el) =>
          /^Cover photo$/i.test((el.innerText || "").trim()) && el.getAttribute("aria-selected") !== "true"
        );
        if (tab) tap(tab);
      }).catch(() => {});
      await humanPause(180, 320);

      const clickedBtn = await igExec(tabId, () => {
        const tap = (el) => (typeof window.__agHumanTap === "function" ? window.__agHumanTap(el) : el.click());
        const dlg = [...document.querySelectorAll('div[role="dialog"]')].pop() || document;
        const btn = [...dlg.querySelectorAll('button,div[role="button"],label,span')].find((el) =>
          /select from computer|upload cover|choose cover/i.test((el.innerText || el.getAttribute("aria-label") || "").trim())
        );
        if (!btn) return false;
        tap(btn.closest('button,div[role="button"],label') || btn);
        return true;
      });
      if (!clickedBtn) return { ok: false, applied: false, status: "cover_button_not_found" };

      await humanPause(260, 460);
      const bindRes = await igBindFilesToInput(tabId, [coverFile], {
        inputExpr: `window.__agIgCoverInp || (() => {
          const dlg = [...document.querySelectorAll('div[role="dialog"]')].pop() || document;
          const all = [...dlg.querySelectorAll('input[type="file"]')];
          return all.find(i => /image/i.test(i.accept || "") && !/video/i.test(i.accept || "")) || all[all.length - 1] || null;
        })()`,
        coverOnly: true
      });
      await humanPause(450, 750);
      return { ok: Boolean(bindRes && bindRes.ok), applied: Boolean(bindRes && bindRes.ok), method: bindRes && bindRes.method, status: bindRes && bindRes.ok ? "cover_uploaded" : "cover_upload_failed" };
    } finally {
      await igExec(tabId, () => {
        if (window.__agIgOrigInpClick) HTMLInputElement.prototype.click = window.__agIgOrigInpClick;
      }).catch(() => {});
    }
  }

  async function igWriteCaptionInDialog(tabId, captionText, { replace = false } = {}) {
    if (!captionText) return { ok: true, skipped: true };
    const norm = (s) => String(s || "").replace(/[\u200B-\u200D\uFEFF]/g, "").replace(/\s+/g, " ").trim();
    const lines = captionText.split("\n").map((l) => l.trim()).filter(Boolean);
    const head = norm(lines[0] || "").slice(0, 40);
    const tail = norm(lines[lines.length - 1] || "").slice(-25);

    const findAndFocus = () =>
      igExec(tabId, () => {
        const dlgs = [...document.querySelectorAll('div[role="dialog"]')].filter((d) => d.getBoundingClientRect().width > 80);
        const dlg = dlgs[dlgs.length - 1] || document;
        const candidates = [
          'div[aria-label="Write a caption..."][contenteditable="true"]',
          'div[aria-label*="caption" i][contenteditable="true"]',
          'div[role="textbox"][contenteditable="true"]',
          'textarea[aria-label*="caption" i]',
          'textarea[placeholder*="caption" i]',
          'div[contenteditable="true"]'
        ];
        for (const sel of candidates) {
          const el = [...dlg.querySelectorAll(sel)].find((e) => {
            const r = e.getBoundingClientRect();
            const aria = (e.getAttribute("aria-label") || "").toLowerCase();
            return r.width > 40 && r.height > 18 && !/comment/i.test(aria) && !e.closest("article");
          });
          if (el) {
            document.querySelectorAll("[data-ag-ig-caption]").forEach((x) => x.removeAttribute("data-ag-ig-caption"));
            el.setAttribute("data-ag-ig-caption", "1");
            el.scrollIntoView({ block: "center" });
            el.click();
            el.focus();
            return { found: true, tag: el.tagName.toLowerCase() };
          }
        }
        return { found: false };
      });

    const focused = await findAndFocus();
    if (!focused || !focused.found) throw new Error("Instagram caption editor was not found inside the Create modal.");

    const readBox = async () =>
      norm(
        await igExec(tabId, () => {
          const el = document.querySelector("[data-ag-ig-caption]");
          return el ? (el.tagName === "TEXTAREA" ? el.value : el.innerText) || "" : "";
        }).catch(() => "")
      );

    // Strategy 1: Synthetic Clipboard Paste (preserves blank lines & Lexical paragraph nodes cleanly)
    await igExec(tabId, (t, shouldReplace) => {
      const el = document.querySelector("[data-ag-ig-caption]");
      if (!el) return;
      el.focus();
      if (el.tagName === "TEXTAREA") {
        const setter = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, "value").set;
        setter.call(el, t);
        el.dispatchEvent(new Event("input", { bubbles: true }));
        el.dispatchEvent(new Event("change", { bubbles: true }));
      } else {
        if (shouldReplace) {
          try {
            if (typeof window.getSelection === "function" && typeof document.createRange === "function") {
              const range = document.createRange();
              range.selectNodeContents(el);
              const sel = window.getSelection();
              if (sel) { sel.removeAllRanges(); sel.addRange(range); }
            }
          } catch (_) {}
          try { document.execCommand("selectAll", false, null); } catch (_) {}
        }
        const dt = new DataTransfer();
        dt.setData("text/plain", t);
        el.dispatchEvent(new ClipboardEvent("paste", { clipboardData: dt, bubbles: true, cancelable: true }));
      }
    }, [/#[^\s#]+$/.test(captionText) ? captionText + " " : captionText, Boolean(replace)]);

    await humanPause(550, 900);
    let current = await readBox();
    const expectedNorm = norm(captionText);
    const exactEnough = !replace || current === expectedNorm || current.length <= expectedNorm.length + 12;
    if (head && current.includes(head) && (!tail || current.includes(tail)) && exactEnough) {
      await igExec(tabId, () => document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }))).catch(() => {});
      return { ok: true, method: "clipboard_paste", verified: true };
    }

    // Strategy 2: CDP Keyboard Input (clears cleanly across macOS Cmd+A AND Linux/Win/Android Ctrl+A)
    const attached = await ensureDebuggerAttached(tabId);
    if (attached) {
      try {
        await findAndFocus();
        await igExec(tabId, () => {
          const el = document.querySelector("[data-ag-ig-caption]");
          if (!el) return;
          el.focus();
          try { document.execCommand("selectAll", false, null); } catch (_) {}
        }).catch(() => {});
        // Send both Ctrl+A (modifiers: 2) and Meta+A (modifiers: 4) before Backspace so both macOS and Linux/Android clear cleanly
        await igCdp(tabId, "Input.dispatchKeyEvent", { type: "keyDown", key: "a", code: "KeyA", modifiers: 2, windowsVirtualKeyCode: 65 });
        await igCdp(tabId, "Input.dispatchKeyEvent", { type: "keyUp", key: "a", code: "KeyA", modifiers: 2, windowsVirtualKeyCode: 65 });
        await igCdp(tabId, "Input.dispatchKeyEvent", { type: "keyDown", key: "a", code: "KeyA", modifiers: 4, windowsVirtualKeyCode: 65 });
        await igCdp(tabId, "Input.dispatchKeyEvent", { type: "keyUp", key: "a", code: "KeyA", modifiers: 4, windowsVirtualKeyCode: 65 });
        await igKey(tabId, "Backspace");
        const rawLines = captionText.split("\n");
        for (let i = 0; i < rawLines.length; i++) {
          let ln = rawLines[i];
          if (/#[^\s#]+$/.test(ln)) ln += " ";
          if (ln) await igCdp(tabId, "Input.insertText", { text: ln });
          if (i < rawLines.length - 1) {
            await igCdp(tabId, "Input.dispatchKeyEvent", { type: "keyDown", key: "Enter", code: "Enter", windowsVirtualKeyCode: 13, modifiers: 8 });
            await igCdp(tabId, "Input.dispatchKeyEvent", { type: "keyUp", key: "Enter", code: "Enter", windowsVirtualKeyCode: 13, modifiers: 8 });
          }
        }
        await igKey(tabId, "Escape");
        await humanPause(450, 750);
        current = await readBox();
        if (head && current.includes(head)) {
          return { ok: true, method: "cdp_keyboard", verified: true };
        }
      } finally {
        await releaseDebugger(tabId);
      }
    }

    throw new Error("Instagram caption could not be verified inside the Create modal.");
  }

  async function igFillLocation(tabId, locationQuery) {
    if (!locationQuery) return { applied: false, skipped: true };
    const filled = await igExec(tabId, (loc) => {
      const dlg = [...document.querySelectorAll('div[role="dialog"]')].pop() || document;
      const inp = dlg.querySelector('input[name="creation-location-input"], input[placeholder*="Add location" i], input[aria-label*="Add location" i]');
      if (!inp) return false;
      inp.scrollIntoView({ block: "center" });
      inp.focus();
      const setter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set;
      setter.call(inp, loc);
      inp.dispatchEvent(new Event("input", { bubbles: true }));
      return true;
    }, [locationQuery]);
    if (!filled) return { applied: false, reason: "location_input_not_found" };

    await humanPause(1100, 1600);
    const picked = await igExec(tabId, (query) => {
      const dlg = [...document.querySelectorAll('div[role="dialog"]')].pop() || document;
      const inp = dlg.querySelector('input[name="creation-location-input"], input[placeholder*="Add location" i], input[aria-label*="Add location" i]');
      const inpRect = inp ? inp.getBoundingClientRect() : null;
      const needle = String(query || "").split(",")[0].trim().toLowerCase();
      const opts = [...dlg.querySelectorAll('div[role="button"],button,li,[role="option"]')].filter((el) => {
        const r = el.getBoundingClientRect();
        const txt = (el.innerText || "").trim();
        return r.width > 60 && r.height > 20 && txt.length > 0 && !/^(Share|Back|Next|Accessibility|Advanced settings|Add location|Add collaborators)$/i.test(txt);
      });
      const locOpt =
        opts.find((el) => needle && (el.innerText || "").toLowerCase().includes(needle)) ||
        opts.find((el) => /location|km|miles|,/i.test(el.innerText || "")) ||
        (inpRect ? opts.find((el) => el.getBoundingClientRect().top >= inpRect.top && el.getBoundingClientRect().top <= inpRect.bottom + 240) : null);
      if (locOpt) { locOpt.click(); return (locOpt.innerText || "").split("\n")[0].trim(); }
      return null;
    }, [locationQuery]).catch(() => null);
    await humanPause(350, 600);
    return { applied: Boolean(picked), selected: picked || null };
  }

  async function igFillAltText(tabId, altTexts = []) {
    const list = (Array.isArray(altTexts) ? altTexts : [altTexts]).map((s) => String(s || "").trim()).filter(Boolean);
    if (!list.length) return { applied: false, skipped: true };

    // Expand Accessibility accordion inside Create dialog (human-tap + smooth scroll for Phone Desktop Mode)
    await igEnsureHumanHelpers(tabId);
    await igExec(tabId, () => {
      const tap = (el) => (typeof window.__agHumanTap === "function" ? window.__agHumanTap(el) : el.click());
      const dlg = [...document.querySelectorAll('div[role="dialog"]')].pop() || document;
      const btn = [...dlg.querySelectorAll('div[role="button"],button,span')].find((el) => /^Accessibility$/i.test((el.innerText || "").trim()));
      if (btn) tap(btn.closest('div[role="button"],button') || btn);
    }).catch(() => {});
    await humanPause(220, 400);

    const res = await igExec(tabId, (texts) => {
      const dlg = [...document.querySelectorAll('div[role="dialog"]')].pop() || document;
      const inputs = [...dlg.querySelectorAll('input[placeholder*="alt text" i], input[aria-label*="alt text" i], textarea[placeholder*="alt text" i], textarea[aria-label*="alt text" i]')];
      if (!inputs.length) return { applied: false, count: 0 };
      const inputSetter = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value").set;
      const areaSetter = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, "value").set;
      let n = 0;
      for (let i = 0; i < inputs.length; i++) {
        const val = texts[i] || texts[0];
        if (!val) continue;
        inputs[i].scrollIntoView({ block: "center" });
        inputs[i].focus();
        const setter = inputs[i].tagName === "TEXTAREA" ? areaSetter : inputSetter;
        setter.call(inputs[i], val.slice(0, 100));
        inputs[i].dispatchEvent(new Event("input", { bubbles: true }));
        inputs[i].dispatchEvent(new Event("change", { bubbles: true }));
        n++;
      }
      return { applied: n > 0, count: n };
    }, [list]);
    await humanPause(350, 600);
    return res || { applied: false, count: 0 };
  }

  async function igConfigureAdvancedSettings(tabId, { hideLikes = false, turnOffComments = false, shareToFeed = true } = {}) {
    if (!hideLikes && !turnOffComments && shareToFeed !== false) return { applied: false, skipped: true };
    await igEnsureHumanHelpers(tabId);
    await igExec(tabId, () => {
      const tap = (el) => (typeof window.__agHumanTap === "function" ? window.__agHumanTap(el) : el.click());
      const dlg = [...document.querySelectorAll('div[role="dialog"]')].pop() || document;
      const btn = [...dlg.querySelectorAll('div[role="button"],button,span')].find((el) => /^Advanced settings$/i.test((el.innerText || "").trim()));
      if (btn) tap(btn.closest('div[role="button"],button') || btn);
    }).catch(() => {});
    await humanPause(220, 400);

    return await igExec(tabId, (hl, tc, stf) => {
      const dlg = [...document.querySelectorAll('div[role="dialog"]')].pop() || document;
      const switches = [...dlg.querySelectorAll('input[type="checkbox"],[role="switch"]')];
      const toggled = [];
      const rowTextOf = (sw) => {
        const ownAria = sw.getAttribute("aria-label") || "";
        let cur = sw.parentElement;
        let text = ownAria;
        for (let depth = 0; depth < 6 && cur && cur !== dlg; depth++) {
          const t = (cur.innerText || "").trim();
          if (/hide like|turn off commenting|also share to feed|share to feed/i.test(t) && t.length < 320) {
            text = `${ownAria} ${t}`;
            break;
          }
          cur = cur.parentElement;
        }
        return text;
      };
      for (const sw of switches) {
        const box = rowTextOf(sw);
        const checked = sw.checked === true || sw.getAttribute("aria-checked") === "true";
        if (hl && /hide like and view counts/i.test(box) && !checked) { sw.click(); toggled.push("hide_likes"); }
        if (tc && /turn off commenting/i.test(box) && !checked) { sw.click(); toggled.push("turn_off_comments"); }
        if (stf === false && /also share to feed|share to feed/i.test(box) && checked) { sw.click(); toggled.push("share_to_feed_off"); }
      }
      return { applied: toggled.length > 0, toggled };
    }, [Boolean(hideLikes), Boolean(turnOffComments), shareToFeed]).catch(() => ({ applied: false }));
  }

  /**
   * Main Instagram Web Publisher (Single Photo, Carousel 2-10, or Reel + Custom Cover + SEO Alt Text).
   */
  async function igWebPublish(kind, args = {}) {
    const t0 = Date.now();
    const media = (args.media_paths || []).filter(Boolean);
    const files = [];
    for (const p of media) files.push(await resolveLocalFile(p, kind === "reel"));
    if (!files.length) throw new Error(`Instagram ${kind} requires at least one image or video file.`);
    if (files.length > 10) throw new Error("Instagram Carousels support a maximum of 10 photos/videos per post.");

    const login = await igCheckLogin({ openIfMissing: true, activateOnLoginNeeded: true });
    if (!login.logged_in) return login;

    const tabId = login.active_tab_id;
    return await igSession(tabId, `Publishing ${kind}`, async () => {
      const steps = [];
      await igAssertNotUserPaused(tabId);
      const restricted0 = await igScanRestriction(tabId);
      if (restricted0) {
        const err = new Error(restricted0);
        err.restriction = restricted0;
        throw err;
      }

      // Pre-validate custom cover BEFORE touching Instagram UI so uploads never abort mid-modal!
      const coverPath = args.cover_path || args.thumbnail_path || null;
      if (coverPath && (kind === "reel" || files.some((f) => isVideoPath(f.path)))) {
        await resolveLocalFile(coverPath, false);
      }

      // 1. Open Create Modal (auto-heals stale modal & supports Phone Desktop Mode icon rail!)
      await igInstallShield(tabId, { stage: "Opening Create modal", uploadActive: true });
      await igOpenCreateModal(tabId);
      steps.push("create_modal_opened");
      await humanPause(200, 360);

      // 2. Attach Media (1-10 files)
      await igAssertNotUserPaused(tabId);
      await igInstallShield(tabId, { stage: `Attaching ${files.length} file(s)`, uploadActive: true });
      const attached = await igBindFilesToInput(tabId, files, { preferDialog: true, coverOnly: false });
      if (!attached || !attached.ok) {
        throw new Error(`Could not attach media into Instagram Create modal (${(attached && attached.error) || "unknown"}).`);
      }
      steps.push(`media:${attached.method}(${attached.count})`);

      // Wait for Crop step ("Crop" header + enabled "Next" button) while auto-dismissing the
      // "Video posts are now shared as reels" info modal that pops ON TOP of the Crop dialog!
      const cropReady = await igWaitFor(tabId, () => {
        const tap = (el) => (typeof window.__agHumanTap === "function" ? window.__agHumanTap(el) : el.click());
        const dlgs = [...document.querySelectorAll('div[role="dialog"]')].filter((d) => d.getBoundingClientRect().width > 50);
        if (!dlgs.length) return null;
        for (const d of dlgs) {
          if (/video posts are now shared as reels|shared as reels|introducing reels/i.test(d.innerText || "")) {
            const okBtn = [...d.querySelectorAll('button,div[role="button"]')].find((b) => /^(OK|Got it)$/i.test((b.innerText || "").trim()));
            if (okBtn) { tap(okBtn); return null; }
          }
        }
        const top = dlgs[dlgs.length - 1];
        const hasNext = [...top.querySelectorAll('div[role="button"],button')].some((b) =>
          /^Next$/i.test((b.innerText || "").trim()) && b.getAttribute("aria-disabled") !== "true" && !b.disabled
        );
        return hasNext ? { ok: true } : null;
      }, [], 35000, 260);
      if (!cropReady) throw new Error("Instagram did not advance to the Crop preview step after attaching media.");
      await humanPause(220, 420);

      // Double-check no delayed "Video posts are now shared as reels" modal appeared
      await igDismissBenignPopups(tabId);

      // 3. Preserve Aspect Ratio Crop (defaults to Original so 4:5 photos & 9:16 Reels aren't cropped to 1:1!)
      const cropRes = await igSelectAspectCrop(tabId, args.aspect_crop || "original");
      steps.push(`crop:${cropRes.mode}${cropRes.applied ? "" : "_default"}`);

      // Tap Next -> Edit / Filters / Reel Cover Step
      await igAssertNotUserPaused(tabId);
      const next1 = await igClickDialogHeaderButton(tabId, "^Next$");
      if (!next1 || !next1.clicked) throw new Error("Could not click 'Next' on Instagram Crop step.");
      steps.push("step_edit");
      await humanPause(280, 520);

      // 4. Custom Reel Cover Upload (when Reel/Video + cover_path/thumbnail_path provided)
      let coverStatus = null;
      if (coverPath && (kind === "reel" || files.some((f) => isVideoPath(f.path)))) {
        await igInstallShield(tabId, { stage: "Uploading custom Reel cover", uploadActive: true });
        coverStatus = await igUploadReelCover(tabId, coverPath);
        steps.push(`cover:${coverStatus.status}`);
        await humanPause(260, 460);
      }

      // Tap Next -> Final Caption / SEO / Share Step
      await igAssertNotUserPaused(tabId);
      const next2 = await igClickDialogHeaderButton(tabId, "^Next$");
      if (!next2 || !next2.clicked) throw new Error("Could not click 'Next' on Instagram Edit step.");
      steps.push("step_caption_seo");

      // Wait for Caption box & enabled Share button
      const shareReady = await igWaitFor(tabId, () => {
        const dlg = [...document.querySelectorAll('div[role="dialog"]')].pop();
        if (!dlg) return null;
        const hasShare = [...dlg.querySelectorAll('div[role="button"],button')].some((b) =>
          /^Share$/i.test((b.innerText || "").trim()) && b.getAttribute("aria-disabled") !== "true" && !b.disabled
        );
        return hasShare ? { ok: true } : null;
      }, [], 20000, 240);
      if (!shareReady) throw new Error("Instagram Caption & Share screen did not appear.");
      await humanPause(220, 420);

      // 5. Populate Caption, Location, Accessibility Alt Text SEO, and Advanced Settings
      const caption = String(args.final_caption || args.caption || "").trim();
      if (caption) {
        await igInstallShield(tabId, { stage: "Writing formatted SEO caption", uploadActive: true });
        const capRes = await igWriteCaptionInDialog(tabId, caption);
        steps.push(`caption:${capRes.method}`);
        await humanPause(200, 380);
      }

      let locationRes = null;
      if (args.location) {
        locationRes = await igFillLocation(tabId, args.location);
        if (locationRes.applied) steps.push(`location:${locationRes.selected}`);
      }

      let altRes = null;
      const altInput = args.alt_texts || (args.alt_text ? [args.alt_text] : []);
      if (altInput.length) {
        altRes = await igFillAltText(tabId, altInput);
        if (altRes.applied) steps.push(`alt_text:${altRes.count}`);
      }

      if (args.hide_like_counts || args.turn_off_commenting || args.share_to_feed === false) {
        const adv = await igConfigureAdvancedSettings(tabId, {
          hideLikes: Boolean(args.hide_like_counts),
          turnOffComments: Boolean(args.turn_off_commenting),
          shareToFeed: args.share_to_feed !== false
        });
        if (adv.applied) steps.push(`advanced:${adv.toggled.join(",")}`);
      }

      // Final Restriction Check BEFORE clicking Share!
      const restrictedBefore = await igScanRestriction(tabId);
      if (restrictedBefore) {
        const err = new Error(restrictedBefore);
        err.restriction = restrictedBefore;
        throw err;
      }

      if (args.dry_run || args.save_draft) {
        const shot = await igCaptureScreenshot(tabId, `ig_${args.save_draft ? "draft_preview" : "dryrun"}_${Date.now()}`);
        return {
          success: true,
          dry_run: Boolean(args.dry_run),
          save_draft_preview: Boolean(args.save_draft),
          via: "instagram_web",
          kind,
          status: args.save_draft ? "draft_not_shared" : "dry_run",
          username: login.username,
          steps,
          cover: coverStatus || undefined,
          alt_text: altRes || undefined,
          location: locationRes || undefined,
          caption,
          screenshot: shot,
          show_user: shot ? `![Instagram Preview](${shot})` : undefined,
          note: args.save_draft ? "Stopped before clicking Share so this Reel was NOT published live. Connect Meta Business Suite for server-side Draft saving." : undefined,
          ms: Date.now() - t0
        };
      }

      // 6. Click Share & Wait Calmly for Instagram Server Confirmation
      await igAssertNotUserPaused(tabId);
      await igInstallShield(tabId, { stage: "Sharing & waiting for confirmation", uploadActive: true });
      const shared = await igClickDialogHeaderButton(tabId, "^Share$");
      if (!shared || !shared.clicked) throw new Error("Could not click Instagram 'Share' button.");
      steps.push("share_clicked");

      const done = await igWaitFor(tabId, () => {
        const dlgs = [...document.querySelectorAll('div[role="dialog"]')].filter((d) => d.getBoundingClientRect().width > 50);
        const text = dlgs.map((d) => d.innerText || "").join("\n");
        if (/your (post|reel) has been shared|post shared|reel shared/i.test(text)) {
          return { ok: true, confirmed: true, text: text.slice(0, 160) };
        }
        if (/couldn['’]t be shared|something went wrong|try again later|we restrict/i.test(text)) {
          return { ok: true, error: text.slice(0, 200) };
        }
        return null;
      }, [], kind === "reel" ? 180000 : 90000, 1200);

      const restrictedAfter = await igScanRestriction(tabId);
      if (restrictedAfter) {
        const err = new Error(restrictedAfter);
        err.restriction = restrictedAfter;
        err.submitted = true;
        throw err;
      }
      if (done && done.error) {
        const err = new Error(`Instagram reported: ${done.error}`);
        err.submitted = true;
        throw err;
      }
      if (!done) {
        const err = new Error("Share was clicked, but Instagram did not show the confirmation banner yet. Check your Instagram profile before retrying.");
        err.submitted = true;
        throw err;
      }

      // Close confirmation dialog cleanly
      await igExec(tabId, () => {
        const closeSvg = document.querySelector('svg[aria-label="Close"]');
        if (closeSvg) (closeSvg.closest('button,div[role="button"]') || closeSvg.parentElement)?.click();
      }).catch(() => {});
      await humanPause(900, 1400);

      // 7. Proof Screenshot on the user's Instagram profile grid!
      const proof = await igCaptureProfileProof(tabId, login.raw_username, kind).catch((e) => ({ ok: false, error: e.message }));
      return {
        success: true,
        via: "instagram_web",
        kind,
        status: "published",
        username: login.username,
        caption,
        cover: coverStatus || undefined,
        alt_text: altRes || undefined,
        location: locationRes || undefined,
        steps,
        confirmation: (done && done.text) || "shared",
        proof,
        show_user: proof && proof.screenshot ? `![Instagram published proof](${proof.screenshot})` : undefined,
        ms: Date.now() - t0
      };
    });
  }

  async function igCaptureProfileProof(tabId, rawUsername, kind = "post") {
    const stamp = new Date().toISOString().replace(/[:.]/g, "-").slice(0, 19);
    const targetUrl = rawUsername
      ? `${IG_ORIGIN}/${rawUsername}/${kind === "reel" ? "reels/" : ""}`
      : IG_HOME_URL;
    await chrome.tabs.update(tabId, { url: targetUrl, active: true }).catch(() => {});
    await waitForTabComplete(tabId, 20000).catch(() => {});
    await humanPause(1800, 2600);
    const postLink = await igExec(tabId, () => {
      const a = document.querySelector('main a[href*="/p/"], main a[href*="/reel/"]');
      return a ? a.href : null;
    }).catch(() => null);
    const shot = await igCaptureScreenshot(tabId, `ig_${kind}_${stamp}`);
    return { ok: Boolean(shot), profile_url: targetUrl, latest_post_url: postLink, screenshot: shot };
  }

  // ==========================================================================
  // 5. Own-Account Content Management: Profile Reader, Edit, Delete, Comments, Insights
  // ==========================================================================

  async function igWebInspectProfile({ username = "" } = {}) {
    const login = await igCheckLogin({ openIfMissing: true, activateOnLoginNeeded: true });
    if (!login.logged_in) return login;
    const handle = String(username || login.raw_username || "").replace(/^@/, "").trim();
    if (!handle) {
      return {
        success: false,
        needs_user_input: true,
        action_required: "USERNAME_REQUIRED",
        user_message: "Instagram is logged in, but I could not detect your @username automatically. Please share your Instagram @username."
      };
    }
    const tabId = login.active_tab_id;
    const url = `${IG_ORIGIN}/${handle}/`;
    await chrome.tabs.update(tabId, { url, active: true });
    await waitForTabComplete(tabId, 20000).catch(() => {});
    await humanPause(1400, 2100);

    const data = await igExec(tabId, () => {
      const header = document.querySelector("header") || document.body;
      const text = (header.innerText || "").trim();
      const lines = text.split("\n").map((l) => l.trim()).filter(Boolean);
      const posts = [...document.querySelectorAll('main a[href*="/p/"], main a[href*="/reel/"]')].slice(0, 12).map((a) => {
        const img = a.querySelector("img");
        return {
          url: a.href,
          is_reel: a.href.includes("/reel/"),
          alt: img ? (img.alt || "").slice(0, 140) : ""
        };
      });
      const statsMatch = {
        posts: (text.match(/([\d.,]+[KMB]?)\s+posts/i) || [])[1] || null,
        followers: (text.match(/([\d.,]+[KMB]?)\s+followers/i) || [])[1] || null,
        following: (text.match(/([\d.,]+[KMB]?)\s+following/i) || [])[1] || null
      };
      const linkEl = header.querySelector('a[href^="https://l.instagram.com"], a[rel*="nofollow"]');
      return {
        url: location.href,
        header_lines: lines.slice(0, 15),
        stats: statsMatch,
        has_link_in_bio: Boolean(linkEl),
        recent_posts: posts
      };
    });

    return { success: true, username: `@${handle}`, ...data };
  }

  async function igWebEditPost({ post_url, new_caption }) {
    if (!post_url || !isInstagramUrl(post_url)) {
      return { success: false, needs_user_input: true, action_required: "POST_URL_REQUIRED", user_message: "Please provide the Instagram post or Reel URL you want to edit." };
    }
    if (!new_caption) {
      return { success: false, needs_user_input: true, action_required: "CAPTION_REQUIRED", user_message: "Please tell me the new caption text you want to save on this post." };
    }
    const login = await igCheckLogin({ openIfMissing: true, activateOnLoginNeeded: true });
    if (!login.logged_in) return login;
    const tabId = login.active_tab_id;

    return await igSession(tabId, "Editing Instagram post", async () => {
      await chrome.tabs.update(tabId, { url: post_url, active: true });
      await waitForTabComplete(tabId, 20000).catch(() => {});
      await humanPause(1200, 1800);

      // Click "..." More options menu
      const menuOpened = await igExec(tabId, () => {
        const svg = document.querySelector('svg[aria-label="More options"]');
        if (!svg) return false;
        (svg.closest('button,div[role="button"]') || svg.parentElement)?.click();
        return true;
      });
      if (!menuOpened) throw new Error("Could not find the 'More options' (...) menu on this post.");
      await humanPause(550, 900);

      const editClicked = await igExec(tabId, () => {
        const btn = [...document.querySelectorAll('div[role="dialog"] button, div[role="dialog"] div[role="button"]')].find((b) => /^Edit$/i.test((b.innerText || "").trim()));
        if (!btn) return false;
        btn.click();
        return true;
      });
      if (!editClicked) throw new Error("'Edit' option not found — make sure you own this Instagram post.");
      await humanPause(800, 1300);

      await igWriteCaptionInDialog(tabId, new_caption, { replace: true });
      await humanPause(500, 800);

      const saved = await igClickDialogHeaderButton(tabId, "^Done$");
      if (!saved || !saved.clicked) throw new Error("Could not click 'Done' to save the edited caption.");
      await humanPause(1200, 1800);
      const shot = await igCaptureScreenshot(tabId, `ig_edited_${Date.now()}`);
      return { success: true, post_url, status: "updated", screenshot: shot, show_user: shot ? `![Edited Post Proof](${shot})` : undefined };
    });
  }

  async function igWebDeletePost({ post_url, confirm_delete }) {
    if (!post_url || !isInstagramUrl(post_url)) {
      return { success: false, needs_user_input: true, action_required: "POST_URL_REQUIRED", user_message: "Please provide the Instagram post URL to delete." };
    }
    if (!confirm_delete) {
      return {
        success: false,
        needs_user_input: true,
        action_required: "DELETE_CONFIRMATION_REQUIRED",
        user_message: `Please confirm that you want to permanently delete ${post_url} (pass confirm_delete: true).`
      };
    }
    const login = await igCheckLogin({ openIfMissing: true, activateOnLoginNeeded: true });
    if (!login.logged_in) return login;
    const tabId = login.active_tab_id;

    return await igSession(tabId, "Deleting Instagram post", async () => {
      await chrome.tabs.update(tabId, { url: post_url, active: true });
      await waitForTabComplete(tabId, 20000).catch(() => {});
      await humanPause(1200, 1800);

      const menuOpened = await igExec(tabId, () => {
        const svg = document.querySelector('svg[aria-label="More options"]');
        if (!svg) return false;
        (svg.closest('button,div[role="button"]') || svg.parentElement)?.click();
        return true;
      });
      if (!menuOpened) throw new Error("Could not open More options (...) on this post.");
      await humanPause(550, 900);

      const delClicked = await igExec(tabId, () => {
        const btn = [...document.querySelectorAll('div[role="dialog"] button, div[role="dialog"] div[role="button"]')].find((b) => /^Delete$/i.test((b.innerText || "").trim()));
        if (!btn) return false;
        btn.click();
        return true;
      });
      if (!delClicked) throw new Error("'Delete' button not found — verify you own this post.");
      await humanPause(700, 1100);

      // Confirm second "Delete" prompt
      const confirmed = await igExec(tabId, () => {
        const btns = [...document.querySelectorAll('div[role="dialog"] button, div[role="dialog"] div[role="button"]')].filter((b) => /^Delete$/i.test((b.innerText || "").trim()));
        const pick = btns[btns.length - 1];
        if (!pick) return false;
        pick.click();
        return true;
      });
      if (!confirmed) throw new Error("Could not click confirmation 'Delete' button.");
      await humanPause(1500, 2200);
      return { success: true, post_url, status: "deleted" };
    });
  }

  async function igWebComments({ action = "list", post_url = "", text = "", reply_to_username = "" }) {
    if (!post_url || !isInstagramUrl(post_url)) {
      return { success: false, needs_user_input: true, action_required: "POST_URL_REQUIRED", user_message: "Please share the URL of your Instagram post so I can read or reply to comments." };
    }
    const login = await igCheckLogin({ openIfMissing: true, activateOnLoginNeeded: true });
    if (!login.logged_in) return login;
    const tabId = login.active_tab_id;

    await chrome.tabs.update(tabId, { url: post_url, active: true });
    await waitForTabComplete(tabId, 20000).catch(() => {});
    await humanPause(1200, 1800);

    const restricted = await igScanRestriction(tabId);
    if (restricted) {
      const err = new Error(restricted);
      err.restriction = restricted;
      throw err;
    }

    if (action === "list" || action === "read") {
      const comments = await igExec(tabId, () => {
        const items = [];
        const nodes = [...document.querySelectorAll('ul li, div[role="button"]')];
        const seen = new Set();
        for (const li of document.querySelectorAll("ul > div, ul li")) {
          const txt = (li.innerText || "").trim();
          if (!txt || txt.length < 3 || txt.length > 600 || seen.has(txt)) continue;
          const a = li.querySelector('a[href^="/"]');
          const user = a ? (a.getAttribute("href") || "").replace(/^\/+|\/+$/g, "") : "";
          if (!user || user.includes("/")) continue;
          seen.add(txt);
          items.push({ username: `@${user}`, text: txt.replace(/\s+/g, " ").slice(0, 260) });
          if (items.length >= 25) break;
        }
        return items;
      });
      return { success: true, post_url, count: comments.length, comments };
    }

    if (!text || !String(text).trim()) {
      return { success: false, needs_user_input: true, action_required: "COMMENT_TEXT_REQUIRED", user_message: "Please tell me the exact reply text you want to post." };
    }

    return await igSession(tabId, "Posting reply on own post", async () => {
      // Optional: click Reply under a specific commenter's username
      if (reply_to_username) {
        const targetHandle = String(reply_to_username).replace(/^@/, "").toLowerCase();
        await igExec(tabId, (handle) => {
          for (const li of document.querySelectorAll("ul > div, ul li")) {
            const a = li.querySelector(`a[href="/${handle}/"]`);
            if (a) {
              const rep = [...li.querySelectorAll('button,span,div[role="button"]')].find((b) => /^Reply$/i.test((b.innerText || "").trim()));
              if (rep) { rep.click(); return true; }
            }
          }
          return false;
        }, [targetHandle]);
        await humanPause(500, 850);
      }

      const typed = await igExec(tabId, (msg) => {
        const box = document.querySelector('textarea[aria-label*="Add a comment" i], textarea[placeholder*="Add a comment" i], form textarea');
        if (!box) return false;
        box.scrollIntoView({ block: "center" });
        box.focus();
        const setter = Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype, "value").set;
        const prefix = box.value && box.value.trim().startsWith("@") ? box.value.trim() + " " : "";
        setter.call(box, prefix + msg);
        box.dispatchEvent(new Event("input", { bubbles: true }));
        box.dispatchEvent(new Event("change", { bubbles: true }));
        return true;
      }, [String(text).trim()]);
      if (!typed) throw new Error("Could not find the comment input box on this post.");
      await humanPause(600, 1000);

      const posted = await igExec(tabId, () => {
        const form = document.querySelector('form');
        const btn = form && [...form.querySelectorAll('div[role="button"],button[type="submit"],button')].find((b) => /^Post$/i.test((b.innerText || "").trim()) && !b.disabled);
        if (!btn) return false;
        btn.click();
        return true;
      });
      if (!posted) throw new Error("Could not click 'Post' for the comment.");
      await humanPause(1400, 2000);

      const restrictedAfter = await igScanRestriction(tabId);
      if (restrictedAfter) {
        const err = new Error(restrictedAfter);
        err.restriction = restrictedAfter;
        throw err;
      }
      return { success: true, post_url, status: "comment_posted", text: String(text).trim() };
    });
  }

  async function igWebInspect(args = {}) {
    const url = args.url ? String(args.url) : null;
    const tab = await igEnsureTab({ targetUrl: url || IG_HOME_URL, activate: true, forceNavigate: Boolean(url) });
    if (args.wait_ms) await sleep(Math.min(12000, +args.wait_ms));
    const filter = args.filter || "";
    const data = await igExec(tab.id, (flt, max) => {
      const vis = (el) => {
        const b = el.getBoundingClientRect();
        const s = getComputedStyle(el);
        return b.width > 2 && b.height > 2 && s.visibility !== "hidden" && s.display !== "none";
      };
      const re = flt ? new RegExp(flt, "i") : null;
      const items = [];
      const sel = '[role="button"],button,a[href],[role="tab"],[role="menuitem"],[role="checkbox"],[role="switch"],input,textarea,[contenteditable="true"],[role="textbox"]';
      for (const el of document.querySelectorAll(sel)) {
        const isFile = el.tagName === "INPUT" && el.type === "file";
        if (!isFile && !vis(el)) continue;
        const label = (el.getAttribute("aria-label") || el.getAttribute("placeholder") || el.innerText || el.value || "").replace(/\s+/g, " ").trim().slice(0, 70);
        if (re && !re.test(label) && !isFile) continue;
        items.push({
          tag: el.tagName.toLowerCase(),
          role: el.getAttribute("role") || undefined,
          type: el.type || undefined,
          label,
          accept: isFile ? el.getAttribute("accept") : undefined,
          dlg: Boolean(el.closest('[role="dialog"]')) || undefined
        });
        if (items.length >= max) break;
      }
      const dialogs = [...document.querySelectorAll('[role="dialog"]')].filter(vis).map((d) => (d.innerText || "").replace(/\s+/g, " ").slice(0, 160));
      const touchCapable = "ontouchstart" in window || (navigator.maxTouchPoints || 0) > 0;
      const uaMobile = /Android|Mobile|iPhone|iPad/i.test(navigator.userAgent || "");
      const phoneDesktopMode = (touchCapable || uaMobile) && innerWidth >= 760;
      return {
        url: location.href,
        title: document.title,
        viewport: [innerWidth, innerHeight],
        phone_desktop_mode: phoneDesktopMode,
        sidebar_mode: innerWidth < 768 ? "mobile_bottom_bar" : innerWidth < 1264 ? "collapsed_icon_rail" : "expanded_desktop_rail",
        dialogs,
        items
      };
    }, [filter, Math.min(250, +args.max || 100)]);
    return { success: true, tab_id: tab.id, ...data };
  }

  async function igWebEval(args = {}) {
    const tab = await igEnsureTab({ targetUrl: args.url || IG_HOME_URL, activate: true, forceNavigate: Boolean(args.url) });
    const ok = await ensureDebuggerAttached(tab.id);
    if (!ok) throw new Error("Could not attach debugger to the Instagram tab.");
    try {
      const r = await igCdp(tab.id, "Runtime.evaluate", {
        expression: String(args.expression || "location.href"),
        returnByValue: true,
        awaitPromise: true,
        userGesture: true
      });
      if (r && r.exceptionDetails) throw new Error((r.exceptionDetails.exception && r.exceptionDetails.exception.description) || "eval failed");
      return { success: true, tab_id: tab.id, value: r && r.result ? (r.result.value !== undefined ? r.result.value : r.result.description) : null };
    } finally {
      await releaseDebugger(tab.id);
    }
  }

  global.InstagramWeb = {
    IG_ORIGIN,
    IG_HOME_URL,
    isInstagramUrl,
    igEnsureTab,
    igCheckLogin,
    igScanRestriction,
    igInstallShield,
    igRemoveShield,
    igCaptureScreenshot,
    igCaptureProfileProof,
    igWebPublish,
    igWebInspectProfile,
    igWebEditPost,
    igWebDeletePost,
    igWebComments,
    igWebInspect,
    igWebEval
  };
})(typeof self !== "undefined" ? self : globalThis);
