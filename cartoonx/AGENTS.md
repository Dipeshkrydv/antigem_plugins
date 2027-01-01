---
name: cartoonx
description: Standalone AntiGem plugin & skill (v2.1.0) — complete Google Vids filmmaking textbook & automation suite for deeply emotional, character-consistent 3D/clay cartoon films (`vids_*` MCP tools ONLY). Includes in-depth Camera Movement & Staging Bible (8 moves, lenses, 180° axis, 3-plane depth, warm-vs-cool separation), Step-by-Step End-to-End How-To-Make Manual (dual-lane Google Vids, supporting-cast lock, FFmpeg 48kHz conform/mix recipes, troubleshooting), real forensic audits of *Quack* (`JB3gUW9mS-c`) AND *Miniature Whale Rescue* (all 6 real drift bugs fixed!), 7-Lock Consistency + 3-Slot Ingredients + `create`/`animate`/`edit`, Dual-Voice Script & 12-Factor Prompt Compiler, pure-stdlib Frame-by-Frame Video Analyzer (`analyze-video`), Split-Panel Seam Auditor (`audit-consistency`), and 12-check `self-test`.
version: 2.1.0
---

# CartoonX — Master Rule (v2.1.0 · Complete Google Vids Filmmaking Studio)

> **100% Google Vids ONLY (`vids_*` MCP tools).** Distills the best prompting, scripting, consistency-auditing, and frame-by-frame reverse-engineering architecture from `2d-video-editing-studio`, `deepdoc`, and `deepx-google-flow` — **re-engineered specifically for Google Vids** (`3-Slot Ingredients`, `create`/`animate`/`edit`, `vids_lock_reference`, `vids_generate`, `vids_music_master`, native `48 kHz` diegetic audio + character voices).

## Core Reference Books (In-Depth Craft — Everything Explained)
- **Complete How-To-Make Production Manual (Step 0→6 + FFmpeg Recipes):** [`END_TO_END_HOW_TO_MAKE_GUIDE.md`](./END_TO_END_HOW_TO_MAKE_GUIDE.md)
- **Camera Movement, Lenses, 180° Axis & 3-Plane Depth Bible:** [`CAMERA_MOVEMENT_AND_STAGING_BIBLE.md`](./CAMERA_MOVEMENT_AND_STAGING_BIBLE.md)
- **Google Vids Execution Engine (Flow → Vids Twist):** [`GOOGLE_VIDS_ENGINE.md`](./GOOGLE_VIDS_ENGINE.md)
- **Frame-by-Frame Video Analyzer & Seam Auditor:** [`FRAME_BY_FRAME_ANALYZER.md`](./FRAME_BY_FRAME_ANALYZER.md)
- **Storytelling & Dual-Voice Script Engine:** [`STORYTELLING_AND_SCRIPT_ENGINE.md`](./STORYTELLING_AND_SCRIPT_ENGINE.md)
- **12-Factor + 7-Slot Google Vids Prompt Compiler:** [`PROMPT_ENGINE_AGENT.md`](./PROMPT_ENGINE_AGENT.md)
- **24fps Psychology & 7-Lock Consistency Bible:** [`CHARACTER_PSYCHOLOGY_BIBLE.md`](./CHARACTER_PSYCHOLOGY_BIBLE.md)
- **Dual-Voice + Google Vids Lyria Music Bus:** [`AUDIO_DUAL_VOICE_STANDARD.md`](./AUDIO_DUAL_VOICE_STANDARD.md)
- **Emotional Variety & Silence Budgets:** [`CREATIVE_DIRECTOR.md`](./CREATIVE_DIRECTOR.md)
- **Real Film Audits & Guides:** [`references/whale-rescue-audit.md`](./references/whale-rescue-audit.md) · [`references/quack-analysis.md`](./references/quack-analysis.md) · [`references/project-intake.md`](./references/project-intake.md) · [`references/prompt-templates.md`](./references/prompt-templates.md) · [`references/quality-control.md`](./references/quality-control.md)

---

## 1. Simple Human Rule
Write stories in simple, warm, heartfelt words — **never lecture**. Let a **tiny character's actions, pauses, offered hands, eye-contact, dirt smudges, and silence** carry the deep meaning.

## 2. Smart Intake (Ask Only Missing Basics — 1 Card)
Read everything the user already shared first. Ask ONLY missing items from [`references/project-intake.md`](./references/project-intake.md):
1. Story idea, emotional archetype & 1-line `soul_thesis`
2. Recurring cast (`2–3` characters + reference images if supplied)
3. Duration (`60–90 s` Short / `2–3 min` / `5–6 min` Film), Aspect Ratio (`9:16` / `16:9` / `2.39:1`), Narrator Language
4. **Voice 1** (your storyteller narration — Voice 2 foley/character voices & Layer 3 Lyria music stay **Google Vids native!**)
5. World mood & act color script

Save confirmed choices immediately into `<project>/project_state.json`. **Never store API keys, cookies, or personal paths in project files or git.**

---

## 3. The 7-Lock Character Consistency + Google Vids 3-Slot Contract
Lock every character once inside `CAST.json` before generating Shot 1 — **single-frame 3/4 portrait ONLY (NEVER 4-panel turnaround split grids!)**, registered via `vids_lock_reference` and attached in **locked 3-Slot Ingredients order** (`Slot 1 = CHAR_01`, `Slot 2 = CHAR_02 / PROP_01`, `Slot 3 = LOC_01`):
1. **Silhouette & Fixed Height Ratio** (`CHAR_02 = 0.75× CHAR_01`, `CHAR_03 = 5.0× CHAR_01`)
2. **Iconic Headgear / Outline** (recognizable even at `luma 20` inside dark caves)
3. **Color-Split Contrast** (each hero owns an uncontested hue band; light shifts brightness, never base hue)
4. **Minimalist Face Rig** (matte dot eyes + catchlights + thin floating brows + tiny nose — zero uncanny morphing)
5. **Tactile Material Lock** (hand-painted matte clay + blush subsurface + woven/fur textures — **zero glossy plastic sheen**)
6. **One Continuity Prop** (shared item grounding separate clips into one journey)
7. **Forward-Only Per-Character Wear (`continuity_state`)** (`clean → dusty_cheek → wet → soaked → warm_dry` — apply cumulative dirt/wetness via Google Vids **`edit`** mode without regenerating the actor!)

## 4. Measured 24fps Psychology & Acting Timing
From dense 24fps frame-by-frame analysis of *Quack* ([`CHARACTER_PSYCHOLOGY_BIBLE.md`](./CHARACTER_PSYCHOLOGY_BIBLE.md)):
- **Smooth on ones (`24 fps`)** with symmetric bell-curve ease-in/out.
- **Anticipation → Blink → Hold:** `5 f` reaction blink + `15 f` (`0.63 s`) worried hold before reveals.
- **Consent Pause (`12 f` / `0.50 s`):** Offer one open hand and *wait* before the companion reaches back.
- **Mirror-Neuron Brows:** Match soft inverted-V eyebrow angles across two-shots.
- **Emotional Processing Lag (`24–30 f` / `1.0–1.25 s`):** Stay eyes-open stunned inside a hug *before* slowly closing eyes.
- **Sacred Stillness Hold (`54 f` / `2.25 s`):** Hold the cheek-to-chest embrace so viewers feel the emotion.

## 5. Dual-Voice + Google Vids Native Music Bus
Full spec: [`AUDIO_DUAL_VOICE_STANDARD.md`](./AUDIO_DUAL_VOICE_STANDARD.md).
- **Voice 1 — Storyteller (You):** Warm close-mic narration (`125–145 WPM`), leaving `1.5–4.5 s` pauses at emotional beats.
- **Voice 2 — Inside the Video (Google Vids Native `48 kHz` — NEVER strip `-an`):** Water, stream, cave drip/flood, moss footsteps, shell crack, frog croak, birds + **non-verbal character speaking sounds** (*"hmm?"*, *"eh!"*, *"uh-oh"*, *"peep!"*, *"quack!"*, giggles, sniffles, hug sighs).
- **Layer 3 — Crazy Per-Act Score (Google Vids Lyria `vids_music_master`):** Separate music stems per act ducked `-8 to -12 dB` under Voice 1 with `1.2–3.8 kHz` vocal-pocket EQ carving.
- **Zero Clash Rule:** Every shot uses ONE mode: `STORYTELLER_LEAD`, `WORLD_SPEAKS`, or `SILENT_WEIGHT` (`>= 25%` `WORLD_SPEAKS`/`SILENT_WEIGHT`, **>= 1 `SILENT_WEIGHT >= 3.0 s`**).

## 6. CLI Commands (Zero Third-Party Dependencies — Runs on Mac, Win, Linux & Android Termux!)
```bash
CX="python3 scripts/cartoonx.py"

$CX new projects/my_story                                        # Scaffold CAST, STORY_BIBLE, SHOT_LIST, project_state
$CX analyze-video ref.mp4 --out analysis_ref                     # Reverse-engineer ANY reference video (cuts, cadence, hex, LUFS, RMS, sheet!)
$CX audit-consistency projects/my_story --frames-dir qa_frames   # Split-panel seam detector + RGB/luma/sat drift report & sheet
$CX validate projects/my_story                                   # Gates G01-G11 (per-char wear, 3-slot refs, clash, slop, timing)
$CX compile-prompts projects/my_story                            # 4-section blueprint MD + Google Vids JSON (create/animate/edit + 3 slots!)
$CX sheet final.mp4 -o qa_sheet.jpg --count 12 --cols 4          # Native-aspect side-by-side contact sheet
$CX mix-check final.mp4 --mode film                              # Film: -16.5 LUFS (-17.5..-15.5), LRA 10-18 LU, <= -1.0 dBTP
$CX mix-check short.mp4 --mode short                             # Short: -14.5 LUFS (-15.5..-13.5), LRA 8-14 LU, <= -1.0 dBTP
$CX self-test                                                    # 12-check automated bug-free regression suite
```

## 7. Production Order (Google Vids Native — Zero Manual Loops)
1. **Reverse-Engineer Reference (if supplied):** `cartoonx.py analyze-video` → inspect `contact_sheet.jpg` & `REFERENCE_BREAKDOWN.md`
2. **Soul Thesis, Archetype & Dual-Voice Script:** `STORY_BIBLE.json` + `SHOT_LIST.tsv` (`vids_mode`: `create`/`animate`/`edit`)
3. **Validate & Compile:** `cartoonx.py validate` → `cartoonx.py compile-prompts`
4. **Google Vids Handshake & Phase-1 Anchors:** `vids_instant_handshake` → generate/upload single-frame `CHAR_XX` + `LOC_XX` → `vids_lock_reference` → `cartoonx.py audit-consistency`
5. **Wave-1 Pilot (3–4 shots) → Wave-2 Clips + Lyria Act Stems:** `vids_generate` / `vids_fast_paste_prompt` (`48 kHz` audio ON, zero baked music) + `vids_music_master`
6. **Upload Voice 1, Mix, Export & Verify:** `vids_upload_anything` → `vids_voice_cutter` → `vids_export` → `cartoonx.py mix-check` + `cartoonx.py sheet` + Muted Test!
