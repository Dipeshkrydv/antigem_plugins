#!/usr/bin/env bash
set -euo pipefail

# Universal Zero-Dependency Installer for Trendy 3D Animation (v1.1.0)
# Works smoothly on Android Phones (Termux / AntiGem Mobile), macOS, Linux, and Windows WSL.
# Zero numpy, zero scipy, zero Chrome, zero Node.js, and zero API keys required!

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
echo "=== Installing Trendy 3D Animation ($ROOT) ==="

IS_TERMUX=0
if [ -d "/data/data/com.termux" ] || [ -n "${TERMUX_VERSION:-}" ]; then
  IS_TERMUX=1
fi

if [ "$IS_TERMUX" -eq 1 ]; then
  echo "[1/4] Detected Android / Termux phone — installing lightweight native packages..."
  pkg update -y
  # Only ffmpeg + python + python-pillow are needed for full 2.5D/3D Phone Cinema rendering!
  pkg install -y ffmpeg python python-pillow
  # Optional upgrades (never fatal if unavailable on low-storage phones):
  pkg install -y espeak-ng 2>/dev/null || true
  pkg install -y nodejs-lts 2>/dev/null || true
  pkg install -y x11-repo 2>/dev/null && pkg install -y chromium 2>/dev/null || echo "Note: Chromium optional — Phone-First Pure-Python 2.5D/3D Cinema Engine runs smoothly with ZERO Chrome!"
  pip install --upgrade edge-tts 2>/dev/null || echo "Note: edge-tts optional — offline native/beat-timed voiceover fallback is built in!"
else
  echo "[1/4] Detected Desktop OS — installing lightweight optional deps (pillow, edge-tts)..."
  python3 -m pip install --break-system-packages --quiet pillow edge-tts 2>/dev/null \
    || python3 -m pip install --quiet pillow edge-tts || true
fi

echo "[2/4] Registering Trendy 3D Animation skill globally..."
for SDIR in "$HOME/.gemini/config/skills/trendy-3d-animation" \
            "$HOME/.claude/skills/trendy-3d-animation" \
            "$HOME/.agents/skills/trendy-3d-animation"; do
  mkdir -p "$SDIR"
  cp -f "$ROOT/SKILL.md" "$SDIR/SKILL.md"
done

echo "[3/4] Running universal environment doctor & style lint..."
python3 "$ROOT/studio.py" doctor
python3 "$ROOT/studio.py" styles --lint

echo "[4/4] Running quick universal self-test (incl. Android zero-dependency check)..."
python3 "$ROOT/studio.py" selftest --quick

echo "✓ Trendy 3D Animation v1.1.0 is ready!"
echo "  Quick Phone Command: python3 $ROOT/studio.py autopilot --project ~/videos/my_3d --style toon_short_3d --fast"
