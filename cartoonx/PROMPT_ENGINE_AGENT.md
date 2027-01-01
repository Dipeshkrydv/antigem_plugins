# PROMPT_ENGINE_AGENT.md — CartoonX 4-Section Blueprint & 7-Slot Prompt Compiler

> Adapted from our proven **4-Section Shot-by-Shot Video Prompt Builder** (explicit `vo_visual_bridge`, optical density contrast, `★ SIGNATURE EMOTIONAL BEAT`, transition exit → entry continuity) — **tuned strictly for CartoonX's character-consistent emotional storytelling on Google Vids / Veo / Gemini.**

---

## Core Mission: 100% Logical Emotion-to-Visual Consistency

Every viewer judges an animated story in 2 seconds by two questions:
1. **"Is this the exact same living character from the previous shot?"**
2. **"Does the action, lighting, silence, and sound make me FEEL what the storyteller just said?"**

Never paste raw Hindi/Nepali/English narration directly into a Google Vids prompt, and never let generic buzzwords (`stunning`, `masterpiece`, `epic`, `breathtaking`) replace real lens, light, acting, and material specs.

---

## The 5 Non-Negotiable Rules of CartoonX Prompting

### Rule 1 — Explicit `vo_visual_bridge` on Every Shot
For every row in `SHOT_LIST.tsv`, write a 1-line `vo_visual_bridge` explaining *why* this picture belongs to this spoken line or silent beat:
- **Bad:** `"Two cute characters standing in a forest looking sad, masterpiece cinematic."`
- **Good:** `vo_visual_bridge`: *"Shows silent brotherhood after the fall without needing words — protector offers hand first and waits half a second before companion accepts."*

### Rule 2 — 3-Pass Reference Lock (Zero Split-Grid Turnarounds!)
1. **Pass 1A (`STYLE_REF_01`, optional if custom mood supplied):** One clean establishing mood frame locking medium, grain, subsurface matte clay finish, and color temperature.
2. **Pass 1B (`CHAR_01..CHAR_03` + `LOC_01..LOC_04`):** Generate **SINGLE-FRAME** 3/4 full-body portraits (NEVER 4-panel turnaround split grids — grid borders leak into video!) + empty character-free location plates.
3. **Pass 2 (Google Vids Video Clips):** Attach the actual `CHAR_XX` + `LOC_XX` images AND paste **all 7 locked slots** verbatim:
   1. `[FORMAT & LENS]` — `2.39:1` / `16:9` / `9:16`, `24fps` on ones, lens (`24mm` / `50mm` / `85mm macro`), calm drift/hold
   2. `[CHARACTER LOCK]` — verbatim DNA block + fixed `height_ratio` + forward-only `continuity_state` (`clean → dusty_cheek → wet → soaked → warm_dry`)
   3. `[WORLD & COLOR SCRIPT]` — act hex palette + tactile matte clay / woven caps / real down fur (**zero glossy plastic**) + ONE motivated key light
   4. `[PHYSICAL ACTION]` — ONE clear grounded action with exact prop/contact (`0s → mid → end`)
   5. `[PSYCHOLOGY & ACTING]` — measured 24fps timing (`5f` blink, `12f` consent pause, `24–30f` stunned hug lag, `54f` embrace stillness)
   6. `[CAMERA MOVE]` — rotated `EXTREME_WIDE` / `EYE_LEVEL_TWO_SHOT` / `EXTREME_MACRO_REACTION` / `OVER_THE_SHOULDER_DISCOVERY`
   7. `[NATIVE 48kHz DIEGETIC AUDIO]` — exact physical foley + non-verbal vocal tag (if `WORLD_SPEAKS`), PLUS explicit **`strictly no background music, no narrator voiceover, no text, no watermark`**

### Rule 3 — Pure Visual English Prompts (Zero Narration Leak!)
Keep `voice1_narration` in **your target language** (`Hindi` / `Hinglish` / `English` / `Nepali`). Write `prompt` in **pure visual English** so Google Vids never burns random garbled letters or Devanagari glyphs onto the frame!

### Rule 4 — Contrast-Driven Emotional Density (`LOW` / `MEDIUM` / `HIGH`)
Never stack 5 intense climax cuts back-to-back, and never stay flat for 10 shots:
- **`LOW`**: Calm establishing dawn drift, quiet sadness, `SILENT_WEIGHT` (`-32..-38 dB`), `54f` embrace stillness holds.
- **`MEDIUM`**: Reaction cuts (`2.5–4s`), comedic discovery beats, journey glides, offered-hand gestures.
- **`HIGH`**: Egg crack burst, slippery fall, floodwater surge rescue climax!
- **`★ SIGNATURE EMOTIONAL BEAT`** (`signature: true`, **1–3 per film**): Mark your peak heart-touching shots (e.g., dirt-plan macro, lone reaching hand + palm-to-wrist rescue, cheek-to-chest golden hug, sunset farewell eye-contact).

### Rule 5 — Exit → Entry Transition Continuity (`transition_logic`)
CartoonX uses **95% clean straight cuts** (zero cheesy whip-zooms or glitches!), linked by eye-line, light progression, or physical motion (`transition_logic`):
- *"Macro brow tilt left → straight cut on eye-line to wide towering egg on right."*
- *"Dusty cheek hug warms orange → gentle cut out to golden amber dusk meadow matching warm rim light."*

---

## Automated 4-Section Blueprint Compiler (`cartoonx.py compile-prompts`)

Run one command to compile `CAST.json` + `STORY_BIBLE.json` + `SHOT_LIST.tsv` into:
1. **`plans/director_prompt_blueprint.md`** — All 4 mandatory sections:
   - **Section 1:** Shot-by-Shot Emotional, Dual-Voice & Prompt Timeline
   - **Section 2:** Master Acting, Audio & Music Inventory
   - **Section 3:** Emotional & Pacing Density Map (`LOW` / `MEDIUM` / `HIGH`)
   - **Section 4:** Multi-Act Energy & Color-Temperature Arc
2. **`plans/google_vids_prompts.json`** — Structured machine-ready JSON containing:
   - `phase1_character_prompts[]` (single-frame safe!)
   - `phase1_location_prompts[]` (empty world plates!)
   - `phase2_clip_prompts[]` (full 7-slot prompts w/ verbatim Character Lock injected automatically!)
   - `phase3_act_music_prompts[]` (separate Google Vids Music stem prompts per act!)

```bash
python3 scripts/cartoonx.py validate projects/my_story
python3 scripts/cartoonx.py compile-prompts projects/my_story
```
