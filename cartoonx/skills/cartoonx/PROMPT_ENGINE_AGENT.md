# Creative Prompting Agent Protocol (`PROMPT_ENGINE_AGENT.md`)

Before prompt authoring, read `PROJECT_INTAKE.md` and the project's reference analysis and continuity bible. Derive style/palette from supplied images rather than overwriting them with a niche preset. Verify real attachments for each scene. For still-image-only production, follow `../image-story-director/SKILL.md` and its still-frame prompt contract instead of importing video choreography.

> Modeled on the 4-Section Shot-by-Shot Video Prompt Builder framework (Shot-by-Shot Effects Timeline, Master Effects Inventory, Effects Density Map, and Three-Act Energy Arc) engineered specifically for 3D Pixar/Clay/Cinema animated stories & documentaries on **Google Vids (`vids_*`)** (`Google Vids 3D Image -> 2.1 -> Pro -> 2 Lite` keyframes/scenes + `Google Vids Veo Native` / `Google Vids Veo Native` start-frame locked video).

---

## Core Mission: 100% Logical Voiceover-to-Visual Storytelling

Every viewer judges a documentary in the first 2 seconds by one question: **"Does what I am SEEING logically explain and amplify what I am HEARING right now?"**

Never let a regex fallback guess a generic room or paste raw narration text into a Flow prompt. Before calling `engine.py prompts`, YOU act as the **Senior Creative Prompting Agent**, read every beat's exact spoken `narration` in `plans/visual_storyboard.json`, and direct every shot so it is visually explained, logically matched to the voiceover, and technically specific.

---

## The 5 Non-Negotiable Rules of Creative Documentary Prompting

### Rule 1 — Explicit `vo_visual_bridge` on Every Beat
For every beat, write a 1-line `vo_visual_bridge` explaining the **exact logical connection** between the spoken voiceover and the visual frame:
- **Literal visual** (when the voiceover describes a real event, person, or object): depict the exact physical action, setting, and artifact.
- **Concrete visual metaphor** (when the voiceover explains an abstract concept like compounding, psychology, debt trap, inflation, or systemic illusion): invent a **tactile, unmistakable physical metaphor** drawn in the same 3D animated feature (Pixar / Clay / PBR) world — never a vague standing character.

| Voiceover Beat (Hindi / Hinglish / English) | BAD Prompt (Unlogical / Amateur) | GOOD Prompt (`PROMPT_ENGINE_AGENT` Standard) |
| :--- | :--- | :--- |
| *"Har bank receipt sirf ₹500 Cr dikhati thi, par 8 cycles mein ₹4,000 Cr ghum raha tha."* | `"A stunning financial office scene with documents and dramatic lighting"` | **Bridge**: Visually shows one paper receipt multiplying into an unstable towering stack across linked desks. **Visual Action**: `"Overhead 50mm bird's-eye desk view: gloved hands slide a single crisp stamped paper receipt across dark mahogany, triggering overlapping semi-transparent motion echoes that fan out into eight towering paper stacks casting long jagged shadows across linked bank desks"` |
| *"Dimag turant sasta dopamine dhoondhta hai jab aap thake hote ho."* | `"A man looking tired in his room, epic cinematic lighting"` | **Bridge**: Externalizes the brain's dopamine craving as a warm glowing lure pulling the fatigued character's gaze. **Visual Action**: `"85mm tight profile silhouette of @CHAR_01 slumped at a dim bedside desk; faint luminous amber filaments arc subtly behind his temple toward a glowing handheld screen pulsing with soft circular notification halos in cold blue midnight shadow"` |
| *"Ek missing ledger entry ne poore market ka bharam tod diya."* | `"Stock market crash dramatic visual, breathtaking masterpiece"` | **Bridge**: Links the single missing ledger line directly to the collapsing market illusion. **Visual Action**: `"100mm macro insert: a brass ruler stops abruptly on a blank crimson-circled line inside an open leather ledger; rack focus snaps backward as a tall glass partition behind the desk fractures diagonally across warm tungsten reflections"` |

### Rule 2 — Technical Specificity Over Marketing Fluff
Write like a **director's technical shot notes**, never like a marketing brief:
- **BANNED HYPE WORDS** (auto-stripped & flagged by QA): `stunning`, `breathtaking`, `jaw-dropping`, `mind-blowing`, `masterpiece`, `epic`, `awesome`, `amazing`, `incredible`, `beautifully rendered`.
- **Use measurable camera, speed, and optical language**:
  - Exact lens & framing: `24mm wide establishing`, `35mm documentary tracking`, `50mm over-the-shoulder`, `85mm portrait close-up`, `100mm macro insert`.
  - Exact camera angles & rolls: `eye-level`, `35-degree downward aerial`, `14-degree clockwise Dutch tilt rotating +5 degrees`.
  - Exact speed & timing on video beats: `speed ramp (deceleration from brisk whip-blur to 100% sharp lock)`, `approximately 20-25% slow-motion speed emphasizing falling paper and eye tension`, `clean 100% real-time stride`.
  - Describe the **visual result**, not editing software UI (say *"the frame whips briskly right-to-left with directional motion blur"*, not *"add a whip pan preset in Premiere"*).

### Rule 3 — Separate Pass-2 Keyframe Still Craft vs. Pass-3 Living Video Choreography
Because the pipeline enforces **100% Keyframe-First Start-Frame Video Lock**:
- **Pass-2 Keyframe (`Google Vids 3D Image` -> `2.1` -> `Pro` -> `2 Lite`)** paints the **exact opening visual composition** matching every word of the voiceover: explicit character emotion & facial expression, distinct body pose & props, 3-layer foreground/midground/background depth (`@CHAR_XX`), exact room architecture (`@LOC_XX`), consistent style (`@STYLE_REF_01`), lighting direction, and **ZERO text/letters/numbers**.
- **Pass-3 Video (`Google Vids Veo Native` / `Google Vids Veo Native` from `start_frame`)** directs the **0s -> mid -> end full-body motion arc** from that locked opening frame: walking stride, hand interaction with props, torso turn, fabric/rain/smoke physics, named optical effect, camera move, and exit transition logic.
- **Never leak raw Devanagari/Hindi narration or quoted speech** into a Flow prompt — always translate into pure English visual direction so Flow never hallucinates gibberish text.

### Rule 4 — Contrast-Driven Effects Density & Signature Visual Moments
**Contrast drives impact.** Never run 5 high-energy effects back-to-back, and never leave 8 flat static shots in a row:
- **HIGH DENSITY** (Opening hooks, shocks, turning points): stacked optical effects (e.g., `Speed ramp (deceleration) + directional motion blur`, `Dynamic Dutch roll (~15°) + creeping dolly`, `Optical light bloom flash + scale push-in`, `Whip pan exit transition`).
- **MEDIUM DENSITY** (Evidence, escalation, close-up tension): focused technical effects (`In-camera rack focus`, `Deep slow-motion (~25% speed)`, `Geometric match-cut push-in`).
- **LOW DENSITY** (Breathing holds, emotional landings, 2.5D animated image beats): `Clean optical breathing hold` or `Multi-plane 2.5D Steadicam parallax glide` so key voiceover lines breathe.
- **★ SIGNATURE VISUAL EFFECT**: Mark **1–3 peak moments** per documentary (`is_signature_shot: true`, e.g., around ~60–65% climax turning point) with an unforgettable hero visual (such as a multi-exposure time-slice motion echo, mirror/fracture contrast reveal, or dramatic overhead spiral push-in).

### Rule 5 — Transitions Are Shots (Exit -> Entry Logic)
Every shot must state **how Shot N exits** to motivate **how Shot N+1 enters**:
- Whip-pan right-to-left across a dark foreground pillar -> whip-pan deceleration into the next room.
- Macro rack focus onto a circular brass coin / clock dial / vault wheel -> geometric match-cut into the next circular focal object.
- Locked eye-line hold -> sharp hard cut on the narrator's key word.
- Clean breathing fade/dissolve -> historical era shift.

---

## Mandatory 4-Section Output Blueprint (`plans/director_prompt_blueprint.md`)

Running `python3 engine.py prompts --project <dir> --storyboard <dir>/plans/visual_storyboard.json` automatically compiles and exports **`plans/director_prompt_blueprint.md`** containing ALL FOUR mandatory sections:

### Section 1: SHOT-BY-SHOT EFFECTS & VISUAL TIMELINE
```text
SHOT [N] ([MM:SS-MM:SS]) — [Shot Name] [VIDEO | HIGH DENSITY]  ★ SIGNATURE VISUAL EFFECT
• VOICEOVER: "[Exact spoken line for this exact beat]"
• VO-TO-VISUAL LOGIC: [1-line explanation of why this visual matches the narration]
• EFFECT: [Primary optical/motion effect] + [secondary stacked effect]
• VISUAL ACTION: [Concrete, highly explained 3D animated feature / clay tactile scene & physical choreography]
• CAMERA & LENS: [Exact lens mm, framing angle, and camera move]
• TIMING & SPEED: [Exact speed % / ramp + 0s->mid->end full-body action]
• TRANSITION LOGIC: [How Shot N exits and hands off into Shot N+1]
• LOCKED REFS: @CHAR_01, @LOC_01, @STYLE_REF_01
```

### Section 2: MASTER EFFECTS INVENTORY
Numbered inventory of every distinct optical/motion effect used across the film with exact usage counts (`used Nx`), shot numbers, and editorial role.

### Section 3: EFFECTS DENSITY MAP
Timeline chunked into `HIGH` / `MEDIUM` / `LOW` density segments verifying visual rhythm and contrast.

### Section 4: ENERGY ARC
Three-Act energy calibration:
- **Act 1 (Opening Hook)**: Explosive entry & immediate stakes
- **Act 2 (Controlled Escalation & Signature Moments)**: Alternating density waves peaking on Signature Visual Effect beats
- **Act 3 (Resolution & Landing)**: Kinetic effects withdraw cleanly into calm holds so the final takeaway lands with gravity

---

## Strict QA Enforcement (`G17` + `G18` — Creative Director, Unified Color Palette & Zero Forgotten References)
Before rendering, `engine.py qa` runs **18 strict gates**, including **G17** and **G18**:

### G17 — Creative Prompt Director & VO Alignment Gate
1. Zero placeholder brackets (`[WRITE CONCRETE...]`, `[EXPLAIN IN 1 LINE...]`) or generic fallback filler.
2. Zero banned marketing hype adjectives (`stunning`, `breathtaking`, `epic`, `masterpiece`).
3. Zero raw Devanagari / non-visual narration text leaked inside Flow prompts.
4. Every beat has explicit `vo_visual_bridge`, `camera_behavior`, `effect_stack`, and `transition_exit`.
5. Contrast-driven density variety (`>= 2` of `HIGH`/`MEDIUM`/`LOW` on 6+ beat videos) + `>= 1` Signature Visual Effect shot.
6. `plans/director_prompt_blueprint.md` present with all 4 mandatory sections.

### G18 — Unified Color Palette Lock, Single-Frame Portraits & Zero Forgotten References Gate
1. **ONE Locked Color Palette Bible (`color_palette_bible`)**: Every project locks a single palette derived from user references (`--custom-palette` / `plans/reference_analysis.md`) OR the matched niche bible (`shadow_hex`, `midtone_hex`, `surface_hex`, `key_highlight_hex`, `single_accent_hex`) injected verbatim into Pass-1A `STYLE_REF_01`, Pass-1B `CHAR_XX` & `LOC_XX`, Pass-2 Images/Keyframes, Pass-3 Videos, Pass-4 Thumbnails, and uniform FFmpeg color harmonization (`build_style_grade_filter`).
2. **Single-Frame Hero Character Portraits (NO Split-Panel Turnaround Grids!)**: Every `CHAR_XX` master is generated as ONE clean full-bleed 3/4 medium-close portrait so Flow never leaks 4-panel collage grids into scenes or videos.
3. **`@STYLE_REF_01` ALWAYS Locked (100% of Beats) + `ANCHOR_SCENE_01` Reinjection**: `STYLE_REF_01` is ALWAYS index 0 in `scene_refs` alongside `CHAR_XX` and `LOC_XX`. After Wave-1 Pilot inspection, Wave 2 also attaches verified `ANCHOR_SCENE_01` so color temperature, lens, and facial identity stay 100% locked across BOTH Image-Only and Image+Video pipelines!
4. **Schema-Exact Reference Attachment in Google Vids (`vids_*`)**:
   - Pass-1A/1B references are renamed via `vids_lock_reference { handle: '@CHAR_XX' }` and saved to `plans/vids_references.json`.
   - Standard Mode uses parallel `vids_generate (3-Slot Ingredients)` (with per-item `references: [media_ids...]`) and parallel `vids_generate (vids_mode='animate')` (with per-item `start_frame` ONLY — never combined with `references`).
   - Google Vids locks `@STYLE_REF_01`, `@CHAR_XX`, and `@LOC_XX` via `vids_lock_reference` and packs up to 3 exact Ingredients slots per shot (`Slot 1 CHAR_01`, `Slot 2 CHAR_02/PROP_01`, `Slot 3 LOC_01`) across Dual-Lane Wave-2.
   - Style Purity Parity (**G15**): Stylized 3D styles guard against flat-2D, live-action photo, and cheap glossy plastic toy sheen drift; `photoreal_3d_commercial` guards against 2D cartoon, plastic toy sheen, and split-panel collage drift!
