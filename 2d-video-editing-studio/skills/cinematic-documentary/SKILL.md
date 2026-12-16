---
name: cinematic-documentary
description: >-
  Universal Film-Level Cinematic Documentary & Crime Video Editing Studio (V4.1) inside
  2D Video Editing Studio. Produces Netflix Original / feature-film animated documentaries,
  true-crime thrillers, geopolitics, history, financial scams, and investigative deep-dives
  from 60s shorts up to 10–15+ minute multi-chapter films. Built around the Film-Level Cinema
  Architecture: 80% pure full-bleed 35mm animated imagery, exact 2.5D shallow-DoF rack-focus
  blur points (`bg_blur: 13.0–14.0`) with scene lighting harmonization (`match_bg: true`) and
  dark-velvet `cinema_plate` reveals (ZERO white Polaroid boxes), ported `mg-kit` 3D metallic
  sculpted glow + diagonal `light_sweep` + 35mm `light_leak` (`mg_text_fx`), light theatrical
  movie subtitles (`movie_sub`, strictly OFF on Intro, Chapters, Quotes & Verdict), voiceover-
  literal 35mm asset matching, Phase-1 `STYLE_REF` + `CHAR_01` + `LOC_01..06` long-form
  continuity lock, Smart Hybrid Google Flow + Anti-Gravity Nano Banana 3 asset routing, and
  flat-RAM Android `split` + lossless single-bed `join` rendering. 100% universal across all
  niches and languages (English, Hindi, Hinglish).
version: 4.1.0
---

# Universal Film-Level Cinematic Documentary & Crime Studio (`style: "noir"`)

> **Style ID:** `"style": "noir"` (aliases: `crime`, `suspense`, `truecrime`, `cinematic_doc`, `documentary_cinema`, `investigative`, `thriller`, `history_doc`, `geopolitics`, `mystery`)
> **Primary Target:** **Android Phone First (Termux / AntiGem Mobile, `<140 MB` RAM)** + full Desktop parity.
> **100% Universal:** Works for ANY gripping story — True Crime, Geopolitics, History, Financial Scams, Corporate Collapses, Psychology, Tech/Cyber, Mystery, or Biography — with zero channel branding.
> **Auto-Wired in Engine:** `python3 studio.py direct --project projects/<name> --style noir --aspect 16:9` now automatically compiles this EXACT Film-Level Architecture (Intro, Pure 35mm Film Spine, 2.5D Blur Rack-Focus Highlights, Dark `cinema_plate` Reveals, Chapter Openers, Verdict Outro, and Voiceover-Matched Prompts)!

---

## 1. The Exact 5-Layer Film-Level Cinema Architecture (How Every Beat Works)

NEVER turn a cinematic documentary into a cluttered slideshow or sticker collage! Every video — whether **60 seconds or 15 minutes** — is built from **5 strictly separated visual beat types** with exact blur points, exact FX, and exact caption gates:

| Beat Type | Share of Video | Exact Layout & Blur Point | Exact FX & Typography (`mg_text_fx`) | Captions (`movie_sub`) |
| :--- | :---: | :--- | :--- | :---: |
| **1. Theatrical Intro & Chapter Openers** | Beat `01` + every **2–3 min** (~14 scenes) in 10–15 min films | `layout: "era_card"` · `bg_blur: 0` (sharp 35mm establishing shot) | `era_title` (`ae_glow_reveal`, `light_sweep: true`) + `float_name` (`ae_slide_up`, `glow: 0.35`) + `fx: ["iris_spotlight", "light_leak"]` | **`false` (STRICTLY OFF!)** |
| **2. Pure Full-Bleed Animated 35mm Film** *(Story Spine)* | **55–60%** of all scenes | `layout: "cinematic_full"` · `bg_blur: 0` · **`items: []`** | **ZERO text clutter!** Pure voiceover-matched 35mm full-bleed shot + relentless living camera (`push_in`, `drift`, `pan_right`, `pull_out`) + `film_burn` / `smooth_zoom` / `dip` | **`true`** (light `movie_sub`) |
| **3. Surveillance / Archive Camcorder Beat** | Whenever VO mentions CCTV, camera, corridor, footage, recording | `layout: "cinematic_full"` · `bg_blur: 0` · **`items: []`** | `fx: "camcorder_hud"` (live ticking `REC` + timecode + `CAM 01 · ARCHIVE` inside full-bleed 16:9/9:16 safe zone) + `transition: "film_burn"` | **`true`** (light `movie_sub`) |
| **4. 2.5D Multi-Layer Rack-Focus Prop & Alive 3D Stat** | **20–22%** (numbers, money, clues, documents — never 2 in a row!) | `layout: "intel_brief"` · **`bg_blur: 9.5`** (Anamorphic Optical Bokeh Shader) + **`atmosphere: "cinema_bokeh"`** | **Multi-layer stack (NEVER 1 lonely prop!):** Left top = alive glowing sculpted 3D highlight (`font: "noir_serif"`, `material: "silver-3d"`/`"gold-3d"`, `glow: 0.55`, `glow_color: "#F2A541"`, **`light_sweep: true`**); Left mid = feathered velvet `glass_card` forensic sub-fact (`ae_slide_up`); Right = voiceover-matched forensic cutout (`enter: "depth_focus"`, **`match_bg: true`**) + `fx: ["iris_spotlight", "light_leak"]` | **`true`** (light `movie_sub`) |
| **5. 2.5D Multi-Layer Character / Twist Reveal** | **12–15%** (65% climax twist, suspect/architect/mastermind reveals) | `layout: "interrogation"` · **`bg_blur: 10.0`** (Anamorphic Optical Bokeh Shader) + **`atmosphere: "cinema_bokeh"`** | **3-layer commanding reveal (NEVER a tiny lonely square!):** Center = commanding dark-velvet **`frame: "cinema_plate"`** portrait (`CHAR_01`, `enter: "depth_focus"`, **`match_bg: true`**); Left = alive glowing `gold-3d` title (`light_sweep: true`) + `glass_card` clue; Right = voiceover-matched secondary forensic exhibit (`enter: "depth_focus"`, `match_bg: true`) + `fx: ["iris_spotlight", "light_leak"]` + `transition: "iris_wipe"` | **`true`** (light `movie_sub`) |
| **6. Theatrical Verdict / Outro** | Final scene | `layout: "redacted_statement"` · **`bg_blur: 9.5`** + **`atmosphere: "gold_dust"`** | Sliding `redact` reveal bar uncovering the final truth on the closing punch word + `fx: ["iris_spotlight", "light_leak"]` + `transition: "dip"` | **`false` (STRICTLY OFF!)** |

### Hard Film-Level Rules (Enforced Automatically by `NOIR QUALITY GATE` — ZERO Skipped Features!)
1. **Anamorphic Optical Cinema Bokeh Shader (NEVER Flat Photoshop Blur!):**
   - `bg_blur` in `render.py` automatically runs a 3-stage optical cinema shader: (a) specular highlight bokeh bloom lift, (b) 2x anamorphic horizontal-weighted optical blur capped at `9.5–10.5px` so architecture stays evocatively visible, and (c) chiaroscuro radial spotlight vignette + subtle diagonal volumetric beam + cold-teal/warm-amber split-tone — paired with **`atmosphere: "cinema_bokeh"`** (42 3-depth parallax bokeh motes) and **`"gold_dust"`** on Intros/Verdicts!
2. **Multi-Asset Richness + Alive Glowing Fonts (NEVER 1 Tiny Lonely Cutout!):**
   - Every crime/suspense highlight MUST use alive, sculpted glowing 3D serif typography (`noir_serif` + `silver-3d`/`gold-3d` + `glow: 0.52–0.55` + `light_sweep: true`) paired with multi-layer foreground composition (`glass_card` forensic proof + `depth_focus` cutout / commanding `cinema_plate` portrait). Visual richness + silky **30fps** smoothness (`fps: 30`, `CAM_FPS = 30`) drive 100% of audience retention!
3. **ZERO White Sticker / Polaroid Boxes:**
   - NEVER use `frame: "polaroid"` in `noir` (auto-flagged by `NOIR QUALITY VIOLATION`!). ALWAYS use dark-velvet **`frame: "cinema_plate"`** + **`match_bg: true`**.
4. **ZERO Consecutive Animation Repeats & ZERO Zoom-In/Zoom-Out Pumping (Silky 3D + Slide Motion Law):**
   - **HARD BAN** on irritating mid-scene `medium -> close -> wide` zoom-pumping `cuts` AND consecutive repeated camera moves, transitions, or entrances!
   - Every scene glides with **ONE smooth, uninterrupted 30fps motion** rotating strictly without back-to-back repeats across:
     - **True 3D Pinhole Parallax (`depth25d`):** `truck_right_dolly`, `crane_reveal`, `hero_orbit_3d`, `truck_left_dolly`, `archival_float` on full-bleed cinema scenes!
     - **Silky Directional Slides & Crane Moves:** `pan_right`, `parallax_drift`, `pan_left`, `rise`, `dolly_drift`, `pull_out` (never two zooms in a row!).
     - **Real 3D Perspective Card Glide (`tilt_3d`):** Live 3D yaw/pitch perspective rotation + specular glass sheen + subtle mirror reflection on `cinema_plate` portraits & alternating forensic props, paired with non-repeating entrances (`slide`, `depth_focus`, `slide_l`, `blur_focus`, `ae_scale_blur`).
     - **Non-Repeating Transitions:** `smooth_glide` → `anamorphic_wipe` → `film_burn` → `iris_wipe` → `swish_wipe` → `luma_wipe` → `dip`.
5. **100% Full-Bleed Edge-to-Edge 16:9 / 9:16 Framing (ZERO Top/Bottom Black Gaps!):**
   - `letterbox: 0.0` is locked across the entire `noir` engine — every 35mm scene fills **100% of the frame edge-to-edge** with ZERO black top/bottom letterbox bars or gaps.
6. **ZERO AI Typography Slop & Light `movie_sub` Discipline:**
   - ZERO decorative lines, ZERO `~...~` AI underlines, ZERO `//` slashes (use clean `·` middots), and **STRICTLY `"captions": false`** on Intro (`era_card`), Chapter Openers, Quotes, and Verdict (`redacted_statement`). All features (including zero consecutive camera/transition repeats and zero zoom-pumping cuts) are verified automatically by the `NOIR QUALITY GATE` in `studio.py qc` so nothing can ever be missed!

---

## 2. Voiceover-to-Asset Precision Matching (Every Visual Matches Every Spoken Line!)

Viewers drop off instantly when visuals feel generic or disconnected from the narration. Enforce **3-Level Voiceover Sync**:

1. **Voiceover-Literal 35mm Scene Prompts (`core/story_director.py` → `_build_noir_cinema_plate`):**
   - Every spoken sentence in `LINES.tsv` is translated **literally** into a 35mm anamorphic film still:
     - *Voiceover says:* `"Security camera four in the basement corridor caught a lone figure walking past the sensors."`
     - *Generated 35mm Scene:* High-angle security perspective of a dimly lit concrete basement corridor at 2 AM, lone silhouetted figure passing glowing red motion sensors, harsh overhead strip light, cold teal shadows, warm practical reflections, 35mm grain.
     - *Auto FX:* `fx: "camcorder_hud"`, `layout: "cinematic_full"`, `items: []`.
2. **Voiceover-Matched Forensic Props (`NOIR_FORENSIC_PROPS`):**
   - When the narration mentions money/scam/ledger → `prop_exhibit_ledger`; vault/key/breach → `prop_vault_keycard`; secret/file/agency → `prop_classified_dossier`; CCTV/tape/call → `prop_surveillance_tape`; city/route/border → `prop_evidence_map`; midnight/clock → `prop_forensic_watch`; bribe/cash → `prop_cash_briefcase`; court/verdict → `prop_court_gavel`; server/hack/leak → `prop_microfilm_drive`.
   - Every prop is rendered in **photoreal 35mm forensic studio lighting** (NEVER cartoon icons!) on `#FF00FF`, keyed cleanly via pure-Python `core/key.py`, and color-matched at render time with `match_bg: true` + `enter: "depth_focus"`.
3. **0ms Word-Locked Triggers (`WORDS.tsv`):**
   - Every sculpted highlight (`title`), floating forensic prop (`asset`), dark `cinema_plate` reveal (`photo`), and sliding redaction bar (`redact`) fires on the **exact spoken word** from `WORDS.tsv` (never arbitrary guessed seconds!).

---

## 3. Making 10–15+ Minute Cinematic Documentaries (Full Long-Form Architecture)

Anyone can produce a **10–15 minute Netflix-grade documentary** on an Android phone or desktop without losing character consistency, visual freshness, or running out of RAM:

### A. Exact Math & Chapter Structure for 10–15 Minute Films
| Video Length | Target Spoken Words | `LINES.tsv` Beats | Chapter Resets (`era_card`, `captions: false`) | Unique 35mm Scenes + Props |
| :--- | :---: | :---: | :---: | :---: |
| **45–60s Short** | 135–165 words | 8–14 lines | Intro only (`01`) | 10–16 assets |
| **3–5 min Mini-Doc** | 450–750 words | 35–60 lines | Intro + 1–2 Chapters | 45–75 assets |
| **10 min Deep Dive** | 1,400–1,600 words | 100–130 lines | Intro + **4 Chapters** (every ~2.2 min) | 100–140 assets |
| **15 min Feature Doc** | 2,100–2,400 words | 150–190 lines | Intro + **6 Chapters** (every ~2.3 min) | 150–210 assets |

- **Write Chapter-by-Chapter (2–3 min per chapter):** Never summarize minutes 6–15! Keep every chapter gripping with a mini-hook, escalating proof (`intel_brief`), pure visual immersion (`cinematic_full`), and a chapter cliffhanger before the next `era_card` reset.
- **Keep Language Human & Gripping (Ages 11–15+ Friendly):** Short punchy sentences, clear storytelling, zero boring textbook jargon — sounds like a master documentary storyteller speaking straight to one viewer.

### B. Phase-1 Continuity Lock (`STYLE_REF` + `CHAR_01` + `LOC_01..LOC_06`)
`studio.py direct --style noir` automatically generates Phase-1 anchors BEFORE any story shot so minute 14 looks like the exact same 35mm movie as minute 1:
1. **`STYLE_REF`:** Locks the 35mm anamorphic lens, crushed obsidian shadows, cold teal lowlights, warm amber practicals, and Kodak film grain.
2. **`CHAR_01` (`kind: "scene"`, `3:4` 35mm chiaroscuro portrait):** Locks the central suspect / leader / figure's exact face, age, hair, and dark attire across the entire 15-minute film AND doubles as the crisp `cinema_plate` portrait on twist reveals!
3. **`LOC_01..LOC_06`:** Automatically detects recurring environments (vault, security corridor, interrogation room, war room, courtroom, rain-slicked street) and locks empty 35mm establishing plates first, then attaches `ref: "STYLE_REF,LOC_XX"` (+ `CHAR_01` when the person appears) to every scene shot!

### C. Smart Hybrid Dual-Engine Asset Generation (Android-First, `$0` Default)
Run `python3 studio.py loop-manifest --project projects/<name> --route hybrid --style noir`:
- **Google Flow (`ELEMENTS_FLOW.tsv`, 4-Tier Cascade: `Nano Banana 3` → `Nano Banana Pro` → `Nano Banana 2.1` → Anti-Gravity Loop overflow):** Generates `STYLE_REF`, `CHAR_01`, `LOC_01..LOC_06`, and all **full-bleed 35mm narrative scenes** using multi-reference locking!
- **Anti-Gravity Nano Banana 3 Continuous Loop (`scripts/antigravity-bulk-loop.py` via `run_workflow`):** Generates all **foreground forensic cutouts & highlight props (`prop_*`)** in parallel (Android-safe 4–6 workers, atomic `bulk-checkpoint.json` resume, pure-Python `core/key.py` RGBA matting straight into `elements/cut/`), locked to `STYLE_REF`!
- *(Alternative pure paths also supported: Pure Google Flow `--mode agent|standard`, Pure Anti-Gravity Loop `--route all`, or Paid Gemini API `GEMINI_API_KEY`.)*

### D. Flat-RAM `<180 MB` Long-Form Rendering (`split` + Single-Bed `join`)
For ANY video **5 minutes or longer (10–15+ min)**:
1. **Voiceover:** Use per-line cached `studio.py voice` (`Cartesia Sonic 3.6` or `$0` unlimited `--provider edge` for 15-min scripts, or `--input-audio VO.wav` + `studio.py sync`).
2. **Music Arc & Beat-Mapped SFX:** Respect user's BGM/SFX choice (`--no-bgm` / `--no-sfx` if requested). For full mix, rotate dark suspense/documentary beds every 3–4 min with `-14 LUFS / -1.5 dBTP` mastering and beat-mapped risers, film burns, and hits.
3. **Chunked Render + Lossless Join (Auto-Resumes Interrupted Parts!):**
   ```bash
   python3 studio.py split --project projects/<name> --part-sec 120 --render
   python3 studio.py join  --project projects/<name> --out master.mp4
   ```

---

## 4. Ported `mg-kit` Text Animations & Cinema FX Quick Reference (`core/engine/mg_text_fx.py`)

| Property | Exact Values | Where To Use |
| :--- | :--- | :--- |
| **`box`** | `"era_title"`, `"float_name"`, `"glass_card"`, `"breaking_ticker"`, `"cctv"` | Intro/Chapters (`era_title` + `float_name`), rare broadcast callouts |
| **`enter`** | `"ae_glow_reveal"`, `"ae_slide_up"`, `"ae_scale_blur"`, `"cinema_track"`, `"mask_rise"`, `"depth_focus"` | `ae_glow_reveal` on Intro titles, `ae_slide_up` on `float_name`, `depth_focus` on ALL 2.5D foreground props & `cinema_plate` portraits |
| **`material`** | `"silver-3d"`, `"gold-3d"`, `"crimson-3d"`, `"cobalt-3d"`, `"emerald-3d"`, `"violet-3d"`, `"obsidian-3d"` | Sculpted 3D metallic sheen on rare `intel_brief` highlight stats (`silver-3d` / `gold-3d`) |
| **`glow` + `glow_color`** | `"glow": 0.35–0.48`, `"glow_color": "#F2A541"` | Multi-pass optical pyramid bloom (`fx-glow.js` port) |
| **`light_sweep`** | `"light_sweep": true` | Live diagonal specular light sweep gliding across Intro/Chapter `era_title` (`fx-light.js` port) |
| **`fx` (scene-level)** | `"iris_spotlight"`, `"light_leak"`, `"camcorder_hud"` (can be a list: `["iris_spotlight", "light_leak"]`) | Intro/Chapters (`["iris_spotlight", "light_leak"]`), Rack-Focus (`"light_leak"`), Twist (`["iris_spotlight", "light_leak"]`), CCTV (`"camcorder_hud"`) |
| **`bg_blur` (scene-level)** | `0` (sharp film), `13.0` (prop/stat rack-focus), `14.0` (portrait/twist rack-focus) | Smoothly pulls background from `0px` → creamy anamorphic bokeh |
| **`match_bg` (item-level)** | `"match_bg": true` | Auto-harmonizes foreground prop / `cinema_plate` lighting & color temperature to scene background |

---

## 5. Exact End-to-End Pipeline Commands (60s Short OR 10–15 Min Feature Film)

```bash
# 1. Create workspace & write voiceover script (LINES.tsv)
python3 studio.py new projects/<name>
python3 studio.py script-audit --project projects/<name>

# 2. Generate voiceover with exact ms WORDS.tsv (Cartesia Sonic 3.6, Free Edge TTS, or User Audio)
python3 studio.py voice --project projects/<name> --voice anuj --lang en   # or --provider edge / --input-audio VO.wav

# 3. Auto-Direct Film-Level Cinema SHOTS.json + EDIT.json (Phase-1 anchors + VO-matched 35mm shots + exact blur/FX/captions!)
python3 studio.py direct --project projects/<name> --style noir --aspect 16:9

# 4. Generate 100% AI 35mm visuals (Recommended: Smart Hybrid = Flow for scenes/chars + Anti-Gravity NB3 for cutouts)
python3 studio.py loop-manifest --project projects/<name> --route hybrid --style noir
# -> Run Google Flow MCP (`studio_generate_assets`) on ELEMENTS_FLOW.tsv + run_workflow(scripts/antigravity-bulk-loop.py)
python3 studio.py key --project projects/<name>

# 5. Consistency, 0ms Sync, Pacing & Visual QC Gates (inspect _stills/sheet.jpg!)
python3 studio.py consistency --project projects/<name>
python3 studio.py sync-audit --project projects/<name> && python3 studio.py pacing --project projects/<name> && python3 studio.py qc --project projects/<name>
python3 studio.py sheet --project projects/<name> --every 5

# 6. 3-Bus -14 LUFS Editorial Mix (respecting user BGM/SFX choice)
python3 studio.py mix --project projects/<name>              # add --no-bgm and/or --no-sfx if user opted out

# 7. Render Final Master (Short: render --fast/--1080p | 5-15+ min: split + lossless join!)
python3 studio.py render --project projects/<name> --fast    # for < 5 min
# OR for 5–15+ min long-form (flat <180 MB RAM, auto-resumes):
python3 studio.py split --project projects/<name> --part-sec 120 --render
python3 studio.py join  --project projects/<name> --out master.mp4
```

Read [PLAYBOOK.md](PLAYBOOK.md) for copy-paste Film-Level `EDIT.json` templates (including the exact Intro → Pure Film → 2.5D Rack-Focus Prop → 2.5D `cinema_plate` Twist → Chapter Reset → Verdict sequence), 35mm prompt formulas, and genre presets.
