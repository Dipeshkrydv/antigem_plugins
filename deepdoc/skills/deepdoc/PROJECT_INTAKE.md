# Project intake and visual reference contract

These rules govern intake and references for DeepDoc and Image Story Director. They replace the old full-checklist hard stop. Production-specific technical requirements still apply.

## Ask once, in a human way

Before any question, read the conversation, supplied guide, attachments, and the active project's `project_state.json`. Extract all details already supplied, including details embedded in a script, audio file, or reference image. Never ask the user to restate them. If the brief is complete, give a short working summary and proceed; a complete request already confirms the project. Do not add an approval round to reconfirm it.

Use this order for missing details, grouped into one concise message rather than sequential questionnaires:

1. **Project and working title**: Establish which project is active and its type: documentary, short story, long story, or commercial. A working title can be proposed from the topic; a final title is not a blocker. Do not ask whether a project is new when that is already clear.
2. **Topic and focus**: Identify the subject, central angle, audience if given, and intended takeaway. Build an engaging hook and storytelling approach without inventing documentary facts.
3. **Sources**: Read supplied scripts, notes, documents, links, audio, and factual data. Distinguish factual sources from visual references. A fictional story needs a premise, not a research packet. Ask about a factual gap only if it materially blocks the work; never invent sources or claim an unread source was verified.
4. **Visual style and reference images**: Reuse supplied references. Only ask about style if neither a reference nor a usable description exists and choosing it would materially change the result. Use everyday choices such as textured illustrated storybook, cinematic illustration, or realistic photography, not internal preset names.
5. **Caption style**: Examples: clean subtitles, highlighted spoken words, or no captions. A screenshot's captions are not automatically the requested caption design. Keep captions separate from generated artwork.
6. **Duration**: Use this single label. Accept seconds or minutes. Do not ask separately for runtime, clip duration, or beat mode. If no duration is requested, derive it from supplied audio or estimate it from the script and identify the estimate. Actual audio timing supersedes an estimate; if a requested duration conflicts materially with supplied audio, ask only how to resolve that conflict.
7. **Aspect ratio**: Say vertical 9:16, horizontal 16:9, square 1:1, or both. Infer it from an explicit delivery request; do not blindly inherit the dimensions of a screenshot containing a social app interface.
8. **Language and voice**: Say "Which language, and should I use your recording or create the voiceover?" Skip either half already answered. Present the requested voice choices in ordinary language: Google AI Studio voice, a free local voice if installed, ElevenLabs API, your own voiceover, or Cartesia API. Offer only choices available in the environment, explaining briefly if setup is needed. Do not expose TTS, alignment flags, backend names, or credential jargon in the intake. Google AI Studio browser speech creation is distinct from Gemini API speech creation; do not silently substitute one for the other. Existing engine providers must be checked before use; a voice option in this guide does not implement a new engine provider.

Ask only genuinely necessary missing questions. Optional details can use stated working defaults. If the user has supplied a proper guide, follow it and resolve routine choices from that guide. One focused follow-up is appropriate for a new material conflict or a newly missing dependency, never to repeat the intake.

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

Build master character/prop sheets and location plates from these references before dependent scenes. Compare their result to the original reference; a generated variant is not automatically the new source of truth. Re-anchor every batch to the original masters and style reference to limit accumulated drift. Review contact sheets at batch boundaries and compare the final sequence to the opening scenes. Regenerate failed images with the same anchors, changing only what is needed; keep accepted scenes intact. Reference locking improves consistency but cannot guarantee identical model output.

## Fast project record

Use `project_state.json` as the single authority for project decisions and pending questions. Start with [the project-state template](../image-story-director/project_state.template.json), filling only fields needed for this project. This is agent-maintained data, not an automatically enforced database. Keep the brief compact; detailed prompts and research stay in their linked files. Never store API keys or tokens in the project record.

For older projects, import `project_state.md` once, preserving confirmed values and unresolved questions; retain the original as an archive, not a second writable authority. Do not repeat intake during migration. If records conflict and the conversation does not resolve it, ask only about the conflicting field.

Each decision records its value, whether it is confirmed or inferred, and where it came from. Record pending questions before asking and clear them when answered. A pending unanswered question is not permission to assume its answer. Checkpoint after intake, reference setup, each completed generation batch, and a revision. Do not rewrite the whole project for each scene.

For image-only projects, read [the fast production workflow](../image-story-director/FAST_WORKFLOW.md) for scene dependencies, reference selection, and selective regeneration. For existing mixed-video projects, retain their engine's own artifact formats and use the shared record only for intake decisions; do not replace `gate_config.json` or engine manifests with this template.
