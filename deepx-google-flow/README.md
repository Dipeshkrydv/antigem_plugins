# DeepX Google Flow Studio (AntiGem plugin) — v1.3.1

## What's new in v1.3.1 (Dec 15, 2026 Live Google Flow UI Sync & Phone WebView Submit Fix)
- **Phone / Android WebView Standard Mode Submit Fix (`"Flow did not issue a generation request"`)**:
  - `tapArm()`/`tapSeen()` in `page-helpers.js` (v36) verifies that trusted native Android touches actually land ON `Start generation` (`flow-generate-icon-button button`). If `freezeZoom` or WebView DPI shifts a touch off the 32×32 button, `tapOrClick()` immediately falls back to `cdp_mouse` and center-coordinate Pointer+Mouse+click `s.clickSubmit()` instead of false-passing!
  - Hardened `send()` retry ladder: refreshes `submitInfo()` after `captureVisibleTab`, self-heals accidental Agent toggles / cleared prompts at `1.2s` + fires `s.clickSubmit()`, tries `pressEnter()` at `2.8s`, captures rotated `batchexecute` RPCs dynamically via an upgradeable `window.__agFlowWatchHook`, accepts `BELUGA_THINKING_LOW/MED/HIGH`, and recovers freshly started tiles via `contents()`.
  - `runStandard()` retries once cleanly on submit-dispatch failure and automatically falls back to **Agent Mode** (`auto_fallback !== false`) so phone users are never stranded.
- **Full Dec 15, 2026 Google Flow UI Update**:
  - **14 Live Image Aspect Ratios**: `8:1`, `4:1`, `21:9`, `16:9`, `3:2`, `4:3`, `5:4`, `1:8`, `1:4`, `9:16`, `2:3`, `3:4`, `4:5`, `1:1`.
  - **Nano Banana 3 Thinking Level & Native Resolution + 8K Upscale**: `thinking_level` (`Low`/`Medium`/`High`), `image_resolution` (`1k`/`2k`), `2K`/`4K`/`8K` image upscale, and 3-tier live quota cascade (`Nano Banana 3 -> Nano Banana 2.1 -> Nano Banana 2 Lite`; legacy alias `Nano Banana Pro` maps to `2.1`).
  - **Active Video Models**: `Omni 1.2 Flash` (alias `Omni Flash 1.2`, 3–15s, `360p`/`720p`/`1080p`, Omni Extend) & `Veo 3.1 - Lite` (4/6/8s, `720p`/`1080p`).
  - **Character Studio (3 Official Entry Paths + `deepx_open_character_studio`)**: opens via top-right `Add media menu (+)` -> `Create character`, `Characters` filter -> `New character`, or `/project/<id>/character`; supports model selection (`Nano Banana 3` / `2.1` / `2 Lite`), `Format prompt` chip, `Characters` + `Avatars` discovery, `account_circle` icon-ligature scrubbing, and automatic tab-switch off `Characters` before `Upload media`.
  - **Agent Mode (`deepx-agent-page.js` v22)**: `flow-agent-mode-switch` (`Flow Agent`, `spark`/`spark_off`), `Use side panel` (`right_panel_open`), `Open session history` (`forum`) -> `Create new session`, `Agent settings -> Memory -> Add new` (`Use memory` switch + `Memory title` + `Memory description`), `Image defaults` (`1k`/`2k` + `Thinking level`), `/tools` & `/trash` guards, left-sidebar exclusions, and upgraded `flow_get_ui_diagnostics` (98 tools total).

## Previous Releases
- **v1.2.9 (Dec 10, 2026)**: Instant synchronous `execCommand('insertText')` paste without premature `blurAll()`, collapsed `ProseMirror` (`shownEditor`), `.agent-panel-slide-out` isolation, smooth Character Studio `Edit name` -> `Done`, `@character` resolution.
- **v1.2.8 (Dec 10, 2026)**: Sync AntiGem `executeScript` bridge, `Select model family` targeting, `flow-agent-panel` detection, `macaron_cookie` duration matching.
- **v1.2.7 (Dec 5–8, 2026)**: `Nano Banana 3` default + automatic quota fallback, active video models, hardened upload portals, UI diagnostics & control highlighting.

The DeepX Google Flow Chrome extension, rebuilt as an AntiGem MCP plugin (98 tools). Every feature is an MCP tool plus a skill, so any AntiGem user (Android Phone or Desktop) can install it and generate straight from chat.

## Architecture

```
worker.js                      thin MCP listener (v1.3.1)
deepx-core.js                  DeepX layer: login check, mode question, standard runner + auto-fallback, 98 tools
tools/build_classic_bundle.py  builds deepx-bundle.js for classic workers (YouTube/Instagram/Meta/Facebook)
deepx-agent.js                 Agent Mode engine (prepare, ≤24 part builder, paste+tap, idle wait, approvals, jobs)
deepx-agent-page.js            MAIN-world Agent page helper (v22 — Dec 15 2026 Flow UI)
flow-client.js                 AntiGem native Flow engine (tab, project, RPC, verified phone tap, send guard, tile recovery)
flow-workflows.js              Batch / storyboard / Character Studio (3 entry paths) / references / chaining workflows
page-helpers.js                Native Flow page helper (v36 — 14 ratios, Thinking level, dynamic RPC capture, hitSubmit check)
storyboard-analyzer.js         DeepX storyboard architect
deepx-knowledge.js             DeepX Dec 15 2026 options knowledge base
```

## Install
1. AntiGem → Settings → Custom AntiGem Plugins → Repositories → add `Dipeshkrydv/antigem_plugins` → install **DeepX Google Flow Studio**. Alternatively, ZIP this folder and use Install ZIP.
2. MCP settings → Custom AntiGem Plugin MCP → choose **DeepX Google Flow Studio**.
3. Sign in to Google once in the Flow tab that opens in the AntiGem browser.
