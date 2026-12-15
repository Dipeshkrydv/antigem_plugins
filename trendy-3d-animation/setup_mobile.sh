#!/usr/bin/env bash
set -euo pipefail

# Universal One-Command Installer for 3D Video Editing Studio
# Works natively on Android Termux (phone) AND macOS / Linux desktops.

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
echo "=== Installing 3D Video Editing Studio ($ROOT) ==="

IS_TERMUX=0
if [ -d "/data/data/com.termux" ] || [ -n "${TERMUX_VERSION:-}" ]; then
  IS_TERMUX=1
fi

if [ "$IS_TERMUX" -eq 1 ]; then
  echo "[1/4] Detected Android / Termux environment -- installing native packages..."
  pkg update -y
  pkg install -y ffmpeg python python-numpy python-pillow nodejs-lts
  # Try chromium + x11-repo if user wants hardware-free SwiftShader 3D WebGL alongside pure-Python Software 3D
  pkg install -y x11-repo 2>/dev/null || true
  pkg install -y chromium 2>/dev/null || echo "Note: Chromium not installed -- pure-Python Software 3D renderer will handle 3D builds cleanly."
  pip install --upgrade edge-tts faster-whisper 2>/dev/null || pip install --upgrade edge-tts
else
  echo "[1/4] Detected Desktop OS -- checking Python deps..."
  python3 -m pip install --break-system-packages --quiet numpy pillow scipy soundfile edge-tts 2>/dev/null \
    || python3 -m pip install --quiet numpy pillow scipy soundfile edge-tts || true
fi

echo "[2/4] Registering AI Skills & Rules globally..."
for SDIR in "$HOME/.gemini/config/skills/3d-video-editing-studio" \
            "$HOME/.claude/skills/3d-video-editing-studio" \
            "$HOME/.agents/skills/3d-video-editing-studio"; do
  mkdir -p "$SDIR"
  cp -f "$ROOT/SKILL.md" "$SDIR/SKILL.md"
done

echo "[3/4] Checking FFmpeg & regenerating style docs..."
command -v ffmpeg >/dev/null 2>&1 || echo "⚠ Please install ffmpeg before rendering"
python3 "$ROOT/studio.py" styles --lint
python3 "$ROOT/studio.py" styles --doc

echo "[4/4] Running quick end-to-end 3D self-test..."
python3 "$ROOT/studio.py" selftest --quick

echo "✓ 3D Video Editing Studio is installed and ready!"
echo "  Quick Mobile Command: python3 $ROOT/mobile_run.py --project ~/videos/my_3d --fast"
