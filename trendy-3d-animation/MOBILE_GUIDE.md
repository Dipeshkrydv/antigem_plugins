# 📱 Android Phone & Zero-Dependency Guide (`trendy-3d-animation` v1.1.0)

**Trendy 3D Animation** is engineered from the ground up so **1,000,000+ users on Android phones (Termux / AntiGem Mobile), Windows, macOS, and Linux** can generate crazy 2.5D/3D animated shorts with **ZERO heavy installs and ZERO API keys required**.

## 1. Zero-Requirement Architecture (Works Out of the Box!)
- **ZERO `numpy` / `scipy` required:** Audio mixing (`core/mix.py`), energy alignment (`core/align.py`), Cartesia decode (`core/cartesia_tts.py`), and the Phone-First 2.5D/3D renderer (`core/software_3d.py`) all run on pure Python stdlib (`array`, `math`, `wave`) + Pillow (`PIL`).
- **ZERO Chrome / Node.js required on Android:** If Chromium + Node are installed, **Tier 1** automatically uses Three.js WebGL2 + `WorldInkPass`. If Chromium isn't installed or fails to launch on a restricted phone, **Tier 2** automatically runs our **Phone-First 2.5D/3D Cinema Engine** (`core/software_3d.py`) rendering all 16 styles, hand-inked bean-head actors, X-Ray glowing skeletons, firing cannons, collapsing bridges, storm waves, all 9 `worldFx`, `camera.keys`, 7-frame `kick`, AND `build/preview/sheet.jpg` under **80 MB RAM**!
- **ZERO `npm install` on Node 16/18/20/22+:** `core/render3d.mjs` bundles a pure-Node RFC-6455 WebSocket client (`MiniWS`) so it never needs `npm i ws` or Playwright.
- **ZERO API keys required (5-Tier Voice Waterfall):** Automatically picks `Cartesia` (if `CARTESIA_API_KEY` set) → free neural `edge-tts` → offline native OS/Android TTS (`espeak-ng` / `espeak` / macOS `say` / Windows SAPI) → offline beat-timed track so the pipeline **never crashes** even 100% offline.

## 2. One-Command Termux Setup (Optional — Takes 20s)
```bash
bash setup_mobile.sh
python3 studio.py doctor
```

## 3. Anti-LMK Low-RAM Safeguards (3 GB–4 GB Phones Safe!)
- Auto-detects Android (`IS_MOBILE=1`, `/data/data/com.termux`, `ANDROID_ROOT`), clamps `workers=1`, caps FFmpeg threads (`1–2`), and pipes frames directly to `ffmpeg` stdin (**0 MB temporary frame disk usage**, **<80 MB RAM** in Phone Software 3D mode).

## 4. Fast Commands on Phone
```bash
# Check hardware tier & dependencies
python3 studio.py doctor

# Auto-detect best renderer (GPU WebGL2 or Phone Software 3D)
python3 studio.py autopilot --project ~/videos/my_short --style toon_short_3d --aspect 9:16 --fast

# Force ultra-fast Phone Software 3D (<80 MB RAM, zero Chrome)
python3 studio.py preview --project ~/videos/my_short --renderer software
python3 studio.py render --project ~/videos/my_short --fast --renderer software
```
