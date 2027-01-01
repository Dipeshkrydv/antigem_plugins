---
name: cartoonx
description: Standalone AntiGem plugin & skill for deeply emotional, meaning-rich, character-consistent 3D cartoon storytelling videos built natively with Google Vids / Veo / Gemini video generation. Includes 7-Lock Character Consistency + measured 24fps acting psychology, 5-archetype Dual-Voice Storytelling & Scripting Engine, 4-Section Prompting Engine & 7-Slot Clip Compiler (`cartoonx.py compile-prompts`), Dual-Voice Cinema Audio Bus (Voice 1 your storyteller narration + Voice 2 Google Vids native 48kHz water/foley/character vocalizations + Layer 3 per-act Google Vids music, LRA 10-18 LU), 12-Gate QC validator, mix-check, native-aspect contact sheet, and 10-check self-test.
version: 1.1.0
---

# CartoonX — Master Rule (v1.1.0)

> Focused **100% on ONE craft**: **deep, heart-touching, meaning-driven 3D cartoon stories with unbroken character consistency, measured 24fps viewer psychology, Dual-Voice storytelling/scripting, and Google Vids native sound & music.**
> Built in standard AntiGem plugin layout (`manifest.json` + `icon.svg` + `SKILL.md` + `AGENT/AGENTS/CLAUDE/GEMINI.md` + `CREATIVE_DIRECTOR.md` + `STORYTELLING_AND_SCRIPT_ENGINE.md` + `PROMPT_ENGINE_AGENT.md` + `CHARACTER_PSYCHOLOGY_BIBLE.md` + `AUDIO_DUAL_VOICE_STANDARD.md` + `references/` + `templates/` + `scripts/cartoonx.py`).

## Core Reference Books
- **Storytelling & Dual-Voice Script Engine:** [`STORYTELLING_AND_SCRIPT_ENGINE.md`](./STORYTELLING_AND_SCRIPT_ENGINE.md)
- **4-Section Prompting Engine & Compiler:** [`PROMPT_ENGINE_AGENT.md`](./PROMPT_ENGINE_AGENT.md)
- **24fps Psychology & 7-Lock Consistency Bible:** [`CHARACTER_PSYCHOLOGY_BIBLE.md`](./CHARACTER_PSYCHOLOGY_BIBLE.md)
- **Dual-Voice + Google Vids Music Bus:** [`AUDIO_DUAL_VOICE_STANDARD.md`](./AUDIO_DUAL_VOICE_STANDARD.md)
- **Emotional Variety & Silence Budgets:** [`CREATIVE_DIRECTOR.md`](./CREATIVE_DIRECTOR.md)
- **Smart 1-Card Intake:** [`references/project-intake.md`](./references/project-intake.md)
- **Google Vids Prompt & Music Templates:** [`references/prompt-templates.md`](./references/prompt-templates.md)
- **12-Gate QC & Self-Test Matrix:** [`references/quality-control.md`](./references/quality-control.md)
- **Reference Film Proof (*Quack* `JB3gUW9mS-c`, 60 shots + `seqA–seqF`):** [`references/quack-analysis.md`](./references/quack-analysis.md)

---

## 1. Simple Human Rule
Write stories in simple, warm, heartfelt words — **never lecture**. Let a **tiny character's actions, pauses, offered hands, eye-contact, and silence** carry the deep meaning.

## 2. Smart Intake (Ask Only Missing Basics — 1 Card)
Read everything the user already shared first. Ask ONLY missing items from [`references/project-intake.md`](./references/project-intake.md):
1. Story idea, archetype, & the **one deep feeling** (`soul_thesis`) the viewer carries home
2. Recurring cast (`2–3` characters + reference images if supplied)
3. Duration (`60–90 s` Short / `2–3 min` / `5–6 min` Film), Aspect Ratio (`9:16` / `16:9` / `2.39:1`), Narrator Language
4. **Voice 1** (your storyteller narration — Voice 2 foley/character sounds & Layer 3 music stay Google Vids native!)
5. World mood & act color script

Save confirmed choices immediately into `<project>/project_state.json`. **Never store API keys or tokens in project files or git.**

---

## 3. The 7-Lock Character Consistency Law
Lock every character once inside `CAST.json` before generating Shot 1 — repeat verbatim DNA AND attach the actual **single-frame reference image** (`refs/CHAR_XX.png`, NEVER a 4-panel turnaround split grid!):
1. **Silhouette & Fixed Height Ratio** (e.g., `CHAR_02 = 0.75× CHAR_01`, `CHAR_03 = 5.0× CHAR_01`)
2. **Iconic Headgear / Outline** (recognizable even in darkness at `luma 20`)
3. **Color-Split Contrast** (each hero owns an uncontested hue band; light shifts brightness, never base hue)
4. **Minimalist Face Rig** (matte dark dot eyes + crisp catchlights + thin floating eyebrows + tiny nose — zero uncanny morphing)
5. **Tactile Material Lock** (hand-painted matte clay + subtle subsurface blush + woven/fur textures — **zero glossy plastic sheen**)
6. **One Continuity Prop** (shared item grounding separate clips into one journey)
7. **Forward-Only Physical Wear (`continuity_state`)** (`clean → dusty_cheek → wet → soaked → warm_dry` — tracked **per character**; never magically reset clean mid-crisis!)

## 4. Measured 24fps Psychology & Acting Timing
From dense 24fps frame-by-frame analysis of *Quack* ([`CHARACTER_PSYCHOLOGY_BIBLE.md`](./CHARACTER_PSYCHOLOGY_BIBLE.md)):
- **Smooth on ones (`24 fps`)** with symmetric bell-curve ease-in/out.
- **Anticipation → Blink → Hold:** Quick `5 f` reaction blink + `15 f` (`0.63 s`) worried hold before reveals.
- **Consent Pause (`12 f` / `0.50 s`):** Offer one open hand and *wait* before the companion reaches back.
- **Mirror-Neuron Brows:** Match soft inverted-V eyebrow angles across two-shots.
- **Emotional Processing Lag (`24–30 f` / `1.0–1.25 s`):** Let a character stay eyes-open stunned inside a hug *before* slowly closing eyes.
- **Sacred Stillness Hold (`54 f` / `2.25 s`):** Hold the cheek-to-chest embrace so the viewer actually feels the tears.

## 5. Dual-Voice + Google Vids Native Music Bus
Full spec: [`AUDIO_DUAL_VOICE_STANDARD.md`](./AUDIO_DUAL_VOICE_STANDARD.md).
- **Voice 1 — Storyteller (You):** Warm close-mic narration (`125–145 WPM`), leaving `1.5–4.5 s` pauses at emotional beats.
- **Voice 2 — Inside the Video (Google Vids Native `48 kHz` — NEVER strip `-an`):** Water, stream, cave drip/flood, moss footsteps, shell crack, frog croak, birds + **non-verbal character speaking sounds** (*"hmm?"*, *"eh!"*, *"uh-oh"*, *"peep!"*, *"quack!"*, giggles, sniffles, hug sighs).
- **Layer 3 — Crazy Per-Act Score (Google Vids Native Music):** Separate music stems per act (Dawn harp → Playful pizzicato → Journey strings/horn → Fragile solo piano → Flood tremolo swell → Golden flute farewell → Playful reprise), ducked `-8 to -12 dB` under Voice 1.
- **Zero Clash Rule:** Every shot in `SHOT_LIST.tsv` uses exactly ONE mode: `STORYTELLER_LEAD`, `WORLD_SPEAKS`, or `SILENT_WEIGHT` (`>= 25%` `WORLD_SPEAKS`/`SILENT_WEIGHT`, **>= 1 `SILENT_WEIGHT >= 3.0 s`**).

## 6. CLI Commands (Run From CartoonX Plugin Root)
```bash
CX="python3 scripts/cartoonx.py"

$CX new projects/my_story                       # Scaffold CAST.json, STORY_BIBLE.json, SHOT_LIST.tsv, project_state.json
$CX validate projects/my_story                  # Enforce Gates G01-G11 (per-char state, clash, slop, hygiene, timing)
$CX compile-prompts projects/my_story           # Emit plans/director_prompt_blueprint.md + plans/google_vids_prompts.json
$CX sheet final.mp4 -o qa_sheet.jpg             # Native-aspect side-by-side consistency contact sheet
$CX mix-check final.mp4 --mode film             # Film: -16.5 LUFS (-17.5..-15.5), LRA 10-18 LU, <= -1.0 dBTP
$CX mix-check short.mp4 --mode short            # Short: -14.5 LUFS (-15.5..-13.5), LRA 8-14 LU, <= -1.0 dBTP
$CX self-test                                   # 10-check automated bug-free regression suite
```

## 7. Production Order (Always Follow)
1. **Soul Thesis, Archetype & 6-Act Dual-Voice Script** (`STORY_BIBLE.json` + `STORYTELLING_AND_SCRIPT_ENGINE.md`)
2. **Character Bible & Single-Frame Refs** (`CAST.json` → `refs/CHAR_XX.png`, `refs/LOC_XX.png`)
3. **Shot Ledger, `vo_visual_bridge` & Clash Check** (`SHOT_LIST.tsv` → `cartoonx.py validate`)
4. **Compile 4-Section Blueprint + Google Vids JSON** (`cartoonx.py compile-prompts`)
5. **Generate Google Vids Clips (`48 kHz` audio ON, no music baked into clip)** + **Per-Act Google Vids Music Stems**
6. **Mix Voice 1 + Voice 2 + Layer 3** → `cartoonx.py mix-check`
7. **Visual Consistency Ship Audit** → `cartoonx.py sheet` → inspect contact sheet → pass Muted Test!
