# QUALITY CONTROL, VIRAL SCRIPT AUDIT, 5-LOCK CONSISTENCY & 18-GATE QA (v3.0.0)

Every CartoonX production (both **`image_only`** and **`image_plus_video`**, across ALL **14 universal genres** and **10 visual styles** on Android Phones, Windows, macOS, and Linux) must pass:
1. **Viral Hook & Retention Script Audit (`engine.py script-audit`)** — `score >= 74/100`, zero cliché openers, open-loop pivots, SFX story triggers, and `2.0s–3.0s` beat density!
2. **Lock-4 Consistency Proof Visual & Palette Audit (`engine.py verify-media`)** — `plans/consistency_contact_sheet.jpg` visually inspected via `read_file` across ALL backends (Flow Tier 1/2 AND Tier-3 Reference-Locked Fallback)!
3. **18-Gate Strict Automated QA (`engine.py qa --strict`)** — `19/19 PASS` including Beat-Mapped Cinema SFX discipline (`G12`), Character DNA Fingerprint continuity (`G08`/`G14`/`G18`), and 4-Section Director Blueprint (`G17`).
4. **Lock-5 Post-Render Broadcast & Visual Proof (`engine.py verify-output`)** — `ffprobe` A/V sync (`<= 0.40s`), `-14 LUFS`, `blackdetect`, and `output/qa_frames_strip.jpg` visually verified via `read_file`!
5. **Pre-Release 8-Check Regression Gate (`engine.py self-test`)** — `8/8 PASS` covering Android Mobile, Windows path escaping, `extension_google-vids-studio` (`vids_*` MCP) recovery, Viral Script Audit, Beat-Mapped Cinema SFX, and real FFmpeg renders!

---

## 1. The 19-Gate Automated QA Matrix (`engine.py qa --project <dir> --strict`)

| Gate # | Gate Name | Pass Criteria |
| :---: | :--- | :--- |
| **G01** | **Timestamped Cold Open** | Opens directly inside story/conflict (zero *"Hello friends"* / *"Aaj ki is video mein"* filler) |
| **G02** | **Multi-Duration Clause Pacing** | Every beat respects its target pacing window (`3s`/`4s`/`10s`/`15s` or custom `--scene-gap`), honoring natural real-VO sentence endings; `10s`/`15s` video beats carry `>=3` sub-beats |
| **G03** | **100% Zero Narration Loss** | Exact normalized spoken token sequence matches original script 100.0% |
| **G04** | **Shot Variety & Max 2 Portraits** | Never more than 2 consecutive portrait close-ups; rotates wides, mediums, inserts, OTS, tracking |
| **G05** | **Pipeline Cadence (`Image-Only` or `3:1` Hybrid)** | `image_only`: 100% still beats with zero duplicate adjacent V-Zoom profiles. `image_plus_video`: balanced mix with max 3 consecutive stills and zero duplicate adjacent V-Zoom profiles |
| **G06** | **Visual Style Lock & NO-Text Guard** | 100% of prompts carry `STRICTLY NO text` + active style marker or `@STYLE_REF_01` custom style lock |
| **G07** | **Lip-Sync & Living Motion** | Off-screen VO beats forbid lip movement; dialogue beats route to `hero_video` (or character-locked scenes in `image_only`) |
| **G08** | **Permanent Continuity IDs (`CHAR_XX` + `LOC_XX`)** | Every recurring character & location carries permanent IDs + single-frame master prompts |
| **G09** | **Clean White Typography** | Lower-third/title overlays stay crisp `#FFFFFF` without clutter |
| **G10** | **Manifest Integrity & Clip Polish v1** | All referenced SFX/BGM/Font assets exist in `assets_manifest.json` and Clip Polish v1 contract is valid |
| **G11** | **Anti-Dummy-Error Prompt Quality** | Zero hype adjectives, balanced char budgets (`200–2200` chars), camera & lighting clauses + safe fallbacks ready |
| **G12** | **Need-Based Motion Graphics & Beat-Mapped Cinema SFX** | Restrained overlays (`<=55%` mixed / `<=68%` image-only) + Beat-Mapped Cinema SFX (`--sfx-intensity cinema|dynamic|subtle`, 10 allowed cues, gain & adaptive cooldown compliant) |
| **G13** | **Zero Recycled Prompts & Unique Scene Direction** | Zero `"alternate angle #2"` filler and `<=10%` near-duplicate scene action overlap |
| **G14** | **Strict `@CHAR_XX`/`@LOC_XX` Lock & Keyframe Readiness** | `>=95%` `@reference` coverage and 100% of `hero_video` beats have `expected_keyframe` + `keyframe_prompt` |
| **G15** | **Style-Aware Medium Purity Lock** | **Stylized 3D styles (Pixar, Clay, Miniature, Anime 3D, Noir 3D)**: 100% guard against flat-2D, cheap glossy plastic sheen, and live-action drift. **Photorealistic / Reference-Photo styles**: 100% guard against flat 2D cartoon, cheap glossy plastic toy sheen, and split-panel collage drift |
| **G16** | **Master Style Anchor (`STYLE_REF_01`) Lock** | `STYLE_REF_01` defined and 100% of beats carry real reference anchors |
| **G17** | **Creative Prompting Agent & 4-Section Blueprint** | 4-section `plans/director_prompt_blueprint.md` present, 100% `vo_visual_bridge`, zero leaked Devanagari in visual prompts, density contrast + Signature Shot(s) |
| **G19** | **Millisecond VO-to-Asset Zero-Gap Sync** | `av_delta <= 0.08s`, Cartesia SSE / VTT / Whisper Banded DP / Acoustic Pause-Energy DP sync verified |
| **G18** | **Unified Color Palette & Zero Forgotten References** | 100% of prompts & keyframes lock `palette_id`, `@STYLE_REF_01`, and every visible `@CHAR_XX` / `@LOC_XX` |

---

## 2. Consistency Proof Audit (`engine.py verify-media`)

Runs automatically BEFORE rendering and produces:
1. **`plans/consistency_contact_sheet.jpg`**: Native-aspect grid (`9:16` portrait tiles for vertical Shorts/Reels, `16:9` widescreen tiles for landscape — zero cropped faces!) placing Row 1 (`STYLE_REF_01`, `CHAR_01..N`, `LOC_01..N`) directly above generated beats with green `OK 94%` or red `DRIFT 58%` badges.
2. **`plans/consistency_report.json`**: Quantitative Palette/Luminance Coherence Score (`0–100%`) + Split-Grid Collage Artifact Detector + exact `flagged_beats[]` list. Visually inspect the contact sheet (`read_file`) and surgically regenerate ONLY flagged beats (max 2 retries) before rendering.

---

## 3. Lock-5 Post-Render Verification (`python3 engine.py verify-output --project <dir>`)

Runs automatically as ONE command and saves `output/render_verification.json` + **`output/qa_frames_strip.jpg`**:
1. **Stream & Resolution Check (`ffprobe`)**: Valid H.264 (`yuv420p`) + AAC `48kHz` stereo matching exact target dimensions (`1080x1920` or `1920x1080`) @ `30 fps`.
2. **A/V Duration Sync**: Video and audio streams match within `<= 0.40s` (typically `<= 0.02s`).
3. **Broadcast Loudness (`ebur128`)**: Integrated `-14.0 LUFS` broadcast range (`-18.5` to `-11.0 LUFS`), True Peak clean.
4. **Zero Accidental Black Frames (`blackdetect`)**: Flags any unexpected black stalls `> 0.45s`.
5. **6-Frame Native-Aspect Visual Proof Strip (`output/qa_frames_strip.jpg`)**: Open with `read_file` to verify crisp bold Devanagari/English captions, zero bleed across scene cuts, Reels/Shorts safe zones, exact sunlit/custom palette, and clean CTA pill on BOTH Android Phone and Desktop!
