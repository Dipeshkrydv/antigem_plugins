# 📱 Mobile Termux & Phone Production Guide (`3d-video-editing-studio`)

Running full 3D video generation natively on an Android phone inside **Termux** or AntiGem Mobile is a first-class workflow in `3d-video-editing-studio`.

## 1. One-Command Phone Install
Run once from this folder:
```bash
bash setup_mobile.sh
```
This installs `ffmpeg`, `python`, `python-numpy`, `python-pillow`, `nodejs-lts`, `edge-tts`, registers AI skills, validates all 6 styles, and verifies both audio mixing and pure-Python Software 3D rendering.
Optional WebGL mode on Termux: `pkg install -y x11-repo && pkg install -y chromium` (uses SwiftShader `--single-process` flags cleanly with zero GPU lockups).

## 2. Anti-LMK Low-RAM Safeguards
Android's Low Memory Killer (`lmkd`) terminates background processes that spike RAM past ~250–350 MB.
- `mobile_run.py` automatically clamps `workers=1`, disables high-cost MSAA/post bloom in turbo/draft modes, and streams rendered frames directly into `ffmpeg` stdin via backpressure (`--mode pipe`), keeping RAM well under **140 MB** and temporary disk overhead at **0 MB**.

## 3. Render Presets for Phone vs Desktop
| Flag | Resolution | FPS | Renderer Engine | Best For |
|---|---|---|---|---|
| `--draft` | 540x960 (or 960x540) | 24 | Software 3D / SwiftShader | Instant <15s mobile iteration |
| `--turbo` | 540x960 | 30 | WebGL (`post=0, shadow=low`) | Fast TikTok/Reels review |
| `--fast` | 720x1280 | 30 | WebGL (`post=1, blur=0`) | **Mobile HD default** |
| `--1080p` | 1080x1920 | 30 | WebGL (`post=1, blur=1`) | Final Desktop / high-spec phone master |

## 4. Force Software 3D Renderer Anytime
Even on a minimal phone with **no Chromium/Chrome installed**, render any `story.json`:
```bash
python3 mobile_run.py --project ~/videos/my_3d --draft --renderer software
```
