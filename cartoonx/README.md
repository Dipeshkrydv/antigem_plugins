# CartoonX (`v2.1.0`) — Complete Google Vids Filmmaking Studio

Standalone **AntiGem plugin & skill** following the repository standard of `Dipeshkrydv/antigem_plugins`, engineered **100% natively for Google Vids (`vids_*` MCP tools)** by twisting the best prompting, consistency, and frame-by-frame analysis ideas from `2d-video-editing-studio`, `deepdoc`, and `deepx-google-flow` onto Google Vids' native Gemini Omni / Veo / Lyria stack.

## Key Capabilities
- **Complete How-To-Make Manual (`END_TO_END_HOW_TO_MAKE_GUIDE.md`):** Step 0→6 production playbook with dual-lane Google Vids generation (`hero_lane_a` + `world_lane_b`), supporting-cast & animal anchor fixes, exact `48 kHz` FFmpeg conform/mix recipes, and troubleshooting.
- **In-Depth Camera & Staging Bible (`CAMERA_MOVEMENT_AND_STAGING_BIBLE.md`):** 8 exact camera moves, focal-length emotional ladder (`24mm`→`100mm macro`), `180°` axis blocking, 3-plane depth stack, warm-vs-cool contrast, and phone-scale readability test.
- **Real Forensic Audits:** *Quack* (`JB3gUW9mS-c`, `60` shots + `seqA–seqF`) **AND** *Miniature Whale Rescue* (`references/whale-rescue-audit.md`, `16` shots + all 6 real drift fixes!).
- **100% Google Vids Native (`GOOGLE_VIDS_ENGINE.md`)**: 3-Slot Ingredients Lock (`Slot 1 CHAR_01, Slot 2 CHAR_02/PROP_01, Slot 3 LOC_01`), `create` / `animate` / `edit` state-delta modes, `vids_lock_reference` `@handle` registry, `vids_music_master` per-act Lyria stems, and preserved `48 kHz` native foley + character voices.
- **Pure-Stdlib Frame-by-Frame Analyzer (`cartoonx.py analyze-video`)**: Feed ANY local MP4 to extract scene cuts, cadence (`on_ones`/`on_twos`/`static`), per-shot luma/sat/hex, EBU R128 loudness, 15s RMS silence drops, split-panel seam warnings, `contact_sheet.jpg`, `analysis_report.json`, and `REFERENCE_BREAKDOWN.md` — zero OpenCV/NumPy required!
- **Split-Panel Seam & Consistency Auditor (`cartoonx.py audit-consistency`)**: Pure-stdlib RGB-histogram, warmth, luma, saturation & center-seam 4-panel detector scoring every generated frame/anchor against `STYLE_REF` / median baseline.
- **7-Lock Consistency + 24fps Psychology (`CHARACTER_PSYCHOLOGY_BIBLE.md`)** + **5-Archetype Dual-Voice Scripting (`STORYTELLING_AND_SCRIPT_ENGINE.md`)** + **12-Factor 7-Slot Prompt Compiler (`PROMPT_ENGINE_AGENT.md`)**.

## Quickstart
```bash
python3 scripts/cartoonx.py new projects/my_film
python3 scripts/cartoonx.py analyze-video ref.mp4 --out analysis_ref
python3 scripts/cartoonx.py audit-consistency projects/my_film --frames-dir qa_frames
python3 scripts/cartoonx.py validate projects/my_film
python3 scripts/cartoonx.py compile-prompts projects/my_film
python3 scripts/cartoonx.py sheet final.mp4 -o qa_sheet.jpg --count 12 --cols 4
python3 scripts/cartoonx.py mix-check final.mp4 --mode film
python3 scripts/cartoonx.py self-test
```
