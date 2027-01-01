# GOOGLE VIDS NATIVE 3D PIPELINE (`vids_*` MCP TOOLS ONLY — ZERO GOOGLE FLOW!)

> **Absolute Backend Law**: CartoonX `v3.0.0` runs **100% natively on Google Vids (`extension_google-vids-studio`, `vids_*` MCP tools ONLY)**. NEVER call `flow_*`, `deepx_*`, or manual `browser_mcp` click loops, and NEVER ask the user to manually paste prompts or click Generate.

---

## 1. Pre-Flight Handshake (Run Once Per Session)
1. `vids_instant_handshake {}` — confirm the live Google Vids extension bridge.
2. `vids_get_quota {}` — check remaining Veo/image/Lyria generation quota.
3. `vids_get_options {}` — inspect active aspect ratios, modes, and audio options.
4. `vids_open_or_create { "title": "<project_id>" }` — open a clean Google Vids project canvas.

---

## 2. The 3-Slot Ingredients Lock & Supporting-Cast Law
Google Vids accepts **3 clean Ingredient slots** per scene generation. Pack them strictly in order via `vids_upload_anything` + `vids_lock_reference` (`@handle`):

| Slot | Role | Example |
| :--- | :--- | :--- |
| **Slot 1** | Lead Hero (`CHAR_01`) or Primary Animal/Prop | `@CHAR_01` (locked single-frame 3/4 3D portrait) |
| **Slot 2** | Supporting Character (`CHAR_02`), Animal, or Hero Prop (`PROP_01`) | `@CHAR_02` (teacher, parent, rival) OR `@PROP_01` (snail, diary, plate) |
| **Slot 3** | Empty Establishing Location Plate (`LOC_01`) | `@LOC_01` (sunlit classroom, cliff stairs, beach) |

### Lessons Directly Proven From *Miniature Whale Rescue* (`references/whale-rescue-audit.md`)
1. **Lock EVERY recurring secondary human AND animal!** Leaving a teacher or snail unlocked caused drift across shots (`S01 → S02 → S05 → S09 → S13` blonde/no-glasses → grey-curly/glasses; snail spotted brown-cream → solid orange ribbed clay). Lock them in `CAST.json` + Slot 2!
2. **Single-Frame 3/4 Portraits ONLY:** Never generate 4-panel turnaround split grids (they leak collage borders into video frames). Run `engine.py verify-media` (automatic seam detector flags any split grid!).
3. **Full Verbatim Garment DNA on Action Shots:** Wide/action pushes (like `S13`) soften stripes/details if abbreviated — paste the full `character_dna_fingerprint` verbatim into every shot prompt!
4. **Never Cram Unrelated Human Refs onto Pure World Shots:** Use Dual-Lane Wave-2 (`lane_a_hero` vs `lane_b_world_macro`) so whales, snails, skies, and macro inserts stay pure!

---

## 3. Dual-Lane 2-Wave Production Sequence (`engine.py vids-plan`)

```bash
python3 engine.py vids-plan --project "<project_dir>" --generation-mode dual_lane --agent-batch-size 12
```

1. **Pass 1A (`STYLE_REF_01`)**: Generate ONE 3D material/lighting anchor seeded with exact hex swatches from `engine.py palette-extract` (when user references exist). Lock via `vids_lock_reference` (`@STYLE_REF_01`).
2. **Pass 1B (`CHAR_01..N` + `LOC_01..N`)**: Generate ONE single-frame 3/4 3D portrait per character (including animals & recurring supporting cast!) + empty establishing plates (`NO people`). Inspect EVERY master via `read_file` before scenes!
3. **Wave 1 Pilot (3–4 shots)**: Generate representative hook, hero, secondary-cast, and climax shots. Inspect via `read_file` -> promote the cleanest shot as **`ANCHOR_SCENE_01`**.
4. **Wave 2 Dual-Lane (`create` / `animate` / `edit`)**:
   - **`lane_a_hero`**: Shots containing `CHAR_01` (keeps hero identity + exact wardrobe locked).
   - **`lane_b_world_macro`**: Pure environment, animal, prop, and macro shots (ZERO unrelated human refs).
   - **`vids_mode = create`**: Fresh shot composition from 3-Slot Ingredients.
   - **`vids_mode = animate`**: Start-frame locked 24 fps Veo animation with embedded `48 kHz` foley & non-verbal character vocalizations (`vids_generate` / `vids_avatar_to_video` / `vids_frame_chain_plan`).
   - **`vids_mode = edit`**: Cumulative state deltas (cheek dust smudge, tears, wet sleeves, mud, chalkboard typo fix like `S03` `"Save Swhale"` → `"Save the whale"`) preserving exact existing geometry!
5. **Pass 4 (`vids_music_master` — Per-Act Lyria Music Stems)**: Never stretch one flat external MP3 across the whole film! Generate 4–5 distinct instrumental act stems (Hook Pulse → Escalation → **`-32..-38 dB` Silence Drop Drone** → Hero Payoff Swell → Tender Echo Tail).
6. **Pass 5 (`THUMB_01..04`)**: Generate 4 clean `16:9` high-CTR 3D hero thumbnails (`NO baked-in text`), then composite crisp `Montserrat-Bold` / `Khand-Bold` titles in post.
7. **Post-Export Take Manifest, `48 kHz` Native Audio & Watermark Cleanup**:
   - Record every winning take via `vids_take_manifest` (`S03_v2.mp4` style re-roll tracking).
   - Preserve embedded `48 kHz` stereo foley & character sighs/gasps/laughs (`vids_voice_cutter` + `build_whale_film.py` conform rules).
   - Remove the corner Gemini/Google Vids watermark cleanly before final FFmpeg render.
   - Run `python3 engine.py finalize --project "<project_dir>"` -> Lock-4 contact sheet + 19-Gate QA + `-14 LUFS` render + Lock-5 `output/qa_frames_strip.jpg`.

---

## 4. Error Recovery & Zero-Stall Discipline
- **Login Required (`401` / expired session)**: Tell the user once to sign in inside the Google Vids tab, wait, and resume.
- **Quota / Rate Limit (`429`)**: Exponential backoff `30s -> 60s -> 120s`, then resume only unfinished lane items (`vids_take_manifest` prevents duplicate re-rolls!).
- **Policy / Safety Filter**: Swap named real-person labels for neutral physical `safe_physical_descriptor` and retry once.
- **Diegetic Text Typo (e.g., `"Save Swhale"`)**: Inspect every on-screen prop/chalkboard word; re-roll cleanly with `vids_mode = edit` until exact spelling passes!
