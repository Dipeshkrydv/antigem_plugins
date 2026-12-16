---
name: voice-sfx-studio
description: "Complete Studio Voice Editing & Precision SFX Editing Engine (v1.0). Combines raw recorded voice cleanup (de-click, adaptive de-noise, room de-reverb, de-ess, breath taming, word-level filler/stutter surgery), Cartesia Sonic 3.6 beat-cache & surgical single-beat retakes, acoustic-indexed peak-aligned SFX spotting over voiceovers & video cuts (476+ indexed SFX, 20 multi-layer recipes, soxr micro-pitching), dynamic voice-pocket spectral carving, smooth lookahead BGM ducking, pre-drop breath pockets, true 2-pass -14 LUFS mastering, full stem export, and Creator Audio DNA extraction/matching from any YouTube/Reel reference."
---

# voice-sfx-studio — Complete Voice Editing & Precision SFX Editing Engine

Use this skill whenever the user wants to **edit, clean, humanize, sound-design, mix, master, or reference-match voiceovers, raw mic recordings, talking-head videos, or SFX soundscapes**.

## Studio Audio Toolbelt

| Tool | Path | What It Does |
|---|---|---|
| **Voice Cleanup, Surgery & 2-Pass Masterer** | `skills/voice-polish-silence/scripts/voice-polish.py` (`studio.py voice-polish`) | `clean` (de-click, adaptive `afftdn` de-noise, soft room de-reverb, `deesser`, smooth `-10 dB` breath taming), `surgery` (Whisper word-level `um`/`uh` filler + stutter removal + remapped `words.json`), `trim`, `audit` (0–100 Expression Score), `master` (true 2-pass linear `-14 LUFS` + creator EQ match), `polish` |
| **Universal Expressive TTS Director** | `skills/humanized-voice/scripts/voice-director.py` (`studio.py voice-director`) | Plain-text / inline-tag / JSON-plan Sonic 3.6 director with per-beat RMS leveling, studio room-tone stitching, `--match-profile`, and `--align-words` |
| **Acoustic SFX Vault Indexer** | `skills/voice-sfx-studio/scripts/sfx-indexer.py` (`studio.py sfx-index`) | Indexes all files in `audio/sfx/` -> `audio/sfx/acoustic-index.json` (exact `onset_s`, `peak_from_onset_s`, active `rms_db`, brightness, stereo width, envelope shape, quality grade) |
| **Voice-Driven & Cut-Driven SFX Spotter + Mixer** | `skills/voice-sfx-studio/scripts/sfx-spotter.py` (`studio.py sfx-spot`) | Spots 20 multi-layer SFX recipes onto spoken semantics (numbers, twists, steps, warnings, pointers, pauses), beat timelines, and MP4 scene cuts; aligns risers by exact peak timestamp; carves dynamic `1.2–3.8 kHz` vocal pocket in BGM + SFX; smooth lookahead sidechain ducking; pre-drop breath pockets; exports stems, editable `sfx-cue-sheet.json`, true 2-pass `-14 LUFS` master, remuxed MP4, and dark-studio HTML Mix Inspector |
| **Creator Reference Audio DNA Matcher** | `skills/voice-sfx-studio/scripts/ref-audio-matcher.py` (`studio.py ref-audio`) | `extract` any YouTube/Reel URL or local file -> `audio/profiles/<creator>.json` (8-band LTAS vocal EQ match filter, pitch, WPM, pause tiers, SFX density, BGM ducking, LUFS); `compare` scores your audio 0–100% against the creator! |

---

## Quick Production Workflows

### 1. Clean & Surgically Edit a Raw Recorded Voiceover (Mic / Phone / Talking-Head)
```bash
python3 skills/voice-polish-silence/scripts/voice-polish.py \
  polish raw-mic.wav --out audio/dialogue-master.wav \
  --clean --mic phone-bedroom --cut-fillers --pace youtube --preset sm7b-podcast
```
Mic presets: `phone-bedroom`, `usb-mic`, `studio-condenser`, `ai-tts`.
Master presets: `hookrex-mentor`, `sm7b-podcast`, `narrator`, `punchy-reel`, `warm-doc`, `cinematic-trailer`, `clear-tutorial`, `bedroom-rescue`, `raw-clean`.

### 2. Generate & Surgically Polish an AI / Cartesia Voiceover (Zero Robotic Splice Seams)
```bash
# Expressive beat-by-beat Cartesia Sonic 3.6 synthesis + RMS leveling + organic stitching + word alignment:
python3 skills/humanized-voice/scripts/voice-director.py \
  --script-file script.txt --out audio/vo.wav --voice anuj --lang hi-IN --pace youtube --align-words
```

### 3. Auto-Spot Layered SFX + Spectrally-Carved Ducked BGM on Any Voiceover or Video
```bash
python3 skills/voice-sfx-studio/scripts/sfx-spotter.py \
  audio/vo.wav --out-dir audio/mix \
  --style hookrex-explainer --density balanced --music social_network --html-report
```
- **Editable Cue Sheet Loop (Pro Editor Workflow):**
  1. Run with `--plan-only` -> creates `audio/mix/sfx-cue-sheet.json`
  2. Tweak any cue timestamp, recipe (`twist_reveal`, `stat_counter`, `list_step`, `paper_flip`, `camera_snap`, `warning_thud`, `chapter_whoosh`, `punchline_weight`, `dry_irony_pop`, `hero_drop`, `whip_pan`, `ui_click`, `sparkle_lift`), `pan`, `pitch_scale`, or `gain_offset_db`
  3. Re-render stems + master in ~1s: `--cue-sheet audio/mix/sfx-cue-sheet.json --music social_network --html-report`
- **Direct Video Remux:** Pass an `.mp4` as input + `--mux-video final_sfx.mp4` to detect BOTH spoken cues AND visual scene cuts and remux broadcast audio directly onto the video!

### 4. Clone Any Creator's Voice Tone & SFX/Mix Feel From a YouTube/Reel Reference
```bash
# Step 1: Extract Creator Audio DNA profile
python3 skills/voice-sfx-studio/scripts/ref-audio-matcher.py \
  extract "https://www.youtube.com/watch?v=VIDEO_ID" --name creator-name

# Step 2: Apply matched EQ + SFX density + BGM ducking + LUFS automatically!
python3 skills/voice-polish-silence/scripts/voice-polish.py \
  master raw-vo.wav --out vo-matched.wav --preset sm7b-podcast --match-profile audio/profiles/creator-name.json

python3 skills/voice-sfx-studio/scripts/sfx-spotter.py \
  vo-matched.wav --out-dir audio/mix --profile audio/profiles/creator-name.json --music tech --html-report

# Step 3: Score your final mix side-by-side against the reference creator (0-100%)
python3 skills/voice-sfx-studio/scripts/ref-audio-matcher.py \
  compare audio/mix/mix-master.wav --profile audio/profiles/creator-name.json
```

### 5. Re-Index Whenever You Add New SFX to `audio/sfx/`
```bash
python3 skills/voice-sfx-studio/scripts/sfx-indexer.py
```
