# QUALITY CONTROL & AUTOMATED QA GATES

Every Video Project Autopilot production must pass **10 Story/Visual QA Gates** AND **8 Automated Technical/Render QA Checks** enforced programmatically by `scripts/qa_validator.py`. If ANY critical gate fails in `--strict` mode, `qa_validator.py` exits non-zero and blocks rendering until fixed.

---

## 1. The 10-Point Video Project Documentary Quality Gates

| Gate # | Gate Name | Pass Criteria | Automated Check in `qa_validator.py` |
| :---: | :--- | :--- | :--- |
| **G01** | **Timestamped Cold Open** | First beat opens with Date/Time/Location/Crisis + curiosity hook (zero *"Hello friends"* filler) | Checks Act 0 opening text against banned filler patterns & verifies intro sting presence |
| **G02** | **Multi-Duration Beat Density** | Every beat stays within its mode's target window (`3s`/`4s`/`10s`/`15s` ±25%); `10s`/`15s` beats include `>=3` internal sub-beats | Validates `duration_sec` bounds & `sub_beats` array on all beats |
| **G03** | **Zero Narration Loss** | `100.0%` of original script words appear sequentially across beats with zero omitted or reordered words | Exact normalized token sequence equality (`ledger_tokens == script_tokens`) |
| **G04** | **Shot Variety & Anti-Portrait Cap** | Never more than **2 consecutive character portraits**; rotates wide, aerial, medium, close-up, OTS, insert, map, crowd | Scans consecutive `shot_type` run lengths; fails if portrait streak > 2 |
| **G05** | **Hybrid Video + Smooth V-Zoom Balance** | For `>=12 min` documentaries: `hero_video` share between `35%` and `75%`; max `3` consecutive `vzoom_image` beats; zero consecutive identical V-Zoom profiles | Validates `media_role` ratio, max consecutive image run, and adjacent `motion_profile` diversity |
| **G06** | **2D/2.5D Layered Style Lock** | Every visual prompt carries the semi-realistic 2D/2.5D style anchor & negative guards (`NO baked-in text`, `NOT flat vector`, `NOT plastic 3D`) | Scans prompt payloads for mandatory style/negative guards |
| **G07** | **Lip-Sync & Living Motion Discipline** | Off-screen VO beats explicitly forbid lip movement (`lip_sync: false`); on-screen dialogue beats enable `lip_sync: true` and route to `hero_video` | Verifies every `lip_sync: true` beat uses `media_role == "hero_video"` and every `lip_sync: false` beat has motion cue |
| **G08** | **Continuity IDs Locked** | Recurring characters carry permanent `CHAR_XX` tags and locations carry `LOC_XX` tags | Validates non-empty `location_id` and character reference formatting (`CHAR_\d+`) |
| **G09** | **Clean White Typography Discipline** | Only `intro_center` (Act 0 only), `bottom_left` (date/location jumps only), or `none` (default on >=80% of beats); zero neon/multi-color styles | Checks overlay enum, confirms `intro_center` only in Act 0, and verifies `none` ratio >= 75% |
| **G10** | **Audio Ducking, Assets & Circular Close** | All referenced SFX, BGM, and Font files exist in `assets_manifest.json`; BGM ducking configured (`-24 dB` under VO, `-12 dB` pause, `-14 LUFS` master); Act 6 closes cleanly | Verifies every asset path against `assets_manifest.json`, checks audio standards, and verifies Act 6 completion |

---

## 2. Post-Render Verification Checks (After FFmpeg / Clip Polish Render)

When `--video output/final_master.mp4` is passed to `qa_validator.py`:
1. **Container & Stream Health (`ffprobe`)**: Confirms valid H.264 (`yuv420p`) video stream + AAC stereo audio stream, zero corrupted frames.
2. **Exact Resolution & FPS**: Matches requested preset (`1920x1080` @ `24 fps` for `1080p`, etc.) and aspect ratio (`16:9` or `9:16`).
3. **A/V Duration Sync**: Verifies total rendered video duration matches planned timeline duration within `±0.50 seconds`.
4. **Broadcast Loudness Check**: Confirms `loudnorm` target (`-14.0 LUFS ± 1.5 LU`, true peak `<= -1.0 dBTP`).
5. **Zero Black-Frame Stalls**: Confirms no unintentional black-frame freeze exceeding `1.2s` outside Act dip-to-black transitions.

---

## 3. CLI Usage

```bash
# Pre-render strict validation (blocks bad timelines before burning render CPU)
python3 skills/deepdoc/scripts/qa_validator.py \
  --ledger project/beat_ledger.json \
  --timeline project/timeline_plan.json \
  --manifest skills/deepdoc/assets_manifest.json \
  --strict \
  --report project/output/qa_report.json

# Post-render validation including ffprobe audit
python3 skills/deepdoc/scripts/qa_validator.py \
  --ledger project/beat_ledger.json \
  --timeline project/timeline_plan.json \
  --manifest skills/deepdoc/assets_manifest.json \
  --video project/output/final_master.mp4 \
  --strict
```
