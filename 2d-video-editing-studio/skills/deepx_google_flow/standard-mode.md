# Standard mode (without Agent) + Phone WebView Fix + Automatic Fallback (v1.3.0)

## Engine
AntiGem's native Google Flow engine (`page-helpers.js` v36 + `flow-client.js`):
1. If Agent Mode (`flow-agent-mode-switch`, Agent pill, or expanded `flow-agent-panel`) was active, it closes the panel, flips Agent off, invalidates stale settings caches, and waits for the Standard prompt box and `Settings trigger`.
2. Configures image/video mode, model, aspect ratio (all **14 live image ratios** or `16:9`/`9:16` video), native resolution (`1k`/`2k` image; `360p`/`720p`/`1080p` video), **Thinking level** (`Low`/`Medium`/`High` for `Nano Banana 3`), output count (`x1`–`x4`), and video duration (`3–15s` slider).
3. Attaches references across `Characters`, `Avatars`, `All`, `Images`, `Uploads`, `Style`, `Voices`, `Videos` tabs (or uploads via `All`/`Uploads` / header `Add media menu -> Upload`), pastes the prompt instantaneously via `execCommand('insertText')`, and dispatches generation.

Limits: ≤500 prompts per call; `count` 1–4 outputs per prompt.
- **Image models (3 live tiers)**: `Nano Banana 3` (default; auto quota fallback `Nano Banana 3 -> Nano Banana 2.1 -> Nano Banana 2 Lite`; legacy alias `Nano Banana Pro` maps to `2.1`).
- **Image ratios (14 live options)**: `8:1`, `4:1`, `21:9`, `16:9`, `3:2`, `4:3`, `5:4`, `1:8`, `1:4`, `9:16`, `2:3`, `3:4`, `4:5`, `1:1`.
- **Image native resolution & Thinking level**: `image_resolution` (`1k`/`2k`), `thinking_level` (`Low`/`Medium`/`High`), upscale `2K`/`4K`/`8K`.
- **Video models**: `Omni 1.2 Flash` (alias `Omni Flash 1.2`, default, 3–15 s, `360p`/`720p`/`1080p`, Omni Extend), `Veo 3.1 - Lite` (4/6/8 s, `720p`/`1080p`). Video ratio: `16:9` or `9:16`.
- `dry_run:true` prepares everything and blocks the request before it is sent (no credits spent).

## Phone / Android WebView Submit Fix (v1.3.0 — Eliminates `"Flow did not issue a generation request"`)
- **Submit-button hit verification**: `tapArm()`/`tapSeen()` verifies that trusted native Android touch events actually landed ON `flow-generate-icon-button button` (`hitSubmit: true`). If `freezeZoom` or WebView DPI shifts a native tap off the 32×32 button, `tapOrClick()` no longer false-passes — it immediately executes `cdp_mouse` and center-coordinate Pointer+Mouse+click `s.clickSubmit()`.
- **Self-healing retry ladder**: at `1.2s` verifies Agent wasn't accidentally toggled & prompt wasn't cleared, then fires `s.clickSubmit()`; at `2.8s` fires `s.pressEnter()` + `s.clickSubmit()`; at `5.2s` checks for newly started generation tiles.
- **Dynamic rotated-RPC & tile recovery**: `watch()` uses an upgradeable hook (`window.__agFlowWatchHook`), accepts all `BELUGA_THINKING*` model keys, auto-captures rotated `batchexecute` generation RPCs when `expect()` is armed, records `window.__agFlowAllRpcs` for diagnostics, and recovers freshly generated media from `contents()` if Flow visibly renders a tile over an alternate transport.
- **Stuck loader removal**: `clearStuckLoader()` sets `display = 'none'` and `pointerEvents = 'none'` on stalled `flow-loading-page` overlays.

## Block & Submit-Failure Fallback → Agent Mode
Treated as a Google block: error text or an on-page notice that says *unusual activity / traffic*, *suspicious*, *automated queries*, *extension interfering / not supported*, *disable extensions*, *verify you're human*, *captcha / reCAPTCHA*, `PUBLIC_ERROR_UNUSUAL…`, `PERMISSION_DENIED`, HTTP 403.

In addition, if Standard Mode still fails to dispatch a generation request after 1 clean Standard retry (e.g. Flow UI/WebView blocks standard clicks) and `auto_fallback !== false`, DeepX automatically switches the failed item(s) to **Agent Mode** so the user still gets their image/video without manual intervention!

When fallback triggers:
1. Unsent prompts are cancelled immediately and re-sent in **one Agent Mode job** (≤24 per part, back-to-back).
2. The parent job shows `fallback_job_id`, and scenes show `rerouted_to_agent` → `done_in_agent_mode`.
3. For 15 minutes after a Google block, new `generation_mode:"standard"` requests route straight to Agent Mode (`note` explains why).

Set `auto_fallback:false` only if the user explicitly refuses Agent Mode.
