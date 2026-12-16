# 2D Video Editing Studio — V4.2.0 (Universal Multi-Character & 30fps Long-Form Engine)

**Autonomous 2D & 2.5D Broadcast Video Production Engine for Android (Termux / AntiGem Mobile) & Desktop (macOS / Linux / Windows).**

Turn a topic, brief, or script into a polished, **0.0ms Whisper + acoustic word-synced** explainer or documentary across **6 official flagship styles**, a **Universal 14-Archetype Multi-Character Designer (`studio.py character` — 10,000+ unique looks + custom user character prompts + automatic `CHAR_01..CHAR_04` casts, zero hardcoded single stickman)**, **Phase-1 `STYLE_REF + CHAR_XX + LOC_XX` consistency lock & zero-empty-scene 5–20+ min engine**, **silky 30fps animations** (captions, visuals, text, numbers & cutouts), **10-pack topic-adaptive Latin + Devanagari fonts**, **real-time trending topic search & deep article reader**, **Nano Banana 3 dual-path visual generation**, a **3-tier humanized voice waterfall**, **3-bus `-14 LUFS` audio mastering (with optional BGM & SFX toggles)**, and **resumable single-bed long-form rendering** — staying flat **under 140–180 MB RAM** on Android phones.

---

## Install as an AntiGem Plugin

1. Open **AntiGem** → **Settings → Custom AntiGem Plugins → Repositories**.
2. Add repository:
   ```text
   Dipeshkrydv/antigem_plugins
   ```
3. Click **Install** on **2D Video Editing Studio (v4.2.0)**.

### Local Python Dependencies
```bash
pip install -r requirements.txt
# Optional Path B (Direct Gemini API v1beta) & local audio alignment:
pip install "google-genai>=3.8.0" faster-whisper
# Verify environment & FFmpeg/libass/HarfBuzz support:
python3 studio.py doctor
```
> **Note:** V4.0 eliminates the `soundfile` / `libsndfile` system dependency by writing 48 kHz 16-bit PCM WAV via Python stdlib `wave` + `numpy`.

---

## 6 Flagship Official Styles (+ 2.5D Depth Parallax)

Run `python3 studio.py styles` or inspect [`STYLES.md`](./STYLES.md) for palettes, typography contracts, and ready-to-use scene recipes.

| # | Style Key | Description & V4.0 Signature Craft |
|---|---|---|
| 1 | `finance` | **High-Detail 2D Cartoon Finance & Mixed Cinema MG (V4.2 Hybrid)** — Story-first 2D cartoon storytelling mixed with living 3D cinema stages (`cinema_3d_dark`/`cinema_3d_light`), compounding spline curves, `calc_card`, KPI counters, and parabolic coin flows (`--visual-mode auto \| cartoon_only \| explain_only`). |
| 2 | `vox` | **Vox 3-Mode 3D Cinema Diorama** — `vox_white`, `vox_mix`, and `vox_dark` (+ `vox_linen`) combining multi-plane photorealistic Nano Banana 3 assets into unified 3D camera dioramas (`diorama_3d`) with minimal typography only. |
| 3 | `stickman` | **Stickman Hybrid Documentary (V4.5 Universal Multi-Character)** — Silky 30fps full-bleed 2D cartoon scenes + living camera (`breath`/`dolly_drift`/`punch_react`), **14 studio character archetypes × 12 palettes + custom user prompts (`studio.py character`) + multi-character `CHAR_01..CHAR_04` casts**, Rule-of-Thirds rack-focused cutouts (`bg_focus`, `match_scene_lighting`), scene-palette-derived dimensional `stickman_card`s (`derive_card_palette()`), 10-pack topic-adaptive Latin + upright Devanagari fonts, and zero burnt-in subtitles. |
| 4 | `noir` | **Cinematic Documentary & Crime Noir** — Film-level 35mm full-bleed (`80%+`), shallow-DoF `bg_blur` rack-focus bokeh, `match_bg` lighting, dark-velvet `cinema_plate`, sculpted `mg_text_fx` glow/light-sweep, `movie_sub` (OFF on intro/chapters). |
| 5 | `doodle` | **Hand-Drawn Doodle** — Warm `#F8F6EF` paper, strict 3-crayon palette, `Kalam` hand lettering, drawn-on whiteboard reveals. |
| 6 | `arcade` | **Hybrid Retro (16-Bit Arcade + 80s/90s VHS/CRT)** — Pixel-art stages & sprites, VHS camcorder HUD, CRT scanlines, animated 16-bit HP bars, synthwave glitches, RPG double-border dialogue boxes. |

### 2.5D / 3D Multi-Plane Depth Parallax (`core/engine/depth25d.py`)
- Exact pinhole camera presets (`dolly_in_hero`, `truck_right_dolly`, `hero_orbit_3d`, `crane_reveal`, `rack_focus_pull`, `archival_float`).
- **Z-Sandwiched Typography:** Place editorial headlines *behind* midground subjects while foreground elements drift past.
- 4-level O(1) DoF bokeh mip-pyramid, Telea inpainting behind cutouts, and LRU stage eviction (`<=2` live stages, `<140 MB` mobile RAM).

---

## Verified Dual-Path Nano Banana 3 Visual Engine (`core/nano_banana.py`)

| Feature | Path A — Built-in DeepX Google Flow (**Default, $0**) | Path B — Direct Gemini API `v1beta` (**Optional**) |
|---|---|---|
| **Setup** | Google login in AntiGem browser (`deepx_check_login`) | `GEMINI_API_KEY` env var + `google-genai >= 3.8.0` |
| **Model Cascade** | `Nano Banana 3` → `Nano Banana 2.1` → `Nano Banana 2 Lite` | `gemini-nano-banana-3` → `gemini-nano-banana-2.1` |
| **Resolution & Ratios** | `1k`/`2k` native + `2K`/`4K`/`8K` upscale · 14 live aspect ratios | `1K`/`2K`/`4K` + direct `upscale` (`2K`/`4K`/`8K`) |
| **Thinking & Refs** | `Low` / `Medium` / `High` · up to 14 refs + Character Studio `@handle` | `minimal` / `medium` / `high` · up to 14 refs (4 chars + 10 objects) |
| **Cutouts & Layers** | Solid `#FF00FF` magenta → `core/key.py` unmixing alpha + inner holes + EDT contours | Native transparent RGBA PNG (`background="transparent"`), 3–6 layer `decompose_layers`, hard mask edits, editable `svg_layering`, `previous_interaction_id` |
| **Batching** | Agent Mode (`<=24`/part) or Standard Mode (auto Agent fallback) | Direct async/batch API execution |

---

## Anti-Robot Humanized Voice, Silence Remover & 3-Bus Studio Audio (`core/voice.py`, `skills/voice-polish-silence/`)

1. **Cartesia Sonic 3.6 (`--provider cartesia`, `API_VERSION 2026-08-14`):** Native `generation_config` (`emotion`, `speed`, `volume`, `pronunciation_dict_id`) with **58 emotions** and **31 curated Emotive/Hindi voices** (`kyle`, `leo`, `maya`, `tessa`, `monica`, `gavin`, `jace`, `brandon`, `finn`, `ariana`, `anuj`, `dev`, `siya`, `rohan`, `kabir`). Free tier at [play.cartesia.ai](https://play.cartesia.ai).
2. **Free Microsoft Edge Neural TTS (`--provider edge`):** Automatic **$0 zero-key fallback** with expressive prosody and exact millisecond `WordBoundary` timestamps.
3. **User-Recorded Audio (`--input-audio VO.wav`):** Automatically strips dead air (`remove-silence`), masters with `human-warm` (`-14 LUFS`), and aligns to `LINES.tsv` via `faster-whisper` + 2 ms acoustic onset lock.
4. **Zero-Robot Human Realism Built In:** Creative 3-act auto-direction (`--emotion auto`), smart mid-speech breath-aware silence tightening (`--pace tight|reel|youtube|podcast|documentary`), per-line RMS continuity leveling, 12 ms cosine edge fades, `-60 dBFS` studio room-tone bridging, and **`human-warm` true 2-pass `-14 LUFS` mastering**.
5. **Stacked Studio Audio CLI:**
   - `python3 studio.py remove-silence raw.wav --out clean.wav --keep-silence 0.05 --enhance --preset human-warm` *(NeuralFalcon PyDub / Librosa / zero-dep NumPy)*
   - `python3 studio.py voice-polish polish raw.wav --out VO.wav --clean --mic phone-bedroom --cut-fillers --preset human-warm`
   - `python3 studio.py voice-director --script-file script.txt --out VO.wav --voice kyle --pace reel`
   - `python3 studio.py sfx-spot VO.wav --out-dir audio_mix --style hookrex-explainer` · `studio.py ref-audio extract <URL> --name creator`

---

## Quickstart & V4.0 CLI Command Reference

```bash
# 0. Pre-flight diagnostics (Python deps, FFmpeg, libass/HarfBuzz, bundled fonts & audio)
python3 studio.py doctor

# 1. Create a new project workspace & audit script retention (0-100 score)
python3 studio.py new projects/my_video
python3 studio.py script-audit --project projects/my_video

# 2. Generate or align voiceover (Cartesia -> free Edge TTS -> custom audio)
CARTESIA_API_KEY=... python3 studio.py voice --project projects/my_video --voice anuj --lang hi
#   or free zero-key:  python3 studio.py voice --project projects/my_video --provider edge
#   or own recording:  python3 studio.py voice --project projects/my_video --input-audio VO.wav

# 3. Story-to-Scene Director (LINES.tsv -> SHOTS.json + EDIT.json)
python3 studio.py direct --project projects/my_video --style finance --aspect 16:9

# 4. Generate visuals & extract transparent cutouts with EDT contours + soft shadows
python3 studio.py assets --project projects/my_video --mode agent    # or MCP studio_generate_assets
python3 studio.py key --project projects/my_video

# 5. Quantitative consistency, pacing & visual QC gates
python3 studio.py consistency --project projects/my_video
python3 studio.py pacing --project projects/my_video
python3 studio.py qc --project projects/my_video

# 6. 3-Bus Editorial Audio Master (-14 LUFS / -1.5 dBTP, vocal-pocket EQ, sidechain ducking)
python3 studio.py mix --project projects/my_video

# 7. Render final video
python3 studio.py render --project projects/my_video --fast     # 720p HD mobile default (<140 MB RAM)
python3 studio.py render --project projects/my_video --turbo    # 540p ultrafast draft
python3 studio.py render --project projects/my_video --1080p    # 1080p broadcast master
```

### Long-Form 5–30 Minute Continuous Single-Bed Rendering (`core/parts.py`)
```bash
python3 studio.py split --project projects/my_doc --part-sec 120
# Render each part with flat RAM, then concat video losslessly (-c:v copy) over ONE continuous -14 LUFS audio master:
python3 studio.py join --project projects/my_doc --out master.mp4
```

### Useful Inspection Commands
- `python3 studio.py styles` / `studio.py styles --lint` / `studio.py styles --doc`
- `python3 studio.py recipes <style> [recipe]`
- `python3 studio.py sheet` (storyboard QC contact sheet → `_stills/sheet.jpg`)
- `python3 studio.py selftest --quick`

---

## Cross-Platform & Mobile Engineering Guarantees

- **HarfBuzz `libass` Typography:** Crisp Devanagari conjuncts + Latin headlines across macOS, Windows, Linux, and Android Termux using bundled static-bold fonts (`Anton`, `Manrope`, `Playfair Display`, `Montserrat`, `Khand`, `Baloo2`, `Noto Sans Devanagari`, `Kalam`).
- **Anti-Offline Server & Anti-LMK Shield:** Direct RGB24 stdin FFmpeg piping, scheduled GC, LRU 2.5D stage cap, and 10-frame GIL micro-yields keep memory flat **< 140 MB** and prevent Termux WebSocket disconnects.
- **Zero Hardcoded Secrets:** API keys (`CARTESIA_API_KEY`, `GEMINI_API_KEY`) are read strictly from environment variables.

---

## Directory Architecture

```text
2d-video-editing-studio/
├── SKILL.md                  # Master V4.0 autonomous director skill
├── AGENTS.md / CLAUDE.md / GEMINI.md / AGENT.md  # Synchronized concise V4.0 rules (<7 KB)
├── STYLES.md                 # Auto-generated 7 official style specs & recipes
├── CREATIVE_DIRECTOR.md      # Editorial design variety budgets & anti-clutter laws
├── requirements.txt          # Core & optional Python dependencies
├── studio.py                 # Master V4.0 CLI entrypoint
├── core/
│   ├── story_director.py     # Semantic Story-to-Scene Director (7-act arc & metaphors)
│   ├── nano_banana.py        # Verified Dual-Path Nano Banana 3 (Flow + Gemini API v1beta)
│   ├── voice.py              # 3-Tier Voice Waterfall (Cartesia -> Edge TTS -> User Audio)
│   ├── script_audit.py       # 0-100 viral hook, open-loop & WPM script auditor
│   ├── consistency_audit.py  # Pure-PIL/NumPy histogram & split-panel consistency auditor
│   ├── key.py                # Magenta unmixing alpha + inner-hole + EDT contour keyer
│   ├── mix.py                # 3-bus -14 LUFS broadcast audio & deduped Foley SFX mixer
│   ├── parts.py              # 5–30 min chapter splitter & continuous single-bed joiner
│   └── engine/
│       ├── depth25d.py       # 2.5D/3D pinhole parallax, DoF bokeh & Z-sandwiched text
│       ├── render.py         # Direct stdin FFmpeg streaming renderer & Anti-Offline Shield
│       ├── kit.py            # Shadows, EDT contours, cards, charts & HarfBuzz libass
│       ├── styles.py         # 7 official style registry & spec linter
│       └── variety.py        # Automatic design-variety & anti-repetition guardian
├── styles/                   # finance_editorial.py, vox_documentary.py, stickman_hybrid.py, ...
├── fonts/                    # Bundled static-bold Latin & Devanagari studio fonts
├── audio/                    # Curated zero-duplicate SFX + CATALOG.tsv + music beds
└── skills/                   # Modular style & directing skill references
```

---

## License & Credits
Built by Dipesh Kr Yadav. Free for personal and commercial video production.
