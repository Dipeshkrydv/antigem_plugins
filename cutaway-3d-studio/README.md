# Cutaway 3D Studio (v1.1.0)

**Universal 3D Cutaway One-Take Video Studio** for **Desktop (Blender 4.x EEVEE Next / Cycles Metal/CUDA)** AND **Android Phones (Zero-Install Three.js WebGL PBR Player + Termux/Mobile Safe Export)** — with an integrated, zero-numpy **Broadcast QC, Contact Sheet, SFX Sync-Check, Calm WPM Voice Pacing, Copy-Lint & Multi-Aspect Repurposing Suite**.

## Highlights
- **Zero Hardcoding:** Every environment, cutaway cavity, prop, character, animal, 3D teaching outline, block arrow, camera move, caption, and SFX is declared in one `film.json` blueprint.
- **Pure-Math 2D Cutaway Carver (`engine/cutaway_carver.py`):** Automatically carves any combination of open-front rooms, tunnels, shafts, or decks with zero Booleans and seamless world-space PBR shaders.
- **Calm, Silky Pacing (`calm_cinematic` default):** `48–72f` `smootherstep` camera glides (`0°` roll, zero overshoot), `14–18f` `smoothstep` build drops with `1%` settle sink, and an exact velvety **Frame-0 loop-back**.
- **Desktop + Android Dual Engine:**
  - **Tier 1 (`--engine blender`):** Blender 4.x EEVEE Next / Cycles + `180°` shutter motion blur + MPFB 163-bone rigged characters (with procedural 7-head fallback).
  - **Tier 2 (`--engine web3d`):** Self-contained Three.js PBR HTML5 player (`player.html`) running live at `30–60 fps` on Android phones & AntiGem chat (`html_app`), plus deterministic `window.renderAt(t)` export for headless Chromium / `motlab`.
- **Full Broadcast Production & QC Suite (Zero NumPy):**
  - `doctor` · `validate` · `lint` (AI-slop copy linter) · `pace` (WPM guard + pitch-preserving `atempo` clamp + `"cue:<phrase>"` audio-anchored timeline binding) · `preview` · `render` · `qc` (visual still/black/Frame-0/hook checks + 2-pass `-14 LUFS` `--fix`) · `contact-sheet` · `sync-check` (SFX-to-movement `±120ms` verifier) · `repurpose` (`.srt`/`.vtt`, `16:9` & `1:1` cutdowns, `publish_kit.json`) · `self-test` (10-point automated release gate).

## Quick Start
```bash
python3 engine/cli.py doctor
python3 engine/cli.py self-test
python3 engine/cli.py preview presets/ocean_submarine.json --out out_sub
python3 engine/cli.py render  presets/underground_bunker.json --out out_bunker --qc --fix-loudness --publish-kit
```
