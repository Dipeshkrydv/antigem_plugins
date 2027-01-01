# PROMPT_ENGINE_AGENT.md — CartoonX Google Vids 12-Factor & 7-Slot Prompt Compiler

> Synthesizes **`deepdoc`** (`PROMPT_ENGINE_AGENT.md` 4-section blueprint + `vo_visual_bridge` + density contrast), **`2d-video-editing-studio`** (`ANTI_LINEUP_FIX` + prompt hygiene + sanitization), **`claude video prompt builder`** (technical specificity + transitions as shots), and **`google-vids-studio`** (`vids_apex_prompt_thinker` 12 factors + **3-Slot Ingredients** + **`create` / `animate` / `edit`** modes).

---

## Core Mission: Unbroken Character Consistency + Emotional Truth on Google Vids

Every viewer judges a Google Vids cartoon film in 2 seconds by two questions:
1. **"Is this the exact same living character from the previous shot?"**
2. **"Does the action, lighting, silence, and native 48 kHz sound make me FEEL the story?"**

Never paste raw Hindi/Nepali/English narration directly into a Google Vids prompt, and never let marketing fluff (`stunning`, `masterpiece`, `epic`, `breathtaking`, `awesome`) replace measurable lens, light, material, and acting directions.

---

## 1. The 12-Factor CartoonX Prompt Checklist (Google Vids Apex Standard)

Every compiled clip prompt accounts for:
1. **Core verbatim emotional intent** (`vo_visual_bridge` — literal action or tangible visual metaphor!)
2. **Location micro-truths** (mossy cracks, dewdrops, damp soil, lived-in props — zero sterile empty sets)
3. **One motivated key light + Kelvin mood** (warm rose dawn, dappled forest noon, cold slate cave cyan rim, golden amber sunset)
4. **Exact lens & framing** (`24mm` wide, `50mm` eye-level two-shot, `85mm` macro shallow bokeh)
5. **3-layer depth stack** (soft blurred foreground leaf/reed, grounded midground hero, hazy bokeh background)
6. **Tactile zero-plastic materials** (hand-painted matte clay skin, subsurface cheek blush, woven scales, real down fur)
7. **180° screen axis & blocking lock** (left/right positions stay consistent across cuts — zero face-swaps!)
8. **Color-split hero separation** (each `CHAR_XX` owns one uncontested hue band; light shifts brightness, never base hue)
9. **Measured 24fps acting delta (`0s → mid → end`)** (`5f` blink, `12f` consent pause, `24–30f` stunned hug lag, `54f` embrace stillness)
10. **Native `48 kHz` diegetic audio (Voice 2)** (exact water, footsteps, drips, cracks, **non-verbal character vocalizations**, `strictly no background music, no narrator`)
11. **Clean safe-zone cinema framing** (`2.39:1` / `16:9` / `9:16` with generous breathing space, zero UI clutter)
12. **Negative artifact lock** (zero split-panel turnaround grids, zero glossy plastic, zero whip-zooms, zero burnt-in text, zero watermarks)

---

## 2. Three Google Vids Prompt Modes (`vids_mode` Column)

| `vids_mode` | Google Vids Action | Slot / Attachment Rule | What the Prompt Directs |
|---|---|---|---|
| **`create`** *(default)* | Create new clip from **3-Slot Ingredients** | Slot 1 `CHAR_01`, Slot 2 `CHAR_02`/`PROP_01`, Slot 3 `LOC_01` (locked order!) | Full 7-slot prompt anchored back to **original Phase-1 single-frame masters** (NEVER blind N-1 chains!) |
| **`animate`** | Animate from exact **previous clip's final frame** | Attach crisp extracted last frame via `vids_upload_anything` (`animate_image`) | **Motion & expression delta ONLY** — lock exact face geometry, eye spacing, cap texture, and outfit identical to start frame! |
| **`edit`** | Apply **physical state delta (`CHR-06`)** | Attach clean clip/frame via `vids_upload_anything` (`edit_video`) | **Preserve person, camera, and backdrop 100%** — change ONLY cumulative state (*add faint brown dust smudge on left cheek / damp darkened fur / warm exit glow*)! |

---

## 3. Anti-Lineup Lock & 7-Slot Compiled Structure

Every `create` prompt injected by `cartoonx.py compile-prompts` enforces:
```text
[VIDS MODE: CREATE | 3-SLOT INGREDIENTS: Slot1=CHAR_01, Slot2=CHAR_02, Slot3=LOC_03]
[CHARACTER LOCK] STRICT SINGLE POSE PER CHARACTER — match exact face, height ratio, silhouette, outfit & matte clay finish of attached Ingredients; NEVER copy a turnaround lineup or split panel. <VERBATIM CHAR_XX DNA>. State: <continuity_state>.
[CAMERA] <EXTREME_WIDE | EYE_LEVEL_TWO_SHOT | EXTREME_MACRO_REACTION | OVER_THE_SHOULDER_DISCOVERY>, <camera_move>.
<FORMAT & LENS + WORLD COLOR SCRIPT + PHYSICAL ACTION + PSYCHOLOGY TIMING + NATIVE 48kHz DIEGETIC AUDIO + STRICTLY NO MUSIC / NO NARRATOR / NO TEXT / NO WATERMARK>
```

---

## 4. Contrast Density (`LOW`/`MEDIUM`/`HIGH`) & `★ SIGNATURE EMOTIONAL BEAT`
- **`LOW`**: Calm dawn establish, `SILENT_WEIGHT` drops (`-32..-38 dB`), `54f` embrace stillness.
- **`MEDIUM`**: Crisp discovery cuts (`2.5–4s`), comedy beats, journey glides, offered-hand gestures.
- **`HIGH`**: Egg crack burst, slip/fall, floodwater surge rescue climax.
- **`★ SIGNATURE EMOTIONAL BEAT`** (`signature: true`, **1–3 per film**): Mark peak soul beats so your Google Vids generation budget focuses maximum QA retries on the shots viewers cry over!

---

## 5. Run the Automated Prompt Compiler
```bash
python3 scripts/cartoonx.py validate projects/my_story
python3 scripts/cartoonx.py compile-prompts projects/my_story
```
Outputs:
- `plans/director_prompt_blueprint.md` — 4 mandatory sections (Timeline, Audio/Music Inventory, Density Map, Act Energy Arc)
- `plans/google_vids_prompts.json` — Ready-to-dispatch JSON with **`vids_tool_map`**, **`ingredients_slots` (max 3)**, **`phase1_character_prompts`**, **`phase1_location_prompts`**, **`phase2_clip_prompts`**, and **`phase3_act_music_prompts`** (`vids_music_master`)!
