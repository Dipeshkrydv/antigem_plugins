# Dec 15, 2026 Google Flow Live UI & Phone WebView Update Analysis (v1.3.0)

## Root Cause & Fix of Phone Error `"Flow did not issue a generation request"`
On Android Phone (AntiGem Mobile WebView), Standard Mode (`deepx_generate` with `generation_mode: "standard"`) previously failed with `"Flow did not issue a generation request"` because:
1. `freezeZoom(true)` forces `width=1280` viewport scaling on phone WebViews, which can offset native fractional touch coordinates (`antigem.automation({ tap: { fx, fy } })`) by several pixels away from the `32×32` `Start generation` button (`flow-generate-icon-button button`).
2. `tapArm()`/`tapSeen()` counted ANY trusted touch event on `window` as a hit — even when the touch landed outside `Start generation` — causing `tapOrClick()` to return `{ method: 'antigem_frac' }` and skip `s.clickSubmit()` both initially AND on the 1.8s retry.
3. Fixed in `page-helpers.js` v36 + `flow-client.js` + `deepx-core.js` v1.3.0:
   - **`hitSubmit` verification**: `tapArm()`/`tapSeen()` verifies the trusted event actually landed ON `submitButton()`. Missed native taps immediately fall through to `cdp_mouse` and center-coordinate Pointer+Mouse+click `s.clickSubmit()`.
   - **Self-healing retry ladder**: re-measures `submitInfo()` after `captureVisibleTab`, heals accidental Agent switch toggles or cleared prompts at `1.2s`, fires `s.clickSubmit()` directly, tries `pressEnter()` at `2.8s`, and checks `tileStats()` / `contents()` to recover generated media even on alternate transports.
   - **Upgradeable `watch()` hook + Dynamic Rotated-RPC Capture**: accepts `BELUGA_THINKING_LOW/MED/HIGH`, captures rotated `batchexecute` generation RPCs when `expect()` is armed, and records `window.__agFlowAllRpcs` for full error diagnostics.
   - **Automatic Agent Mode fallback**: after 1 clean Standard retry, if Standard Mode still cannot dispatch on the host WebView (`auto_fallback !== false`), `runStandard()` seamlessly switches the job to Agent Mode instead of stranding the user.

## Live Dec 15, 2026 Google Flow UI Changes Synced
1. **Character Studio (3 Official Entry Paths)**:
   - Top-right header `Add media menu` (`+`) -> `Create character`
   - Top media filter bar `Characters` -> `New character`
   - Direct SPA route `/project/<id>/character` (via new `deepx_open_character_studio` / `flow_open_character_studio`)
   - Supports model selector (`Nano Banana 3` / `2.1` / `2 Lite`), `Format prompt` chip, `Edit name` -> `Done`, and `Characters` + `Avatars` discovery with `account_circle` icon-ligature scrubbing.
2. **Image Settings & Models**:
   - **3 Live Image Models**: `Nano Banana 3` -> `Nano Banana 2.1` -> `Nano Banana 2 Lite` (legacy alias `Nano Banana Pro` maps to `2.1`).
   - **14 Live Aspect Ratios**: `8:1`, `4:1`, `21:9`, `16:9`, `3:2`, `4:3`, `5:4`, `1:8`, `1:4`, `9:16`, `2:3`, `3:4`, `4:5`, `1:1`.
   - **Native Resolution (`1k`/`2k`) + Thinking Level (`Low`/`Medium`/`High`)** + **`2K`/`4K`/`8K` Upscale**.
3. **Video Settings & Models**:
   - **`Omni 1.2 Flash`** (alias `Omni Flash 1.2`, 3–15s, `360p`/`720p`/`1080p`, Omni Extend) & **`Veo 3.1 - Lite`** (4/6/8s, `720p`/`1080p`).
4. **Add Ingredients Popover (`+`) & Upload Fix**:
   - Live tabs: `All`, `Style`, `Images`, `Videos`, `Voices`, `Characters`, `Avatars`, `Uploads`.
   - `button.sidebar-upload-btn` is hidden while on `Characters` tab; DeepX automatically switches to `All`/`Uploads` or falls back to header `Add media menu -> Upload`.
5. **Agent Mode (`deepx-agent-page.js` v22)**:
   - `flow-agent-mode-switch` (`Flow Agent`, `spark`/`spark_off`), `Use side panel` (`right_panel_open`), `Open session history` (`forum`) -> `Create new session`, `Agent settings -> Memory -> Add new` (`Use memory` switch + `Memory title` + `Memory description`), `Image defaults` (`1k`/`2k` + `Thinking level`), and left-sidebar/sub-view exclusions (`/tools`, `/trash`, `flow-project-nav-list`, `mat-sidenav`, `flow-navigation-header`, `flow-media-filter-bar`).
