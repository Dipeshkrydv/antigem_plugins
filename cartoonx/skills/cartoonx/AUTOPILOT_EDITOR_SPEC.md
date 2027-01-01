# AUTOPILOT VIDEO EDITOR SPECIFICATION (FFMPEG ENGINE + CLIP POLISH MCP ADAPTER)

This document defines the deterministic post-production specification implemented by `scripts/build_timeline_plan.py` and `scripts/autopilot_editor.py`. It renders broadcast-ready **CartoonX 3D 3D animated stories & documentaries** via native **FFmpeg** today, while emitting a structured **Clip Polish MCP** payload so you can swap to the Clip Polish MCP editing application in one flag (`--backend clip-polish-mcp`) without altering a single upstream script.

---

## 1. Visual Assembly & Sub-Pixel Smooth V-Zoom Engine

### Why Sub-Pixel Oversampling Matters
Standard FFmpeg `zoompan` on a `1920x1080` image snaps crop coordinates to integer pixels, causing visible stair-step jitter on slow documentary zooms. `autopilot_editor.py` eliminates jitter completely by:
1. Upscaling input stills to **2x supersampled canvas** (`3840x2160` for `1080p` output, or `2560x1440` for `720p`) with `lanczos` scaling.
2. Applying **cosine ease-in-out** motion expressions inside `zoompan` at `24 fps` (`fps=24`):
   - Progress ratio: `p = min(on / N, 1.0)`
   - Smooth ease curve: `e = 0.5 * (1 - cos(PI * p))`
3. Downsampling cleanly back to target delivery resolution (`1920x1080`, `yuv420p`) with subtle filmic anti-aliasing.

### Exact FFmpeg Smooth V-Zoom Motion Expressions
- **`vzoom_in_smooth`** (`1.00 → 1.12`):
  `z='1.00+0.12*0.5*(1-cos(PI*min(on/N,1)))'` · `x='iw/2-(iw/zoom/2)'` · `y='ih/2-(ih/zoom/2)'`
- **`vzoom_out_reveal`** (`1.14 → 1.00`):
  `z='1.14-0.14*0.5*(1-cos(PI*min(on/N,1)))'` · `x='iw/2-(iw/zoom/2)'` · `y='ih/2-(ih/zoom/2)'`
- **`parallax_pan_lr`** (fixed `1.10` zoom, smooth left-to-right glide):
  `z='1.10'` · `x='(iw-iw/zoom)*(0.12+0.76*0.5*(1-cos(PI*min(on/N,1))))'` · `y='(ih-ih/zoom)/2'`
- **`parallax_pan_rl`** (fixed `1.10` zoom, smooth right-to-left glide):
  `z='1.10'` · `x='(iw-iw/zoom)*(0.88-0.76*0.5*(1-cos(PI*min(on/N,1))))'` · `y='(ih-ih/zoom)/2'`
- **`tilt_up_monument`** (`1.08 → 1.12` + gentle upward rise):
  `z='1.08+0.04*0.5*(1-cos(PI*min(on/N,1)))'` · `x='(iw-iw/zoom)/2'` · `y='(ih-ih/zoom)*(0.80-0.55*0.5*(1-cos(PI*min(on/N,1))))'`
- **`tilt_down_desk`** (`1.06 → 1.14` + downward drop onto evidence):
  `z='1.06+0.08*0.5*(1-cos(PI*min(on/N,1)))'` · `x='(iw-iw/zoom)/2'` · `y='(ih-ih/zoom)*(0.18+0.60*0.5*(1-cos(PI*min(on/N,1))))'`
- **`subbeat_punch_zoom`** (two-stage eased push for `10s`/`15s` clips):
  `z='1.00+0.07*0.5*(1-cos(PI*min(on/(N*0.48),1)))+0.08*0.5*(1-cos(PI*max(0,min((on-N*0.52)/(N*0.48),1))))'`
- **`micro_breathe_hold`** (living documentary breath):
  `z='1.03+0.015*sin(PI*min(on/N,1))'` · `x='(iw-iw/zoom)/2'` · `y='(ih-ih/zoom)/2'`

### Video Clip Normalization (`hero_video` beats)
- Normalize all Google Vids (`vids_*`) clips (`Google Vids Veo Native` / `Google Vids Veo Native`) to exact frame rate (`fps=24`), exact resolution (`scale=W:H:force_original_aspect_ratio=increase,crop=W:H`), square pixels (`setsar=1`), and exact beat duration (`trim=0:DUR,setpts=PTS-STARTPTS`)—with optional subtle `1.00 → 1.03` micro-push if clip motion is calm.

---

## 2. Transitions & Pacing Discipline

Never abuse cheesy wipes or spinning transitions. Match authentic CartoonX 3D editorial polish:
- **Standard Story Cut**: Clean **hard cut** synchronized to voiceover clause boundary (`0.0s` overlap) with an optional `0.15s` audio J/L lead-in.
- **Act Boundary / Chapter Shift**: **Dip-to-black** (`0.35s` fade out + `0.35s` fade in) paired selectively on major Acts (2, 4, 5) with a warm low-passed transition breath (`-21.0 dB`).
- **Intro Sting Exit**: Smooth `0.45s` cross-dissolve (`xfade=transition=fade:duration=0.45`) from centered title card into Act 1.
- **Timeline Memory Safety (12–30 Min)**: Render in chunks of `30` beats into `chunks/chunk_001.mp4 ...`, then assemble lossless via FFmpeg `concat` demuxer so FFmpeg filtergraphs never hit command-line length or RAM limits.

---

## 3. Clean White Typography Overlay Spec (`drawtext`)

Strictly follows CartoonX 3D's zero-clutter documentary visual identity:
- **Font Selection (from `assets_manifest.json`)**:
  - English Title / Date: `fonts/english/Montserrat-Bold.ttf` or `fonts/english/Manrope-Bold.ttf`
  - Hindi / Hinglish Title: `fonts/hindi/Khand-Bold.ttf`
  - Hindi / Hinglish Overlay: `fonts/hindi/NotoSansDevanagari-VF.ttf`
- **Styling**: Pure crisp white `#FFFFFF` (`fontcolor=white`), clean dark drop shadow (`shadowcolor=black@0.75:shadowx=2:shadowy=3`), **NO** neon outlines, **NO** rainbow colors, **NO** solid cartoon boxes.
- **Placement Rules (3 Allowed States ONLY)**:
  1. **`intro_center`**: Used ONLY during Act 0 Intro Sting (year/title card, e.g. `1992` or `OPERATION MEGHDOOT`). Centered at `x=(w-text_w)/2:y=(h-text_h)/2`, font size `76px` (`1080p`), smooth `0.35s` alpha fade-in / fade-out.
  2. **`bottom_left`**: Used ONLY on chronological date or city/location jumps (e.g. `23 APRIL 1992 | DALAL STREET, MUMBAI`). Anchored strictly at `x=64:y=h-96`, font size `34px` (`1080p`), `0.30s` fade-in, `2.5s` hold, `0.30s` fade-out.
  3. **`none`**: Default on **all other beats** (~85–90% of the documentary).

---

## 4. Automated Audio Mixing, SFX & Sidechain BGM Ducking

> **3D Audio Upgrade**: When assembling Veo clips from Google Vids, **preserve embedded `48 kHz` stereo foley** alongside these 28 bundled SFX + 8 BGM beds (or replace the single bed with per-act `vids_music_master` Lyria stems with a real `-32..-38 dB` stillness drop!).

All audio assets resolve deterministically from `assets_manifest.json` (standalone bundled `cartoonx` audio/fonts library):

| Audio Track | Target Level | Behavior |
| :--- | :---: | :--- |
| **Voiceover (`VO`)** | `-14 LUFS` anchor (`0 dB` bus) | High-pass filter at `80 Hz`, gentle documentary compression (`3:1`), clear intelligibility priority |
| **Intro BGM (`Act 0 Sting`)** | `-10 dB` (no VO) / `-22 dB` (under VO) | Auto-selected from `bgm_library.intro` (default `tension_build.mp3`), fades out cleanly over `1.5s` into Main BGM |
| **Main BGM (`Acts 1–6`)** | **`-24 dB` under VO** / **`-12 dB` during pauses** | Automated FFmpeg `sidechaincompress` keyed by Voiceover track (`threshold=0.025:ratio=8:attack=25:release=320`) so music ducks smoothly the millisecond the narrator speaks and swells effortlessly in pauses |
| **Sparse Low-Sound SFX (`223` library)** | **`-23.0 dB` to `-19.5 dB`** (`3.2–3.8 kHz` LP) | **NEVER scattered on ordinary beats.** Keep 75–85%+ of beats pure VO + ducked BGM. Trigger ONLY on 2.5D cutout evidence highlights (`cutout_highlight_soft`, `-22.5 dB`, `6.5s` priority spacing), major Act scene shifts (`scene_change_soft`, `-21.0 dB`, `>=10s` cooldown), selective Smooth V-Zoom focal reveals (`zoom_air_soft`, `-23.0 dB`, `>=14s` cooldown), and once on Act 0 title (`intro_pulse`, `-19.5 dB`) |
| **Master Output Loudness** | **`-14.0 LUFS` / `-1.0 dBTP`** | Final two-pass or EBU R128 `loudnorm=I=-14:TP=-1.0:LRA=11` normalization for YouTube broadcast compliance |

---

## 5. Clip Polish MCP Future Backend Adapter Contract (`clip_polish_job.json`)

When migrating from local FFmpeg rendering to the **Clip Polish MCP** application, `python3 engine.py render --project <dir> --backend clip-polish-mcp` (or `python3 scripts/autopilot_editor.py --backend clip-polish-mcp`) outputs a clean versioned contract (`schema: "clip-polish-mcp/v1"`):

```json
{
  "schema": "clip-polish-mcp/v1",
  "project_id": "harshad_mehta_1992",
  "canvas": { "width": 1920, "height": 1080, "fps": 24, "aspect_ratio": "16:9" },
  "audio_master": { "target_lufs": -14.0, "true_peak_dbtp": -1.0 },
  "tracks": {
    "video": [
      {
        "clip_id": "001_scene_001",
        "source_path": "media/clips/001_scene_001.mp4",
        "source_type": "video",
        "start_sec": 0.0,
        "end_sec": 4.0,
        "transition_in": "fade_in_0.35s",
        "transition_out": "cut",
        "motion": { "profile": "natural_video_micro_push", "easing": "cubic-in-out", "start_scale": 1.0, "end_scale": 1.02 }
      }
    ],
    "voiceover": [{ "source_path": "media/voiceover.mp3", "start_sec": 0.0, "gain_db": 0.0 }],
    "bgm": [
      { "role": "intro", "source_path": "audio/music/crime_and_suspense/tension_build.mp3", "start_sec": 0.0, "end_sec": 45.0, "duck_under_vo_db": -22.0, "pause_swell_db": -10.0 },
      { "role": "main", "source_path": "audio/music/documentary.mp3", "start_sec": 43.5, "end_sec": 780.0, "duck_under_vo_db": -24.0, "pause_swell_db": -12.0 }
    ],
    "sfx": [
      { "cue": "cutout_highlight_soft", "source_path": "audio/sfx/paper/paper_flip.mp3", "at_sec": 26.8, "gain_db": -22.5, "lowpass_hz": 3800 }
    ],
    "typography": [
      { "placement": "intro_center", "text": "1992", "start_sec": 36.0, "end_sec": 44.0, "font": "fonts/english/Montserrat-Bold.ttf", "color": "#FFFFFF" }
    ]
  }
}
```
This guarantees **100% zero-rework migration** when Clip Polish MCP goes live.
