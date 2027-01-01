# FRAME_BY_FRAME_ANALYZER.md — Universal Reference Video Reverse-Engineering Guide

> Built by unifying the analysis engines of **`2d-video-editing-studio`** (`consistency_audit.py` 36-bin RGB hist + seam detector), **`deepdoc`** (`verify-media` + 18-gate telemetry), and **`CartoonX`'s 24fps psychological teardown** (*Quack* `JB3gUW9mS-c`).
> Use this exact protocol on **every new reference video the user shares** so CartoonX keeps absorbing verified craft — **zero guessing, zero hallucinated frames!**

---

## 1. One-Command Automated Frame-by-Frame Analyzer (`cartoonx.py analyze-video`)

Pure **Python stdlib + FFmpeg/FFprobe** (zero OpenCV / NumPy / ML installs required — works identically on macOS, Linux, Windows, AND Android Termux!):

```bash
python3 scripts/cartoonx.py analyze-video /path/to/reference.mp4 --out analysis_out --scene-thresh 0.28
```

### What It Produces Automatically
1. **`analysis_report.json`** — Exact measured telemetry:
   - Resolution, aspect ratio, native FPS (`24` / `30` / `60`), frame count, duration, codec, audio sample rate & channels
   - **Detected scene cuts & full shot list** (`start`, `end`, `dur`, `mean_luma`, `mean_sat`, `dominant_hex`, `seam_suspect`)
   - **Cadence verdict** (measured on consecutive frame diffs across first 120 frames: `on_ones` smooth cinema vs `on_twos` stop-motion/stylized vs `static_slideshow`)
   - **EBU R128 Audio Dynamics** (`integrated_lufs`, `lra_lu`, `true_peak_dbfs`)
   - **15-second RMS & silence-pocket curve** (pins exact `SILENT_WEIGHT` drops and loudest climax peaks!)
2. **`contact_sheet.jpg`** — Native-aspect visual grid of mid-frames across the full video (portrait tiles for `9:16`, landscape tiles for `16:9` / `2.39:1`).
3. **`REFERENCE_BREAKDOWN.md`** — Pre-populated shot table + telemetry summary ready for human/agent psychological annotation!

---

## 2. The 6-Lens Deep Psychological Inspection Protocol

After running `analyze-video`, open `contact_sheet.jpg` AND dense strips around the 4 key emotional turns (Opening, Bonding/Comedy, Crisis Silence, Reunion/Payoff) and inspect **6 concrete lenses**:

| Lens | What To Measure | Why It Matters For Google Vids |
|---|---|---|
| **1. Character Consistency Matrix** | Put `CHAR_XX` from Act 1 (day), Act 4 (dark/crisis), and Act 5 (golden sunset) side-by-side. Check height ratio, silhouette headgear, eye spacing, base hue vs lighting shift, and **dirt/wetness wear**. | Builds the verbatim `CAST.json` 7-Lock DNA block + 3-Slot Ingredients order! |
| **2. Cadence & Micro-Timing (`seqA–seqF`)** | Extract every `3–8 f` around: (a) reaction blink, (b) offered-hand consent pause, (c) physical action contact, (d) stunned hug lag, (e) stillness hold. | Gives exact frame timings (`5f`, `12f`, `15f`, `24–30f`, `54f`) to put into Google Vids `animate` prompts! |
| **3. Color-Temperature Act Script** | Record `mean_luma`, `mean_sat`, and dominant hexes per act. Notice dark-crisis drops (`luma 20–45`) vs golden farewell pops (`sat 0.72–0.90`). | Locks `STORY_BIBLE.json` act palettes + motivated practical light direction! |
| **4. Camera Scale Grammar** | Tag each shot `EXTREME_WIDE` / `EYE_LEVEL_TWO_SHOT` / `EXTREME_MACRO_REACTION` / `OVER_THE_SHOULDER_DISCOVERY`. Check max consecutive repeats & straight-cut ratio (`~95%`!). | Prevents static medium-shot monotony and bans whip-zoom slop! |
| **5. Dual-Voice & Silence Architecture** | Listen across 15s RMS buckets. Mark exact `SILENT_WEIGHT` drops (`<= -32 dB`, `>= 3 s`), `WORLD_SPEAKS` foley/character beats, and `STORYTELLER_LEAD` narration spaces. | Shapes exact `SHOT_LIST.tsv` audio modes + Google Vids Lyria per-act music prompts! |
| **6. Split-Panel & Drift Forensics** | Run `cartoonx.py audit-consistency` on generated frames/anchors to catch accidental **2×2 / 4-panel turnaround seams** (`seam_ratio > 3.6`) or hue/luma drift before assembling the film! | Stops broken AI renders before wasting full video export time! |

---

## 3. Rules When Analyzing User-Provided Videos
- **Never fabricate frame-level details** if a URL is blocked by anti-bot/login walls (e.g. YouTube `429`). Report the block plainly and ask for the local MP4 file!
- **Always extract real files first** (`analyze-video` + `sheet`) and inspect the actual pixels + audio before updating `references/`.
- **Credit reference sources accurately** (e.g. distinguish CGI student short films like *Quack* from native AI videos) while distilling strictly **original, copyright-safe craft rules**.
