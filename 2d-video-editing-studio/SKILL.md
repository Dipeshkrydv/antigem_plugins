---
name: 2d-video-editing-studio
description: Autonomous 2D & 2.5D/3D video studio (v4.1.0) for Android Termux and desktop with 6 official styles, universal Phase-1 Character+Scene+Location lock (100% consistent across 5-20+ min videos), zero-empty-scene visual density, silky 30fps captions/visuals/text/number/cutout animations, 10-pack topic-adaptive fonts, 0.0ms Whisper+acoustic sync, humanized Cartesia/Edge TTS, -14 LUFS mastering, and resumable single-bed long-form rendering.
---

# 2D Video Editing Studio — Complete Master Skill Guide (v4.1.0)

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
1. **`finance`** *(V4.4 Hybrid)* — High-detail 2D cartoon storytelling + mixed 3D cinema data widgets (`odometer`, `spline_chart`, `bar_chart`, `calc_card`, `balance_scale`, `kpi_ring`, etc.). Supports `--visual-mode auto | cartoon_only | explain_only`. Never hardcode a preset character — follow the user's script.
2. **`vox`** *(3-Mode 3D Diorama)* — `vox_white`, `vox_mix`, `vox_dark` (+ `vox_linen`) combining multi-plane photorealistic Nano Banana 3 assets into one 3D camera scene (`diorama_3d`). Minimal text only.
3. **`stickman`** *(V4.4 Universal Hybrid)* — Silky 30fps full-color 2D cartoon scenes, split-sheet stickmen, Rule-of-Thirds rack-focused cutouts (`bg_focus`, `match_scene_lighting`), scene-palette-derived dimensional `stickman_card`s (`derive_card_palette`, never flat snow-white), living camera (`breath`/`dolly_drift`/`punch_react`), zero burnt-in captions.
4. **`noir`** — Cinematic mystery/documentary (`80%+` full-bleed film scenes, shallow bokeh, dark `cinema_plate`, case files; PG-13 safe for ages 11–15).
5. **`doodle`** *(V5.1 Broadcast Sketchbook Cinema)* — Full-bleed hand-drawn ink & marker/watercolor worlds + 4 tactile modes (`doodle_notebook`, `doodle_chalkboard`, `doodle_blueprint`, `doodle_kraft`), upright studio fonts, Apple optical `blur_reveal` titles, silky 2-phase Ink-First → Color-Wash `sketch_draw`, 2.5D `float`, live self-drawing `doodle_circle` & `highlighter`, `state_swap`, and charts (20 recipes).
6. **`arcade`** — 16-bit pixel stages/sprites + 80s/90s VHS/CRT HUD, HP bars, RPG dialogue boxes.

---

## 5. Universal Character, Style & Scene Consistency Lock + Zero Dummy Art Law (ALL 6 Styles)
- **ZERO DUMMY / PLACEHOLDER ART LAW:** NEVER draw cheap PIL circles, boxes, or fake programmatic stick-figures as hero art or demo visuals. EVERY scene, character, and prop MUST be generated by a real AI image engine (**Google Flow Nano Banana 3 MCP** default, **Anti-Gravity Agent Loop**, or **Paid Gemini API**).
- **Universal Phase-1 → Phase-2 Consistency Lock (Automatically Enforced by `story_director.py`, `prompt_engine.py`, `worker.js`, and `shot_lint.py` across ALL 6 Styles):**
  1. **Phase 1 (Lock Anchors First — Generated BEFORE Any Scene Shot):**
     - `STYLE_REF` (`ref_type: "style"`, 2K High thinking) — locks exact art medium, ink line weight, lighting, and palette for the entire video.
     - `CHAR_01..CHAR_04` (`ref_type: "character"`, `ref: "STYLE_REF"`, 2K High thinking) — single-pose character master portraits derived dynamically from the user's script (zero hardcoded cast; Anti-Lineup lock — NEVER split turnaround sheets).
     - `LOC_01..LOC_06` (`ref_type: "location"`, `ref: "STYLE_REF"`, 2K High thinking) — clean establishing environment plates for every recurring room/street/world.
  2. **Phase 2 (Attach Multi-Refs to EVERY Scene & Cutout):**
     - Every scene shot carries comma-separated multi-refs (`ref: "STYLE_REF,CHAR_01,LOC_01"`).
     - Every prop/cutout carries `ref: "STYLE_REF"` (or `"STYLE_REF,CHAR_01"` when featuring the hero) so cutouts match the exact scene ink & color harmony.
     - `prune_unused_shots()` performs full transitive closure over comma-separated `ref` chains so Phase-1 anchors (`STYLE_REF`, `CHAR_*`, `LOC_*`) are **NEVER deleted or stripped**!
- **Generation Paths (Zero Manual Pasting):**
  - **Path A — Built-in DeepX Google Flow (`$0` default):** `Nano Banana 3 -> Pro -> 2.1 -> Anti-Gravity Loop` cascade via `studio_generate_assets` / `studio.py generate` (alias: `studio.py assets`). Cutouts on `#FF00FF` → `core/key.py` RGBA + clean adaptive contours.
  - **Path B — Anti-Gravity Bulk Loop (`scripts/antigravity-bulk-loop.py`):** Resumable parallel loop (`4–6` workers Android, `12–16` Desktop) with `style_anchor`, `character_refs`, `location_refs`, and `bulk-checkpoint.json`.
  - **Smart Hybrid (Best for Characters + 5–20 Min Videos):** `studio.py loop-manifest --route hybrid` sends hero character/location scenes to Google Flow and cutouts/props to Anti-Gravity Loop in parallel.
  - **Path C (Optional):** Direct Gemini API (`GEMINI_API_KEY` + `gemini-nano-banana-3`, native RGBA).
- **Visual Proof Gate:** Always run `python3 studio.py lint` AND `python3 studio.py consistency` before render; `--regen` any drifting shots.

---

## 6. Long Videos (5 to 20+ Min Rule — Zero "Empty-Empty" Scenes!)
For any video **5 minutes or longer** (5m, 10m, 15m, 20m+):
1. **Chapter-by-Chapter Writing:** Build the script and storyboard in **2–3 min chapters** (~140–160 words/min), then combine into one master `LINES.tsv`, `SHOTS.json`, and `EDIT.json`. **NEVER summarize, shorten, or starve later minutes.**
2. **Zero-Empty-Scene Visual Density Mandate (`>= 65%` asset-to-line minimum, visual beat every `1.5–3.0s`):**
   - Lock `1 STYLE_REF + 1–5 CHAR_XX + 4–6 LOC_XX` in Phase 1.
   - Generate fresh unique scene plates on **at least 60%+ of scenes** (`idx % 2 == 0` + every hook, story beat, turning point, climax, and act opener) — NEVER skip 2 of 3 scenes!
   - On alternating beats, **NEVER leave a blank empty wall**: pair a locked `LOC_XX` establishing plate (with fresh camera framing / punch-in / rack-focus) OR a scene-derived dimensional card with a **bespoke script-matched hero cutout (`ct_sNN_...`) or animated data/number widget**!
   - `studio.py lint` automatically warns if a long video misses `STYLE_REF`, leaves `>35%` of shots unlinked to anchors, or drops below `65%` visual coverage.
3. **Smart Hybrid + Checkpoints:** Use `--route hybrid` (or Anti-Gravity Loop) so 100–300+ assets resume cleanly if interrupted.
4. **Voice for Long Videos:** Per-line `vo_parts/` cache avoids re-generating unchanged lines. If Cartesia free quota is low, use `$0` unlimited **Edge Neural TTS** (`--provider edge`).
5. **Music Arc (if BG Music = Yes):** Switch crossfaded music tracks every `3–4 min` (`bed_01..bed_05`) so 10–20 min videos stay fresh.
6. **Split & Lossless Single-Bed Join (Flat `<180 MB` RAM on Android & Desktop):**
   ```bash
   python3 studio.py split --project projects/<name> --part-sec 120 --render
   python3 studio.py join  --project projects/<name> --out master.mp4
   ```
   *(Auto-resumes already finished parts; pass `--force` only to re-render. Joins video-only 30fps CFR chunks with `-c:v copy` over ONE seamless `-14 LUFS` `mix.wav`.)*

---

## 7. Complete 30fps Smooth Animation Guide (Every Element Explained Clearly)
Every video defaults to **silky 30fps (`fps: 30`, `CAM_FPS: 30`)** using critically-damped cubic/Bezier curves (`Image.BICUBIC`, zero 12fps camera stutter, zero Nyquist vibration, zero crunchy jitter):

| Category | Exact `EDIT.json` Types & Controls | How It Looks & Best Practices |
|---|---|---|
| **1. Visual & Camera Motion** | `camera`: `"breath"`, `"dolly_drift"`, `"punch_react"`, `"push_in"`, `"drift"`, `"pan_right"`, `"pull_out"` · `bg_focus: true` · `cuts: [...]` · `bg_events: [...]` · `diorama_3d` / `depth25d` | Continuous organic 30fps camera breathing & drift; `bg_focus: true` softly blurs & dims the background (`5.2px`, `16%`) when a hero cutout or data card lands so subjects pop with cinema depth. |
| **2. Cutout Animation** | `type: "asset"` · `enter`: `"squash_pop"`, `"crash_in"`, `"pop"`, `"rise"`, `"slide_left"`, `"slide_right"` · `motion: "float"` · `slot`: `"hero_right"`, `"hero_left"`, `"right"`, `"left"`, `"auto"` · `state_swap` | Smooth critically-damped spring pop + subtle weightless 2.5D float. Auto `match_scene_lighting` blends color temperature into the background; dark scenes get warm specular rims instead of glaring white clipart borders. Never slap tiny cutouts into busy corners. |
| **3. Text Animation & Dynamic Fonts** | `type`: `"title"`, `"keyword"`, `"bigtext"`, `"kicker"`, `"callout"`, `"highlight_sweep"`, `"manifesto_stack"` · `enter`: `"ae_slide_up"`, `"ae_scale_blur"`, `"blur_reveal"`, `"word_pop"`, `"char_reveal"`, `"wipe"` · `box`: `"stickman_tag"`, `"highlighter"`, `"kraft_tape"`, `"doodle_circle"`, `"pill"` | **NEVER reuse one static font across different topics!** `resolve_topic_fonts()` auto-selects from **10 curated Latin + crisp upright Nepali/Hindi Devanagari packs** (`tech_ai_future`, `finance_wealth`, `history_empire`, `crime_mystery`, `psychology_mind`, `science_curiosity`, `story_playful`, `mythology_epic`, `documentary_press`, `viral_hook`) shaped via HarfBuzz `libass`. Max 2 short text items/scene. Never use flat snow-white cards (`derive_card_palette()` harmonizes card tones to the scene). |
| **4. Number & Data Animation** | `type: "odometer"` (rolling digits), `type: "counter"` (`box: "stickman_tag"` or hero), `type: "spline_chart"`, `type: "bar_chart"` / `"bar_race"`, `type: "kpi_ring"`, `type: "calc_card"`, `type: "balance_scale"`, `type: "psychology_meter"`, `type: "timeline"` | Full 30fps smooth `ease_out_cubic` / `ease_out_expo` rolling & growth (zero 24-step ticking!) with smooth fade + critically-damped entrance glide. Always pass real `from`, `to`, `prefix` (`₹`/`$`), `suffix` (`%`/`Cr`/`M`), and `label`. |
| **5. Captions (Subtitles)** | `captions`: `"auto"` / `"off"` · Styles: `"movie_sub"`, `"cinema_glow"`, `"vox_pill"`, `"pop"`, `"box"` · per-scene `captions: false` on intros/chapter titles | Locked at **0.0ms** phrase start with silky `0.09s` cubic fade-in, exact word-by-word highlight, and smooth `0.09s` fade-out (never abrupt pop or vanish). Always `"off"` for `stickman`. |
| **6. Transitions** | `transition`: `"smooth_glide"`, `"smooth_zoom"`, `"whip_pan_blur"`, `"smooth_morph"`, `"swish_wipe"`, `"iris_reveal"`, `"whip_paper"`, `"anamorphic_wipe"`, `"cut"` | Optical motion-blurred glides & zooms mixed with clean cuts on beat hits — never jarring or repetitive. |

---

## 8. 0.0ms Razor-Sharp Whisper & Acoustic Sync + Humanized Audio (`-14 LUFS`)
- **Zero-Millisecond Voice-to-Asset Sync (`studio.py sync`):**
  - **Whisper + Monotonic Fuzzy DP:** `faster-whisper` (`vad_filter=True`, `beam_size=5`, auto-inferred script language, fallback to `openai-whisper`) + Unicode NFC Devanagari/English fuzzy Needleman-Wunsch DP so number/spelling differences (`50,000` ↔ `50000`, `इंसानों` ↔ `इंसानो`) lock to exact Whisper bounds.
  - **2ms Pure-NumPy Acoustic Onset Snapping:** Snaps every line/phrase start to the exact 2ms acoustic voice onset (works on Android & Desktop with zero extra libs), corrects Edge-TTS MP3 codec priming delay (~25–50ms), and uses an exact integer `total_samples / SR` cursor (**0.000ms cumulative drift**).
  - **0.0ms Visual == SFX Parity:** `cue_lead: 0.0` + nearest 30fps frame-boundary snapping in `Timeline` + identical fuzzy/phrase matching in `mix.Resolver` guarantees voice, visuals, captions, and SFX hit on the **exact same millisecond**.
- **Anti-Robot Humanized Voice & Stacked Silence Remover:**
  - **3-Tier Zero-Robot Voice (`core/voice.py` + `core/cartesia_tts.py`):** Cartesia Sonic 3.6 (`2026-08-14` native `generation_config`, `--emotion auto` 3-act direction, 58 emotions, **31 emotive/Hindi voices**: `kyle`, `leo`, `maya`, `tessa`, `monica`, `gavin`, `jace`, `brandon`, `finn`, `ariana`, `anuj`, `dev`, `siya`, `rohan`, `kabir`) → `$0` Edge Neural TTS (`--provider edge`) → User Audio (`--input-audio VO.wav` + `studio.py sync`). Includes per-line RMS continuity leveling, 12ms cosine edge fades, `-60 dBFS` studio room-tone bed, and **`human-warm` 2-pass `-14 LUFS` studio mastering**.
  - **Stacked Silence Remover (`studio.py remove-silence` & auto inside `studio.py voice`):** NeuralFalcon PyDub / Librosa adaptive crossfade / zero-dep NumPy (Android-safe) + `--enhance --preset human-warm` (`--pace tight|reel|youtube|podcast|documentary`, `--keep-silence 0.05`).
  - **Respect User's BGM & SFX Choice:** Save `"audio": {"bgm": true/false, "sfx": true/false}` in `EDIT.json` and/or pass `--no-bgm` / `--no-sfx` to `studio.py mix` / `render`. Velvety cinema VO bus + vocal-pocket EQ ducked BGM + deduped foley SFX master cleanly to **-14.0 LUFS / -1.5 dBTP**.
  - **Full Audio Toolbelt:** `studio.py sync`, `remove-silence`, `voice-polish`, `voice-director`, `sfx-spot`, `sfx-index`, `ref-audio`.

---

## 9. Complete Step-by-Step Pipeline Commands
```bash
# 1. Pre-flight & project setup
python3 studio.py doctor && python3 studio.py new projects/<name>
python3 studio.py trends --style <style> --read --project projects/<name>   # optional real-time research
python3 studio.py script-audit --project projects/<name>

# 2. Voiceover + 0.0ms Whisper & 2ms acoustic onset lock
python3 studio.py voice --project projects/<name> --voice anuj --lang en
python3 studio.py sync  --project projects/<name>                           # locks VO.tsv + WORDS.tsv + cue_lead=0.0

# 3. Direct SHOTS.json (with Phase-1 STYLE_REF/CHAR_01/LOC_XX anchors) + 30fps EDIT.json
python3 studio.py direct --project projects/<name> --style <style> --aspect 16:9
python3 studio.py lint   --project projects/<name>                          # catches empty scenes & missing refs

# 4. Generate assets (Phase-1 anchors first -> Phase-2 multi-ref scenes & cutouts) + key cutouts
python3 studio.py generate --project projects/<name> --mode agent           # or `loop-manifest --route hybrid`
python3 studio.py key      --project projects/<name>

# 5. Consistency, sync, pacing & visual QC gates
python3 studio.py consistency --project projects/<name>
python3 studio.py sync-audit  --project projects/<name>
python3 studio.py pacing      --project projects/<name>
python3 studio.py qc          --project projects/<name>

# 6. Mix & Render (30fps silky master; split+join for >= 5 min videos!)
python3 studio.py mix --project projects/<name> [--no-bgm] [--no-sfx]
python3 studio.py render --project projects/<name> --fast                   # < 5 min videos
python3 studio.py split  --project projects/<name> --part-sec 120 --render  # >= 5 min videos (flat <180MB RAM)
python3 studio.py join   --project projects/<name> --out master.mp4         # lossless join over 1 seamless mix.wav
```

- **Show Final Output Inline (AntiGem Native Preview — never raw HTML video tags):**
  ```markdown
  ![Storyboard QC Sheet](/abs/path/to/project/_stills/sheet.jpg)
  ![Final Master](/abs/path/to/project/master.mp4)
  ```
