# GOOGLE_VIDS_ENGINE.md — 100% Google Vids Native Pipeline (Flow → Vids Twist)

> **CartoonX runs ONLY on Google Vids (`vids_*` MCP tools) — NEVER Google Flow, NEVER `browser_mcp` click loops.**
> This document translates every battle-tested consistency, batching, reference-lock, and QC idea from `2d-video-editing-studio`, `deepdoc`, and `deepx-google-flow` cleanly onto **Google Vids' native Gemini Omni / Veo / Lyria stack**.

---

## 1. The Architectural Twist: Google Flow vs. Google Vids

| Production Mechanism | Legacy Google Flow Approach | **CartoonX Google Vids Native Twist** |
|---|---|---|
| **Session & Handshake** | `deepx_check_login` + `flow_create_project` | **`vids_instant_handshake`** (`<5ms` cached status, quota, tab lock) + **`vids_open_or_create`** |
| **Prompt Injection** | Flow composer / Agent chat | **`vids_fast_paste_prompt`** (`<8ms` verified injection across `ai_video`, `ai_image`, `music`, `voiceover`, `avatar`) |
| **Reference Registry** | `flow_rename_media` + `plans/flow_references.json` | **`vids_lock_reference`** (persistent `@hero`, `@char_01`, `@char_02`, `@loc_01` `@handle` registry + `0ms` pre-warm!) |
| **Uploading Masters & Voice 1** | `flow_upload_media` | **`vids_upload_anything`** (`assets`, `ingredients`, `animate_image`, `edit_video`, `canvas_drop`) |
| **Character Anchor Slot** | Unlimited refs + `#FF00FF` chroma cutouts | **Exact 3-Slot Google Vids Ingredients Lock (`CHR-02`):** Slot 1 = `CHAR_01`, Slot 2 = `CHAR_02` / `PROP_01`, Slot 3 = `LOC_01` — **NEVER reorder slots within a scene!** |
| **Cumulative Dirt / Wetness** | Re-generate entire scene from scratch | **Google Vids `edit` Mode (`CHR-06`)!** Keep character, camera & background 100% locked; apply ONLY the physical state delta (*dusty cheek, damp fur, rain droplets*)! |
| **Continuous Action Shots** | Start-frame keyframe (`Omni Flash 1.2`) | **Google Vids `animate` Mode** (`last-frame -> animate` for unbroken continuation ONLY; anchor back to master refs on every scene cut to prevent drift!) |
| **Recurring Host / Mascot** | Turnaround grid (forbidden!) | **Single-Frame Portrait** OR **`vids_avatar_to_video`** (captures clean uncropped `CHAR_AVATAR_*.png` anchor) |
| **Voice 1 (Your Storyteller)** | Cartesia / Edge TTS external track | **Your voice uploaded via `vids_upload_anything`** (or `vids_voice_cutter` for breath-safe split + `-14/-16.5 LUFS` mastering) |
| **Voice 2 (Living World + Character)** | External SFX library stitched manually | **Google Vids Native `48 kHz` Stereo Clip Audio!** NEVER strip `-an`! Water, ambience, foley & non-verbal character vocalizations come alive inside every generated clip! |
| **Layer 3 (Per-Act Score)** | External BGM file loop | **`vids_music_master` / `vids_generate_music`** (Google Vids native Lyria stems per act with `1.2–3.8 kHz` vocal-pocket EQ ducking!) |
| **Batching & Take History** | Agent `<= 24` parts / `deepx_job_status` | **`vids_generate`** (bulk prompts / shot list w/ `@handle` auto-resolution) + **`vids_take_manifest`** (save every take; replace ONLY drifted shots!) |
| **Watermark-Free Assembly** | Manual crop/clean | Optional clean local post-pass (`audio_preserved: true`, `48000 Hz`) + **`vids_export`** |

---

## 2. Exact 3-Mode Google Vids Generation Contract (`vids_mode`)

Every shot in `SHOT_LIST.tsv` declares one Google Vids generation mode:

1. **`create` (Default — New Scene / New Angle):**
   - Uses **3-Slot Ingredients Lock**: Slot 1 `CHAR_01`, Slot 2 `CHAR_02`/`PROP_01`, Slot 3 `LOC_01`.
   - Always anchor back to the **original Phase-1 single-frame masters** (NOT beat N-1 → N-2 → N-3 chains, which accumulate drift!).
2. **`animate` (Unbroken Motion Continuation):**
   - Extract the crisp final frame of Shot `N-1` and feed it into Google Vids `animate` mode.
   - Describe **ONLY the motion & emotional delta** (`0s -> mid -> end`), explicitly locking face geometry, eye spacing, cap texture, height ratio, and lighting.
   - Use strictly for **continuous beats** (e.g., hand reaching → palm-to-wrist grip; stunned hug eyes-open → closing eyes!).
3. **`edit` (Cumulative Physical State Delta — `CHR-06`):**
   - Takes an approved frame/clip and applies **ONLY one physical change** (`dusty cheek`, `rain-soaked down fur`, `warm golden exit light shift`, `glowing crack`).
   - Preserves character identity, blocking, and camera framing 100% unchanged!

---

## 3. Zero-Drift 2-Wave Execution Order in Google Vids

1. **Handshake:** Call `vids_instant_handshake` → verify connected tab, quota, and project ready (`vids_open_or_create`).
2. **Phase 1 — Lock Single-Frame Masters (`<= 1` frame per entity):**
   - Upload or generate `STYLE_REF_01`, `CHAR_01..CHAR_03` (**single clean 3/4 full-torso portrait, BOTH shoulders uncropped, zero 4-panel split grids!**), and empty `LOC_01..LOC_04`.
   - Register each handle via **`vids_lock_reference`**.
   - Run **`cartoonx.py audit-consistency`** (split-panel seam check + visual inspection) BEFORE generating video clips!
3. **Wave 1 — Pilot (3–4 Key Shots):**
   - Generate 1 wide establishing shot, 1 two-shot, and 1 emotional macro via **`vids_generate`** / **`vids_fast_paste_prompt`**.
   - Inspect frames side-by-side against `CHAR_XX` masters! Promote the sharpest consistent frame as **`@anchor_scene_01`**.
4. **Wave 2 — Full Film Production:**
   - Generate remaining clips shot-by-shot (or batched via `vids_generate`), keeping **`48 kHz` native audio ON** and `strictly no background music` inside clip prompts.
   - Log every take in **`vids_take_manifest`**. Never re-generate approved shots — surgically re-roll ONLY drifted shots!
5. **Layer 3 — Per-Act Google Vids Lyria Music Stems:**
   - Generate **one distinct stem per act** via **`vids_music_master`** / **`vids_generate_music`** (Dawn Harp → Playful Woodwinds → Journey Strings → Fragile Solo Piano → Rescue Swell → Golden Flute Farewell → Epilogue Reprise).
6. **Voice 1 Assembly & Final QC:**
   - Upload your narrator track (`vids_upload_anything`), carve `1.5–4.5 s` pauses cleanly at `WORLD_SPEAKS` / `SILENT_WEIGHT` shots, duck music `-8 to -12 dB` under Voice 1, export via **`vids_export`**, then run:
     ```bash
     python3 scripts/cartoonx.py audit-consistency projects/<name> --frames-dir projects/<name>/qa_frames
     python3 scripts/cartoonx.py sheet output/final.mp4 -o output/qa_sheet.jpg --count 12 --cols 4
     python3 scripts/cartoonx.py mix-check output/final.mp4 --mode film
     ```

---

## 4. Hard Rules (Zero Exceptions)
- **Exclusive Vids Lock:** Never fall back to `browser_mcp` manual screenshot/click loops or Google Flow (`flow_*`) tools.
- **No Uncanny Lip-Flap:** Keep mouths restrained/shut during `STORYTELLER_LEAD` beats; reserve vocal sounds (*"hmm?"*, *"eh!"*, *"peep!"*, *"quack!"*, laughs, sighs) for `WORLD_SPEAKS` pauses!
- **Never Strip `-an`:** Native `48 kHz` stereo water/foley/character audio IS Voice 2 — stripping it ruins the soul of CartoonX.
- **100% Zero Secrets:** Never commit API keys, tokens, cookies, or personal local paths inside project files or skills.
