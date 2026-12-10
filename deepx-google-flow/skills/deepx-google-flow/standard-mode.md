# Standard mode (without Agent) + automatic fallback

## Engine
AntiGem's native Google Flow engine: if Agent Mode (spark switch, Agent pill, or expanded Agent side panel) was active, it closes the panel, flips Agent off, invalidates stale settings caches, and waits for the main Standard prompt box and `Settings trigger` before proceeding. It then configures image/video mode, model, aspect, output count, duration and resolution, attaches references or start/end frames, pastes the prompt into the main composer (never the Agent side panel), taps Send with a trusted touch, verifies the outgoing request with a guard, and collects media IDs and files (`~/flow-media/flow_<id>.jpg|mp4`).

Limits: ≤500 prompts per call; `count` 1–4 outputs per prompt.
- Image models: Nano Banana 3 (default; automatic quota fallback `Nano Banana 3 -> Nano Banana 2.1 -> Nano Banana Pro -> Nano Banana 2 Lite`), Nano Banana 2.1, Nano Banana Pro, Nano Banana 2 Lite.
- Video models: Omni Flash 1.2 (default, 3–15 s, 360p/720p/1080p, Omni Extend supported), Veo 3.1 - Lite (4/6/8 s, 720p/1080p).
- Video ratio: 16:9 or 9:16.
- Features (v1.2.9): instant synchronous `execCommand('insertText')` paste without `blurAll()` Send-button stalls, collapsed `ProseMirror` (`shownEditor`) & `.agent-panel-slide-out` isolation, Dec 2026 `Add (+)` -> `Characters` / `Upload media` overlay portal + `flow-character-chip` reference resolution via `@handles`, smooth Character Studio `Edit name` -> `Done` creation, center-scrolled buttons on mobile/desktop-in-phone viewports, orderly `download_folder` / `filename` saves, 3-tier paste fallback, missed-tap recovery, and `remodifyPromptForSafety` safety auto-healing.
- `dry_run:true` prepares everything and blocks the request before it is sent (no credits spent).

## Block detection → Agent Mode
Treated as a Google block: error text or an on-page notice that says *unusual activity / traffic*, *suspicious*, *automated queries*, *extension interfering / not supported*, *disable extensions*, *verify you're human*, *captcha / reCAPTCHA*, `PUBLIC_ERROR_UNUSUAL…`, `PERMISSION_DENIED`, HTTP 403.

When the first block appears:
1. All queued (unsent) prompts are cancelled immediately.
2. Prompts already in flight finish or fail.
3. Every failed or cancelled prompt is re-sent in **one Agent Mode job** (≤24 per part, back-to-back).
4. The parent job shows `fallback_job_id`, and the scenes show `rerouted_to_agent` → `done_in_agent_mode`.
5. For 15 minutes, new `generation_mode:"standard"` requests go straight to Agent Mode (`note` explains why).

Legacy tools (`deepx_generate_image`, `deepx_generate_video`, `deepx_batch_generate`, `deepx_rapid_batch_dispatch`, `flow_generate_*`, `flow_batch_generate`) have the same watchdog: a blocked job gets `fallback: {mode:"agent", job_id}`. Poll that job.

Set `auto_fallback:false` only if the user explicitly refuses Agent Mode.
