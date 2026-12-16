---
name: retro-hybrid
description: >-
  Hybrid Retro Video Editing Studio (16-Bit Arcade Game HUD + 80s/90s VHS/CRT Camcorder &
  Synthwave Glitch Engine) inside 2D Video Editing Studio. Turns ANY topic, story, finance,
  psychology, tech, or history explainer into an ultra-engaging retro rollercoaster: live
  animated 16-bit Boss/Stat HP bars, RGB chromatic glitch headlines, 80s metallic chrome
  synthwave typography, CRT scanlines, live VHS camcorder viewfinder HUDs (`PLAY ▶ SP 1989`),
  fighting-game VS showdowns, COMBO x10 impact badges, 16-bit RPG dialogue boxes, VHS tracking
  tear & CRT power-off transitions, and rapid-fire 1.1s–1.8s viral retention pacing.
version: 3.7.0
---

# Hybrid Retro Video Editing Studio (16-Bit Arcade + 80s/90s VHS/CRT)

> **Style ID in `SHOTS.json` / `EDIT.json`:** `"style": "arcade"` (aliases: `retro`, `retro_hybrid`, `8bit`, `16bit`, `pixel`, `vhs`, `synthwave`, `crt`)
> **Dual-World Secret:** Combine **16-Bit Console Pixel Art** (stages, heroes, bosses, HP bars, loot comparisons, RPG dialogue) with **80s/90s VHS Camcorder & Synthwave CRT Glitches** (`PLAY ▶ SP 1989`, RGB split titles, chrome metallic headlines, CRT power-switch cuts) so viewers get non-stop visual dopamine from frame 0 to the final `GAME OVER / CONTINUE?` loop!

---

## 1. Visual Identity & Hybrid Dual-World Engine

- **Palette**: Deep CRT midnight `#10101C`, crisp phosphor white `#F5F5FA`, muted slate `#8C8CAA`, and **3 electric retro accents**:
  - **Arcade Gold `#FFD700`** — scores, coins, combo multipliers, victory headlines.
  - **Retro Cyan `#00E1FF`** — player HUD frames, synthwave chrome horizon, RPG borders.
  - **Arcade Crimson `#FF325F`** — bosses, damage hits, low-HP alerts, VHS REC dot.
- **Built-In CRT & VHS Finishing**:
  - Automatic subtle **CRT scanlines** (`scanlines: True`) across the whole video.
  - Nearest-neighbor crisp pixel scaling (`pixel: True`) so 16-bit sprites NEVER turn blurry.
  - Per-scene `"fx": "vhs_cam"` triggers authentic **VHS chromatic RGB aberration + live ticking camcorder viewfinder (`PLAY > // VHS-C SP`)** for nostalgic flashbacks and cold opens!
  - `arcade_hud` caption style: double-bordered 16-bit pixel HUD caption plate with gold active-word highlight!

---

## 2. Crazy Retro Text Effects, HUDs & Transitions Arsenal

### Typography Roles (`core/engine/styles.py`)
- **`retro_bold`** (`Aquawax-Black` / `Khand-Bold`) — Heavy synthwave / arcade titles & chrome gradients.
- **`retro_hud`** (`SpaceMono-Bold` / `Khand-Bold`) — Crisp uppercase monospace HUD readouts, HP bars, scores, and VHS dates.
- **`impact`** (`Anton-Regular` / `Khand-Bold`) — `COMBO x10!`, `CRITICAL HIT!`, `BOSS FIGHT!` starbursts & 3D comic pop badges.

### 8 Crazy Retro Motion-Graphic Treatments (`"type": "keyword", "box": "..."` + `"type": "hp_bar"`)
1. **`glitch_rgb`** — Chromatic cyan/magenta RGB split headline with horizontal VHS slice tear & neon shadow.
2. **`chrome_80s`** — Multi-stop 80s synthwave metallic chrome gradient (`cyan -> white horizon -> deep violet -> neon pink -> gold`) with electric outer glow.
3. **`vhs_hud`** — Phosphor-green 1980s/90s camcorder OSD strip (`"PLAY >  SP 1989"`, `"<< REW  OCT 1994"`) with embedded scanlines.
4. **`combo_pop`** — Skewed crimson/yellow `COMBO x10!` / `CRITICAL HIT!` / `LEVEL UP!` high-impact arcade badge.
5. **`rpg`** — Classic 16-bit double-bordered RPG dialogue box with right-side `▶` cursor.
6. **`comic_3d`** — Extruded 3D retro arcade/comic lettering with white die-cut contour.
7. **`neon`** — Glowing dark-plate cyber neon callout (`"PRESS START"`, `"CONTINUE? 9..."`).
8. **`hp_bar`** (`"type": "hp_bar"`) — **Live animated 16-bit segmented health/stat bar** that drains (`100 -> 14`, auto-shifting mint -> gold -> crimson!) or charges (`20 -> 92`) right on the spoken twist word!

### Crazy Retro Entrances, Glow Materials & Transitions (with `assets/mg-kit/` + `mg_text_fx.py`)
- **Entrances:** `ae_glow_reveal` (radiant bloom + live diagonal specular light sweep), `ae_scale_blur` (1.28→1.0 optical blur slam), `ae_slide_up`, `glitch_snap` (RGB channel tear + crisp horizontal snap-in), `punch_zoom` (1.38x viral hook slam-zoom), `pop`, `drop` (boss slam), `slide`, `slide_l`.
- **3D Sculpted Glow Materials:** Add `"material": "gold-3d" | "crimson-3d" | "violet-3d" | "cobalt-3d" | "silver-3d"`, `"glow": 0.55`, and `"light_sweep": true` to ANY retro title or highlight!
- **Transitions**:
  - `vhs_glitch` — VHS tape tracking tear band + RGB chromatic split across the cut!
  - `crt_power` — Classic CRT television vertical collapse to glowing cyan phosphor beam -> expand into next stage!
  - `whip` — Side-scrolling horizontal stage whip!
  - `flash` — Arcade impact hit flash!

---

## 3. High-Retention Pacing & Audience Attention Architecture

| Beat Zone | Cadence | Hybrid Retro Secret Move |
| :--- | :---: | :--- |
| **0–3s Attention Hook** | **1.0s–1.4s** | Open with `vhs_cold_open` (`PLAY > SP 1989` + `chrome_80s` title + `vhs_glitch`) OR `title_screen` (`INSERT COIN` + `punch_zoom`). Instant pattern interrupt! |
| **Stage Escalation (15%–60%)** | **1.3s–1.9s** | Alternate 16-bit stages (`stage_card`, `loot_compare`, `arcade_vs_screen`, `score_counter`) with `vhs_rewind_flashback` cuts (`fx: "vhs_cam"` + `vhs_glitch`) every 12–18s! |
| **65% Signature Boss Twist** | **1.5s–2.2s** | Fire `boss_hp_drain`! Boss drops in (`drop`), `CRITICAL HIT!` (`combo_pop`) punches in, and `hp_bar` drains live `100 -> 14` on the exact twist word! |
| **Final Boss & Loop Outro** | **1.4s–2.0s** | `synthwave_stat` climax -> `game_over` (`crt_power` transition + `glitch_rgb` `GAME OVER` + `CONTINUE? 9...` looping hook). |

---

## 4. Android-First Zero-Boring AI Artwork Law & 4-Tier Asset Engine

**PRIMARY PLATFORM — ANDROID PHONE FIRST (Termux / AntiGem Mobile):** Runs 100% natively on Android phones (`IS_MOBILE=1`, `<140 MB` RAM, Anti-Offline Server Shield, pure-Python `core/key.py` RGBA sprite matting — ZERO Mac/PC-only dependency!).

**HARD LAW (ZERO BORING PLACEHOLDERS):** Every single 16-bit stage backdrop, hero sprite, boss sprite, loot item, world map, and 80s/90s VHS/synthwave scene MUST be **100% AI-generated rich artwork** — NEVER use boxy hand-coded rectangles or flat color circles!

Before generating visuals, offer the user **Smart Hybrid (Recommended)** or Single-Engine generation:

### Recommended — Smart Hybrid: Google Flow + Anti-Gravity Nano Banana 3 Together (`--route hybrid`)
- **Consistent Character/World Stages → Google Flow (`Nano Banana 3` → `Pro` → `2.1`):** Multi-reference character & stage consistency (`ELEMENTS_FLOW.tsv`).
- **Isolated Sprites, Bosses, Loot Cutouts & Motion-Graphic Plates → Anti-Gravity Nano Banana 3 Loop (`scripts/antigravity-bulk-loop.py`):** Parallel Android-safe generation + `core/key.py` RGBA matting!

### Option 1 — Pure Google Flow (DeepX MCP) with 4-Tier Orderly Quota Fallback
- **Tier 1 (Primary):** **`Nano Banana 3`** (sharpest pixel grid & synthwave fidelity + up to 14 simultaneous sprite/style references).
- **Tier 2 (if Nano Banana 3 limit over):** automatically shift to **`Nano Banana Pro`**.
- **Tier 3 (if Nano Banana Pro limit over):** automatically shift to **`Nano Banana 2.1`**.
- **Tier 4 (if Google Flow limit over):** automatic seamless handoff to **Option 2: Anti-Gravity Agent Continuous Loop (`scripts/antigravity-bulk-loop.py`)**!
- **Execution:** `deepx_check_login` -> ask *Agent Mode (≤24/part) or Standard Mode?* -> `python3 studio.py generate --mode agent|standard` -> `python3 studio.py key`.

### Option 2 — Anti-Gravity Agent Continuous Loop (`scripts/antigravity-bulk-loop.py` via `run_workflow`)
- **Unbreakable Character Sprite & Style Consistency Lock:** Phase 1 locks **Master Style Anchor** + **every recurring Hero/Boss Character Sprite Reference (`character_refs`)** with immutable **`character_dna_fingerprint`**; Phase 2 automatically attaches `[style_anchor, *matched_character_refs]` + verbatim character DNA into EVERY stage & sprite shot!
- **Android-Safe Resumable Pool:** Auto-clamps safe mobile concurrency (`4..6` workers on Android phone, up to `12` on Desktop), atomic `bulk-checkpoint.json`, renders isolated sprites on `#FF00FF` magenta -> pure-Python `core/key.py` 32-bit RGBA straight into `elements/cut/`!
- **Execution:**
  1. `python3 studio.py loop-manifest --style arcade --aspect 9:16` (or `16:9`).
  2. Call `run_workflow` with `ScriptPath: "<studio_root>/scripts/antigravity-bulk-loop.py"` and `Args: {"project": "<project_dir>"}`.

---

## 5. The 14 Built-In Hybrid Retro Recipes (`python studio.py recipes arcade`)

| Recipe | Mode | Best For | Signature Motion & FX |
| :--- | :---: | :--- | :--- |
| `vhs_cold_open` | VHS/Synthwave | Hook / Era open | `fx: "vhs_cam"` + `vhs_hud` + `chrome_80s` (`punch_zoom`) + `vhs_glitch` |
| `title_screen` | 16-Bit Arcade | Hook / Opener | Giant title + glowing `PRESS START` neon badge |
| `stage_card` | 16-Bit Arcade | Place / New Act | `STAGE 1` title + side-sliding hero sprite |
| `boss_reveal` | 16-Bit Arcade | Villain / Problem | `*BOSS* FIGHT` + boss sprite `drop` + HP tag |
| `boss_hp_drain` | Hybrid Arcade | 65% Plot Twist | `combo_pop` (`CRITICAL HIT!`) + `glitch_rgb` + live draining `hp_bar`! |
| `arcade_vs_screen` | 16-Bit Fighter | Comparison | Dual sprites (`slide_l` / `slide`) + dual `hp_bar`s + `glitch_rgb` `VS` + `rpg` box |
| `synthwave_stat` | 80s Synthwave | Shocking Number | `combo_pop` (`COMBO x10!`) + live `counter` + `chrome_80s` + `crt_power` |
| `vhs_rewind_flashback` | 80s/90s VHS | Flashback / Quote | `fx: "vhs_cam"` + `<< REW` `vhs_hud` + archive card + `vhs_glitch` |
| `rpg_dialogue` | 16-Bit RPG | Quote / Character | Centered sprite + double-bordered `rpg` dialogue box (`▶`) |
| `loot_compare` | 16-Bit Arcade | Two Options | Side-by-side item sprites + `CHOOSE *ONE*` |
| `score_counter` | 16-Bit Arcade | Stat / Metric | Live `SCORE` counter + hero sprite |
| `level_map` | 16-Bit World | Geography / Journey | Top-down 16-bit world map + `WORLD MAP` kicker |
| `power_up` | 16-Bit Arcade | Solution / Upgrade | `POWER *UP*` + glowing item sprite |
| `game_over` | Hybrid CRT | Outro / Loop | `crt_power` transition + `glitch_rgb` `GAME OVER` + `CONTINUE? 9...` |

Read [PLAYBOOK.md](PLAYBOOK.md) for sprite & VHS backdrop prompt formulas, copy-paste `EDIT.json` timelines, and beat-mapped retro SFX cue maps.
