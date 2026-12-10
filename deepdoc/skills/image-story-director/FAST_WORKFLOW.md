# Fast production and revisions

Use one `project_state.json` per project, initialized from [project_state.template.json](project_state.template.json). The template is a starting shape, not a populated project or an executable validator. The agent updates this record; the existing DeepDoc engine does not read it automatically.

## Keep planning small and useful

Read the record and only the source sections needed for the current task. Analyze each original reference once per content revision; reuse its analysis while the image is unchanged. Check tool capabilities once per session and recheck only after a capability error, a model change, or a missing/stale attachment. Verify actual attachments on every generation request regardless of cached capability information.

Produce only the required master references. Reuse a suitable supplied character sheet rather than generating a redundant one. Prefer one compact storyboard and prompt pack over duplicate planning documents. Keep detailed, scene-specific prompts; speed comes from reuse and execution, not vague prompts.

For each decision, save `value`, `status` (`confirmed` or `inferred`), and `source`. Use stable project, source, entity, reference, and scene IDs. Explicit user corrections replace the field and increment its revision without reopening unrelated decisions. Link source files rather than copying long scripts into the record. Preserve the project ID for revisions and exports.

## Separate identity from state

An entity's `identity` stores defining traits and its identity reference IDs. Its `initial_state` stores mutable facts such as clothing, growth stage, wetness, injury, position, and held objects. Each scene records its own `state_in` and `state_out`; never mutate the original identity to represent a temporary story event.

A seed retains its defining shape/markings while its state progresses through dry, wet, split shell, and sprout. Changes to identity affect all scenes showing the entity. Changes to a state event affect that scene and only later scenes that inherit that event. A later explicit reset, costume change, or time jump can end that dependency.

## Select references before submitting

For each scene, derive `required_reference_ids` from the style anchor and the entities actually visible. Include a location or prop master where relevant. Each reference record contains its role, local file, content revision, and current tool/media mapping. A changed reference file increments its revision; a re-upload alone updates the mapping without changing its visual revision.

Record `attached_reference_ids` and tool media IDs from the submitted/verified request. Confirm every required reference is actually attached, and remove unrelated stale references. Scene submission is blocked if an essential file or mapping is missing. Resolve the file once and reuse it; do not pretend a text tag is an attachment. Consolidated sheets must be inspected and mapped to their constituent IDs.

## Track only meaningful dependencies

Each scene records these dependency revisions when generated:

- Relevant script/source segment and visual meaning.
- Prompt revision, resolved model, style/reference revisions, output aspect ratio, and composition.
- Identity revisions for visible entities and inherited state events.

Keep timestamps, voice choice, caption design, and export settings outside visual dependencies unless they change the actual artwork requirements. Separate the delivery aspect ratio from the image composition so a suitable existing image can be reused with a crop when the result still fits.

Use scene status values `planned`, `submitted`, `generated`, `accepted`, `needs_review`, `stale`, or `blocked`. Before submitting, check for an existing job ID; after a timeout, query that job before retrying so a slow request does not create duplicate generations. An existing image is reusable only if its file exists, its visual dependencies still match, and it was inspected and accepted. Missing files trigger recovery/download before generation.

## Apply revisions selectively

| Change | Work to repeat |
| --- | --- |
| Title, caption font/color, music, export bitrate | Update the relevant text/audio/export only; retain artwork if composition still fits. |
| Voice source or speaking speed | Realign scene timing and review coverage; retain artwork unless scene meaning or shot requirements changed. |
| Wording with the same visual meaning | Update source mapping and timing; review and retain matching images. |
| One scene's action or prop | Mark that scene stale; review only later scenes inheriting the changed state. |
| Character identity/master | Mark scenes containing that character stale; leave unrelated scenes accepted. |
| Global style or palette | Mark dependent scene images stale, including affected masters; keep the previous accepted files for comparison. |
| Output aspect ratio | Check crop/safe areas first; regenerate only scenes that cannot fit the requested composition. |

Never mark a dependent image accepted merely by changing its stored revision numbers. Inspect it against the changed requirements before reusing it. Record the invalidation reason and preserve the prior accepted asset until a replacement passes review.

## Batch ready scenes and bound retries

Estimate required scene images, missing master references, and possible correction calls before production. Reuse any existing user budget; do not introduce a routine budget questionnaire. If no cap was supplied, generate one initial image per planned scene, avoid optional variants/upscales, and allow at most three correction attempts for a failed scene. Disclose any known material cost rather than inventing a price or silently authorizing extra spending.

Generate a small representative first batch and inspect it once. Then submit ready scenes together where the selected tool supports batching. Only scenes whose required references and inherited states are resolved are ready. Use the tool's documented concurrency/rate limits; if unknown, use one active batch rather than guessing. Independent reference preparation can proceed together, but dependent scenes wait for their masters. Keep the first batch's accepted images as final assets rather than throwaway tests.

Checkpoint after each batch. On resume, reconcile submitted jobs and downloaded files, then continue only outstanding work. Do not replay successful jobs, reanalyze unchanged references, or rerender the entire video for an isolated image fix when the editor supports segment replacement. Keep prescribed polling/backoff and stop after the correction limit.

## Focus checks on what changed

Inspect every newly generated or revised image for the exact narration match, required identities, palette/style, and state. Log specific defects and a focused correction rather than a generic request for better quality. Use a contact sheet to review continuity at batch boundaries; compare opening and ending scenes once at completion. No extra user approval is required for routine internal checks.

For final delivery, verify narration coverage, required assets, dimensions, captions, and actual audio timing where applicable. Save the outcome and any unresolved defects in `checks`. Distinguish agent visual inspection from tool-reported technical results. These instructions do not provide automatic image similarity scoring or guarantee generation speed: external model latency and service limits still apply.
