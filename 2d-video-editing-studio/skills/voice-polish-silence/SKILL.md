---
name: voice-polish-silence
description: "Smart breath-aware silence & dead-air remover, anti-boring/monotone voice auditor, and studio broadcast vocal masterer (-14 LUFS). Use whenever a voiceover, TTS track, podcast, or talking-head recording has awkward silences, dead air, sounds flat/boring/robotic, or needs crisp studio vocal mastering."
---

# voice-polish-silence — Smart Silence Remover & Anti-Boring Voice Quality Gate

Use this skill whenever:
- A generated TTS voiceover or recorded voiceover has **dead air, awkward pauses, or sluggish pacing** and needs clean silence removal without clipping words or sounding choppy.
- A voice track **feels boring, flat, monotone, or robotic** and needs acoustic diagnosis + concrete re-direction fixes.
- Any voice file needs **broadcast-ready vocal mastering** (`-14 LUFS`, warm de-mud EQ, presence polish, zero clipping).

Script path: `skills/voice-polish-silence/scripts/voice-polish.py` (or `python3 studio.py voice-polish ...`)

## 1. Smart Breath-Aware Silence Removal (`trim`)

Never blindly strip all silence to 0ms — that turns human speech into an unnatural machine-gun chop. `voice-polish.py` uses **adaptive Librosa RMS threshold calibration** (auto-scaled to the speaker's loudness), preserves natural word tails & breath leads, keeps slightly longer beats for dramatic/paragraph pauses, and stitches every cut with a smooth `10–16ms` triangular crossfade (scaling cleanly from 10s Reels to 60+ min long-form via hierarchical FFmpeg batching).

| Preset (`--pace`) | Best For | Compresses silences `>=` | Target Normal Pause | Target Dramatic Pause |
|---|---|---|---|---|
| `tight` | Ultra-fast viral hooks / ad reads | `0.18s` | `0.09s` | `0.17s` |
| `reel` | YouTube Shorts / Instagram Reels / TikTok | `0.24s` | `0.13s` | `0.22s` |
| `youtube` *(default)* | YouTube explainers, tech videos, tutorials | `0.36s` | `0.20s` | `0.34s` |
| `podcast` | Conversational long-form & interviews | `0.45s` | `0.25s` | `0.40s` |
| `documentary` | Cinematic storytelling with deliberate breaths | `0.58s` | `0.34s` | `0.50s` |

```bash
# Fast Reel silence tightening (Librosa adaptive crossfade engine)
python3 skills/voice-polish-silence/scripts/voice-polish.py \
  trim input.wav --out clean.wav --pace reel --report silence-report.json

# NeuralFalcon PyDub split_on_silence engine (snappy 100ms min silence, -45 dBFS + dBFS-16 auto fallback, keep 0.05s)
python3 skills/voice-polish-silence/scripts/voice-polish.py \
  trim input.wav --out clean.wav --engine pydub --keep-silence 0.05

# All-in-one Silence Remover + Anti-Robot Broadcast Enhancer (PyDub / Librosa / Zero-Dep NumPy + 2-pass human-warm master):
python3 studio.py remove-silence input.wav --out clean.wav --keep-silence 0.05 --enhance --preset human-warm

# Standalone PyDub silence remover directly:
python3 skills/voice-polish-silence/scripts/remove-silence-pydub.py \
  input.wav --out clean.wav --keep-silence 0.05

# Custom thresholds
python3 skills/voice-polish-silence/scripts/voice-polish.py \
  trim input.wav --out clean.wav --min-silence 0.28 --target-pause 0.14
```

## 2. Anti-Boring / Monotone Voice Auditor (`audit`)

Measures 5 real acoustic expressiveness dimensions via Librosa:
1. **Pitch Inflection (`pitch_std_semitones`, `pitch_range_semitones`)**: Flags monotone pitch (< `1.65` semitones).
2. **Vocal Energy Dynamics (`energy_std_db`, `phrase_contrast_db`)**: Flags flat uniform volume (< `3.6 dB`).
3. **Cadence / Speaking Rhythm Variety (`cadence_cv`)**: Flags steady metronome pacing (< `0.14`).
4. **Dead-Air Tightness (`dead_air_pct`, `max_mid_silence_sec`)**: Flags sluggish gaps (>= `0.70s` or > `20%` dead air).
5. **Monotone Streak Windows (`monotone_windows`)**: Pinpoints exact `[start..end]` timestamps where viewers tune out.

Outputs a **Human Expression Score (0–100)**:
- `72–100` -> `HUMAN_EXPRESSIVE` (ready for edit!)
- `58–71` -> `GOOD_NATURAL` (solid; optional energy boost on hook)
- `45–57` -> `MODERATE_FLAT` (trim dead air + add emotion/speed contrast via `humanized-voice`)
- `< 45` -> `BORING_MONOTONE` (MUST re-direct & re-generate flat beats with `humanized-voice`!)

```bash
python3 skills/voice-polish-silence/scripts/voice-polish.py \
  audit voiceover.wav --json-out voice-audit.json
```

### What To Do When `audit` Flags a Boring Voice
1. If `EXCESSIVE_DEAD_AIR` -> run `voice-polish.py trim --pace reel` (or `youtube`).
2. If `LOW_PITCH_VARIETY`, `FLAT_ENERGY_DYNAMICS`, `METRONOME_CADENCE`, or `MONOTONE_STREAK` on a TTS track:
   - Hand the script (or just the flagged timestamps/beats) back to **`humanized-voice`** (`voice-director.py`).
   - Rewrite robotic essay lines into spoken conversational sentences (contractions, rhetorical questions, short punch lines, occasional natural fillers like `Look,`, `Wait—`, `uh,`).
   - Direct beat-by-beat emotional arcs (`[curious]` -> `[mysterious]` -> `[excited speed=1.08]` -> `[amazed]` -> `[confident speed=0.95]`) using Cartesia Emotive voices (`kyle`, `leo`, `maya`, `tessa`, `monica`, `anuj`, `siya`, `dev`) or any user-owned Cartesia voice UUID.

## 3. Raw Mic Cleanup (`clean`) & Word-Level Filler/Stutter Surgery (`surgery`)

For raw recorded mic/phone voiceovers or talking-head footage:
```bash
# Clean clicks, ambient fan/room noise, room echo, harsh sibilance, and loud inhales (-10 dB smooth tame):
python3 skills/voice-polish-silence/scripts/voice-polish.py \
  clean raw-mic.wav --out cleaned.wav --mic phone-bedroom

# Surgically remove 'um'/'uh' fillers + 'the the' stutters + dead air in ONE pass & emit remapped .words.json:
python3 skills/voice-polish-silence/scripts/voice-polish.py \
  surgery cleaned.wav --out tight.wav --pace reel
```
Mic presets (`--mic`): `phone-bedroom`, `usb-mic`, `studio-condenser`, `ai-tts`.

## 4. All-in-One Studio Polish (`polish`) & True 2-Pass EBU R128 Mastering (`master`)

Runs **Optional Cleanup + Optional Filler Surgery / Smart Silence Trim + True 2-Pass Linear Broadcast Mastering (`-14 LUFS` / `-1.0 dBTP`) + Optional Creator EQ Match + Anti-Boring Audit** in a single command:

```bash
python3 skills/voice-polish-silence/scripts/voice-polish.py \
  polish raw-vo.wav --out audio/dialogue-master.wav --clean --mic usb-mic --cut-fillers \
  --pace youtube --preset sm7b-podcast --match-profile audio/profiles/creator.json --report audio/polish-report.json
```

Mastering presets (`--preset`):
- `human-warm` *(anti-robot default)*: velvety warm studio tone (`+1.8dB @ 125Hz`, `-1.4dB @ 280Hz` mud relief, `+1.4dB @ 2.9kHz` presence, `-1.0dB @ 6.8kHz` anti-metallic smoothing, soft `2.1:1` glue, true 2-pass `-14 LUFS`)
- `narrator`: crisp studio voiceover (`-14 LUFS`, de-mud 180Hz, presence 3.2kHz, de-ess, gentle 2.4:1 compression)
- `sm7b-podcast`: classic Shure SM7B broadcast warmth (`120Hz` body, `-2.2dB` 290Hz mud carve, `3.1kHz` presence, de-ess)
- `hookrex-mentor`: warm close-mic mentor calibrated to HookRex DNA
- `punchy-reel`: energetic forward short-form voice (`-13.5 LUFS`, tight 3:1 compression, crisp 3.4kHz presence)
- `warm-doc`: rich documentary baritone warmth (`-14 LUFS`, 125Hz warmth, soft 2:1 compression)
- `cinematic-trailer`: deep chest weight (`105Hz`) + high-impact `3.8kHz` cut-through (`3.2:1`)
- `clear-tutorial`: razor-clean screen-tutorial intelligibility
- `bedroom-rescue`: aggressive boxiness carve (`250Hz` & `520Hz`) + sibilance taming for untreated rooms
- `raw-clean`: transparent 75Hz rumble HPF + true 2-pass linear `-14 LUFS` only
