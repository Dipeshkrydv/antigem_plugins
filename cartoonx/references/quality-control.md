# quality-control.md — 12-Gate CartoonX v2.0.0 Verification & Self-Test Matrix

Run `analyze-video` on references, `audit-consistency` on `refs/` & generated frames, `validate` BEFORE generating clips, `compile-prompts` to emit the Google Vids 3-Slot + 4-Section Blueprint, `mix-check` on final audio, `sheet` for visual review, and `self-test` (`12/12 PASS`) to verify the CLI itself!

---

## Automated + Director Gates (`G01–G12`)

| Gate | Name | Pass Requirement | Failure Tag |
|---|---|---|---|
| **G01** | **Soul Thesis Lock** | `STORY_BIBLE.json` defines a clear 1-sentence emotional takeaway (`>= 12` chars) | `CARTOONX_MISSING_THESIS` |
| **G02** | **Character Bible Complete** | Unique `CHAR_XX` / `LOC_XX` IDs, positive numeric `height_ratio`, valid `#RRGGBB` `palette_hex`, `silhouette`, `material_lock`, `face_lock`, `voice_tag`, and relative `single_frame_ref` | `CARTOONX_INCOMPLETE_CAST` |
| **G03** | **3-Slot Ingredients & Refs** | `100%` of shots list valid `CHAR_XX` / `LOC_XX` refs (max 3 Google Vids Ingredients warning if `> 3` — pack cleanly or use `edit`/`animate`!); `--require-files` confirms disk existence | `CARTOONX_MISSING_CHAR_REF` |
| **G04** | **No Split-Grid Turnarounds** | Prompts forbid 4-panel turnaround sheets / split-panel grids (explicit negations allowed) + `audit-consistency` catches real visual center-seam grids (`seam_ratio > 3.6`, score capped `<= 52`) | `CARTOONX_SPLIT_GRID_RISK` |
| **G05** | **Dual-Voice Clash Guard** | Zero shots ask Voice 1 to speak while a clear Voice 2 vocal (`hmm?`, `eh!`, `quack`, `giggle`, `sigh`, etc.) dominates; `>= 25%` of shots are `WORLD_SPEAKS` or `SILENT_WEIGHT` | `CARTOONX_AUDIO_CLASH` |
| **G06** | **Earned Silence Drop** | At least **1 `SILENT_WEIGHT` shot (`>= 3.0 s`)** exists before climax/payoff | `CARTOONX_NO_SILENCE_DROP` |
| **G07** | **Per-Act Lyria Music Coverage** | Distinct Google Vids Lyria music cues span multiple acts; cues match `STORY_BIBLE.json` `acts[].music_cue` | `CARTOONX_FLAT_MUSIC` |
| **G08** | **Zero Plastic / Slop Words** | Prompts ban un-negated `glossy plastic`, `shiny plastic`, `whip-zoom`, `glitch transition`, `tick-tock`, `airhorn`, `neon captions`, hype words (`masterpiece`, `stunning`, `breathtaking`) | `CARTOONX_BANNED_SLOP` |
| **G09** | **Camera Scale Rotation** | Never `>= 3` consecutive shots locked at identical camera scale | `CARTOONX_STATIC_FRAMING` |
| **G10** | **Per-Character Forward Wear** | Continuity state tracked **per `CHAR_XX` ID** (`clean → dusty → damp → wet → soaked → warm_dry`); clean intercuts never false-alarm, while `warm_dry → wet → clean` fails! | `CARTOONX_STATE_REGRESSION` |
| **G11** | **Prompt Hygiene & Vids Mode** | Finite monotonic `start_sec < end_sec`, unique `shot_id`, valid `vids_mode` (`create`/`animate`/`edit`), zero Devanagari leaked into visual English `prompt`, explicit `no background music`, `no narrator`, `no text` + `48kHz`/diegetic audio | `CARTOONX_PROMPT_HYGIENE` |
| **G12** | **Cinema Mix & Dynamics (`mix-check`)** | **Film:** `-17.5` to `-15.5 LUFS`, `LRA 10.0–18.0 LU`, `<= -1.0 dBTP`. **Short:** `-15.5` to `-13.5 LUFS`, `LRA 8.0–14.0 LU`, `<= -1.0 dBTP` | `CARTOONX_MIX_VIOLATION` |

---

## Automated 12-Check Self-Test (`python3 scripts/cartoonx.py self-test`)
1. Plugin files & valid JSON (`manifest.json` v2.0.0, templates)
2. `AGENT/AGENTS/CLAUDE/GEMINI.md` exact sync with `SKILL.md`
3. Zero hardcoded personal paths (`/Users/`, `C:\Users\`) or secret key patterns
4. `new` scaffold creates expected files & folders
5. `validate` passes cleanly (`0` errors, `0` warnings) on default template
6. `validate` accepts negated slop (`"zero whip-zooms"`, `"zero glossy plastic"`) + clean `CHAR_03` intercut
7. `validate` catches 15/15 injected faults (incl. invalid `vids_mode`, BOM JSON, extra TSV column, duplicate `shot_id`, reversed time, bad hex, split-grid, `hmm?` clash, per-char `G10` regression, Devanagari leak, missing `SILENT_WEIGHT >= 3s`, flat music)
8. `compile-prompts` generates 4-section Markdown + Google Vids JSON (`vids_tool_map`, `ingredients_slots`, `vids_mode`, `phase1..3`)
9. Real FFmpeg `mix-check` passes film (`-16.5 LUFS`) & fails clipping, silence, and missing file
10. Real FFmpeg `sheet` renders valid landscape (`16:9`) & portrait (`9:16`) grids and rejects audio-only files
11. Real FFmpeg `analyze-video` reverse-engineers multi-scene synthetic MP4 (`analysis_report.json`, `contact_sheet.jpg`, `REFERENCE_BREAKDOWN.md`) incl. cut detection, cadence, dominant hex, & RMS curve
12. Pure-stdlib `audit-consistency` passes matching frames and catches synthetic **4-panel split-grid seam** (`seam_suspect=True`, capped score `<= 52`)!
