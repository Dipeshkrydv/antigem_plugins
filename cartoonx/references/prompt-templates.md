# prompt-templates.md — CartoonX Google Vids Prompt Templates

All prompts enforce **tactile matte clay/storybook craft, zero glossy plastic AI sheen, zero random text/watermarks, single-frame character anchors, and clean `48 kHz` diegetic sound**.

---

## 1. Phase-1 Single-Frame Character Anchor Prompts (`CHAR_XX`)

> **Never generate 4-panel turnaround split grids** — panel borders leak into video clips! Generate ONE clean full-body 3/4 portrait per character on a clean, softly lit neutral-warm ground.

```text
[STYLE ANCHOR] Cinematic 3D animated short film still, 24fps filmic look, tactile hand-painted matte clay skin with soft warm subsurface cheek blush, natural woven/organic textures, zero glossy plastic toy sheen, soft directional daylight with subtle bounce fill.
[SUBJECT — SINGLE FRAME] One single character standing centered full-body in a gentle 3/4 pose: <CHARACTER_NAME>, <EXACT SILHOUETTE, HEADGEAR, OUTFIT, COLOR HEXES>. Height cue: <proportion descriptor>. Minimalist expressive face: matte dark circular dot eyes with tiny pinprick white catchlights, thin dark floating eyebrows, tiny round nose, soft subtle neutral-warm mouth. Grounded feet with soft contact shadow on clean soft matte neutral-green/parchment studio ground.
[GUARDRAILS] Strictly one character only, no split panels, no turnaround grid, no text, no labels, no watermark, clean generous breathing space around full silhouette.
```

## 2. Phase-1 Clean Empty Location Plate (`LOC_XX`)

```text
[WORLD] Cinematic 3D animated short film environment plate, 2.39:1 widescreen (or 9:16 vertical), 50mm lens with soft foreground bokeh depth, tactile miniature nature craft — mossy stones, lush layered ferns, drifting sunbeams, clear rippling water. Act color mood: <EXACT ACT HEX PALETTE>. One motivated practical sun/key light from <direction>.
[GUARDRAILS] Completely empty of characters, calm inviting lived-in atmosphere, no text, no signs, no watermark.
```

---

## 3. Phase-2 Google Vids 7-Slot Video Clip Prompt (`SHOT_LIST.tsv`)

Attach the actual `CHAR_XX` + `LOC_XX` images to every clip generation AND paste all 7 slots:

```text
[FORMAT & LENS] <2.39:1 widescreen OR 9:16 vertical> cinematic 3D animated short film, 24fps smooth motion on ones, <24mm wide / 50mm eye-level / 85mm macro> lens with shallow depth-of-field bokeh, organic gentle drift or calm static hold, zero whip-zooms, zero glitch transitions.
[CHARACTER LOCK] Exact character match to attached reference images: <VERBATIM CHAR_01 DNA> + <VERBATIM CHAR_02 DNA>. Locked height ratio: <e.g., CHAR_02 is 0.75x height of CHAR_01; CHAR_03 is 5x height of CHAR_01>. Continuity state: <clean / faint brown dust smudge on left cheek / damp darkened fur / warm golden dry>.
[WORLD & COLOR SCRIPT] <Act mood & exact hex palette>. Tactile matte clay, woven natural caps/fabrics, soft down fur, zero plastic sheen. One motivated key light from <direction> with realistic shadows and subtle subsurface warmth.
[PHYSICAL ACTION] <ONE clear emotional beat with exact physical contact — e.g., offers one open hand and waits half a second before companion reaches back / lifts companion onto duckling's back while sinking slightly>. Grounded feet/hands, real weight.
[PSYCHOLOGY & ACTING] <Exact timing: e.g., natural 5-frame blink, 1.0s stunned eyes-open lag before slowly closing eyes into peaceful embrace, mirrored sad-soft inverted-V eyebrows, calm breathing>.
[CAMERA MOVE] <EXTREME_WIDE / EYE_LEVEL_TWO_SHOT / EXTREME_MACRO_REACTION / OVER_THE_SHOULDER_DISCOVERY> — gentle slow push or calm breathing hold.
[NATIVE 48kHz DIEGETIC AUDIO] <EXACT in-world sounds — e.g., gentle shallow stream babbling over stones, soft mossy footsteps, tiny quiet curious high-pitched "hmm?" vocalization, gentle relieved exhale>. Strictly NO background music, NO narrator voiceover, NO speech paragraphs, NO subtitles, NO floating text, NO watermark.
```

---

## 4. Act-by-Act Google Vids Native Music Prompts (Layer 3)

Generate **one distinct stem per act** so your score breathes like a real movie (crossfade `2–4 s` between stems):

| Act | Google Vids Music Prompt | Target BPM / Texture |
|---|---|---|
| **Act 1 — Dawn Wonder** | `"Delicate cinematic animated film score, warm soft ambient pad, gentle solo harp arpeggios and crystalline celesta notes evoking misty sunrise over a quiet forest stream, spacious midrange, 72 BPM, no drums, no vocals."` | `72 BPM` · ethereal, airy |
| **Act 2 — Curiosity & Comedy** | `"Whimsical animated short film underscore, playful light pizzicato strings, warm bassoon and clarinet motifs, delicate xylophone accents for gentle innocent comedy, bright acoustic chamber feel, 108 BPM, no vocals."` | `108 BPM` · nimble, charming |
| **Act 3 — Journey & Wonder** | `"Sweeping heartwarming orchestral journey theme, lush legato violins, warm noble French horn melody, flowing harp ripples and gentle wooden flute countermelody, hopeful cinema wonder, wide dynamic swells, 96 BPM, no vocals."` | `96 BPM` · expansive, uplifting |
| **Act 4A — Darkness & Comfort** | `"Intimate fragile solo piano over barely audible low cello sustain, sparse delicate notes with long quiet pauses, bittersweet vulnerability and gentle sibling comfort, acoustic studio tone, 64 BPM, no percussion, no vocals."` | `64 BPM` · quiet, aching |
| **Act 4B — Danger & Rescue Swell** | `"Dramatic emotional rescue score rising from low trembling strings and soft muffled timpani heartbeat into an urgent heroic orchestral climax with warm brass release chord, 118 BPM, no harsh synths, no vocals."` | `118 BPM` · urgent → triumphant |
| **Act 5 — Golden Farewell** | `"Emotional golden-hour cinema finale, tender solo wooden flute carrying a nostalgic bittersweet melody over soft swelling warm strings and delicate harp, peaceful love and letting go, warm major-key resolution, 74 BPM, no vocals."` | `74 BPM` · tearful, warm |
| **Act 6 — Playful Epilogue** | `"Joyful light orchestral credits reprise echoing a warm sweet flute and string theme with gentle bouncing pizzicato, bright hopeful storybook ending fading into a clean warm reverb tail, 112 BPM, no vocals."` | `112 BPM` · joyful, smiling |

---

## 5. Diegetic Sound Cue Vocabulary (Voice 2 — Mix & Match Per Shot)

- **Water:** `gentle shallow brook babbling over smooth pebbles`, `single heavy cave water drip echoing softly`, `tiny lilypad oar ripple`, `sudden rushing floodwater surge through rock crack`, `soft submerged bubble trail`, `quiet golden lake lapping`.
- **Nature & World:** `dawn breeze rustling tall reeds`, `soft wet moss footsteps`, `distant soft forest birdsong`, `tiny twig snap under weight`, `crisp fragile eggshell hairline crack`, `dry autumn leaf brush`, `deep resonant green frog ribbit`.
- **Non-Verbal Character Speaking Sounds:** `tiny soft curious "hmm?"`, `gentle surprised "eh!" gasp`, `nervous tiny "uh-oh" squeak`, `soft playful childlike giggle`, `baby duckling delicate "peep! peep!"`, `tiny worried sniffle`, `warm effort grunt lifting friend`, `deep peaceful relieved exhale during hug`.
