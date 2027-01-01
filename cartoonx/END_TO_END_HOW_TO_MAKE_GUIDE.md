# END_TO_END_HOW_TO_MAKE_GUIDE.md — Complete Step-by-Step Google Vids Filmmaking Manual

> **From blank idea (or reference video) → finished, watermark-free, dual-voice, character-consistent Google Vids film.**
> Incorporates real verified lessons from **both** *Quack* (`JB3gUW9mS-c`) **and** our own generated Google Vids film *Miniature Whale Rescue* (`references/whale-rescue-audit.md`).

---

## Step 0 — Tear Down References First (`analyze-video`)
Never guess what makes a reference film work. Run:
```bash
python3 scripts/cartoonx.py analyze-video /path/to/reference.mp4 --out analysis_ref
```
Open `analysis_ref/contact_sheet.jpg` and `analysis_ref/REFERENCE_BREAKDOWN.md` to record:
- Exact aspect ratio, FPS (`24` cinema standard), cadence (`on_ones_smooth` vs `on_twos`), shot count & pacing
- Color-temperature act arc (Dawn → Day → Crisis Dark → Golden Payoff)
- Exact silence drops (`quiet_pct` & `rms_db`) before climaxes

---

## Step 1 — Write a Story With Soul + Dual-Voice Script (`STORYTELLING_AND_SCRIPT_ENGINE.md`)
1. Initialize project:
   ```bash
   python3 scripts/cartoonx.py new projects/my_film
   ```
2. Lock **one-sentence `soul_thesis`** in `STORY_BIBLE.json` + pick **1 of 5 archetypes**.
3. Write `SHOT_LIST.tsv` using **125–145 WPM** narration with **25–40% breathing space** (`WORLD_SPEAKS` + at least **1 `SILENT_WEIGHT >= 3.0 s`**).
4. **Diegetic In-World Text Rule:** Whenever a word appears physically inside the film (chalkboard, sand, wooden sign), keep it **`<= 3 words`**, avoid floating UI subtitles over faces, and plan to re-roll if ANY stray letter appears (caught directly in `Whale Rescue S03`: `"Save Swhale"` → re-rolled to `S03_v2` `"Save the whale"`!).

---

## Step 2 — Complete Character Consistency Workshop (Fixing Every Real Drift Bug!)

> Real audit of *Miniature Whale Rescue* proved **100% hero lock is possible inside Google Vids** (Dipesh stayed consistent across **7/7 shots**!) — **AND** exposed the exact 3 mistakes that broke supporting characters:

| Mistake Caught in Real Render | Why It Happened | **CartoonX Mandatory Fix** |
|---|---|---|
| **1. Supporting Human Drift** *(Teacher changed hair, age, glasses & face across `S01→S02→S05→S09→S13`)* | Only `CHAR_01` had attached reference photos; teacher was text-only! | Give **EVERY visible recurring human** a locked single-frame `CHAR_XX` master + Ingredient slot — **OR** keep supporting extras strictly **from behind / soft foreground bokeh**! |
| **2. Tiny Animal / Prop Drift** *(Snail changed from brown-cream realistic shell in `S01/S02/S15` to solid orange ribbed shell in `S11/S12`)* | Described in text only — no `CHAR_SNAIL` anchor image! | Lock iconic recurring animals & hero props (`CHAR_03` / `PROP_01`) with their **own single-frame master image** attached in Slot 2 whenever they are in focus! |
| **3. Action-Shot Wardrobe Softening** *(`S13` half-zip vertical-striped polo softened into plain sage sleeves)* | High-action prompt shortened garment details! | Repeat the **exact verbatim garment DNA** (*pattern, stripe colors, collar type, wrist thread, footwear*) even on action shots — AND check start/mid/end frames! |

### The 3-Slot Google Vids Ingredients Packing Rule
Because Google Vids `create` mode holds **3 Ingredients slots**, pack deterministically per shot:
- **Solo Hero Shot:** `Slot 1 = CHAR_01` · `Slot 2 = PROP_01 / ANIMAL` · `Slot 3 = LOC_XX`
- **Two-Character Hero Shot:** `Slot 1 = CHAR_01` · `Slot 2 = CHAR_02` *(exact face/outfit lock!)* · `Slot 3 = LOC_XX`
- **World / Macro / Non-Hero Shot:** `Slot 1 = ANIMAL / PROP_01` · `Slot 2 = LOC_XX` · `Slot 3 = STYLE_REF_01`
- **3-Character Crowd/Group Shot:** Lock **main 2 heroes** in Slots 1–2, describe distant 3rd figure as soft silhouette or background depth, OR chain via **`edit` mode**!

---

## Step 3 — Lock Phase-1 Single-Frame Masters + Audit Before Generating Video
1. Validate your plan:
   ```bash
   python3 scripts/cartoonx.py validate projects/my_film
   python3 scripts/cartoonx.py compile-prompts projects/my_film
   ```
2. Call `vids_instant_handshake` → `vids_open_or_create`.
3. Create or upload **SINGLE-FRAME 3/4 full-torso portraits** (`both shoulders uncropped, ZERO 4-panel turnaround split grids!`) for every `CHAR_XX`, `PROP_XX`, and empty `LOC_XX`.
4. Register handles via **`vids_lock_reference`** (`@char_01`, `@char_02`, `@loc_01`).
5. Run **`cartoonx.py audit-consistency projects/my_film`** → confirm **`0` flagged items** and **`seam_suspect: false`** across every master!

---

## Step 4 — Dual-Lane Google Vids Generation (Fast & Clean!)
Separate your shot list into **two clean parallel production lanes** (proven in *Whale Rescue*!):
- **Lane A — Hero Shots (`hero_lane_a.json`):** Every shot featuring locked `CHAR_01` / `CHAR_02` with exact 3-Slot Ingredients attached (`vids_generate` / `vids_fast_paste_prompt`).
- **Lane B — World & Macro Shots (`world_lane_b.json`):** Establishing wides, animal macros, diegetic chalkboard/sand shots, underwater palette flips — attach `PROP`/`ANIMAL`/`LOC`/`STYLE_REF` (never leak unrelated human Ingredients into pure animal/world shots!).

**Always Keep Native `48 kHz` Audio ON** and keep clips `3–6 s` (`1080p`, `24 fps` conform):
- Run a **3-shot Wave-1 Pilot** first → visually inspect against masters → ONLY then generate Wave 2!
- Track every take in **`vids_take_manifest`**. Re-roll ONLY drifted shots (`S03_v2.mp4` style) — never waste time regenerating approved shots!
- **Optional Watermark Clean:** Run clean local SDF removal (`audio_preserved: true`, `48000 Hz`) on raw Google Vids exports before assembly.

---

## Step 5 — Generate Per-Act Music Stems (`vids_music_master`) & Assemble With Exact Pause Timing

### 1. Conform Each Clip (`24 fps` + Preserve Real `48 kHz` Foley — Exact `Whale Rescue` Recipe!)
```bash
# Trim src [ss..se], gently time-fit to target_dur (speed 0.83x..1.20x ONLY!), keep 48kHz stereo foley!
ffmpeg -y -i clips/S01.mp4 \
  -vf "trim=start=0:end=6.04,setpts=(PTS-STARTPTS)*1.0215,scale=1920:1080:flags=lanczos,fps=24,setsar=1,format=yuv420p" \
  -af "atrim=start=0:end=6.04,asetpts=PTS-STARTPTS,atempo=0.9789,aresample=48000,highpass=f=65,volume=0.55,afade=t=in:st=0:d=0.04,afade=t=out:st=6.11:d=0.06" \
  -t 6.17 -c:v libx264 -crf 15 -preset veryfast -pix_fmt yuv420p -c:a pcm_s16le -ac 2 -ar 48000 _build/seg_01.mkv
```
*(Never apply `atempo` outside `0.80–1.25×` — extreme slow-mo/speed-up warps water/voice foley!)*

### 2. Three-Layer Audio Mix With **TRUE Silence Drop** (`LRA 10–18 LU`!)
- **Track 0 (`Voice 1`):** Your narrator track (`48 kHz` stereo-centered), warm natural pacing with real `2–5 s` pauses!
- **Track 1 (`Voice 2`):** Concatenated **real Google Vids native `48 kHz` foley + character voices** (`volume=0.70–0.85` under VO, blooming cleanly in pauses!).
- **Track 2 (`Layer 3`):** Per-act **Google Vids Lyria music stems**, EQ-carved **`equalizer=f=2400:t=q:w=1.4:g=-4.5`** (vocal pocket!), ducked softly under Voice 1, **dropping genuinely down to `0.015–0.025` (`-32` to `-36 dB`) during your `SILENT_WEIGHT` crisis beat**, then blooming warmly to `0.135–0.18` on the Act 5 payoff!
- **Two-Pass EBU R128 Loudnorm:**
  - **Film (`--mode film`):** `I=-16.5:TP=-1.2:LRA=14` → verify **`-17.5..-15.5 LUFS`**, **`LRA 10–18 LU`**, **`<= -1.0 dBTP`**.
  - **Short (`--mode short`):** `I=-14.5:TP=-1.2:LRA=11` → verify **`-15.5..-13.5 LUFS`**, **`LRA 8–14 LU`**, **`<= -1.0 dBTP`**.

### 3. Final Ship Checks (Mandatory!)
```bash
python3 scripts/cartoonx.py audit-consistency projects/my_film --frames-dir projects/my_film/qa_frames
python3 scripts/cartoonx.py sheet output/final.mp4 -o output/qa_sheet.jpg --count 16 --cols 4
python3 scripts/cartoonx.py mix-check output/final.mp4 --mode film
```
Open `qa_sheet.jpg`, watch muted start-to-end, verify zero watermark, zero typos, locked supporting cast, AND genuine silence-to-swell emotion!

---

## Step 6 — Rapid Troubleshooting Table

| Symptom | Root Cause | Exact Fix |
|---|---|---|
| Secondary character changes face/hair | Missing `CHAR_XX` master ref | Lock `CHAR_02` in Slot 2 OR frame from behind / soft bokeh |
| Small animal/prop swaps texture | Text-only description across cuts | Add single-frame `PROP_01`/`CHAR_03` anchor in Slot 2 |
| Extra letter in chalkboard/sand text (`"Save Swhale"`) | AI glyph noise | Keep `<= 3 words`, inspect full-res frame, re-roll `v2`! |
| Hero shirt/collar shifts during action | Action prompt omitted garment DNA | Paste verbatim collar/stripe/wrist DNA into every action prompt |
| Film feels emotionally flat | `LRA < 8 LU`, music never drops | Add true `3–5 s` `SILENT_WEIGHT` beat dropping music to `-32..-36 dB` |
| Clipping distortion (`> -1.0 dBTP`) | Un-limited `amix` sum | Run 2-pass `loudnorm` with `TP=-1.2` + gentle `alimiter` |
