# AUDIO_THREE_MODE_TURN_TAKING.md — Official 3-Mode Storytelling & Zero-Collision Audio System

> **Direct Fix for the *Save the Whale* Overlap Bug:**
> Earlier, while the narrator (Voice 1) was explaining the classroom scene, the teacher character also talked underneath — causing competing voices. **Never again!** Every CartoonX film selects **EXACTLY ONE** of the 3 modes below during intake and passes automated `validate-turns` (`0%` narrator-vs-character collision!).

---

## Mode Matrix: Pick 1 Per Film

| Mode ID | Spoken Narrator (Your VO) | Character Speaking (Google Vids `48 kHz`) | Environment Foley & Ambience | Real Film Benchmark |
| :--- | :---: | :---: | :---: | :--- |
| **`hybrid`** *(Mode 1 — With My VO + Character Turns)* | **YES** (only during `NARRATOR` turns) | **YES** (only during `CHARACTER` turns — **ZERO overlap!**) | **YES (100% continuous)** | *Save the Whale* (fixed with strict turn-taking!) |
| **`ambient`** *(Mode 2 — Pure Visual + Environment + Micro-Sounds)* | **NO (`0%`)** | **Non-verbal ONLY** (sigh, gasp, giggle, grunt, whimper) | **YES (STAR of the film!)** | *Big Buck Bunny* (`f7NwyBnIRTE`), *Quack* (`JB3gUW9mS-c`), *One Brave Trunk* (`QhOEUWK3QQE`), *Grizzy* (`tF4Sx8o-Uhc`) |
| **`dialogue`** *(Mode 3 — Full Character-Spoken Story)* | **NO (`0%`)** | **YES — Characters carry 100% of dialogue & lip-sync inside Google Vids!** | **YES (100% continuous)** | *Le Mal-Aimé 2 / Unloved 2* (`Mm8IyhCiK8A` / `sQYTjgabQbo`) |

---

## 1. Mode 1 (`hybrid`) — Golden Turn-Taking Law (STRICT MUTUAL EXCLUSION)

Every single timeline beat declares **`turn_owner`**:
1. **`turn_owner = "NARRATOR"`**
   - **Your VO (Voice 1):** Active, clear, story-forward.
   - **Character Mouths:** **STRICTLY CLOSED** (listening, blinking, reacting, walking, nodding — **NO talking, NO lip-flap!**).
   - **Google Vids Audio Prompt Clause:** `"NO speech or dialogue from characters; lips stay gently closed; ONLY quiet natural environment foley & ambience."`
   - **Score:** Sidechain-ducked `-24 dB` under VO.
2. **`turn_owner = "CHARACTER"`**
   - **Your VO (Voice 1):** **100% SILENT** — minimum **`0.25 s` clean breath gap** before AND after the character speaks!
   - **Character (Voice 2 — Google Vids native `48 kHz`):** Speaks the exact scripted line with natural lip-sync, eye contact & distinct `CAST.json` voice profile!
   - **Google Vids Audio Prompt Clause:** `"Character speaks clearly in natural voice with accurate lip-sync and matching room acoustics; zero off-screen narrator."`
   - **Score:** Soft `-26 dB` bed so character words read crisp and intimate.
3. **`turn_owner = "AMBIENCE_SILENCE"`**
   - **Both Narrator & Characters:** Silent!
   - **Audio:** Pure **`-32..-41 dB` environment breath** (wind, water drip, rain, soft exhale, distant birds) so emotional pauses hit the heart!

### Exact Zero-Collision Check
- **HARD FAIL** if any `NARRATOR` segment overlaps any `CHARACTER` speech segment (`overlap_sec > 0.0`)!
- **WARNING** if the handoff gap between `NARRATOR` and `CHARACTER` is `< 0.25 s` (feels rushed/stepped-on)!
- **HARD FAIL** if a `CHARACTER` segment appears in `ambient` mode (non-verbal only!) or a `NARRATOR` segment appears in `ambient` / `dialogue` mode!

---

## 2. Mode 2 (`ambient`) — Pure Visual, Environment & Character Micro-Sound
- Use when the story should feel **universal across every language on Earth** (*Big Buck Bunny*, *Quack*, *One Brave Trunk*, *Grizzy*).
- Every Veo prompt locks:
  - **Environment Layer (`48 kHz` rich bed):** birds, breeze through leaves, water trickle, grass crunch, mud squelch, wood creak, fireplace crackle.
  - **Character Micro-Sound Layer:** tiny gasps, curious *"hm?"*, angry squeak, effort grunt, warm sigh, munching/chewing crunch — **zero sentences, zero narrator!**
  - **Music Layer:** Per-act Google Vids Lyria stems (`vids_music_master`) with **`LRA 14–18 LU`** dynamic swing!

---

## 3. Mode 3 (`dialogue`) — Full Character-Driven Story (100% Inside Google Vids)
- Use when characters talk directly to each other through the entire film (*Le Mal-Aimé 2 / Unloved 2*).
- **Voice Consistency Rule:** Every character in `CAST.json` defines a fixed `voice_profile` (age, pitch register, warmth, accent, cadence — e.g. `"warm deep gentle baritone, slight gravelly rasp"` vs `"bright playful curious child voice"`) repeated verbatim on EVERY `CHARACTER` shot!
- **Two-Character Turn Isolation:** Shot-reverse-shot (`S41 → S45`) gives **one speaking character per shot** so Google Vids never mixes two voices on the same face!
- **Environment Never Muted:** Keep room tone, snow wind, cooking chop, plate clink, and door creak alive underneath every spoken line!
- **Optional Subtitles:** Thin refined white text inside the bottom `2.39:1` letterbox matte ONLY (`letterbox_dialogue`), never bouncy TikTok captions blocking faces!

---

## 4. Exact CLI Usage (`skills/cartoonx/engine.py`)
```bash
# Build 3-4 page Director Bibles locked to the exact audio mode:
python3 skills/cartoonx/engine.py deep-scene-pack \
  --project "<project_dir>" \
  --title "Save the Whale" \
  --char-names "CHAR_01=Dipesh,CHAR_02=Teacher" \
  --audio-mode hybrid    # or: ambient | dialogue

# Validate ZERO narrator-vs-character voice collisions in a turn manifest:
python3 skills/cartoonx/engine.py validate-turns --manifest "<project_dir>/plans/audio_turns.json" --mode hybrid
```
