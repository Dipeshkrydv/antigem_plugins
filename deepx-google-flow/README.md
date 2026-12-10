# DeepX Google Flow Studio (AntiGem plugin) — v1.2.9

## What's new in v1.2.9 (Dec 10, 2026 Standard Mode, Instant Paste & Character Reference Fix)
- **Standard Mode & Instant Prompt Paste without Agent Mode**: Updated `page-helpers.js` (v35), `deepx-agent-page.js` (v20), and `flow-client.js` so `promptEl()` never leaks into Agent panels, `fastInsertPrompt()` & `fillPrompt()` paste instantaneously via synchronous `execCommand('insertText')` without premature `blurAll()` disabling the Send button, `tapPoint()` handles 0-width collapsed `ProseMirror` composers, `agentOff()` exits expanded Agent panels smoothly, and `settings()` waits cleanly for controls after switching Image/Video modes.
- **Smooth Character Generation, Auto-Select & Reference Locking**: Fixed `FlowWorkflows.studio()` (`button[aria-label="Edit name"]` mount before `Done`, normalized prompt verification, `auto_attach` + `auto_selected` metadata), `characters()` scanning inside Dec 2026 `Add (+) -> Characters` menus with `<mat-icon>` ligature stripping, `FlowClient.resolveReference()` resolving `@handles` via project library & native Flow characters before local filesystem stat, `flow-character-chip` / `[data-type="mention"]` chip matching in `attachLibraryAssetBatch` & `validate()`, and merged `character_names` + `hero_references` forwarding in `deepx-core.js`.

## What's new in v1.2.8 (Dec 10, 2026 Live Flow UI, Sync Bridge & 4-Step Quota Cascade)
- **Sync AntiGem `executeScript` Bridge + Live Dec 10 Flow UI Fixes**: Updated `page-helpers.js` (v28) and `deepx-agent-page.js` (v19) to target `button[aria-label="Select model family"]` directly (preventing `Aspect ratio` `aria-haspopup="menu"` collisions), support `[role="menuitemradio"]` aspect-ratio menus and open settings popovers, detect `flow-agent-panel` / `flow-creative-agent-prompt-box` / `button[aria-label="Agent settings"]`, and handle `macaron_cookie` in `Omni Flash 1.2` duration matching.
- **Complete 4-Model Quota Cascade**: `Nano Banana 3` -> `Nano Banana 2.1` -> `Nano Banana Pro` -> `Nano Banana 2 Lite`, gracefully skipping unavailable tier entries on free/tier-restricted accounts.

## What's new in v1.2.7 (Dec 5–8, 2026 UI, Model & Quota Fallback Updates)
- **Nano Banana 3 + Automatic Quota Fallback**: `Nano Banana 3` (launched Dec 8, 2026) is the default flagship image model (20/day 1K free; 150/day Plus/Pro; 600/day Ultra). Standard mode detects daily/rate quota hits via error text + DOM snackbar/alert scan (`detectQuotaNotice()`) and automatically cascades `Nano Banana 3 -> Nano Banana 2.1 -> Nano Banana Pro -> Nano Banana 2 Lite`.
- **Active Video Models (Post-Dec 5, 2026)**: Only **`Omni Flash 1.2`** (3–15s, 360p/720p/1080p, Omni Extend) and **`Veo 3.1 - Lite`** (4s/6s/8s, 720p/1080p) are active; legacy aliases map automatically without cluttering UIs or schemas.
- **Hardened Upload & Generate + UI Diagnostics**: `page-helpers.js` + `FlowClient` + `deepx-agent-page.js` strip `<mat-icon>` ligatures, resolve `Add (+)` -> `Upload media` / `Images` / `From device` across Angular Material overlay portals (`[role="menu"]`, `[role="listbox"]`, `.cdk-overlay-container`), capture dynamic `<input type="file">` via `MutationObserver` + prototype hook + `DragEvent` drop fallback, harden Agent `Approve & generate` / `Generate` / SVG submit detection, center-scroll buttons past mobile keyboards (`desktop` / `mobile` / `desktop-in-phone`), and add `deepx_model_status`, `flow_report_quota_and_fallback`, `flow_get_ui_diagnostics`, and `flow_highlight_controls`.

## What's new in v1.2.6 (Standard Mode Overhaul & Nov 2026 Model Alignment)
- **Standard Mode speed & reliability**: `page-helpers.js` + `deepx-agent-page.js` + `FlowClient` add modern toggle/icon-ratio selectors, 3–15s duration slider control, 3-tier paste fallback, chip clearing fallback, 1.8s missed-tap recovery (`dom_click` → `Enter`), `@mention` auto-reference attachment, orderly `download_folder` file output, and `remodifyPromptForSafety` safety retry.
- **Nov 2026 Flow alignment**: `Omni Flash 1.2` default, `Omni Extend` rule in `flow_extend_video` (`Veo Extend` retired Nov 5, 2026), reference preservation in Agent Mode & `flow_chain_scene`, `asset_name`/`auto_attach` on uploads, and `hindi_2d_documentary` `style_preset`.
- **Reliable Agent ↔ Standard switching**: `deepx-agent-page.js` + `page-helpers.js` + `FlowClient.ensureStandardMode` detect spark switches, legacy Agent pills, and expanded Agent side panels accurately; close side panels before turning Agent off; invalidate stale settings caches; exclude Standard `Settings trigger` from Agent settings; and serialize interactive `deepx_flow_agent_*` calls.

## What's new in v1.2.0 (Google Flow Nov 2026 update)
- **Agent spark switch**: Agent Mode now flips Flow's new spark switch inside the prompt box (next to the generate button). The old Agent pill still works.
- **Quick answers**: Agent replies now show above the prompt box. DeepX opens **Use side panel** automatically when an approval or question is waiting; new `deepx_flow_agent_open_chat` tool.
- **Semantic asset search**: new `deepx_search_assets` returns exact matches (name/prompt) first, then Flow's similar results (color, subject, mood).
- Knowledge updated for Flow's faster Agent model and improved Tool Builder.

The DeepX Google Flow Chrome extension, rebuilt as an AntiGem MCP plugin. There is no side panel, popup, WebSocket bridge or setup script. Every feature is an MCP tool plus a skill, so any AntiGem user can install it and generate straight from chat.

## What's new compared to the Chrome extension

| Feature | How it works |
| --- | --- |
| **Mode question before every generation** | `deepx_generate` refuses to generate until the user picks **Agent Mode** or **Standard (without Agent)**. It returns `ASK_GENERATION_MODE`, and the model shows it as one multiple-choice card. |
| **Agent Mode 24-per-part queue** | Any number of prompts (or "100 images of X", "1 to 1000 …") is split into parts of **≤24** and pasted into Google Flow Agent **back-to-back**. Each part is sent with a trusted touch, credit cards are auto-approved and Agent questions are auto-answered. |
| **Automatic block fallback** | If standard generation hits Google's **"unusual activity" / extension / captcha** block, unsent prompts are cancelled and every blocked prompt is re-sent through Agent Mode. For the next 15 minutes, standard requests route straight to Agent Mode. This also covers the legacy `deepx_generate_*` and `flow_generate_*` tools. |
| **Google login check** | Before any generation the engine checks that a Google account is signed in to Flow in the AntiGem browser. If not, it returns `LOGIN_REQUIRED` with one message for the user and generates nothing. |
| **Shared engine** | The same engine (`deepx-core.js`) is built into the 2D Video Editing Studio and Facebook Automation plugins (Facebook uses the classic `deepx-bundle.js` from `tools/build_classic_bundle.py`). |
| **Background jobs** | Each AntiGem MCP call has a 180-second limit, so long work runs as jobs. Poll them with `deepx_job_status` and cancel with `deepx_cancel_job`. |

## Everything from DeepX, kept
- Models: Nano Banana 3 (default) / Nano Banana 2.1 / Nano Banana Pro / Nano Banana 2 Lite, Omni Flash 1.2 (default) / Veo 3.1 Lite (legacy retired models auto-upgraded).
- Agent Mode tools: status, toggle, 100% autopilot settings ("Confirm before generating: Never"), persistent custom instructions (DeepX Master Autopilot Director), approve-all, dispatch, 1–5000-item batch queue.
- Storyboard analyzer: newest DeepX version, with Hindi 2D documentary preset and Devanagari scene markers. Also entity/@handle detection and master reference prompts.
- Characters (generate / upload / rename / list / pipeline), references (upload / attach / batch attach), scene chaining via last frame, combine videos, GIF, upscale, edit / extend, downloads, project management.
- All `deepx_*` tool names, plus the native `flow_*` engine tools (96 tools in total).
- Skills: `deepx-google-flow` (main playbook with detail files), `hindi-2d-spy-documentary`, `retro-8bit-arcade-style`, `gemini-storyboard-director`, `matanyone-video-matting`.

## Architecture

```
worker.js              thin MCP listener
deepx-core.js          DeepX layer: login check, mode question, standard runner, block watchdog, fallback, tools
tools/build_classic_bundle.py  builds deepx-bundle.js for classic workers
deepx-agent.js         Agent Mode engine (prepare, ≤24 part builder, paste+tap, idle wait, approvals, jobs)
deepx-agent-page.js    MAIN-world Flow page helper (Agent spark switch / legacy pill, quick answers + side panel, settings, instructions, approvals, asset search, block detector)
flow-client.js         AntiGem native Flow engine (tab, project, RPC, submit with request guard, collect)
flow-workflows.js      Batch / storyboard / characters / references / chaining workflows
page-helpers.js        Native Flow page helper (composer, settings, picker, capture guard)
storyboard-analyzer.js DeepX storyboard architect (browser port)
deepx-knowledge.js     DeepX options knowledge base
```

Standard mode runs on AntiGem's native Flow engine, the same one used by the bundled `google_flow_mcp` and the 2D Video Editing Studio. Agent Mode is the DeepX engine, ported to AntiGem APIs: `chrome.scripting` MAIN world plus `chrome.antigem.automation` trusted touch.

## Install
1. AntiGem → Settings → Custom AntiGem Plugins → Repositories → add `Dipeshkrydv/antigem_plugins` → install **DeepX Google Flow Studio**. Alternatively, ZIP this folder and use Install ZIP.
2. MCP settings → Custom AntiGem Plugin MCP → choose **DeepX Google Flow Studio**.
3. Sign in to Google once in the Flow tab that opens in the AntiGem browser.

## Example
> **User:** Generate these 60 poster prompts in 9:16 …
> **Assistant:** *(card)* Agent Mode or Standard mode (without Agent)? → **Agent Mode**
> → `deepx_generate {prompts:[…60], generation_mode:"agent", media_type:"image", aspect_ratio:"9:16"}` → job `a1b2c3d4`, 3 parts (24 + 24 + 12) → poll → done.
