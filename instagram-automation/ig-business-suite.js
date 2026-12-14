/**
 * Meta Business Suite Instagram Engine (business.facebook.com) for instagram-automation (v1.1.0)
 *
 * Uses Meta's official Business Suite composer to publish & natively schedule Instagram
 * Feed Photos, Carousels (1-10), Reels (with custom Cover upload), and Stories for linked
 * Professional (Creator / Business) Instagram accounts.
 *
 * Key guarantees:
 * - Strictly selects the Instagram placement and unchecks Facebook unless crosspost_facebook: true.
 * - Uses Meta Business Suite's native Planner scheduler (15 min to 29 days ahead) so Meta publishes
 *   on its own servers — zero background bot activity at publish time!
 * - Tier 1 CDP DOM.setFileInputFiles + Tier 2 chrome.antigem.uploadFiles + Tier 3 1MiB chunked DataTransfer.
 * - Continuous Meta Warning / Restriction scan before & after submit.
 * - Locks screen cleanly during execution (busy + locked heartbeat) and captures proof screenshots.
 *
 * Loaded by worker.js via importScripts("ig-business-suite.js").
 * Relies on worker.js helpers: sleep, humanPause, getStorage, setStorage, waitForTabComplete,
 * resolveLocalFile, ensureDebuggerAttached, releaseDebugger, isVideoPath, IG_RESTRICTION_RE.
 */
(function (global) {
  "use strict";

  const BS_ORIGIN = "https://business.facebook.com";
  const BS_HOME_URL = `${BS_ORIGIN}/latest/home`;
  const BS_CHUNK = 1024 * 1024; // 1 MiB base64 IPC-safe chunk
  const BS_BIG_FILE = 18 * 1024 * 1024; // >18 MiB uses CDP or AntiGem native chooser
  let bsBatchDepth = 0;

  function isBusinessSuiteUrl(u) {
    return /^https:\/\/business\.facebook\.com\//i.test(String(u || ""));
  }

  function bsPathOf(u) {
    try {
      return new URL(u).pathname.replace(/\/+$/, "");
    } catch (_) {
      return "";
    }
  }

  async function bsExec(tabId, func, args = []) {
    const [r] = await chrome.scripting.executeScript({ world: "MAIN", target: { tabId }, func, args });
    return r ? r.result : undefined;
  }

  async function bsWaitFor(tabId, func, args = [], timeoutMs = 15000, every = 450) {
    const end = Date.now() + timeoutMs;
    let last = null;
    while (Date.now() < end) {
      last = await bsExec(tabId, func, args).catch(() => null);
      if (last && (last === true || last.ok)) return last;
      await sleep(every);
    }
    return last || null;
  }

  async function bsScanRestriction(tabId) {
    const text = await bsExec(tabId, () => {
      const boxes = [...document.querySelectorAll('[role="dialog"],[role="alert"],[role="alertdialog"]')]
        .filter((e) => e.getBoundingClientRect().width > 2)
        .map((e) => e.innerText || "")
        .join("\n");
      return (boxes + "\n" + location.href).slice(0, 6000);
    }).catch(() => "");
    const m = typeof IG_RESTRICTION_RE !== "undefined" ? IG_RESTRICTION_RE.exec(text) : null;
    return m ? m[0] : null;
  }

  async function bsLock(tabId, on) {
    try {
      if (chrome.antigem && chrome.antigem.automation) {
        await chrome.antigem.automation(on ? { tabId, busy: true, locked: true } : { tabId, locked: false, busy: false });
      }
    } catch (_) {}
  }

  async function bsSession(tabId, fn) {
    if (bsBatchDepth > 0) {
      const dbg = await ensureDebuggerAttached(tabId);
      try {
        return await fn(dbg);
      } finally {
        if (dbg) await releaseDebugger(tabId);
      }
    }
    await bsLock(tabId, true);
    const hb = setInterval(() => {
      if (chrome.antigem && chrome.antigem.automation) {
        chrome.antigem.automation({ tabId, busy: true }).catch(() => {});
      }
    }, 12000);
    const dbg = await ensureDebuggerAttached(tabId);
    try {
      return await fn(dbg);
    } finally {
      clearInterval(hb);
      if (dbg) await releaseDebugger(tabId);
      await bsLock(tabId, false);
    }
  }

  const bsCdp = (tabId, method, params = {}) => chrome.debugger.sendCommand({ tabId }, method, params);

  async function bsKey(tabId, key) {
    const map = { Enter: [13, "\r"], Tab: [9, ""], Escape: [27, ""], Backspace: [8, ""] };
    const [code, text] = map[key] || [0, ""];
    await bsCdp(tabId, "Input.dispatchKeyEvent", {
      type: "keyDown",
      key,
      code: key,
      windowsVirtualKeyCode: code,
      nativeVirtualKeyCode: code,
      text: text || undefined
    });
    await bsCdp(tabId, "Input.dispatchKeyEvent", {
      type: "keyUp",
      key,
      code: key,
      windowsVirtualKeyCode: code,
      nativeVirtualKeyCode: code
    });
  }

  async function bsClickByText(tabId, regexSrc, { scopeSel = "" } = {}) {
    return await bsExec(tabId, (src, scope) => {
      const re = new RegExp(src, "i");
      const vis = (el) => {
        const b = el.getBoundingClientRect();
        const s = getComputedStyle(el);
        return b.width > 2 && b.height > 2 && s.visibility !== "hidden" && s.display !== "none";
      };
      const root = (scope && document.querySelector(scope)) || document;
      const els = [...root.querySelectorAll('[role="button"],button,[role="tab"],[role="menuitem"],[role="radio"],[role="option"],[role="link"],a,label,[role="switch"],input[type="checkbox"],input[type="radio"]')].filter(vis);
      const txt = (el) => (el.getAttribute("aria-label") || el.innerText || "").replace(/[\u200B-\u200D\uFEFF]/g, "").replace(/\s+/g, " ").trim();
      const hits = els.filter((e) => re.test(txt(e)) && !e.closest('[aria-hidden="true"]'));
      const el = hits.find((e) => e.getAttribute("aria-disabled") !== "true" && !e.disabled) || hits[0];
      if (!el) return { clicked: false };
      if (el.getAttribute("aria-disabled") === "true" || el.disabled) return { clicked: false, disabled: true, label: txt(el) };
      const r0 = el.getBoundingClientRect();
      if (r0.top < 36 || r0.bottom > (window.innerHeight || 800) - 36) el.scrollIntoView({ block: "center", inline: "nearest" });
      const r = el.getBoundingClientRect();
      const cx = Math.round(r.left + r.width * (0.3 + Math.random() * 0.4));
      const cy = Math.round(r.top + r.height * (0.32 + Math.random() * 0.36));
      const c = { bubbles: true, cancelable: true, composed: true, clientX: cx, clientY: cy, view: window };
      if (typeof PointerEvent === "function") {
        el.dispatchEvent(new PointerEvent("pointerover", { ...c, pointerId: 1, isPrimary: true }));
        el.dispatchEvent(new PointerEvent("pointerdown", { ...c, pointerId: 1, isPrimary: true, buttons: 1 }));
      }
      if (typeof MouseEvent === "function") {
        el.dispatchEvent(new MouseEvent("mousedown", { ...c, buttons: 1 }));
        el.dispatchEvent(new MouseEvent("mouseup", c));
      }
      if (typeof PointerEvent === "function") el.dispatchEvent(new PointerEvent("pointerup", { ...c, pointerId: 1, isPrimary: true }));
      el.click();
      return { clicked: true, label: txt(el) };
    }, [regexSrc, scopeSel]);
  }

  async function bsClickLowest(tabId, regexSrc) {
    return await bsExec(tabId, (src) => {
      const re = new RegExp(src, "i");
      const els = [...document.querySelectorAll('[role="button"],button')].filter((b) => {
        const r = b.getBoundingClientRect();
        return r.width > 2 && !b.closest('[aria-hidden="true"]') && re.test((b.innerText || b.getAttribute("aria-label") || "").replace(/[\u200B-\u200D\uFEFF]/g, "").trim());
      });
      els.sort((a, b) => b.getBoundingClientRect().top - a.getBoundingClientRect().top);
      const el = els.find((b) => b.getAttribute("aria-disabled") !== "true" && !b.disabled);
      if (!el) return { clicked: false, found: els.length };
      const r0 = el.getBoundingClientRect();
      if (r0.top < 36 || r0.bottom > (window.innerHeight || 800) - 36) el.scrollIntoView({ block: "center", inline: "nearest" });
      const r = el.getBoundingClientRect();
      const cx = Math.round(r.left + r.width * (0.3 + Math.random() * 0.4));
      const cy = Math.round(r.top + r.height * (0.32 + Math.random() * 0.36));
      const c = { bubbles: true, cancelable: true, composed: true, clientX: cx, clientY: cy, view: window };
      if (typeof PointerEvent === "function") {
        el.dispatchEvent(new PointerEvent("pointerdown", { ...c, pointerId: 1, isPrimary: true, buttons: 1 }));
        el.dispatchEvent(new PointerEvent("pointerup", { ...c, pointerId: 1, isPrimary: true }));
      }
      if (typeof MouseEvent === "function") {
        el.dispatchEvent(new MouseEvent("mousedown", { ...c, buttons: 1 }));
        el.dispatchEvent(new MouseEvent("mouseup", c));
      }
      el.click();
      return { clicked: true, label: (el.innerText || "").trim() };
    }, [regexSrc]);
  }

  async function bsWaitEnabled(tabId, regexSrc, timeoutMs) {
    return await bsWaitFor(tabId, (src) => {
      const re = new RegExp(src, "i");
      const busy = /\b\d{1,2}%|Processing media|Uploading/i.test((document.querySelector('[role="main"]') || document.body).innerText);
      const ok = [...document.querySelectorAll('[role="button"],button')].some(
        (b) => b.getBoundingClientRect().width > 2 && !b.closest('[aria-hidden="true"]') && re.test((b.innerText || "").trim()) && b.getAttribute("aria-disabled") !== "true" && !b.disabled
      );
      return ok && !busy ? { ok: true } : { ok: false, busy };
    }, [regexSrc], timeoutMs, 800);
  }

  async function bsEnsureTab(url = BS_HOME_URL, { navigate = true, activate = true } = {}) {
    let tab = null;
    try {
      const tabs = await chrome.tabs.query({});
      tab = tabs.find((t) => isBusinessSuiteUrl(t.url || t.pendingUrl));
    } catch (_) {}
    if (!tab) {
      tab = await chrome.tabs.create({ url, active: activate });
      await waitForTabComplete(tab.id, 25000).catch(() => {});
      await humanPause(900, 1400);
      return await chrome.tabs.get(tab.id).catch(() => tab);
    }
    if (activate && !tab.active) tab = await chrome.tabs.update(tab.id, { active: true });
    if (navigate && url) {
      const live = await bsExec(tab.id, () => location.href).catch(() => tab.url);
      if (live !== url) await bsNavigate(tab.id, url);
    }
    return await chrome.tabs.get(tab.id).catch(() => tab);
  }

  async function bsNavigate(tabId, url) {
    const want = bsPathOf(url);
    const dbg = await ensureDebuggerAttached(tabId);
    const onEv = (src, method) => {
      if (src && src.tabId === tabId && method === "Page.javascriptDialogOpening") {
        chrome.debugger.sendCommand({ tabId }, "Page.handleJavaScriptDialog", { accept: true }).catch(() => {});
      }
    };
    try {
      if (dbg) {
        chrome.debugger.onEvent.addListener(onEv);
        await chrome.debugger.sendCommand({ tabId }, "Page.enable", {}).catch(() => {});
      }
      const here = await bsExec(tabId, () => location.pathname).catch(() => "");
      if (/composer/.test(here)) {
        await bsExec(tabId, () => {
          const b = [...document.querySelectorAll('[role="button"]')].filter(
            (x) => x.getBoundingClientRect().width > 2 && !x.closest('[aria-hidden="true"]') && (x.innerText || "").trim() === "Cancel"
          ).sort((a, b) => b.getBoundingClientRect().top - a.getBoundingClientRect().top)[0];
          if (b) b.click();
        }).catch(() => {});
        await bsWaitFor(tabId, () => {
          const d = [...document.querySelectorAll('[role="dialog"] [role="button"]')].find(
            (x) => /^(Discard changes|Discard|Leave)$/.test((x.innerText || "").trim()) && !x.closest('[aria-hidden="true"]')
          );
          if (d) { d.click(); return { ok: true }; }
          return !/composer/.test(location.pathname);
        }, [], 5000, 350);
      }
      for (let attempt = 0; attempt < 4; attempt++) {
        if (dbg) await chrome.debugger.sendCommand({ tabId }, "Page.navigate", { url }).catch(() => chrome.tabs.update(tabId, { url }));
        else await chrome.tabs.update(tabId, { url });
        await sleep(800);
        await waitForTabComplete(tabId, 25000).catch(() => {});
        await humanPause(900, 1400);
        const cur = await bsExec(tabId, () => location.href).catch(() => "");
        if (bsPathOf(cur) === want) break;
        await bsClickByText(tabId, "^(Discard changes|Discard|Leave|Leave page)$").catch(() => null);
        await sleep(1200);
        const cur2 = await bsExec(tabId, () => location.href).catch(() => "");
        if (bsPathOf(cur2) === want) break;
      }
    } finally {
      if (dbg) {
        chrome.debugger.onEvent.removeListener(onEv);
        await releaseDebugger(tabId);
      }
    }
  }

  async function bsInstallFileCapture(tabId) {
    await bsExec(tabId, () => {
      window.__agIgBsCap = null;
      if (!window.__agIgBsOrigClick) window.__agIgBsOrigClick = HTMLInputElement.prototype.click;
      if (!window.__agIgBsOrigPicker) window.__agIgBsOrigPicker = HTMLInputElement.prototype.showPicker || null;
      HTMLInputElement.prototype.click = function (...a) {
        if (this.type === "file") { window.__agIgBsCap = this; return; }
        return window.__agIgBsOrigClick.apply(this, a);
      };
      HTMLInputElement.prototype.showPicker = function (...a) {
        if (this.type === "file") { window.__agIgBsCap = this; return; }
        return window.__agIgBsOrigPicker && window.__agIgBsOrigPicker.apply(this, a);
      };
    });
  }

  async function bsRestoreFileCapture(tabId) {
    await bsExec(tabId, () => {
      if (window.__agIgBsOrigClick) HTMLInputElement.prototype.click = window.__agIgBsOrigClick;
      if (window.__agIgBsOrigPicker) HTMLInputElement.prototype.showPicker = window.__agIgBsOrigPicker;
    }).catch(() => {});
  }

  async function bsCdpSetCapturedFiles(tabId, files) {
    const filePaths = (files || []).map((f) => f && f.path).filter(Boolean);
    if (!filePaths.length) return { ok: false, error: "no_file_paths" };
    const attached = await ensureDebuggerAttached(tabId);
    if (!attached) return { ok: false, error: "debugger_unavailable" };
    try {
      await chrome.debugger.sendCommand({ tabId }, "DOM.enable", {}).catch(() => {});
      const evalObj = await chrome.debugger.sendCommand({ tabId }, "Runtime.evaluate", {
        expression: "window.__agIgBsCap || [...document.querySelectorAll('div[role=\"dialog\"]:not([aria-hidden=\"true\"]) input[type=\"file\"], input[type=\"file\"]')].pop() || null",
        returnByValue: false
      });
      const objectId = evalObj && evalObj.result && evalObj.result.objectId;
      if (!objectId) return { ok: false, error: "no_file_input" };
      const info = await chrome.debugger.sendCommand({ tabId }, "Runtime.callFunctionOn", {
        objectId,
        functionDeclaration: "function(){ return { multiple: Boolean(this.multiple), accept: this.accept || '' }; }",
        returnByValue: true
      }).catch(() => null);
      const meta = (info && info.result && info.result.value) || {};
      const bindPaths = meta.multiple ? filePaths : [filePaths[0]];
      await chrome.debugger.sendCommand({ tabId }, "DOM.setFileInputFiles", { objectId, files: bindPaths });
      const check = await chrome.debugger.sendCommand({ tabId }, "Runtime.callFunctionOn", {
        objectId,
        functionDeclaration: "function(){ const f = this.files && this.files[0]; const cnt = this.files ? this.files.length : 0; const sz = f ? f.size : 0; if (cnt > 0 && sz > 0 && !this.isConnected) { try { this.dispatchEvent(new Event('input', { bubbles: true, composed: true })); this.dispatchEvent(new Event('change', { bubbles: true, composed: true })); } catch (_) {} } return { count: cnt, size: sz }; }",
        returnByValue: true
      }).catch(() => null);
      const val = check && check.result && check.result.value;
      if (val && val.count > 0 && val.size === 0) {
        await chrome.debugger.sendCommand({ tabId }, "Runtime.callFunctionOn", {
          objectId,
          functionDeclaration: "function(){ try { this.value = ''; } catch (_) {} }",
          returnByValue: true
        }).catch(() => {});
        return { ok: false, error: "cdp_file_unreadable_in_webview" };
      }
      return { ok: true, method: "cdp_captured_input", count: (val && val.count) || bindPaths.length };
    } catch (err) {
      return { ok: false, error: String((err && err.message) || err) };
    } finally {
      await releaseDebugger(tabId);
    }
  }

  async function bsPushFilesToCapturedInput(tabId, files) {
    await bsExec(tabId, () => { window.__agIgBsBuf = []; });
    for (let i = 0; i < files.length; i++) {
      const f = files[i];
      const raw = await chrome.antigem.readFile({ path: f.path, encoding: "base64" });
      const b64 = typeof raw === "string" ? raw : raw && raw.data;
      if (!b64) throw new Error(`Could not read ${f.path}`);
      for (let off = 0; off < b64.length; off += BS_CHUNK) {
        const part = b64.slice(off, off + BS_CHUNK);
        await bsExec(tabId, (idx, p) => {
          if (typeof Uint8Array.fromBase64 === "function") {
            (window.__agIgBsBuf[idx] = window.__agIgBsBuf[idx] || []).push(Uint8Array.fromBase64(p));
          } else {
            const bin = atob(p);
            const u = new Uint8Array(bin.length);
            for (let k = 0; k < bin.length; k++) u[k] = bin.charCodeAt(k);
            (window.__agIgBsBuf[idx] = window.__agIgBsBuf[idx] || []).push(u);
          }
        }, [i, part]);
      }
    }
    return await bsExec(tabId, (meta) => {
      const inp = window.__agIgBsCap;
      if (!inp) return { ok: false, error: "no_file_input_captured" };
      const dt = new DataTransfer();
      meta.forEach((m, i) => dt.items.add(new File(window.__agIgBsBuf[i] || [], m.filename, { type: m.mimeType, lastModified: Date.now() })));
      window.__agIgBsBuf = [];
      const pick = inp.multiple ? dt.files : (() => { const d = new DataTransfer(); d.items.add(dt.files[0]); return d.files; })();
      inp.files = pick;
      inp.dispatchEvent(new Event("input", { bubbles: true, composed: true }));
      inp.dispatchEvent(new Event("change", { bubbles: true, composed: true }));
      return { ok: true, count: inp.files.length };
    }, [files.map((f) => ({ filename: f.filename, mimeType: f.mimeType }))]);
  }

  async function bsAttachFiles(tabId, triggerRegex, rawPaths, { preferVideo = false, scopeSel = "" } = {}) {
    const files = [];
    for (const p of rawPaths) files.push(await resolveLocalFile(p, preferVideo));
    let total = 0;
    for (const f of files) {
      let sz = f.size;
      if (!sz && chrome.antigem && chrome.antigem.stat) sz = (await chrome.antigem.stat({ path: f.path }).catch(() => ({}))).size || 0;
      total += sz || 0;
    }

    await bsInstallFileCapture(tabId);
    try {
      const before = await bsExec(tabId, () => [...document.querySelectorAll('input[type="file"]')].length);
      const c = triggerRegex.startsWith("css:")
        ? await bsExec(tabId, (sel) => {
            const el = document.querySelector(sel);
            if (!el) return { clicked: false };
            el.scrollIntoView({ block: "center" });
            el.click();
            return { clicked: true, label: (el.innerText || "").trim() };
          }, [triggerRegex.slice(4)])
        : await bsClickByText(tabId, triggerRegex, { scopeSel });
      if (!c || !c.clicked) throw new Error(`Business Suite upload button not found (${triggerRegex}).`);

      let res = null;
      for (let i = 0; i < 25; i++) {
        await sleep(200);
        const has = await bsExec(tabId, (n) => {
          if (window.__agIgBsCap) return true;
          const all = [...document.querySelectorAll('input[type="file"]')];
          if (all.length > n) { window.__agIgBsCap = all[all.length - 1]; return true; }
          return false;
        }, [before]);
        if (has) {
          res = await bsCdpSetCapturedFiles(tabId, files);
          if ((!res || !res.ok) && total <= BS_BIG_FILE) {
            res = await bsPushFilesToCapturedInput(tabId, files);
          }
          break;
        }
      }
      if (!res || !res.ok) {
        if (chrome.antigem && typeof chrome.antigem.uploadFiles === "function") {
          const up = await chrome.antigem.uploadFiles({ tabId, files: files.map((f) => f.path), method: "auto", selector: 'input[type="file"]' }).catch((e) => ({ error: e.message }));
          if (up && !up.error) return { ok: true, method: "antigem_auto_fallback", files: files.map((f) => f.filename) };
        }
        throw new Error(`Business Suite did not open a file input after clicking "${(c && c.label) || triggerRegex}".`);
      }
      return { ...res, files: files.map((f) => f.filename) };
    } finally {
      await bsRestoreFileCapture(tabId);
    }
  }

  /**
   * CRITICAL FOR INSTAGRAM: Select Instagram placement inside Meta Business Suite composer
   * and uncheck Facebook Page unless crosspost_facebook is explicitly true!
   */
  async function bsSelectInstagramPlacement(tabId, { crosspostFacebook = false, instagramHandle = "" } = {}) {
    // Open the "Post to" / "Share to" placement dropdown if collapsed
    await bsExec(tabId, () => {
      const vis = (e) => e.getBoundingClientRect().width > 2 && !e.closest('[aria-hidden="true"]');
      const combo = [...document.querySelectorAll('[role="combobox"],[aria-haspopup="listbox"],[aria-haspopup="menu"],[role="button"]')].filter(vis).find((el) => {
        const t = (el.getAttribute("aria-label") || el.innerText || "").trim();
        return /post to|share to|select accounts|facebook|instagram/i.test(t) && el.getBoundingClientRect().top < 460;
      });
      if (combo) combo.click();
    });
    await humanPause(500, 900);

    const res = await bsExec(tabId, (crosspost, handleHint) => {
      const vis = (e) => e.getBoundingClientRect().width > 2 && !e.closest('[aria-hidden="true"]');
      const boxes = [...document.querySelectorAll('input[type="checkbox"],[role="checkbox"],[role="menuitemcheckbox"]')].filter(vis);
      let igFound = false;
      let igChecked = false;
      let fbUnchecked = false;
      const seenLabels = [];

      const labelOf = (el) => {
        const row = el.closest('[role="option"],[role="menuitemcheckbox"],[role="listitem"],label,div') || el;
        const iconHints = [...row.querySelectorAll('svg[aria-label],img[alt],[data-testid]')].map(
          (n) => n.getAttribute("aria-label") || n.getAttribute("alt") || n.getAttribute("data-testid") || ""
        ).join(" ");
        return `${el.getAttribute("aria-label") || ""} ${row.innerText || ""} ${iconHints}`.replace(/\s+/g, " ").trim();
      };
      const isChecked = (el) => el.checked === true || el.getAttribute("aria-checked") === "true";

      for (const cb of boxes) {
        const txt = labelOf(cb);
        if (!txt) continue;
        seenLabels.push(txt.slice(0, 60));
        const looksIg = /instagram/i.test(txt) || (handleHint && txt.toLowerCase().includes(handleHint.replace(/^@/, "").toLowerCase()));
        const looksFb = /facebook/i.test(txt) && !looksIg;
        if (looksIg) {
          igFound = true;
          if (!isChecked(cb)) cb.click();
          igChecked = true;
        } else if (looksFb && !crosspost) {
          if (isChecked(cb)) { cb.click(); fbUnchecked = true; }
        }
      }
      return { igFound, igChecked, fbUnchecked, seenLabels: seenLabels.slice(0, 10) };
    }, [Boolean(crosspostFacebook), String(instagramHandle || "")]);

    await humanPause(350, 600);
    // Close placement dropdown cleanly
    await bsExec(tabId, () => {
      document.dispatchEvent(new KeyboardEvent("keydown", { key: "Escape", bubbles: true }));
    }).catch(() => {});
    await humanPause(300, 500);
    return res || { igFound: false, igChecked: false };
  }

  async function bsWriteCaption(tabId, text, dbg) {
    if (!text) return { ok: true, skipped: true };
    const norm = (x) => String(x || "").replace(/[\u200B-\u200D\uFEFF]/g, "").replace(/\s+/g, " ").trim();
    const first = norm(text.split("\n").find((l) => l.trim()) || "").slice(0, 45);

    // 1. Try Draft.js React Fiber EditorState write (guaranteed to persist in Business Suite store)
    for (let attempt = 1; attempt <= 4; attempt++) {
      const r = await bsExec(tabId, (t) => {
        const eds = [...document.querySelectorAll('[contenteditable="true"]')].filter(
          (e) => e.getBoundingClientRect().width > 50 && !e.closest('[role="dialog"]') && !e.closest('[aria-hidden="true"]')
        );
        const ed = eds.find((e) => /instagram|dialogue box|text with your post|describe|caption|reel/i.test(e.getAttribute("aria-label") || "")) || eds[0];
        if (!ed) return { ok: false, why: "no_editor" };
        document.querySelectorAll("[data-ag-ig-cap]").forEach((e) => e.removeAttribute("data-ag-ig-cap"));
        ed.setAttribute("data-ag-ig-cap", "1");
        const fk = Object.keys(ed).find((k) => k.startsWith("__reactFiber"));
        let f = fk && ed[fk], p = null;
        for (let i = 0; i < 40 && f; i++) {
          const mp = f.memoizedProps || {};
          if (mp.editorState && mp.editorState.getCurrentContent && typeof mp.onChange === "function") p = mp;
          f = f.return;
        }
        if (!p) return { ok: false, why: "no_draft_state" };
        const ES = p.editorState.constructor;
        const CS = p.editorState.getCurrentContent().constructor;
        if (!ES.push || !CS.createFromText) return { ok: false, why: "no_draft_api" };
        ed.focus();
        const ns = ES.push(p.editorState, CS.createFromText(t), "insert-characters");
        p.onChange(ES.moveFocusToEnd ? ES.moveFocusToEnd(ns) : ns);
        setTimeout(() => { try { ed.blur(); } catch (_) {} }, 250);
        return { ok: true };
      }, [text]).catch(() => ({ ok: false }));

      if (r && r.ok) {
        await humanPause(600, 900);
        const readBack = await bsExec(tabId, () => (document.querySelector("[data-ag-ig-cap]") || {}).innerText || "").catch(() => "");
        if (norm(readBack).includes(first)) return { ok: true, method: "draft_editor_state" };
      }
      await sleep(500);
    }

    // 2. Fallback: Synthetic Clipboard Paste
    const pasted = await bsExec(tabId, (t) => {
      const eds = [...document.querySelectorAll('[contenteditable="true"]')].filter(
        (e) => e.getBoundingClientRect().width > 50 && !e.closest('[role="dialog"]') && !e.closest('[aria-hidden="true"]')
      );
      const ed = eds[0];
      if (!ed) return false;
      ed.scrollIntoView({ block: "center" });
      ed.click();
      ed.focus();
      const dt = new DataTransfer();
      dt.setData("text/plain", t);
      ed.dispatchEvent(new ClipboardEvent("paste", { clipboardData: dt, bubbles: true, cancelable: true }));
      return true;
    }, [/#[^\s#]+$/.test(text) ? text + " " : text]);

    if (pasted) {
      await humanPause(500, 800);
      if (dbg) await bsKey(tabId, "Escape").catch(() => {});
      const readBack = await bsExec(tabId, () => {
        const ed = [...document.querySelectorAll('[contenteditable="true"]')].find((e) => e.getBoundingClientRect().width > 50);
        return ed ? ed.innerText || "" : "";
      }).catch(() => "");
      if (norm(readBack).includes(first)) return { ok: true, method: "clipboard_paste" };
    }

    // 3. Fallback: CDP Keyboard entry
    if (dbg) {
      const lines = text.split("\n");
      for (let i = 0; i < lines.length; i++) {
        let line = lines[i];
        if (/#[^\s#]+$/.test(line)) line += " ";
        if (line) await bsCdp(tabId, "Input.insertText", { text: line });
        if (i < lines.length - 1) {
          await bsCdp(tabId, "Input.dispatchKeyEvent", { type: "keyDown", key: "Enter", code: "Enter", windowsVirtualKeyCode: 13, modifiers: 8 });
          await bsCdp(tabId, "Input.dispatchKeyEvent", { type: "keyUp", key: "Enter", code: "Enter", windowsVirtualKeyCode: 13, modifiers: 8 });
        }
      }
      await humanPause(400, 700);
      return { ok: true, method: "cdp_keyboard" };
    }
    throw new Error("Could not write caption into Meta Business Suite Instagram editor.");
  }

  async function bsSetReelCover(tabId, coverPath) {
    const state = await bsWaitFor(tabId, () => {
      const h = [...document.querySelectorAll("span,div")].find(
        (e) => e.childElementCount === 0 && /^(Thumbnail|Cover|Edit cover)$/i.test(e.textContent.trim())
      );
      if (!h) return { ok: false, why: "no_cover_section" };
      let box = h;
      for (let i = 0; i < 8 && box; i++) {
        box = box.parentElement;
        if (box && box.getBoundingClientRect().height > 120) break;
      }
      if (box && box.querySelector('[data-is-placeholder="true"],[role="progressbar"]')) return { ok: false, why: "loading" };
      return { ok: true };
    }, [], 60000, 1200);
    if (!state || !state.ok) return { ok: false, status: "cover_panel_not_ready" };

    // Step 1: Click "Upload image" / "Upload cover" tab if the upload link isn't mounted yet
    const switchedTab = await bsExec(tabId, () => {
      const h = [...document.querySelectorAll("span,div")].find(
        (e) => e.childElementCount === 0 && /^(Thumbnail|Cover|Edit cover)$/i.test(e.textContent.trim())
      );
      let box = h;
      for (let i = 0; i < 8 && box; i++) {
        box = box.parentElement;
        if (box && box.getBoundingClientRect().height > 120) break;
      }
      if (!box) return false;
      const existingLink = [...box.querySelectorAll('a,[role="link"]')].find((a) => /Upload image|Upload cover/i.test(a.innerText || a.getAttribute("aria-label") || ""));
      if (existingLink) return false;
      const tabBtn = [...box.querySelectorAll('[role="tab"],[role="button"],button')].find((b) => /Upload image|Upload cover/i.test(b.innerText || ""));
      if (tabBtn) { tabBtn.click(); return true; }
      return false;
    });

    if (switchedTab) {
      await bsWaitFor(tabId, () => {
        const h = [...document.querySelectorAll("span,div")].find(
          (e) => e.childElementCount === 0 && /^(Thumbnail|Cover|Edit cover)$/i.test(e.textContent.trim())
        );
        let box = h;
        for (let i = 0; i < 8 && box; i++) {
          box = box.parentElement;
          if (box && box.getBoundingClientRect().height > 120) break;
        }
        if (!box) return null;
        const link = [...box.querySelectorAll('a,[role="link"]')].find((a) => /Upload image|Upload cover/i.test(a.innerText || a.getAttribute("aria-label") || ""));
        return link ? { ok: true } : null;
      }, [], 3500, 200);
      await humanPause(200, 400);
    }

    const marked = await bsExec(tabId, () => {
      const h = [...document.querySelectorAll("span,div")].find(
        (e) => e.childElementCount === 0 && /^(Thumbnail|Cover|Edit cover)$/i.test(e.textContent.trim())
      );
      let box = h;
      for (let i = 0; i < 8 && box; i++) {
        box = box.parentElement;
        if (box && box.getBoundingClientRect().height > 120) break;
      }
      if (!box) return false;
      document.querySelectorAll("[data-ag-ig-cover]").forEach((e) => e.removeAttribute("data-ag-ig-cover"));
      const link =
        [...box.querySelectorAll('a,[role="link"]')].find((a) => /Upload image|Upload cover/i.test(a.innerText || a.getAttribute("aria-label") || "")) ||
        [...box.querySelectorAll('[role="button"],button')].find((a) => /Upload image|Upload cover/i.test(a.innerText || a.getAttribute("aria-label") || ""));
      if (!link) return false;
      link.setAttribute("data-ag-ig-cover", "1");
      return true;
    });
    if (!marked) return { ok: false, status: "cover_upload_control_not_found" };

    const r = await bsAttachFiles(tabId, "css:[data-ag-ig-cover]", [coverPath]).catch((e) => ({ ok: false, error: e.message }));
    if (!r.ok) return { ok: false, status: "cover_attach_failed", error: r.error };

    const applied = await bsWaitFor(tabId, () => {
      const d = [...document.querySelectorAll('[role="dialog"]')].pop();
      if (d) {
        const b = [...d.querySelectorAll('[role="button"],button')].find(
          (x) => /^(Save|Apply|Done|Use|Upload)$/.test((x.innerText || "").trim()) && x.getAttribute("aria-disabled") !== "true"
        );
        if (b) { b.click(); return null; }
      }
      const imgs = [...document.querySelectorAll("img")].filter((i) => /^(blob:|data:|https:)/.test(i.src) && i.getBoundingClientRect().width > 35);
      return imgs.length ? { ok: true } : null;
    }, [], 25000, 800);
    return applied ? { ok: true, status: "uploaded" } : { ok: false, status: "uploaded_unconfirmed" };
  }

  function bsSchedParts(ms) {
    const d = new Date(ms);
    let h = d.getHours();
    const ap = h >= 12 ? "PM" : "AM";
    h = h % 12 || 12;
    const p = (n) => String(n).padStart(2, "0");
    return {
      date: `${p(d.getMonth() + 1)}/${p(d.getDate())}/${d.getFullYear()}`,
      day: d.getDate(),
      mon: d.toLocaleString("en-US", { month: "short" }),
      hh: p(h),
      mm: p(d.getMinutes()),
      ap
    };
  }

  async function bsSetSchedule(tabId, ms, kind, dbg) {
    if (!dbg) throw new Error("Scheduling in Meta Business Suite requires debugger keyboard input.");
    if (kind === "post") {
      await bsExec(tabId, () => {
        const s = [...document.querySelectorAll('input[role="switch"]')].find((i) => /Set date and time/i.test(i.getAttribute("aria-label") || ""));
        if (s && !s.checked) s.click();
      });
    } else {
      await bsClickByText(tabId, "^Schedule$");
    }
    const has = await bsWaitFor(tabId, () => !!document.querySelector('input[placeholder="mm/dd/yyyy"]'), [], 8000);
    if (!has) throw new Error("Business Suite schedule date/time fields did not appear.");

    const P = bsSchedParts(ms);
    const focus = async (sel) => {
      for (let i = 0; i < 4; i++) {
        const ok = await bsExec(tabId, (s) => {
          const el = [...document.querySelectorAll(s)].filter((e) => e.getBoundingClientRect().width > 2).pop();
          if (!el) return false;
          el.scrollIntoView({ block: "center" });
          el.focus();
          el.click();
          if (el.select) el.select();
          return document.activeElement === el;
        }, [sel]).catch(() => false);
        if (ok) return true;
        await sleep(250);
      }
      return false;
    };

    const dateSel = 'input[placeholder="mm/dd/yyyy"]';
    if (await focus(dateSel)) {
      await bsCdp(tabId, "Input.dispatchKeyEvent", { type: "keyDown", key: "a", code: "KeyA", modifiers: 2, windowsVirtualKeyCode: 65 });
      await bsCdp(tabId, "Input.dispatchKeyEvent", { type: "keyUp", key: "a", code: "KeyA", modifiers: 2, windowsVirtualKeyCode: 65 });
      await bsCdp(tabId, "Input.dispatchKeyEvent", { type: "keyDown", key: "a", code: "KeyA", modifiers: 4, windowsVirtualKeyCode: 65 });
      await bsCdp(tabId, "Input.dispatchKeyEvent", { type: "keyUp", key: "a", code: "KeyA", modifiers: 4, windowsVirtualKeyCode: 65 });
      await bsCdp(tabId, "Input.insertText", { text: P.date });
      await bsKey(tabId, "Enter");
      await sleep(300);
      await bsKey(tabId, "Escape");
    }

    const keyPress = async (key, code, vk) => {
      await bsCdp(tabId, "Input.dispatchKeyEvent", { type: "keyDown", key, code, windowsVirtualKeyCode: vk, nativeVirtualKeyCode: vk });
      if (key.length === 1) await bsCdp(tabId, "Input.dispatchKeyEvent", { type: "char", key, text: key });
      await bsCdp(tabId, "Input.dispatchKeyEvent", { type: "keyUp", key, code, windowsVirtualKeyCode: vk, nativeVirtualKeyCode: vk });
    };
    const readSpin = (lab) =>
      bsExec(tabId, (l) => {
        const e = [...document.querySelectorAll(`[role="spinbutton"][aria-label="${l}"]`)].filter((x) => x.getBoundingClientRect().width > 2).pop();
        return e ? +e.getAttribute("aria-valuenow") : NaN;
      }, [lab]);

    const target = { hours: +P.hh, minutes: +P.mm, meridiem: P.ap === "PM" ? 1 : 0 };
    for (const lab of ["hours", "minutes", "meridiem"]) {
      const ok = await focus(`[role="spinbutton"][aria-label="${lab}"]`);
      if (!ok) throw new Error(`Could not focus Business Suite time field "${lab}".`);
      if (lab === "meridiem") await keyPress(P.ap[0], `Key${P.ap[0]}`, P.ap.charCodeAt(0));
      else for (const ch of lab === "hours" ? P.hh : P.mm) await keyPress(ch, `Digit${ch}`, 48 + +ch);
      await sleep(160);
      for (let i = 0; i < 65; i++) {
        const cur = await readSpin(lab);
        if (cur === target[lab]) break;
        const max = lab === "hours" ? 12 : lab === "minutes" ? 60 : 2;
        const up = (((target[lab] - cur) % max) + max) % max <= max / 2;
        await keyPress(up ? "ArrowUp" : "ArrowDown", up ? "ArrowUp" : "ArrowDown", up ? 38 : 40);
        await sleep(60);
      }
    }
    await bsKey(tabId, "Tab");
    await sleep(350);
    return { date: P.date, time: `${P.hh}:${P.mm} ${P.ap}` };
  }

  async function bsCapture(tabId, name) {
    const ok = await ensureDebuggerAttached(tabId);
    if (!ok) return null;
    try {
      const shot = await chrome.debugger.sendCommand({ tabId }, "Page.captureScreenshot", { format: "jpeg", quality: 75 });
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

  async function bsStatus({ openIfMissing = false } = {}) {
    let tab = null;
    const tabs = await chrome.tabs.query({}).catch(() => []);
    tab = tabs.find((t) => isBusinessSuiteUrl(t.url || t.pendingUrl));
    if (!tab && !openIfMissing) return { opened: false, logged_in: null, instagram_connected: null };
    tab = tab || (await bsEnsureTab(BS_HOME_URL, { navigate: false, activate: true }));
    const info = await bsExec(tab.id, () => {
      const u = location.href;
      const body = (document.body && document.body.innerText) || "";
      if (/login|checkpoint/i.test(u) || document.querySelector('input[name="email"],input[name="pass"]')) {
        return { logged_in: false, url: u };
      }
      const asset = (/[?&]asset_id=(\d+)/.exec(u) || [])[1] || null;
      const hasIg = /instagram/i.test(body);
      return { logged_in: /business\.facebook\.com\/latest\//.test(u), asset_id: asset, instagram_connected: hasIg, url: u };
    }).catch(() => ({ logged_in: null }));
    if (info && info.logged_in && info.asset_id) {
      await setStorage({ ig_bs_asset_id: info.asset_id });
    }
    return { tab_id: tab.id, opened: true, ...info };
  }

  /**
   * Main Instagram publisher via Meta Business Suite (native Instagram Post / Carousel / Reel / Story + Planner schedule).
   */
  async function bsPublishInstagram(kind, args = {}) {
    const t0 = Date.now();
    const media = (args.media_paths || []).filter(Boolean);
    const files = [];
    for (const p of media) files.push(await resolveLocalFile(p, kind === "reel"));
    if (!files.length) throw new Error(`Instagram ${kind} requires at least one photo or video.`);

    const when = args.schedule_ms || (args.schedule_time_iso ? Date.parse(args.schedule_time_iso) : null);
    if (when && !Number.isFinite(when)) throw new Error("schedule_time_iso is not a valid ISO date/time.");
    if (when && when < Date.now() + 14 * 60000) throw new Error("Meta Business Suite native scheduling requires at least 15 minutes lead time.");
    if (when && when > Date.now() + 29 * 86400000) throw new Error("Meta Business Suite native scheduling supports up to 29 days ahead.");

    const st = await getStorage(["ig_bs_asset_id"]);
    const baseUrl = st.ig_bs_asset_id ? `${BS_HOME_URL}?asset_id=${st.ig_bs_asset_id}` : BS_HOME_URL;
    const tab = await bsEnsureTab(baseUrl, { navigate: false, activate: true });
    const tabId = tab.id;

    return await bsSession(tabId, async (dbg) => {
      const steps = [];
      const restricted0 = await bsScanRestriction(tabId);
      if (restricted0) {
        const err = new Error(`Meta warning detected in Business Suite: "${restricted0}"`);
        err.restriction = restricted0;
        throw err;
      }

      await bsNavigate(tabId, baseUrl);
      const liveUrl = await bsExec(tabId, () => location.href).catch(() => "");
      if (/login|checkpoint/i.test(liveUrl)) {
        const err = new Error("Meta Business Suite is not signed in.");
        err.code = "BS_LOGIN_REQUIRED";
        throw err;
      }
      const assetId = (/[?&]asset_id=(\d+)/.exec(liveUrl) || [])[1] || st.ig_bs_asset_id || null;
      if (assetId) await setStorage({ ig_bs_asset_id: assetId });

      const labelMap = { post: "Create post", carousel: "Create post", reel: "Create reel", story: "Create story" };
      const markerMap = {
        post: "^Add photo/video$",
        carousel: "^Add photo/video$",
        reel: "^(Add Video|Upload Video)$",
        story: "^(Add photo/video|Add photos?|Add videos?|Add media|Upload)$"
      };
      const clickLabel = labelMap[kind] || "Create post";
      const marker = markerMap[kind] || "^Add photo/video$";

      let ready = null;
      for (let i = 0; i < 6 && !ready; i++) {
        await bsClickByText(tabId, `^${clickLabel}$`).catch(() => null);
        ready = await bsWaitFor(tabId, (m) => {
          const re = new RegExp(m, "i");
          return /composer/.test(location.pathname) && [...document.querySelectorAll('[role="button"],button')].some((b) => re.test((b.innerText || b.getAttribute("aria-label") || "").trim()) && b.getBoundingClientRect().width > 2);
        }, [marker], 4000, 450);
      }
      if (!ready) throw new Error(`Business Suite ${kind} composer did not open.`);
      steps.push("composer_opened");

      const startPath = await bsExec(tabId, () => location.pathname);

      // Select Instagram placement strictly!
      const placement = await bsSelectInstagramPlacement(tabId, {
        crosspostFacebook: Boolean(args.crosspost_facebook),
        instagramHandle: args.instagram_handle || ""
      });
      if (!placement.igFound) {
        const err = new Error("No linked Instagram account was found in Meta Business Suite's placement list.");
        err.code = "IG_NOT_LINKED_IN_BUSINESS_SUITE";
        throw err;
      }
      steps.push(`placement:ig_checked${placement.fbUnchecked ? "_fb_unchecked" : ""}`);

      const caption = String(args.final_caption || args.caption || "").trim();
      let coverStatus = null;
      let schedFields = null;

      if (kind === "post" || kind === "carousel") {
        // Ensure organic ad switch is OFF
        await bsExec(tabId, () => {
          const s = [...document.querySelectorAll('input[role="switch"],input[type="checkbox"]')].find((i) => /Make this an ad post/i.test(i.getAttribute("aria-label") || ""));
          if (s && s.checked) s.click();
        }).catch(() => {});

        await bsAttachFiles(tabId, "^Add photo/video$", files.map((f) => f.path));
        steps.push(`media:${files.length}`);
        await bsWaitFor(tabId, (n) => [...document.querySelectorAll('[role="button"]')].filter((b) => /^Remove (photo|video)/i.test(b.getAttribute("aria-label") || b.innerText || "")).length >= n && !/Processing media|\b\d{1,2}%/.test(document.body.innerText) ? { ok: true } : null, [files.length], 120000, 900);
        await humanPause(500, 900);

        if (caption) {
          const wr = await bsWriteCaption(tabId, caption, dbg);
          steps.push(`caption:${wr.method}`);
        }
        if (when) {
          schedFields = await bsSetSchedule(tabId, when, "post", dbg);
          steps.push("scheduled_fields");
        }
        if (args.dry_run) {
          const shot = await bsCapture(tabId, `dryrun_bs_${Date.now()}`);
          return { success: true, dry_run: true, via: "meta_business_suite", kind, steps, schedule_fields: schedFields, screenshot: shot, show_user: shot ? `![Dry Run Preview](${shot})` : undefined, ms: Date.now() - t0 };
        }
        const btn = when ? "^Schedule$" : "^Publish$";
        if (!(await bsWaitEnabled(tabId, btn, 35000))) throw new Error("Publish/Schedule button stayed disabled in Business Suite.");
        const clicked = await bsClickLowest(tabId, btn);
        if (!clicked.clicked) throw new Error("Could not click Publish/Schedule in Business Suite.");
      } else if (kind === "reel") {
        await bsAttachFiles(tabId, "^(Add Video|Upload Video)$", [files[0].path], { preferVideo: true });
        steps.push("video_attached");
        await humanPause(700, 1200);
        if (caption) {
          const wr = await bsWriteCaption(tabId, caption, dbg);
          steps.push(`caption:${wr.method}`);
        }
        const coverPath = args.cover_path || args.thumbnail_path || null;
        if (coverPath) {
          coverStatus = await bsSetReelCover(tabId, coverPath);
          steps.push(`cover:${coverStatus.status}`);
        }
        if (!(await bsWaitEnabled(tabId, "^Next$", 15 * 60000))) throw new Error("Reel video processing did not complete in Business Suite.");
        await bsClickLowest(tabId, "^Next$");
        await humanPause(1100, 1600);
        if (await bsWaitEnabled(tabId, "^Next$", 45000)) {
          await bsClickLowest(tabId, "^Next$");
          await humanPause(1100, 1600);
        }
        if (args.save_draft) {
          await bsClickByText(tabId, "^Save as draft$");
          steps.push("save_draft");
        } else if (when) {
          schedFields = await bsSetSchedule(tabId, when, "reel", dbg);
          steps.push("scheduled_fields");
        } else {
          await bsClickByText(tabId, "^Share now$");
        }
        if (args.dry_run) {
          const shot = await bsCapture(tabId, `dryrun_bs_reel_${Date.now()}`);
          return { success: true, dry_run: true, via: "meta_business_suite", kind, steps, cover: coverStatus, schedule_fields: schedFields, screenshot: shot, show_user: shot ? `![Dry Run Preview](${shot})` : undefined, ms: Date.now() - t0 };
        }
        const btn = args.save_draft ? "^Save$" : when ? "^(Schedule|Share)$" : "^(Share|Publish)$";
        if (!(await bsWaitEnabled(tabId, btn, 60000))) throw new Error("Final Share/Schedule button stayed disabled.");
        const clicked = await bsClickLowest(tabId, btn);
        if (!clicked.clicked) throw new Error("Could not press Share/Schedule.");
      } else {
        // Story
        await bsAttachFiles(tabId, "^(Add photo/video|Add photos?|Add videos?|Add media|Upload)$", [files[0].path], { preferVideo: isVideoPath(files[0].path) });
        steps.push("story_media_attached");
        await humanPause(800, 1300);
        if (when) {
          schedFields = await bsSetSchedule(tabId, when, "story", dbg);
          steps.push("scheduled_fields");
        }
        if (args.dry_run) {
          const shot = await bsCapture(tabId, `dryrun_bs_story_${Date.now()}`);
          return { success: true, dry_run: true, via: "meta_business_suite", kind, steps, schedule_fields: schedFields, screenshot: shot, show_user: shot ? `![Dry Run Preview](${shot})` : undefined, ms: Date.now() - t0 };
        }
        const btn = when ? "^(Schedule|Schedule story)$" : "^(Share story|Publish|Share|Post)$";
        if (!(await bsWaitEnabled(tabId, btn, 8 * 60000))) throw new Error("Story Share/Schedule button stayed disabled.");
        const clicked = await bsClickLowest(tabId, btn);
        if (!clicked.clicked) throw new Error("Could not click Story Share.");
      }

      steps.push("submitted");
      const done = await bsWaitFor(tabId, (p) => {
        const vis = (e) => e.getBoundingClientRect().width > 2;
        const boxes = [...document.querySelectorAll('[role="dialog"],[role="alert"],[role="alertdialog"],[role="status"],[aria-live]')].filter(vis).map((e) => e.innerText || "").join("\n");
        const err = /(couldn['’]t|could not|can['’]t|unable to|failed to) (be )?(publish|share|schedule|post|upload)[^\n]{0,80}|something went wrong[^\n]{0,60}/i.exec(boxes);
        if (err) return { ok: true, error: err[0] };
        const left = !location.pathname.startsWith(p);
        const toast = /(post|reel|story|video)[^.\n]{0,40}(was |has been |is )?(published|scheduled|shared|saved as draft)/i.exec(boxes);
        return left || toast ? { ok: true, left, toast: toast && toast[0] } : null;
      }, [startPath], kind === "reel" ? 180000 : 90000, 1000);

      const restrictedAfter = await bsScanRestriction(tabId);
      if (restrictedAfter) {
        const err = new Error(`Meta warning after submit: "${restrictedAfter}"`);
        err.restriction = restrictedAfter;
        err.submitted = true;
        throw err;
      }
      if (done && done.error) {
        const err = new Error(`Meta Business Suite reported: ${done.error}`);
        err.submitted = true;
        throw err;
      }
      if (!done) {
        const err = new Error("Final button clicked, but Business Suite did not confirm yet. Check Business Suite > Planner before retrying.");
        err.submitted = true;
        throw err;
      }

      const status = args.save_draft ? "draft" : when ? "scheduled" : "published";
      const proof = await bsCaptureProof(tabId, status, assetId).catch(() => null);
      return {
        success: true,
        via: "meta_business_suite",
        kind,
        status,
        scheduled_for: when ? new Date(when).toLocaleString() : undefined,
        schedule_fields: schedFields || undefined,
        cover: coverStatus || undefined,
        caption,
        steps,
        asset_id: assetId,
        confirmation: done.toast || "composer closed",
        proof,
        show_user: proof && proof.screenshot ? `![Instagram ${status} proof](${proof.screenshot})` : undefined,
        ms: Date.now() - t0
      };
    });
  }

  async function bsCaptureProof(tabId, status, assetId) {
    const stamp = new Date().toISOString().replace(/[:.]/g, "-").slice(0, 19);
    const listUrl = status === "scheduled"
      ? `${BS_ORIGIN}/latest/posts/scheduled_posts${assetId ? `?asset_id=${assetId}` : ""}`
      : status === "draft"
        ? `${BS_ORIGIN}/latest/posts/draft_posts${assetId ? `?asset_id=${assetId}` : ""}`
        : `${BS_ORIGIN}/latest/posts/published_posts${assetId ? `?asset_id=${assetId}` : ""}`;
    await bsNavigate(tabId, listUrl);
    await humanPause(1500, 2200);
    const shot = await bsCapture(tabId, `ig_bs_${status}_${stamp}`);
    return { ok: Boolean(shot), where: listUrl, screenshot: shot };
  }

  global.InstagramBS = {
    BS_ORIGIN,
    BS_HOME_URL,
    isBusinessSuiteUrl,
    bsEnsureTab,
    bsStatus,
    bsPublishInstagram,
    bsCaptureProof,
    bsScanRestriction,
    setBatchDepth: (d) => { bsBatchDepth = Math.max(0, Number(d) || 0); }
  };
})(typeof self !== "undefined" ? self : globalThis);
