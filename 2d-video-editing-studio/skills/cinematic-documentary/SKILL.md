---
name: cinematic-documentary
description: >-
  Universal Cinematic, Documentary & Crime Video Editing Studio — High-retention prestige
  documentary, true-crime thriller, geopolitical, historical, financial, investigative, and
  cinematic storytelling engine inside 2D Video Editing Studio. Unifies DeepDoc's proven
  viral hook psychology, 5-Lock Character & Environment Consistency, Beat-Mapped Cinema SFX,
  and 18-Gate QA with crazy-creative engine motion graphics: optical blur-focus typography,
  box-free wide-tracked era titles, frosted optical-glass intelligence dossiers, live ticking
  camcorder/CCTV viewfinders, iris spotlight hero reveals, red-string evidence boards,
  sliding redaction bars, 35mm film-burn & iris-wipe transitions, and -14 LUFS sidechain
  ducked audio mastering. 100% universal across all topics, niches, and languages (English,
  Hindi, Hinglish).
version: 3.7.0
---

# Universal Cinematic, Documentary & Crime Video Editing Studio

> **Style ID in `SHOTS.json` / `EDIT.json`:** `"style": "noir"` (aliases: `crime`, `cinematic_doc`, `documentary_cinema`, `investigative`, `thriller`, `history_doc`, `geopolitics`, `mystery`)
> **100% Universal Agent:** Built for **ANY** serious, gripping, high-retention story — True Crime, Geopolitics, History, Financial Scams, Corporate Collapses, Psychology, Mystery/Thriller, Biography, Tech Deep-Dives, or Dramatic Storytelling — with **zero channel lock or single-creator branding**.

---

## 1. Hollywood Film-Level Visual Identity (Image-First, Zero Clutter!)

Every frame feels like a **feature film or Netflix Original** — **80% pure full-bleed animated cinema imagery / 20% highlighted theatrical moments**:

- **The Image-First Rule (CRITICAL):** NEVER drown cinema scenes in 3-4 lines of documentary text! Use theatrical typography ONLY at the **Intro / Chapter Openers** and **rare single highlighted points** (`$4.2B MISSING`, `THE ARCHITECT`). On all other beats, let the full-bleed 35mm animated image + smooth camera motion + clean captions carry the story!
- **2.5D Shallow-DoF Rack-Focus & Color-Matched Motion Graphics (ZERO Sticker-Box Polaroids!):**
  - Whenever a foreground prop, evidence object, or subject portrait enters over a scene, NEVER slap a bright white Polaroid sticker box onto a sharp background!
  - ALWAYS enable **`"bg_blur": true`** (smoothly pulls the background from sharp `0px` → creamy anamorphic `12.5px` bokeh blur + subtle `0.76` dim), **`"match_bg": true`** (harmonizes foreground color temperature & exposure directly to the scene's lighting!), **`"frame": "cinema_plate"`** (sleek dark-velvet film frame with subtle inner lens vignette & 1px specular rim), and **`"enter": "depth_focus"`** (continuous 2.5D Z-plane parallax float!).
- **Palette & Grade**: Near-black cinema base `#0A0B0E`, warm archival off-white ink `#ECE8DE`, cold cyan shadows `#78AAD2`, warm practical amber highlights `#F2A541`, and **blood-red `#D7263D` reserved strictly** for rare highlight accents & live REC indicators.
- **Cinema Motion**: Relentless anamorphic `push_in` (6.8%), `depth_focus` 2.5D parallax, `cinema_track` Netflix opening titles, `mask_rise` clip-mask reveals, and `film_burn` / `iris_wipe` / `smooth_zoom` transitions.

---

## 2. Netflix Documentary & Feature-Film Typography Law (ZERO AI Slop!)

**HARD BAN ON DUMMY AI GRAPHICS:**
- **ZERO** generic decorative lines above/below titles (`---- TITLE ----`), **ZERO** accent underlines, **ZERO** AI-template `//` slashes (use clean typographic middots `·` like `MUMBAI · NOVEMBER 1992`), **ZERO** cramped SaaS UI pills with vertical side pipes, and **ZERO** tiny unreadable micro-badges!
- Every text element MUST look like a **Netflix Original Documentary / Feature Film title sequence**:
  - **Massive Theatrical Serif & Display Hierarchy:** `noir_serif` (`PlayfairDisplay-Bold` / `YatraOne-Regular`) + `cinema_era` (`Montserrat-ExtraBold` / `Khand-Bold`) + `cine_clean` (`Manrope-Bold` / `NotoSansDevanagari-Bold`).
  - **Subtle Ivory-to-Champagne Metallic Film Sheen** + deep theatrical dark optical halo (zero harsh box borders!).
  - **Real Feature-Film & After Effects Text Animations (Ported from `assets/mg-kit/` → `core/engine/mg_text_fx.py`):**
    - **`ae_glow_reveal`** — Optical focus pull + multi-pass `fx-glow` cinema bloom + live diagonal specular **`light_sweep`** gliding across the title (`MUMBAI · NOVEMBER 1992`).
    - **`ae_scale_blur`** — Scale `1.28 -> 1.0` + 14px optical defocus pull (`text.js`).
    - **`cinema_track`** — Signature Netflix opening title: optical defocus-to-sharp pull + subtle breathing expansion (`0.96 -> 1.00`).
    - **`mask_rise` / `ae_slide_up`** — DaVinci Resolve / After Effects track-matte upward clip-mask reveal (clean, expensive, zero boxy pop-in).
    - **Sculpted 3D Metallic Materials & Glow (`material` + `glow` + `light_sweep` + `fx: "light_leak"`):** Apply `"material": "silver-3d" | "gold-3d" | "crimson-3d" | "cobalt-3d" | "emerald-3d" | "violet-3d" | "obsidian-3d"`, `"glow": 0.45` (multi-pass pyramid bloom from `fx-glow.js`), `"light_sweep": true` (diagonal specular sheen from `fx-light.js`), and `"fx": "light_leak"` (warm 35mm corner light leak) on intro titles and highlighted points!
    - **`depth_focus`** — 2.5D rack-focus Z-plane parallax float for foreground evidence/portraits over blurred backgrounds.
  - **Box-Free Film Eyebrows (`"design": "cinema_clean"`):** Wide-tracked warm champagne-gold eyebrow typography (`CHAPTER ONE · THE EVIDENCE`) with soft shadow — zero numbered AI template boxes!

### 8 Prestige Film Typography & Documentary Callout Treatments (`"type": "keyword", "box": "..."`)
1. **`era_title`** — Massive theatrical serif (`PlayfairDisplay-Bold`) with warm ivory-to-champagne metallic film sheen, wide `0.18` tracking, deep optical halo, ZERO lines & ZERO boxes (`"MUMBAI · NOVEMBER 1992"`).
2. **`float_name`** — Clean wide-tracked (`0.22`) Netflix subtitle / location whisper with deep cinema shadow (`"THE NIGHT THE VAULT OPENED"`).
3. **`glass_card`** — Bold, broadcast-scale editorial cinema fact typography floating on a softly feathered velvet-dark gradient scrim (no SaaS pill border, no dummy pipe — supports `*gold*` accent words!).
4. **`breaking_ticker`** — Prestige documentary broadcast fact band with glowing crimson live dot, bold tracked uppercase typography, and smooth feathered fade.
5. **`cctv` / `timestamp`** — Monospaced surveillance tag with red recording dot (`"02:14:09 · CAM 04"`).
6. **`redact_bar`** — Heavy archival blackout strip (or animated `"type": "redact"` that slides open on the exact reveal word!).
7. **`torn`** — Ripped archival newspaper/evidence scrap with soft shadow.
8. **`label`** — Heavy archival exhibit tag.

### Subtle Movie Subtitle Law (`"captions": "movie_sub"`) — WHERE TO USE & WHERE NEVER TO USE
NEVER use chunky TikTok/Reels bold karaoke captions with loud red/orange flashing words inside a cinematic documentary film! Always use **`"captions": "movie_sub"`**:
- **Look & Feel:** Light, refined theatrical movie subtitles (`Manrope-SemiBold` / `NotoSansDevanagari-Bold`, `35px` @ 1080p 16:9 / `42px` @ 9:16), warm cinema off-white `#F4F1EA` at soft opacity, subtle feathered shadow, tucked gracefully above the bottom letterbox bar with a gentle fade — **zero thick black cartoon outlines, zero loud red/orange jumping words**.
- **EXACT CAPTION PLACEMENT RULES (MANDATORY):**

| Scene Type | Captions (`"captions"`) | Why (Film Editing Discipline) |
| :--- | :---: | :--- |
| **Intro / Opening Title Card (`era_opener`, `cold_open`)** | **`false` (OFF)** | **STRICTLY ZERO captions on the Intro!** Let the theatrical opening title breathe like a real movie / Netflix Original. |
| **Chapter / Act Shift Title Cards (`era_title`)** | **`false` (OFF)** | Never fight a centered theatrical chapter title with subtitles underneath it. |
| **Full-Screen Quotes & Big Stat Title Beats (`witness_quote`, `case_number`)** | **`false` (OFF)** | Never force the viewer to read the same words twice on screen. |
| **Final Verdict / Outro Title (`verdict`)** | **`false` (OFF)** | Let the final theatrical line land in clean silence/focus. |
| **Pure Full-Bleed Animated Film Scenes (`cinematic_scene`, `camcorder_tape`)** | **`true` (`movie_sub`)** | Subtle theatrical movie subtitles support spoken narration cleanly without distracting from 35mm imagery. |
| **2.5D Rack-Focus Reveal Beats (`dossier_glass`, `twist_reveal`, `breaking_intel`)** | **`true` (`movie_sub`)** | Keep `movie_sub` subtle at the bottom ONLY when the voiceover adds context beyond the single highlighted stat/name; set `false` if the spoken line is identical to the on-screen highlight. |
| **16:9 YouTube Cinema Films (Optional Pure Mode)** | **`movie_sub` or `"off"`** | Default to light `movie_sub` on story scenes (OFF on Intro/Chapters/Outro); set global `"captions": "off"` if uploading native YouTube `.srt` closed captions instead. |

### Creative Variety Law (Anti-Template Budget)
- Rubber stamps (`CLASSIFIED`, `EXPOSED`, `CONSPIRACY`) are capped at **max 2x per video, ≥ 3 scenes apart**.
- Other emphasis beats rotate across `tab`, `tape`, `scrawl`, `seal`, `glass_card`, `redact`, and `counter` (automatically audited by `core/engine/variety.py`).
- **Max 2 text elements per scene** (Rule of One Dominant Idea). Never stack kicker + title + 3 badges + stamp simultaneously.

---

## 3. Viral Retention Architecture (Absorbed from DeepDoc Story Engine)

### The 0–3 Second Scroll-Stopper Cold Open Law
- **HARD BAN** on slow intros: ZERO `"Hello friends"`, `"Welcome back"`, `"Today we will talk about"`, or `"Ek baar ki baat hai"`.
- Open directly inside **crisis, contradiction, timestamp, shocking number, or unanswered mystery**:
  - Beat 1 (`0.0s–2.2s`): `era_opener` or `cold_open` (`film_burn` or `punch_zoom`, `iris_spotlight`, sub-bass `intro_pulse` SFX).
  - Beat 2 (`2.2s–4.5s`): Visual proof / `camcorder_tape` or `breaking_intel` raising the stakes immediately.
  - Beat 3 (`4.5s–7.5s`): The **Core Open Loop** (the question that forces viewers to stay until the final 10 seconds).

### Pacing & Open-Loop Re-Hook Math
| Format | Target Words | Visual Beats | Beat Cadence | Re-Hook Cadence |
| :--- | :---: | :---: | :---: | :---: |
| **45–60s Short / Reel** | 135–175 words | 20–32 beats | **1.4s–2.4s** (hook 1.0–1.5s) | Every **8–12 seconds** |
| **2–3 min Mini-Doc** | 280–450 words | 60–110 beats | **1.5s–2.5s** | Every **20–30 seconds** |
| **5–15 min Deep-Dive** | 700–2,200 words | 150–450+ beats | **1.6s–2.8s** (contrast with 3.5s breathing holds) | Chapter reset every **2–3 min** |

### 7-Act Psychological Story Arc (Long-Form & High-Retention Shorts)
1. **Act 1 — Cold Open Crisis** (0–12%): Timestamp + shocking consequence + open question.
2. **Act 2 — The Setup / Normal World** (12–25%): Establish the key figure (`prime_suspect`) and world (`era_opener`).
3. **Act 3 — The Hidden Mechanism / Conspiracy** (25–48%): Assemble clues (`evidence_board`, `dossier_glass`, `two_suspects`).
4. **Act 4 — Escalation & Data Shock** (48–62%): Hard numbers hit hard (`breaking_intel`, `case_number`, `cctv_grid`).
5. **Act 5 — Signature Hero Twist (~65% mark)** (62–75%): Pattern interrupt! `twist_reveal` (`iris_wipe` + `iris_spotlight` + `redact` reveal + dramatic boom).
6. **Act 6 — Fallout & Confrontation** (75–90%): Witness testimony (`witness_quote`), camcorder evidence (`camcorder_tape`), consequences.
7. **Act 7 — Lingering Verdict** (90–100%): Close the opening loop with a chilling or unforgettable final line (`verdict`).

---

## 4. Android-First Zero-Boring AI Artwork Law & 4-Tier Asset Engine

**PRIMARY PLATFORM — ANDROID PHONE FIRST (Termux / AntiGem Mobile):** This entire studio runs natively on Android phones (`IS_MOBILE=1`, `<140 MB` RAM, Anti-Offline Server Shield, pure-Python `core/key.py` RGBA matting — ZERO Mac/PC-only dependency!).

**HARD LAW (ZERO BORING PLACEHOLDERS):** Every single scene background, character portrait, forensic exhibit, archival photo, and atmospheric plate MUST be **100% AI-generated studio-grade artwork** — NEVER draw plain PIL shapes, flat colored boxes, or empty solid backgrounds!

Before generating visuals, offer the user **THREE official Android-first asset modes** (with **Smart Hybrid** recommended so BOTH Google Flow & Anti-Gravity Nano Banana 3 do what they do best!):

### Option 1 (Recommended) — Smart Hybrid: Google Flow + Anti-Gravity Nano Banana 3 Together
- **Character & World-Consistent Narrative Scenes → Google Flow (`Nano Banana 3` → `Pro` → `2.1`):** Uses Google Flow's multi-reference locking (up to 14 refs) for every recurring character & consistent cinematic story environment (`ELEMENTS_FLOW.tsv`).
- **Motion-Graphic Cutouts, Foreground Props, Exhibits & Highlight Plates → Anti-Gravity Nano Banana 3 Loop (`scripts/antigravity-bulk-loop.py`):** Generates crisp foreground motion-graphic assets in parallel, locked to the Google Flow Style Anchor, with pure-Python `core/key.py` RGBA matting on Android!
- **Run:** `python3 studio.py loop-manifest --route hybrid --style noir` → generate `ELEMENTS_FLOW.tsv` on Google Flow + run `run_workflow(scripts/antigravity-bulk-loop.py)` for the motion-graphic cutouts!

### Option 2 — Pure Google Flow (DeepX MCP) with 4-Tier Orderly Quota Fallback
- **Tier 1 (Primary):** **`Nano Banana 3`** → **Tier 2:** **`Nano Banana Pro`** → **Tier 3:** **`Nano Banana 2.1`** → **Tier 4:** seamless automatic handoff to **Anti-Gravity Agent Continuous Loop** if Flow quota is exhausted.
- **Execution:** Run `deepx_check_login` -> ask *Agent Mode (≤24/part) or Standard Mode?* -> `python3 studio.py generate --mode agent|standard` -> `python3 studio.py key`.

### Option 3 — Pure Anti-Gravity Agent Continuous Loop (`scripts/antigravity-bulk-loop.py` via `run_workflow`)
- **Unbreakable Character Reference & DNA Consistency Lock:** Phase 1 locks Master Style Anchor + every recurring Character Reference Portrait (`character_refs`) with immutable `character_dna_fingerprint`; Phase 2 auto-attaches `[style_anchor, *matched_character_refs]` + verbatim character DNA into EVERY shot.
- **Android-Safe Resumable Pool:** Safe mobile concurrency (`4..6` workers on Android phone), atomic `bulk-checkpoint.json`, `#FF00FF` magenta → pure-Python `core/key.py` 32-bit RGBA straight into `elements/cut/`!
- **Run:** `python3 studio.py loop-manifest --route all --style noir` → `run_workflow(ScriptPath="scripts/antigravity-bulk-loop.py")`.

### 5-Lock Character & Environment Consistency Protocol (Applies to BOTH Options)
1. **Lock 1 — Master Style & Cast Anchors**: Define an immutable `character_dna_fingerprint` (exact age, face, hair, outfit + color hex, lighting mood) for every recurring person and generate **ONE single-frame 3/4 portrait** per key character + key empty location plates first (NEVER 4-panel turnaround collages!).
2. **Lock 2 — Wave-1 Pilot Gate (3–4 Shots)**: Generate Beat 1 + primary character/location shots first, inspect visually, and lock the strongest frame as style anchor.
3. **Lock 3 — Zero-Bleed Batch Generation**: Keep consistent 35mm anamorphic chiaroscuro prompt lock on EVERY shot; attach only visible cast/location references for each shot.
4. **Lock 4 — Word-Locked `EDIT.json` Choreography**: Every visual, redaction reveal, red string, glass card, and counter triggers on the **exact spoken word** from `WORDS.tsv`.
5. **Lock 5 — Contact Sheet & Strict QA (`studio.py check` + `studio.py sheet`)**: Inspect every rendered beat for zero text overlap, safe-zone compliance, palette consistency, and `-14 LUFS` audio balance.

---

## 5. Beat-Mapped Cinema SFX & Audio Mastering (`core/mix.py`)

Never ship a dry slideshow with silent cuts. Layer 10 narrative SFX categories onto exact visual/word cues:
- `intro_pulse` / sub-bass riser on Beat 1 cold open (`0.0s`)
- `film_burn` / soft whoosh bridged `-0.10s` across major Act transitions
- `dramatic_hit` / boom on `twist_reveal`, `redact` reveal, and rubber stamp slams
- `tension_riser` leading into prime suspect or conspiracy reveals
- `clock_tick` under ticking deadlines or countdowns
- `story_foley` (camera shutter on `polaroid` drops, paper flip on `dossier_glass`, keyboard/radio static on `cctv_grid` & `camcorder_tape`)
- **Mix Target**: Voiceover anchored at **`-14.0 LUFS` / `-1.0 dBTP`**, BGM sidechain-ducked smoothly **`-22 to -24 dB` under voice** and swelling cleanly during deliberate pauses.

---

## 6. The 14 Built-In Scene Recipes (`python studio.py recipes noir`)

| Recipe | Best For | Signature Motion & FX |
| :--- | :--- | :--- |
| `era_opener` | Cold open / Act shift / Location | `era_title` (`blur_focus`) + `float_name` + `iris_spotlight` + `film_burn` |
| `cold_open` | Hook / Mystery reveal | `kicker` + sliding `redact` bar + `CLASSIFIED` stamp |
| `dossier_glass` | Evidence / Intel breakdown | Dual frosted `glass_card` callouts + `punch_zoom` forensic cutout |
| `camcorder_tape` | Archive / Found footage | Full-frame live ticking `camcorder_hud` + `cctv` tag |
| `breaking_intel` | Shocking stat / Financial hit | Live `counter` + `punch_zoom` evidence + `breaking_ticker` strip |
| `twist_reveal` | 65% Signature Plot Twist | `iris_wipe` + `iris_spotlight` + polaroid + `glass_card` + `EXPOSED` stamp |
| `evidence_board` | Connecting suspects/clues | 4 pinned polaroids + animated red strings drawn on named words |
| `prime_suspect` | Character / Villain dossier | Centered portrait + 3 forensic callout pointers + `tab` emphasis |
| `witness_quote` | Real quotes / Testimony | Prestige `serif` quote + broadcast `lower_third` |
| `cinematic_scene` | Atmospheric breathing hold | Edge-to-edge 35mm plate + slow `push_in` + discreet `cctv` tag |
| `cctv_grid` | Multi-angle night timeline | 2x2 surveillance quad grid |
| `two_suspects` | Rivalry / Conflict compare | Side-by-side polaroids + `*WHO* LIED?` headline |
| `case_number` | Key year / Casualty / Sum | Giant plain `counter` + pinned polaroid detail |
| `verdict` | Unforgettable Outro | Redacted final truth sliding open on the last key word |

Read [PLAYBOOK.md](PLAYBOOK.md) for copy-paste `EDIT.json` sequences, 14-genre visual/SFX presets, and prompt engineering templates.
