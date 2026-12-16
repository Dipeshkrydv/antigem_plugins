---
name: 2d-video-editing-studio
description: Simple, autonomous 2D & 2.5D/3D video studio (V4.x) for Android Termux and Desktop. Writes clear, everyday human scripts for an 11-15 audience, searches & reads real-time trending topics, asks minimal questions (Style, Topic, Duration, Language, Ratio, BG Music Yes/No, SFX Yes/No, Voiceover choice, Asset Generator: DeepX Google Flow MCP / Anti-Gravity Agent Loop / Smart Hybrid / Paid Gemini API — plus Agent vs Standard Mode ONLY when DeepX Flow is chosen), locks consistent characters and scenes across short and 10-20+ min long videos, supports 6 official trained styles (finance, vox, stickman, noir, doodle, arcade), 3-tier voice with 0ms sync, and resumable -14 LUFS single-bed rendering.
---

# 2D Video Editing Studio — Final Master Rule (V4.x)

> Works on **Android (Termux / AntiGem)** and **Desktop (macOS / Linux / Windows)**.
> Full style details: [`STYLES.md`](./STYLES.md) · Variety budgets: [`CREATIVE_DIRECTOR.md`](./CREATIVE_DIRECTOR.md).

---

## 1. Simple Human Language & 11–15 Audience Rule
- **Talk simple:** Keep chat replies short, clear, and friendly. Never dump giant walls of jargon.
- **Write for ages 11–15:** Every script must sound like a smart, friendly human talking to an 11 to 15 year old — short sentences, everyday words, fun real-life examples, strong hooks, and zero boring textbook or corporate words.

---

## 2. Smart Intake — Ask Only Missing Basics (Never Too Many Questions)
- **Interactive Chat (Mode A):** Skip anything the user already told you. Ask ONLY what is missing in **ONE short card**:
  1. **Style** (6 Official Trained Styles: `finance`, `vox`, `stickman`, `noir`, `doodle`, `arcade`)
  2. **Topic** *(or run live `studio.py trends --read` to search & read a hot real-time topic)*
  3. **Duration** (`45–60s` Short, `2–5 min`, or `10–20 min` Long Video)
  4. **Language** (English, Hindi, Hinglish, etc.) & **Aspect Ratio** (`16:9` or `9:16`)
  5. **BG Music?** (`Yes` / `No`) & **SFX (Sound Effects)?** (`Yes` / `No`)
  6. **Voiceover?** (`Free Edge TTS ($0)`, `Cartesia Sonic 3.6`, or `Your Own Audio File`)
  7. **Asset Generator?** (`DeepX Google Flow MCP ($0)`, `Anti-Gravity Agent Loop`, `Smart Hybrid (Flow + Loop)`, or `Paid Gemini API`)
- **Conditional Card 2 (ONLY if DeepX Google Flow MCP or Smart Hybrid is chosen):**
  - Run `deepx_check_login` first (if `LOGIN_REQUIRED`, tell them to sign in and wait).
  - Ask **once**: **Agent Mode (`<=24`/part)** or **Standard Mode (per-asset + auto Agent fallback)**.
  - *(If **Anti-Gravity Agent Loop** or **Paid Gemini API** is chosen, **skip Card 2** — zero extra questions!)*
- **Zero questions after that** — run the full pipeline and render the final video (`master.mp4`) on autopilot.
- **CLI / Headless (Mode B):** Ask zero questions. Read flags/files and run straight through.
- **No legacy tools:** Never call `kokoro_vo.py`, `whisper_align.py`, `flow-auto`, or `ws://127.0.0.1:8792`.

---

## 3. Real-Time Trending Topic Search & Deep Reader (`studio.py trends` / `read-topic`)
- When the user needs a topic or wants a researched viral script, run live search + deep read (`$0`, no API key):
  ```bash
  python3 studio.py trends --style <style> --read [--pick 1] [--duration 60|600|1200] [--project projects/<name>]
  python3 studio.py read-topic "<topic or article URL>" --style <style> [--project projects/<name>]
  ```
- Searches live **Google Trends, Google News, Wikipedia Top Views, and Reddit**, **reads the real article/Wikipedia/Reddit facts and numbers**, and saves `TOPIC_RESEARCH.md` + `TOPIC_RESEARCH.json` straight into the project so Antigravity writes a real, factual, 11–15 friendly script (never guessing from a headline).

---

## 4. Six Official Trained Styles (Pick 1 Per Video — No Lip-Flap Puppets)
Lock ONE style per project (`studio.py styles` / `studio.py recipes <style>` — 6 official trained styles, 106 recipes):
1. **`finance`** *(V4.4 Hybrid)* — High-detail 2D cel-shaded cartoon storytelling (zero photorealism, zero goofy slapstick) + mixed 3D cinema data widgets (`odometer`, `spline_chart`, `bar_chart`, `calc_card`, `balance_scale`, `kpi_ring`, `clock`, `fly`), **seamless VFX `cinema_blend` optical compositing** (light-wrap + grounded floor shadows + `blur_focus` entrances — NEVER dummy cutout stickers!), bold underlined typography (zero tiny AI kickers), automatic Phase-1 `STYLE_REF`+`CHAR_01`+`LOC_XX` lock, and `--visual-mode auto | cartoon_only | explain_only`. Never hardcode a preset character — follow the user's script.
2. **`vox`** *(V4.5 3-Mode Full-World 3D Camera Diorama · aliases: `box`, `box_paper`, `documentary`)* — **IRON LAW:** EVERY 3–4s Vox/Box scene MUST be a full-bleed, smoothly animated multi-plane `diorama_3d` world (`vox_white`, `vox_mix`, `vox_dark`) combining drifting sky/clouds + seamless `tile_x: true` misted horizon/skyline (`ground_fade: true`) + grounded architecture/landmark (`ground_shadow: true`) + grounded hero/vehicle (`hero: true`, `wheel_spin`/micro-motion) + swaying foreground bokeh foliage (`z: 1.48`, `blur: 2.6`) + at most ONE Z-sandwiched year/date (`{"type": "bigtext", "z_plane": "behind", "slot": "back"}`) + `"captions": "vox_pill"` + `"cue_lead": 0.0` (voice-locked `stops[].at`).
   - **STRICTLY FORBIDDEN IN VOX/BOX (auto-flagged by `VOX QUALITY VIOLATION` gate):** ZERO lone floating cutouts in empty white/black voids, ZERO yellow/red `arch_orb` circles (`shape: "ring"`), ZERO `light_cone` dotted triangles (`shape: "cone"`), ZERO cropped `paper_fade` sky boxes, ZERO `torn` chin strips, ZERO white `"captions": "box"` plates on dark backgrounds, and ZERO pink/magenta unkeyed car windows (`core/key.py` V4.5 auto-neutralizes enclosed automotive glass).
   - **Copy-Ready `diorama_3d` Scene Blueprint (works for ANY topic — history, biography, cities, industry, finance):**
     ```json
     {"id":"01","at":"@01","bg":"vox_sky_white","layout":"diorama_stage","look_preset":"vox_white","camera":"diorama_3d","transition":"cut",
      "diorama_3d":{"enabled":true,"diorama":true,"mode":"white","stops":[{"t":0.0,"x":-0.18,"z":1.00,"yaw":-1.8},{"at":"KEYWORD","x":0.02,"z":1.08,"yaw":0.4,"hold":0.06},{"t":1.0,"x":0.18,"z":1.12,"yaw":1.8}],
      "layers":[{"src":"procedural_clouds","z":0.22,"drift_vx":0.022,"y":0.22,"h":0.30},{"src":"HORIZON_PLATE","z":0.40,"y":0.74,"h":0.48,"tile_x":true,"ground_fade":true,"grade":"match_mode"},{"src":"LANDMARK_BUILDING","z":0.68,"x":0.04,"y":0.86,"h":0.62,"ground_shadow":true,"grade":"match_mode"},{"src":"HERO_OR_VEHICLE","z":1.00,"x":0.08,"y":0.90,"h":0.48,"hero":true,"ground_shadow":true,"grade":"match_mode"},{"src":"FG_TREES","z":1.48,"x":0.44,"y":0.98,"h":0.56,"blur":2.6,"sway_deg":1.5,"grade":"match_mode"}]},
      "items":[{"type":"bigtext","text":"1998","z_plane":"behind","slot":"back","color":"ink"}]}
     ```
3. **`stickman`** *(V4.3 Hybrid)* — Full-color 2D cartoon scenes, split-sheet stickmen, die-cut stickers, palette-matched `stickman_card`s, living camera (`breath`/`punch_react`), zero burnt-in captions.
4. **`noir`** — Cinematic mystery/documentary (`80%+` full-bleed film scenes, shallow bokeh, dark `cinema_plate`, case files; PG-13 safe for ages 11–15).
5. **`doodle`** *(V5.1 Broadcast Sketchbook Cinema)* — Full-bleed hand-drawn ink & marker/watercolor worlds + 4 tactile modes (`doodle_notebook`, `doodle_chalkboard`, `doodle_blueprint`, `doodle_kraft`), **prestige upright studio fonts (`InterDisplay-Black` / `InterDisplay-ExtraBold`)**, **Apple optical `blur_reveal` titles**, **silky 2-phase Ink-First → Color-Wash `sketch_draw`**, weightless 2.5D parallax `float`, **live self-drawing `doodle_circle` & `highlighter`**, mind-maps, `state_swap` flips, and animated charts (20 recipes).
6. **`arcade`** — 16-bit pixel stages/sprites + 80s/90s VHS/CRT HUD, HP bars, RPG dialogue boxes.

---

## 5. Consistent Character & Scene Lock + Zero Dummy Art Law (Every Video)
- **ZERO DUMMY / PLACEHOLDER ART LAW:** NEVER draw cheap PIL circles, boxes, or fake programmatic stick-figures as hero art or demo visuals. EVERY scene, character, and prop MUST be generated by a real AI image engine (**Google Flow Nano Banana 3 MCP** default, **Anti-Gravity Agent Loop**, or **Paid Gemini API**).
Never let characters or repeating rooms randomly morph between shots:
- **Phase 1 (Lock Anchors First):** Generate `STYLE_REF` + every recurring character portrait (`CHAR_01..`) + every recurring place/room plate (`LOC_01..`) before regular shots. Characters always come from the user's script (zero hardcoded cast).
- **Phase 2 (Attach Multi-Refs to Every Shot):** Put comma-separated refs (`STYLE_REF,CHAR_01,LOC_01`) in `ELEMENTS.tsv` (`ref` column) or `antigravity-loop-manifest.json` (`character_refs` + `location_refs`). Keep immutable Character DNA + single-pose Anti-Lineup lock (never split turnaround grids).
- **Generation Paths (Zero Manual Pasting):**
  - **Path A — Built-in DeepX Google Flow (`$0` default):** `Nano Banana 3 -> Pro -> 2.1 -> Anti-Gravity Loop` cascade via `studio_generate_assets` / `studio.py generate` (alias: `studio.py assets`). Keyed RGBA assets (`core/key.py`) composite via **`cinema_blend` VFX optical light-wrap + grounded floor shadows** on `finance`/`vox` (NEVER dummy white sticker cutout borders!).
  - **Path B — Anti-Gravity Bulk Loop (`scripts/antigravity-bulk-loop.py`):** Resumable parallel loop (`4–6` workers on Android, up to `12–16` on Desktop) with `style_anchor`, `character_refs`, `location_refs`, and `bulk-checkpoint.json`.
  - **Smart Hybrid (Best for Characters + Long Videos):** `studio.py loop-manifest --route hybrid` sends hero character/location scenes to Google Flow and cutouts/props to Anti-Gravity Loop in parallel.
  - **Path C (Optional):** Direct Gemini API (`GEMINI_API_KEY` + `gemini-nano-banana-3`, native RGBA).
- **Visual Proof Gate:** Run `python3 studio.py consistency` before render and `--regen` any red/failed shots.

---

## 6. Long Videos (10 to 20+ Min Rule)
For any video **5 minutes or longer** (especially 10–20 min):
1. **Chapter-by-Chapter Writing:** Build the script and storyboard in **2–3 min chapters** (~140–160 words/min), then combine into one master `LINES.tsv`, `SHOTS.json`, and `EDIT.json`. Never summarize or starve later minutes.
2. **Smart Cast & Location Reuse:** Lock `1 STYLE_REF + 2–5 CHAR_XX + 4–10 LOC_XX` in Phase 1. Reuse locations with fresh camera moves, 2.5D crops, cutouts, and widgets (`~12–18` fresh unique assets/min; visual change every `2.5–4.0s`).
3. **Smart Hybrid + Checkpoints:** Use `--route hybrid` (or Anti-Gravity Loop) so hundreds of assets resume cleanly if interrupted.
4. **Voice for Long Videos:** Per-line `vo_parts/` cache avoids re-generating unchanged lines. If Cartesia free quota is low, use `$0` unlimited **Edge Neural TTS** (`--provider edge`).
5. **Music Arc (if BG Music = Yes):** Switch crossfaded music tracks every `3–4 min` (`bed_01..bed_05`) so 10–20 min videos stay fresh.
6. **Split & Lossless Single-Bed Join (Flat `<180 MB` RAM):**
   ```bash
   python3 studio.py split --project projects/<name> --part-sec 120 --render
   python3 studio.py join  --project projects/<name> --out master.mp4
   ```
   *(Auto-resumes already finished parts; pass `--force` only to re-render. Joins video-only CFR chunks with `-c:v copy` over ONE seamless `-14 LUFS` `mix.wav`.)*

---

## 7. Voice, BGM/SFX Choice, 0ms Sync & Clean Finish
- **3-Tier Voice (`core/voice.py`):** Cartesia Sonic 3.6 (`CARTESIA_API_KEY`) -> `$0` Edge Neural TTS (`--provider edge`) -> User Audio (`--input-audio VO.wav` + `studio.py sync`). Extra cleanup tools: `voice-polish`, `voice-director`, `sfx-spot`, `ref-audio`.
- **Strictly Follow User's BGM & SFX Choice:**
  - Save `"audio": {"bgm": true/false, "sfx": true/false}` in `EDIT.json` and/or pass `--no-bgm` / `--no-sfx` to `studio.py mix`, `render`, or `autopilot`.
  - Voice-only (`--no-bgm --no-sfx`), SFX-only (`--no-bgm`), BGM-only (`--no-sfx`), and Full Mix all master cleanly to **-14 LUFS / -1.5 dBTP**.
- **0ms Sync & Clean Look:** Run `sync-audit`, `pacing`, and `qc` before render. Max 2 short text items/scene, dynamic topic-matched fonts (`resolve_topic_fonts()`, HarfBuzz Latin + Devanagari), soft padded shadows, rubber stamp max 2x/video, zero jitter loops, zero hardcoded API keys.
- **Quick Pipeline:**
  ```bash
  python3 studio.py doctor && python3 studio.py new projects/<name>
  python3 studio.py trends --style <style>
  python3 studio.py script-audit --project projects/<name>
  python3 studio.py voice --project projects/<name> --voice anuj --lang en
  python3 studio.py direct --project projects/<name> --style <style> --aspect 16:9
  python3 studio.py generate --project projects/<name> --mode agent   # or `assets` / `loop-manifest --route hybrid`
  python3 studio.py key --project projects/<name>
  python3 studio.py consistency --project projects/<name>
  python3 studio.py sync-audit --project projects/<name> && python3 studio.py pacing --project projects/<name> && python3 studio.py qc --project projects/<name>
  python3 studio.py mix --project projects/<name> [--no-bgm] [--no-sfx]
  python3 studio.py render --project projects/<name> --fast           # for >=5m use `split --part-sec 120 --render` + `join`
  ```
- **Show Final Output Inline (AntiGem Native Preview — never raw HTML video tags):**
  ```markdown
  ![Storyboard QC Sheet](/abs/path/to/project/_stills/sheet.jpg)
  ![Final Master](/abs/path/to/project/master.mp4)
  ```
