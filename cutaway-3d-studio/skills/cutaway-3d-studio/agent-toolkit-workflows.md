# Agent Video Toolkit Production Workflows (Integrated in Cutaway 3D Studio)

All production quality, timing, audio-anchored sync, copy-lint, visual critique, and repurposing workflows adapted from `digitalsamba/agent-video-toolkit` into zero-dependency pure Python (Android Termux + Desktop safe):

## 1. Machine Doctor (`cli.py doctor`)
Always check local capabilities (Blender, Apple Metal/CUDA GPU, FFmpeg HW encoders, Pillow, `motlab`, `yt-dlp`, Android/Mobile mode) before scheduling a long render:
```bash
python3 engine/cli.py doctor
```

## 2. Copy Linting Before Spending Render Time (`cli.py lint`)
Never ship scripts, captions, titles, or descriptions containing em-dashes, AI cliché phrasing (`"delve"`, `"tapestry"`, `"game-changer"`, `"seamless"`, `"in today's fast-paced world"`), or banned brand phrases:
```bash
python3 engine/cli.py lint film.json --brand brands/default.json
python3 engine/cli.py lint script.txt
```

## 3. Calm Voice Delivery-Pace Guard & Audio-Anchored Timelines (`cli.py pace` + `--captions-json`)
- **Problem:** TTS & cloned voices frequently rush (`175–210 WPM`) and drift from estimated scene lengths.
- **Solution 1 (Pace Guard):** Measure spoken WPM (stripping `[pause]` / `<break/>` tags) and clamp rushed narration cleanly via pitch-preserving FFmpeg `atempo` (floor `0.85x`, default calm ceiling `155 WPM`):
  ```bash
  python3 engine/cli.py pace voiceover.mp3 --text-file script.txt --clamp --max-wpm 155
  ```
- **Solution 2 (Audio-Anchored Cue Binding):** Put `"cue:<spoken phrase>"` in `film.json` start frames (`camera`, `objects`, `sfx`, `captions`) and pass `--captions-json word_timestamps.json` to `cli.py render` — every visual beat snaps to the exact word timestamp with zero TTS drift.

## 4. Visual Critique Contact Sheet (`cli.py contact-sheet`)
Inspect the entire finished film on one image before delivering:
```bash
python3 engine/cli.py contact-sheet out/video.mp4 -o out/contact_sheet.png --count 10 --cols 5
```

## 5. Automated Post-Render QC & 2-Pass Loudness Fix (`cli.py qc`)
Verifies:
- Readable video/audio streams, FPS, resolution
- Frame-0 visual richness (Shorts/Reels cover check)
- Zero mid-video black gaps (`>= 0.5s`)
- Zero accidental frozen stretches (`> 3.2s` across a 4×3 spatial tile grid)
- Active opening 2-second visual hook
- EBU R128 loudness (`-14 LUFS` target, `<= -1.0 dBTP` true peak after AAC)
```bash
python3 engine/cli.py qc out/video.mp4 --fix
```
`--fix` runs 2-pass linear FFmpeg `loudnorm` while copying the video stream (`-c:v copy`, zero video re-encode) and automatically re-verifies post-AAC true peak headroom.

## 6. Movement-to-SFX Sync Verification (`cli.py sync-check`)
Measures the loudest 50ms audio peak of an SFX file and compares it against actual pixel motion (`peak` / `impact` / `onset`) inside the cropped screen region (`w:h:x:y`), flagging drift over `±120ms`:
```bash
python3 engine/cli.py sync-check --video out/video.mp4 --sfx thud.wav --at 4.20 --kind impact
```

## 7. Multi-Aspect Repurposing, Subtitles & Publish Kit (`cli.py repurpose`)
One command generates `.srt` + `.vtt` subtitles, `16:9` (cinema-blurred backdrop) + `1:1` square cutdowns, copy-linted `DESCRIPTION.md`, 5-frame thumbnail candidate sheet, and `publish_kit.json`:
```bash
python3 engine/cli.py repurpose film.json --video out/video.mp4 --out out/publish --aspects 16:9,1:1
```
