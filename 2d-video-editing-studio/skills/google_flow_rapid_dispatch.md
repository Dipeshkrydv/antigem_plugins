---
name: Google Flow Asset Engine (DeepX)
description: Built-in DeepX Google Flow engine for every 2D Studio asset (v3.5.7 / DeepX v1.2.6). Login check, one Agent/Standard question, then autopilot; Agent Mode ≤24 prompts per part back-to-back; reliable bidirectional Agent <-> Standard mode switching; automatic Agent fallback on unusual-activity blocks.
version: 3.5.7
---

# Google Flow Asset Engine (built-in DeepX)

- **Only path for assets:** `studio_generate_assets {project_dir, generation_mode}` (or `deepx_generate` for one-off images or videos). No other Flow extension, no `flow-auto`, no 8792 bridge, no manual pasting or downloading.
- **Order:** `deepx_check_login` (on `LOGIN_REQUIRED`, give the user the one sign-in message and stop) → last question "with Agent Mode or without Agent Mode?" → generate on autopilot → poll `deepx_job_status` (30 s) → `python studio.py key`.
- **Agent Mode:** switches Flow to Agent with "Confirm before generating: Never", syncs the DeepX consistency instructions, and pastes prompts in parts of ≤24 back-to-back. Flow Agent questions and credit cards are answered automatically. New media are matched to asset names with strict zero-padded chronological numbering and auto-downloaded to `elements/raw/` (or `deepx_renders/<project_name>`) with zero order mismatch.
- **Without Agent:** AntiGem native composer with a request guard, orderly sequential naming, and exact settings. If Agent Mode (spark switch, Agent pill, or expanded side panel) was active, `ensureStandardMode` automatically closes the panel, flips Agent off, invalidates stale settings caches, and waits cleanly for the Standard prompt box and `Settings trigger`. If Google shows "unusual activity" / an extension / a captcha, the remaining and blocked assets are re-sent through Agent Mode automatically. For 15 minutes after a block, new requests go straight to Agent Mode. All rendered clips auto-download in strict chronological sequence.
- **v1.2.6 / v3.5.7 engine (Nov 30 2026):** Reliable bidirectional Agent ↔ Standard switching (`deepx_flow_agent_toggle {active:true|false}` serialized per tab, side panel + spark switch detection, Standard `Settings trigger` excluded from Agent settings); Settings/Instructions panels auto-close before paste; prompts are pasted instantly and verified; Send is confirmed in ~1.5 s; each Agent part downloads in parallel (8 at a time) while the next part generates. Never paste, toggle mode via `browser_eval_js`, or download manually.
- **Zero duplicates:** existing `elements/cut|raw/<name>` files are skipped, identical prompts are generated once and copied, and referenced assets are generated after their reference.
- **$0 cost:** uses the user's signed-in Google Flow account in the AntiGem browser.
