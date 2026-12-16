#!/usr/bin/env bash
# matte_cut.sh : Extract a true 32-bit transparent RGBA foreground subject PNG
# from an image or video frame using macOS Apple Vision (scripts/matte.swift).
# Extracted from motion-graphic studio for 2d-video-editing-studio.
#
# Usage:
#   bash scripts/matte_cut.sh <input_image_or_video> <out.png> [timestamp_sec=0.5]
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MATTE="$HERE/matte.swift"
MATTE_BIN="/tmp/antigem_vision_matte_bin"

if [[ "$(uname -s)" != "Darwin" ]] || [[ ! -f "$MATTE" ]]; then
  echo "Apple Vision matting requires macOS + matte.swift" >&2
  exit 2
fi

# Compile once to native binary (~0.12s/image instead of ~1.0s Swift JIT on 100+ batches!)
if [[ ! -x "$MATTE_BIN" || "$MATTE" -nt "$MATTE_BIN" ]]; then
  if command -v swiftc >/dev/null 2>&1; then
    swiftc -O "$MATTE" -o "${MATTE_BIN}.tmp.$$" 2>/dev/null && mv -f "${MATTE_BIN}.tmp.$$" "$MATTE_BIN" || rm -f "${MATTE_BIN}.tmp.$$"
  fi
fi

run_matte() {
  if [[ -x "$MATTE_BIN" ]]; then
    "$MATTE_BIN" "$1" "$2"
  else
    swift "$MATTE" "$1" "$2"
  fi
}

IN="${1:?usage: matte_cut.sh <image_or_video> <out.png> [timestamp_sec]}"
OUT="${2:?usage: matte_cut.sh <image_or_video> <out.png> [timestamp_sec]}"
TS="${3:-0.5}"

mkdir -p "$(dirname "$OUT")"
EXT="${IN##*.}"
EXT_LOW="$(printf '%s' "$EXT" | tr '[:upper:]' '[:lower:]')"

if [[ "$EXT_LOW" == "mp4" || "$EXT_LOW" == "mov" || "$EXT_LOW" == "webm" || "$EXT_LOW" == "mkv" ]]; then
  TMP_JPG="$(mktemp /tmp/matte_frame_XXXXXX.jpg)"
  ffmpeg -y -v error -ss "$TS" -i "$IN" -frames:v 1 -q:v 2 "$TMP_JPG"
  run_matte "$TMP_JPG" "$OUT"
  rm -f "$TMP_JPG"
else
  run_matte "$IN" "$OUT"
fi
