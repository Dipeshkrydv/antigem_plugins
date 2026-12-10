---
name: image-story-director
description: Create documentaries and short or long stories from consistent AI still images, using supplied visual references and a script or voiceover. Use when the user requests image-model-only storytelling, including a requested Nano Banana 3 workflow.
version: 1.1.0
---

# Image Story Director

Create a coherent visual story from still images. Generate all scene artwork with the user's selected image model; do not call video-generation models. An edited video may use still holds, crops, pans, gentle zooms, transitions, captions, narration, and sound. These are editing operations, not generated character animation. Deliver only the requested artifact: storyboard/prompt pack, generated images, or a finished video when an available editing tool supports it.

Read [FAST_WORKFLOW.md](FAST_WORKFLOW.md) before starting production or applying a revision. Use its structured record, per-scene reference selection, identity/state split, and dependency rules. Optimize by reusing accepted work and batching independent scenes; do not trade continuity checks for speed. These are agent workflow instructions, not a new runtime implementation.

## 1. Brief and source of truth

Read [the shared intake and reference contract](../deepdoc/PROJECT_INTAKE.md) before asking questions. Reuse the current project and all supplied details. Use simple labels: project/title, topic, sources, visual style, captions, duration, aspect ratio, language, and voice. Save confirmed choices and current stage in `project_state.json` within the project's own directory. Do not run an intake for each chapter or revision.

Distinguish documentary facts, user-approved script, fictional invention, and visual metaphors. Make a compelling angle and clear hook without inventing factual claims, dates, quotations, statistics, or sources. If audio is supplied, it is the timing authority; preserve the spoken sequence. If only a script is supplied, estimate timing until audio exists. Do not claim word-level synchronization from text alone.

## 2. Model and available tools

Record the requested model label, including `"Nano Banana 3"` when requested. Execute Google Flow calls via **`extension_deepx-google-flow` MCP** (`deepx_check_login`, `deepx_model_status`, `deepx_generate`, `deepx_job_status`), which natively enforces the orderly quota cascade **`Nano Banana 3 -> Nano Banana 2.1 -> Nano Banana Pro -> Nano Banana 2 Lite`** (`auto_fallback_model: true`) without switching to video models. Inspect available generation tools and their current model options first; never claim a fallback silently if the user disabled model fallback (`auto_fallback_model: false`). Save the resolved model and reuse it.

Use only tools actually present and their documented schemas. Reference images must be submitted through real reference inputs. If using Flow, obey that tool's login, mode, attachment, polling, and batch rules while reusing project choices. This skill does not add a second Flow-mode question. If references cannot be attached, do not claim locked image generation. A prompt mentioning `STYLE_REF_01` is not an attached file.

This is an agent-directed workflow, not a new `engine.py` command or a claim that the existing Python renderer supports all-image stories. Do not send these projects through DeepDoc's mixed-video planner/QA expecting its 3:1 ratio or video choreography checks to accept still-only work. Use available image and editing tools directly, and state any real generation or export blocker.

## 3. Original references and continuity bible

Inspect supplied images in detail following the shared contract. Save `plans/reference_analysis.md`, original reference paths, tool media IDs, and a `plans/continuity_bible.md` before dependent scene generation. Keep style and identity roles distinct. A character example must remain the identity anchor in every scene where that character appears; a style-only example must not introduce its character into unrelated scenes.

The continuity bible records:

- `STYLE_REF_01`: medium, outlines, shading, texture, depth, detail density, framing language, lighting treatment, and reference-derived palette with color roles. Distinguish sampled hex values from visual estimates.
- `CHAR_XX`: stable facial structure, skin tone, hair, proportions, age cues, costume colors, fabric, accessories, distinctive marks, and original/master image IDs. Preserve visible specifics instead of saying only "same person."
- `LOC_XX`: geography, architecture, layout, landmarks, recurring background objects, lighting direction, and master plates.
- `PROP_XX`: recurring objects, animals, or plants, their silhouette, dimensions relative to subjects, colors, markings, materials, and master images. Give narratively important seeds or objects their own identity.
- Scene-state ledger: time/place, subject positions, clothing condition, held objects, growth/aging/injuries, weather, and every motivated change. Track what happened before the current scene and what must remain true afterward.

Create missing master sheets/plates with the selected image model, anchored to the supplied reference. Review these before using them. Reuse source masters, not only the immediately previous generated image, so drift does not accumulate. Attach style plus the relevant masters and, when useful, the preceding accepted scene. Maintain those attachments on regeneration, retries, chapter changes, and mode switches. Resolve reference limits using a verified consolidated sheet or a smaller generation group; never silently drop a required identity.

## 4. Script to scene mapping

Write `plans/image_storyboard.md` with one stable, zero-padded scene ID per beat and the exact narration in order. Derive the scene count from meaning, pacing, requested duration, and actual audio, rather than fixing every scene to four seconds. Split a line only when the visual idea changes. Do not omit, duplicate, or reorder narration to fit an arbitrary shot count.

For every scene specify:

1. Exact voiceover line and known start/end time; label estimates clearly.
2. A concrete one-sentence explanation of what the image communicates and why it matches this line.
3. The visible subject, event, gesture, expression, and story state. Use a justified visual metaphor for abstract ideas, not unrelated decorative artwork.
4. Character/location/prop IDs, relevant master image IDs, palette roles, and continuity entering/leaving the scene.
5. Framing, camera height/angle, perspective, foreground/midground/background, focal hierarchy, depth treatment, lighting, and caption-safe space appropriate to the requested aspect ratio.
6. A meaningful link to neighboring scenes: a matched object, gaze direction, location, cause/effect, contrast, or time change. Vary close-ups, wide views, inserts, and cutaways while keeping the same visual world.

For a seed story, identity continuity includes the seed's shape/markings as it falls, lands, gets wet, and sprouts; the state changes because the script describes growth. Do not keep a seed visually unchanged when the narration says it has germinated. For scientific/factual cutaways, preserve explanatory accuracy and use a metaphor only when presented as such.

## 5. Detailed still-image prompt contract

Write `plans/image_prompt_pack.md`. Each prompt describes one finished frame, not a 0-second-to-end video action. Include these fields with concrete scene-specific details, never unfilled placeholders:

```text
SCENE ID / OUTPUT FILE / ASPECT RATIO
EXACT NARRATION / KNOWN TIMING OR ESTIMATE
VO-TO-VISUAL REASON
ACTUAL ATTACHED REFERENCES AND THEIR ROLES
IDENTITY LOCK: visible defining character/prop features and exact costume colors
LOCATION AND STATE LOCK: geography, layout, time, previous event, current changes
SINGLE VISIBLE MOMENT: subject, action captured, expression, interaction, physical detail
COMPOSITION: shot size, perspective, focal hierarchy, foreground/midground/background
STYLE AND PALETTE: reference-derived medium, outline, shading, texture, color roles
LIGHT: direction, softness, contrast, temperature, continuity with adjacent scenes
FINISHING SPACE: crop allowance and caption-safe region
AVOID: concrete likely identity/style/anatomy/state errors; no unwanted text/UI/logos
CONTINUITY HANDOFF: what the next scene inherits
```

Repeat essential identity/style details and actual reference attachments in each tool request. Do not rely on an image service remembering earlier prompts or a text nickname. Avoid contradictory style language, generic adjectives, filler alternate angles, and excessive tiny detail that obscures the narration's central idea. Use an explicit frozen action such as "a single amber seed suspended below an open hand" rather than requesting falling, landing, and germinating inside one still.

Keep the script and voiceover in the chosen language. Write generation instructions in the selected image tool's effective prompt language, ordinarily English, without baking the narration into the artwork. Captions are separate editorial text unless requested. Request no app interface, borrowed watermark, or accidental lettering.

## 6. Generate, inspect, correct

Generate a small first batch containing representative close/wide shots and recurring identities, inspect it against the original references, and correct drift before continuing. This is an agent QA step, not a mandatory extra user approval. Save scene IDs, prompt revisions, dependencies, attachments, generated media IDs, accepted local paths, and status in the `scenes` collection of `project_state.json`. Do not maintain a second writable `plans/scene_manifest.json`; migrate an existing manifest once, preserving its records.

Inspect every scene and batch contact sheet for narration match, identity, palette, art treatment, lighting continuity, location/prop geometry, anatomy, unintended text, and state progression. Re-anchor chapters to the original masters. Compare the final scene to the opening and a full-sequence contact sheet. Regenerate only failed scenes with a focused correction and the same source masters. After three unsuccessful corrections to the same scene, record the unresolved defect, stop retrying that scene, and report the precise limitation; never call it accepted or silently replace the model.

Reference locking and inspection improve consistency; they do not guarantee perfect outputs. Do not claim a visual review happened unless the images were actually inspected.

## 7. Assemble and verify the requested deliverable

For an image pack, deliver accepted ordered images, the narration/scene mapping, and prompt/reference manifests. Do not add an audio-generation intake to a request for images only. For a finished video, use actual narration timing to build a continuous timeline, add separate captions in the chosen language, and apply restrained still-image motion that does not crop out the subject or imply generated full-body animation. Keep narration intelligible over music and effects. Honor the user's chosen recording or voice source; offer setup only if the selected voice path is unavailable.

Verify output dimensions/aspect ratio, readable captions and safe margins, ordered scene coverage with no narration gaps or accidental repeats, actual duration and audio synchronization, and absence of missing assets/black frames. State what was actually generated, inspected, and exported, and identify estimated timing or unresolved defects. These are workflow review criteria; do not claim the existing DeepDoc QA script automatically enforces them.
