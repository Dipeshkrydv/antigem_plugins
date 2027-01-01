# quality-control.md — 12-Gate CartoonX Quality Verification & Self-Test Matrix

Run `python3 scripts/cartoonx.py validate <project>` BEFORE generating videos, `compile-prompts <project>` to emit the 4-section blueprint + structured JSON, `mix-check <final.mp4>` to verify cinema dynamics, `sheet <final.mp4>` for side-by-side visual review, and `self-test` to verify the tool itself!

---

## Automated + Director Gates (`G01–G12`)

| Gate | Name | Pass Requirement | Failure Tag |
|---|---|---|---|
| **G01** | **Soul Thesis Lock** | `STORY_BIBLE.json` defines a clear 1-sentence emotional takeaway (`>= 12` chars) | `CARTOONX_MISSING_THESIS` |
| **G02** | **Character Bible Complete** | Unique `CHAR_XX` / `LOC_XX` IDs, positive numeric `height_ratio`, valid `#RRGGBB` `palette_hex`, `silhouette`, `material_lock`, `face_lock`, `voice_tag`, and relative `single_frame_ref` | `CARTOONX_INCOMPLETE_CAST` |
| **G03** | **Reference Anchors Attached** | `100%` of shots list valid `CHAR_XX` / `LOC_XX` refs (and `--require-files` confirms files exist on disk!) | `CARTOONX_MISSING_CHAR_REF` |
| **G04** | **No Split-Grid Turnarounds** | Prompts forbid 4-panel turnaround sheets / split-panel grids (explicit negations like `"no turnaround grid"` allowed!) | `CARTOONX_SPLIT_GRID_RISK` |
| **G05** | **Dual-Voice Clash Guard** | Zero shots ask Voice 1 to speak while a clear Voice 2 vocal (`hmm?`, `eh!`, `quack`, `giggle`, `sigh`, etc.) dominates; `>= 25%` of shots are `WORLD_SPEAKS` or `SILENT_WEIGHT` | `CARTOONX_AUDIO_CLASH` |
| **G06** | **Earned Silence Drop** | At least **1 `SILENT_WEIGHT` shot (`>= 3.0 s`)** exists before climax/payoff | `CARTOONX_NO_SILENCE_DROP` |
| **G07** | **Per-Act Music Coverage** | Distinct Google Vids music cues span multiple acts; cues match `STORY_BIBLE.json` `acts[].music_cue` | `CARTOONX_FLAT_MUSIC` |
| **G08** | **Zero Plastic / Slop Words** | Prompts ban un-negated `glossy plastic`, `shiny plastic`, `whip-zoom`, `glitch transition`, `tick-tock`, `airhorn`, `neon captions`, hype words (`masterpiece`, `stunning`, `epic`) | `CARTOONX_BANNED_SLOP` |
| **G09** | **Camera Scale Rotation** | Never `>= 3` consecutive shots locked at identical camera scale | `CARTOONX_STATIC_FRAMING` |
| **G10** | **Per-Character Forward Wear** | Continuity state tracked **per `CHAR_XX` ID** (`clean → dusty → damp → wet → soaked → warm_dry`); clean intercuts of uninvolved characters never false-alarm, while `warm_dry → wet → clean` regressions DO fail! | `CARTOONX_STATE_REGRESSION` |
| **G11** | **Prompt Hygiene & Timing** | Finite monotonic `start_sec < end_sec`, unique `shot_id`, required TSV columns, zero Devanagari leaked into visual English `prompt`, explicit `no background music`, `no narrator`, `no text` + `48kHz`/diegetic audio | `CARTOONX_PROMPT_HYGIENE` |
| **G12** | **Cinema Mix & Dynamics (`mix-check`)** | **Film:** `-17.5` to `-15.5 LUFS`, `LRA 10.0–18.0 LU`, `<= -1.0 dBTP`. **Short:** `-15.5` to `-13.5 LUFS`, `LRA 8.0–14.0 LU`, `<= -1.0 dBTP` | `CARTOONX_MIX_VIOLATION` |

---

## Automated 10-Check Self-Test (`python3 scripts/cartoonx.py self-test`)
1. Plugin files & valid JSON (`manifest.json`, templates)
2. `AGENT/AGENTS/CLAUDE/GEMINI.md` exact sync with `SKILL.md`
3. Zero hardcoded personal paths (`/Users/`, `C:\Users\`) or secret key patterns
4. `new` scaffold creates expected files & folders
5. `validate` passes cleanly (`0` errors, `0` warnings) on default template
6. `validate` accepts explicitly negated phrases (`"zero whip-zooms"`, `"zero glossy plastic"`) AND accepts clean intercut of `CHAR_03` after `CHAR_01` gets wet
7. `validate` catches EVERY injected fault (BOM JSON error, extra TSV column, duplicate `shot_id`, reversed timestamps, bad hex, split-grid slop, `hmm?` vocal clash, per-char `warm_dry -> wet -> clean` regression, missing `SILENT_WEIGHT >= 3s`, Devanagari leak in visual prompt, flat music cues)
8. `compile-prompts` generates valid 4-section `director_prompt_blueprint.md` + `google_vids_prompts.json`
9. Real FFmpeg `mix-check` passes film (`-16.5 LUFS`) & short (`-14.5 LUFS`), fails clipping & silence, fails missing file
10. Real FFmpeg `sheet` renders valid non-empty contact sheets for `16:9` AND `9:16` videos and rejects audio-only files cleanly
