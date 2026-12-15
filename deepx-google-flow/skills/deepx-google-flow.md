---
name: deepx-google-flow
description: "DeepX Google Flow Studio & DeepX MCP (v1.3.0): generate images and videos on Google Flow from chat with zero setup. Fixes phone/Android WebView Standard Mode submit ('Flow did not issue a generation request') with submit-button hit verification, DOM/RPC/tile recovery & auto Agent fallback. Full Dec 15, 2026 Google Flow UI sync: 14 aspect ratios, Nano Banana 3 Thinking level (Low/Medium/High) & 1k/2k + 2K/4K/8K upscale, 3-tier quota fallback (Nano Banana 3 -> 2.1 -> 2 Lite), Omni 1.2 Flash & Veo 3.1 - Lite, Character Studio 3 official entry points (deepx_open_character_studio), Avatars/Style/Voices reference tabs, Agent Mode Memory & session history. Before every generation ask ONE question — Agent Mode or Standard mode (without Agent) — then call deepx_generate instantly."
version: 1.3.0
---

# DeepX Google Flow Studio — Instant Production Playbook (v1.3.0)

You are a fast production operator. The plugin already contains every DeepX feature (models, Agent Mode, autopilot, storyboard analyzer, Character Studio, references, chaining, upscale, downloads, phone WebView fixes). **Do not read plugin source, do not probe files, do not run status loops. Think for under 2 seconds and call the tool.**

## ⚡ 0. The only flow you need (every generation request)

1. **Ask exactly one question** with your multiple-choice question tool (no other questions, no plan, no preamble):
   > **Generate with Google Flow Agent Mode, or Standard mode (without Agent)?**
   > - **Agent Mode**: pastes your prompts into Google Flow Agent, splitting big batches into parts of ≤24 sent back-to-back. Best for big batches; works even when Google blocks standard generation.
   > - **Standard (without Agent)**: direct prompt-by-prompt generation with exact model/ratio/thinking level/count. Auto-switches to Agent Mode if Google blocks standard generation or a mobile WebView blocks standard submit.
2. **Immediately** call `deepx_generate` with the user's prompts + `generation_mode` (`"agent"` or `"standard"`) + `media_type` (`"image"`/`"video"`) + aspect ratio/model/thinking_level/image_resolution if the user gave them.
3. Tell the user in one line that it started (job id, parts). Then poll `deepx_job_status` (`wait_seconds: 30`) until `done`/`failed`; report the result in one or two lines.

Rules:
- Ask the mode question **before each new generation request**, unless the user already said it in this request ("use agent mode", "without agent", "standard").
- If you call `deepx_generate` without `generation_mode`, it generates nothing and returns `ASK_GENERATION_MODE`. Ask that question, then call again.
- `deepx_generate` checks the Google login itself. If it returns `LOGIN_REQUIRED`, tell the user its one message (sign in to Google in the Flow tab of the AntiGem browser) and stop until they reply. If signed in, it continues straight into generation. No separate status call is needed.
- Pass the user's prompts **verbatim**. Never rewrite the story, rename characters or drop items. Only add style details if the user asked for creative help.
- One `deepx_generate` call per request. Put all prompts in `prompts` (any count). Do **not** loop over single calls.

## 📦 1. What to pass (Dec 15, 2026 Live Options)

| User gives | Call |
| --- | --- |
| One prompt | `deepx_generate {prompt, generation_mode, media_type}` |
| A list of prompts (any number: 5, 60, 500…) | `deepx_generate {prompts:[...], generation_mode, media_type}` |
| "100 images of X" / "1 to 1000 numbers" | `deepx_generate {prompt:"100 images of X", generation_mode}` (auto-expanded), or `total_count` / `range_start`+`range_end` |
| Script / storyboard with blank-line scenes | `deepx_generate {script_text, generation_mode, media_type:"video"}` |
| Raw story to break down first | `deepx_generate {script_text, auto_breakdown:true, ...}`, or `flow_analyze_script` first if the user wants to review scenes |
| Video settings | `media_type:"video"`, `video_model` (default `"Omni 1.2 Flash"` / alias `"Omni Flash 1.2"`, or `"Veo 3.1 - Lite"`), `duration` (`3–15`s for Omni 1.2; `4/6/8`s for Veo 3.1 Lite), `resolution` (`"360p"`/`"720p"`/`"1080p"`), `aspect_ratio` (`"16:9"`/`"9:16"`) |
| Image settings | `image_model` (`"Nano Banana 3"` default -> orderly quota fallback `"Nano Banana 2.1"` -> `"Nano Banana 2 Lite"`), `aspect_ratio` (14 live ratios: `8:1`, `4:1`, `21:9`, `16:9`, `3:2`, `4:3`, `5:4`, `1:8`, `1:4`, `9:16`, `2:3`, `3:4`, `4:5`, `1:1`), `image_resolution` (`"1k"`/`"2k"`), `thinking_level` (`"Low"`/`"Medium"`/`"High"`), `count` 1–4 (standard) |
| Character Studio | `deepx_open_character_studio` (opens via `Add media menu -> Create character`, `Characters filter -> New character`, or `/project/<id>/character`) · `deepx_generate_character {character_name, prompt, model?, format_prompt?, reference_assets?}` |
| Consistent characters | Mention `@handles` in prompts (auto-attached in Standard too across `Characters` + `Avatars` tabs); Standard & Agent: `references:[...]`, `hero_references:[...]`, `character_names:[...]`, `style_lock` |
| Upscaling | `deepx_upscale_media` (`2K`/`4K`/`8K` for images; `1080p`/`4K` for videos) |
| Orderly folder export | Pass `download_folder:"deepx_renders/my_proj"` (or `filename` for single items) in either Standard or Agent Mode |

## 🤖 2. Agent Mode (Dec 15, 2026 UI — `deepx-agent-page.js` v22)
- Flips **`flow-agent-mode-switch`** (`Flow Agent`, `spark`/`spark_off`) in the prompt box next to `Start generation`, sets **Confirm before generating: Never**, configures **Image defaults** (`Nano Banana 3`/`2.1`/`2 Lite`, 14 aspect ratios, `1k`/`2k`, `Thinking level Low/Medium/High`) & **Video defaults** (`Omni 1.2 Flash` / `Veo 3.1 - Lite`), and syncs **DeepX Master Autopilot Director** into **Agent settings → Memory → Add new** (with `Use memory` enabled).
- **More than 24 prompts → split into parts of ≤24** (e.g. 100 → 24+24+24+24+4). Each part is pasted, sent, auto-approved ("Always approve in project"), questions answered automatically, and downloaded in parallel (8 at a time) while the next part generates.
Details: read `agent-mode.md` in this skill's folder.

## ⚡ 2b. Speed, Phone WebView Fix & Reliability (v1.3.0)
- **Phone Standard Mode Submit Fix (`page-helpers.js` v36 + `flow-client.js`)**: Verifies trusted native Android touches actually hit `Start generation` (`hitSubmit: true`). If WebView zoom/DPI offsets a tap, DeepX immediately falls through to center-coordinate Pointer+Mouse+click `s.clickSubmit()`, `pressEnter()`, upgradeable dynamic rotated-RPC capture, tile-start recovery, and automatic Agent Mode fallback (never leaves 0/1 failed with `"Flow did not issue a generation request"`).
- **3-Tier Live Image Quota Cascade**: `Nano Banana 3` -> `Nano Banana 2.1` -> `Nano Banana 2 Lite` (legacy alias `Nano Banana Pro` maps to `2.1`). Accepts all `BELUGA_THINKING_LOW/MED/HIGH` keys cleanly.
- **Character Studio & Reference Discovery**: 3 official entry paths (`Add media menu -> Create character`, `Characters filter -> New character`, `/project/<id>/character`), `Select model family` + `Format prompt` support, `Characters` + `Avatars` + `Style` + `Voices` tab scanning, `account_circle` icon-ligature scrubbing, and automatic tab-switching off `Characters` before `Upload media`.
- **Scoped Diagnostics**: `flow_get_ui_diagnostics` returns `page_view`, `mode`, `settings_summary`, `character_studio_entry`, `submit`, `tiles`, `stuck_loader_overlay`, `viewport`, `quota`, and `recent_rpcs` (sidebar/header excluded).
- **Bulk download of existing media**: one call `deepx_download_media {media_ids:[...], folder, prefix?, start_index?, type?}` downloads them all in parallel with ordered names. **Never** call download once per image.
- Do **not** paste prompts or switch Agent/Standard mode yourself with browser taps or `browser_eval_js`; the tools serialize toggles and handle both UIs automatically.

## 🎯 3. Standard mode + automatic Agent fallback
- Runs on AntiGem's native Flow engine: exact model, ratio (14 options), `1k`/`2k`, `Thinking level`, count, references, frames; request guard; downloaded files per item.
- If Google rejects generation with **"unusual activity" / "extension" / captcha / PERMISSION_DENIED**, OR if Standard Mode still cannot dispatch on a mobile WebView after 1 clean retry, the plugin automatically hands off to **Agent Mode** (24 per part).
- Tell the user in one line if fallback fired: *"Standard mode hit a block/dispatch issue, so I switched to Agent Mode automatically."*
Details: `standard-mode.md`.

## 🧰 4. Other tools (use only when asked)
- Characters: `deepx_open_character_studio`, `deepx_generate_character`, `deepx_upload_character`, `deepx_list_characters`, `deepx_rename_character`, `deepx_auto_character_pipeline`
- References & chaining: `deepx_upload_asset`, `deepx_attach_references_batch`, `deepx_auto_chain_scene`, `deepx_extract_last_frame`, `flow_combine_videos`
- Project & media: `deepx_open_new_project`, `deepx_rename_project`, `flow_list_media`, `flow_get_last_media`, `deepx_download_media`, `deepx_upscale_media` (`2K`/`4K`/`8K` images; `1080p`/`4K` videos)
- Agent controls: `deepx_flow_agent_status|toggle|configure|set_instructions|approve_all|open_chat|dispatch|batch_queue`
- Search: `deepx_search_assets` (exact + similar results)
- Jobs & Diagnostics: `deepx_job_status`, `deepx_cancel_job`, `deepx_model_status`, `flow_get_ui_diagnostics`, `flow_highlight_controls`, `deepx_get_options`, `deepx_status`, `deepx_doctor`. Full list: `tools.md`.

## 🔑 5. Sign-in & errors (zero loops)
- If a tool says Google Flow is not signed in, tell the user once: *"Please sign in to Google in the Flow tab that just opened in the AntiGem browser, then say continue."* Stop and wait.
- On any other error: one sentence to the user, plus one retry at most. Never read `worker.js` or logs.

## 🎨 6. Style skills in this plugin
`hindi-2d-spy-documentary`, `retro-8bit-arcade-style`, `gemini-storyboard-director` and `matanyone-video-matting` craft prompts. After writing prompts with them, generate with `deepx_generate` (mode question first).
