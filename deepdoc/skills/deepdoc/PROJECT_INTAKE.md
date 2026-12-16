# Project intake and visual reference contract

These rules govern intake and references for DeepDoc and Image Story Director. They replace the old full-checklist hard stop. Production-specific technical requirements still apply.

## Ask once, in a human way

Before any question, read the conversation, supplied guide, attachments, and the active project's `project_state.json`. Extract all details already supplied, including details embedded in a script, audio file, or reference image. **NEVER double-ask or re-ask a question already answered.** Save every confirmed choice immediately to `project_state.json`. If the brief is complete, summarize cleanly and proceed.

Ask **ONLY the missing questions from these 6 items** in order (using `ask_question` with clickable options when helpful):

1. **Visual Style, Colors, Background & Pipeline (`Q1`)**:
   - Which visual style do you need? (e.g., `sunlit_2d_illustrated` [Sparrow/Train graphic-storybook look], `anime_cinema` [theatrical anime film], `cinematic_2d`, `painterly_2d`, `vox_collage`, `noir_dossier`, `minimal_editorial`, `pixel_8bit`, `photoreal_cinematic`, `photoreal_commercial`, or describe your own custom style — and invite the user to share any **reference image or screenshot**).
   - What **colors** & **background type** do you want? (When references are shared, NEVER guess hexes — ALWAYS extract measured hexes deterministically via `python3 engine.py palette-extract --images references/* --output plans/extracted_palette.json`!)
   - **Image-Only vs Image + Video**:
     - *Image-Only (`image_only`)*: Uses the Flow Image model (`Nano Banana 3` -> `2.1` -> `Pro` -> `2 Lite`) OR Tier-3 Reference-Locked fallback with our **5-Lock Consistency-Proof Pipeline** (`palette-extract`, Single-Frame Portraits + `character_dna_fingerprint`, Wave-1 Pilot `ANCHOR_SCENE_01`, Signature-Grouped `<= 5` Micro-Batches in Agent Mode / Parallel `items[]` in Standard Mode, `verify-media`, Beat-Mapped Cinema SFX, and Lock-5 `verify-output`).
     - *Image + Video (`image_plus_video`)*: Uses the image model for character/scene consistency anchors, then generates start-frame locked video clips (`Omni Flash 1.2` / `Veo 3.1 - Lite`).
2. **Topic / Genre or Existing Script (`Q2`)**:
   - What topic/story do you want (across ALL **14 universal genres**: `drama_emotional`, `moral_story`, `thriller_horror`, `mythology_epic`, `sci_fi_fantasy`, `psychology_mind`, `crime`, `finance`, `biography`, `history`, `geopolitics`, `tech_science`, `business`, `commercial`), OR do you already have a script to paste?
   - Suggest 3–5 **real-time trending topics** fetched right now via `python3 engine.py trends --niche auto --geo IN`, and ALWAYS audit every drafted script with `python3 engine.py script-audit` (`score >= 74`, ZERO cliché openers!) before voiceover or art!
3. **Duration, Aspect Ratio & Language (`Q3`)**:
   - Accept exact duration (or infer from supplied audio), Aspect Ratio (`16:9` Landscape, `9:16` Vertical, or `1:1`), and Language (Hindi, Hinglish, English, Nepali, or custom).
4. **Voiceover Preference & Save-Once Private API Key (`Q4`)**:
   - **Check Saved Keys First (NEVER Re-Ask!)**: Run `python3 engine.py keys status` (or inspect `saved_voice_keys` from `engine.py doctor`) BEFORE asking for ANY API key!
   - Ask whether they want **Cartesia**, **Google AI Studio / Gemini TTS**, **ElevenLabs**, **OpenAI**, **Free `edge-tts`**, or **their own audio file (`--input-audio`)**.
   - **Save Once, Never Re-Ask, Zero Leaks**: If their chosen API provider ALREADY shows `configured: true` (from `~/.deepdoc/credentials.json` or env), **DO NOT ask for their API key again** — use it directly! If it is not saved yet and they paste a key, IMMEDIATELY save it privately on their own device via `python3 engine.py keys set --provider <provider> --key "<key>"` (stored strictly in `~/.deepdoc/credentials.json` with `0600` owner-only permissions — **NEVER** write keys into `project_state.json`, plugin files, scripts, or git!) and let them know it is saved privately so they won't be asked again.
   - If **Google AI Studio** is chosen: run `python3 engine.py aistudio-script` so the script outputs the **official Google AI Studio Speech Playground format**:
     - Separate **`[Style instructions field]`** (pasted ONLY into the separate Style box — NEVER inside the Script box!)
     - Clean **`[Script / Text field]`** using ONLY official angle-bracket vocal cues (`<short pause>`, `<breath>`, `<sigh>`) — strictly **ZERO `[square brackets]`**!
     - Provide both Option A (Single-Turn) and Option B (Multi-Turn), and note that silence trimming + `--max-pause-sec 0.32` tightening run automatically on `--input-audio` unless `--no-trim-silence` is passed.
5. **Google Flow Mode (`Q5` — Ask ONLY once per project)**:
   - Choose **Agent Mode (Recommended for fast multi-scene batches)** or **Standard Mode (Parallel `flow_generate_image` / `flow_generate_video` `items[]` with exact per-scene `references` / `start_frame`)**. Execute via Tier 1 `extension_deepx-google-flow` -> Tier 2 `deepx-flow` Chrome Bridge (exact verified schemas!) -> Tier 3 Reference-Locked `image-generator` auto-fallback if Flow UI submit sticks twice (NEVER ask the user to manually paste prompts!).
6. **Scene Gap, Background Music (BGM) & SFX Choice (`Q6`)**:
   - Ask pacing between scenes according to voiceover: **`2.2s–2.5s` viral cinema pace for Shorts/Reels (`30s–90s`, ~12–26 dynamic shots — NEVER 5s static slides!)** or **`3.0s` clause-synced for long-form (`2–30 min`)**.
   - **Always ask the user/audience once about Background Music (BGM) & SFX** (skip if they already stated it):
     1. **Auto Genre-Matched Bundled BGM + Cinema SFX** *(Recommended — 8 built-in studio BGM tracks + 28 SFX, sidechain-ducked under voiceover at `-14 LUFS`)*
     2. **My Own Custom Background Music file** *(user provides their own MP3/WAV/M4A -> pass `--bgm-audio "<path>"`)*
     3. **SFX Only — No Background Music** *(pass `--no-bgm`)*
     4. **Pure Voiceover Only — No BGM & No SFX** *(pass `--no-bgm --no-sfx`, ideal if adding trending Instagram/YouTube music inside the app)*

For supplied factual sources, scripts, notes, or audio: read them thoroughly before drafting; distinguish factual evidence from fictional framing and never fabricate statistics or citations. Keep captions separate from generated artwork (`clean subtitles`, `highlighted spoken words`, or `no captions`) using explicit defaults unless the user overrides them.

Persist each confirmed field, its source, reference paths/IDs, the chosen workflow and model, any still-pending question, and current stage in `project_state.json` inside the project's directory. Record working assumptions separately from user-confirmed choices. Update the record when the user changes a choice; do not reopen unrelated fields. Resume from it after a restart. Mark completion without deleting it. Revisions, exports, and continued scenes belong to the same project; start a fresh record only for a clearly new project. If identity is genuinely ambiguous, ask which existing project the user means, without repeating production questions.

## Analyze and attach visual references

Open and inspect each supplied visual reference before prompt authoring. Preserve the original file and assign a stable ID. Classify its role: `STYLE_REF_01`, `CHAR_01`, `LOC_01`, or `PROP_01`; one image can have multiple documented roles. A reference to a character's identity does not automatically authorize copying that image's style. Prefer explicit user role instructions and infer clear roles; ask only if conflicting references materially change the result.

Write `plans/reference_analysis.md` with:

- Medium and rendering: illustrative or photographic treatment, line thickness and color, brushwork, shading, edge softness, depth, grain, paper/paint texture, and detail density.
- Palette: sampled or visually estimated hex values, their role and approximate dominance, contrast, saturation, white balance, shadow/highlight character, and accent usage. Label visual estimates. Preserve a reference-derived palette rather than replacing it with a niche preset. Colors may change only for a motivated story event recorded in continuity state.
- Lighting and framing: direction, softness, time of day, camera height, perspective, subject scale, negative space, and crop/safe areas.
- Identity: visible face structure, skin tone, hair, age cues, proportions, silhouette, costume, accessories, and distinctive marks. Document unseen features as unknown; do not claim a hidden feature was observed. Create one consistent design for necessary unseen views and save it.
- World and props: geography, layout, recurring landmarks, object shape/material/size, and spatial relationships. Mark intentional state changes such as a seed sprouting, clothing getting wet, or a location moving from day to night.

For references resembling the supplied farming images: capture textured storybook illustration, warm earthy soil, muted turquoise sky, ochre sunlight, organic dark outlines, granular shading, and clear close-ups/cutaway views. These are an example analysis, not a mandatory style for other projects. Ignore social UI, logos, watermarks, and embedded text when deriving artwork unless the user specifically requests an overlay design.

Upload or attach the actual relevant image files using the selected tool's supported reference inputs. A prompt mentioning a reference ID is not proof that the file was attached. Maintain a mapping from local path and stable ID to the tool's real media ID; verify attachments before each generation, including retries and mode switches. Keep the style anchor on every scene, and include only the characters, locations, and props actually present. Do not attach an unrelated face to an object-only scene. If reference capacity is exceeded, use a verified consolidated reference sheet or split the work; never silently drop required identities. If the selected model cannot accept necessary references, disclose that concrete blocker instead of claiming reference locking.

Build **SINGLE-FRAME** master hero character portraits (`CHAR_XX` — crisp 3/4 medium-close full-bleed portrait, **NEVER a 4-panel turnaround split grid** that leaks collage seams into scenes/videos!) and clean empty location plates (`LOC_XX`) from these references in ONE parallel `flow_generate_image { items }` call before dependent scenes. If reference photos depict a DIFFERENT world than the story (e.g., village references for a city story), run `engine.py palette-extract` and keep them strictly as `PALETTE_REF` while generating a topic-matched `STYLE_REF_01` so unrelated scenery never leaks! Rename every master with `flow_rename_media { media_id, title }` and save all real IDs in `plans/flow_references.json`. Then run a **Wave-1 Pilot (3–4 shots)** -> inspect -> promote verified hero shot as **`ANCHOR_SCENE_01`** -> generate Wave 2 in **Signature-Grouped `<= 5` Micro-Batches** (Agent Mode) or Parallel `items[]` (Standard Mode) re-anchoring to `[STYLE_REF_01, CHAR_XX, LOC_XX, ANCHOR_SCENE_01]`. Run `engine.py verify-media` (Lock 4) before rendering, and `engine.py verify-output` (Lock 5) after rendering to visually confirm `output/qa_frames_strip.jpg`.

## Fast project record

Use `project_state.json` as the single authority for project decisions and pending questions. Start with [the project-state template](../image-story-director/project_state.template.json), filling only fields needed for this project. This is agent-maintained data, not an automatically enforced database. Keep the brief compact; detailed prompts and research stay in their linked files. Never store API keys or tokens in the project record.

For older projects, import `project_state.md` once, preserving confirmed values and unresolved questions; retain the original as an archive, not a second writable authority. Do not repeat intake during migration. If records conflict and the conversation does not resolve it, ask only about the conflicting field.

Each decision records its value, whether it is confirmed or inferred, and where it came from. Record pending questions before asking and clear them when answered. A pending unanswered question is not permission to assume its answer. Checkpoint after intake, reference setup, each completed generation batch, and a revision. Do not rewrite the whole project for each scene.

For image-only projects, read [the fast production workflow](../image-story-director/FAST_WORKFLOW.md) for scene dependencies, reference selection, and selective regeneration. For existing mixed-video projects, retain their engine's own artifact formats and use the shared record only for intake decisions; do not replace `gate_config.json` or engine manifests with this template.
