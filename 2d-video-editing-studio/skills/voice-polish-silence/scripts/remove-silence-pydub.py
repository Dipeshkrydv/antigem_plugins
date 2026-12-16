#!/usr/bin/env python3
"""
remove-silence-pydub.py — Standalone Silence Remover ported cleanly from
NeuralFalcon/Remove-Silence-From-Audio (silence-remove core only; no Gradio/UI).

Algorithm (exact NeuralFalcon pydub logic):
  1. Loads audio (auto-converts non-WAV/MP3/video inputs via FFmpeg if needed).
  2. Runs pydub.silence.split_on_silence(min_silence_len=100, silence_thresh=-45, keep_silence=int(seconds*1000)).
  3. If no chunks match (quiet recording < -45 dBFS), retries automatically with dynamic threshold = sound.dBFS - 16.
  4. Joins chunks seamlessly and exports to output path (preserving format or WAV).

Usage:
  python3 remove-silence-pydub.py input.wav --out clean.wav --keep-silence 0.05
  python3 remove-silence-pydub.py input.mp3 --keep-silence 0.08 --min-silence-ms 100 --thresh -45
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from pydub import AudioSegment
from pydub.silence import split_on_silence


def _ensure_loadable_audio(src_path: Path, tmp_dir: Path) -> Path:
    """If input is a video or uncommon format, extract WAV cleanly via FFmpeg (preserving native sample rate/channels)."""
    ext = src_path.suffix.lower()
    if ext in (".wav", ".mp3"):
        return src_path
    wav_path = tmp_dir / f"{src_path.stem}_converted.wav"
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(src_path), "-vn", str(wav_path)],
        check=True,
    )
    return wav_path


def remove_silence(
    file_path: str | Path,
    out_path: str | Path | None = None,
    keep_silence_sec: float = 0.05,
    min_silence_len: int = 100,
    silence_thresh: float = -45.0,
    report_path: str | Path | None = None,
) -> dict[str, Any]:
    """
    Core NeuralFalcon pydub silence-removal function.

    Args:
        file_path: Input audio or video file.
        out_path: Output audio file (defaults to <stem>_nosilence.wav next to input).
        keep_silence_sec: Seconds of silence to keep on each side of speech chunks (default: 0.05s = 50ms).
        min_silence_len: Minimum silence duration in ms to split on (default: 100ms).
        silence_thresh: Silence threshold in dBFS (default: -45 dBFS; auto-falls back to sound.dBFS - 16).
    """
    src = Path(file_path).resolve()
    if not src.is_file():
        raise FileNotFoundError(f"Input file not found: {src}")

    if out_path is None:
        ext = src.suffix.lower() if src.suffix.lower() in (".wav", ".mp3", ".flac", ".ogg") else ".wav"
        dst = src.with_name(f"{src.stem}_nosilence{ext}")
    else:
        dst = Path(out_path).resolve()
    dst.parent.mkdir(parents=True, exist_ok=True)

    keep_ms = max(0, int(round(max(0.0, float(keep_silence_sec)) * 1000)))
    used_thresh = float(silence_thresh)

    with tempfile.TemporaryDirectory() as tmp:
        loadable = _ensure_loadable_audio(src, Path(tmp))
        sound = AudioSegment.from_file(str(loadable))
        orig_dur = len(sound) / 1000.0

        # Step 1: Split using default -45 dBFS (exact NeuralFalcon logic)
        audio_chunks = split_on_silence(
            sound,
            min_silence_len=int(min_silence_len),
            silence_thresh=used_thresh,
            keep_silence=keep_ms,
        )

        # Step 2: Dynamic threshold fallback if whole file is quieter than silence_thresh
        if not audio_chunks:
            used_thresh = round(float(sound.dBFS) - 16.0, 2)
            audio_chunks = split_on_silence(
                sound,
                min_silence_len=int(min_silence_len),
                silence_thresh=used_thresh,
                keep_silence=keep_ms,
            )

        combined = AudioSegment.empty()
        for chunk in audio_chunks:
            combined += chunk

        if len(combined) == 0:
            combined = sound

        out_ext = dst.suffix.lower().lstrip(".") or "wav"
        if out_ext == "m4a":
            out_ext = "ipod"
        combined.export(str(dst), format=out_ext)
        new_dur = len(combined) / 1000.0

    removed_sec = max(0.0, round(orig_dur - new_dur, 3))
    reduction_pct = round((removed_sec / orig_dur * 100.0) if orig_dur > 0 else 0.0, 2)

    report = {
        "engine": "pydub-neuralfalcon",
        "source": str(src),
        "output": str(dst),
        "original_duration": round(orig_dur, 3),
        "trimmed_duration": round(new_dur, 3),
        "silence_removed_sec": removed_sec,
        "reduction_pct": reduction_pct,
        "keep_silence_sec": round(keep_ms / 1000.0, 4),
        "min_silence_ms": int(min_silence_len),
        "threshold_db": used_thresh,
        "chunks_count": len(audio_chunks),
    }
    if report_path:
        rp = Path(report_path).resolve()
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main() -> None:
    ap = argparse.ArgumentParser(description="Remove silence from audio using NeuralFalcon's pydub split_on_silence engine.")
    ap.add_argument("input", help="Input audio or video file")
    ap.add_argument("--out", default=None, help="Output audio path (default: <stem>_nosilence.wav)")
    ap.add_argument("--keep-silence", type=float, default=0.05, help="Keep silence up to N seconds per chunk edge (default: 0.05s)")
    ap.add_argument("--min-silence-ms", type=int, default=100, help="Minimum silence length in ms to cut (default: 100)")
    ap.add_argument("--thresh", type=float, default=-45.0, help="Silence threshold dBFS (default: -45; auto-falls back to dBFS-16)")
    ap.add_argument("--report", default=None, help="Optional JSON report path")
    args = ap.parse_args()

    rep = remove_silence(
        args.input,
        out_path=args.out,
        keep_silence_sec=args.keep_silence,
        min_silence_len=args.min_silence_ms,
        silence_thresh=args.thresh,
        report_path=args.report,
    )
    print(
        f"[remove-silence-pydub] {rep['original_duration']:.3f}s -> {rep['trimmed_duration']:.3f}s "
        f"(removed {rep['silence_removed_sec']:.3f}s / {rep['reduction_pct']:.1f}% | "
        f"chunks={rep['chunks_count']} | keep={rep['keep_silence_sec']}s | thresh={rep['threshold_db']}dB) -> {rep['output']}"
    )


if __name__ == "__main__":
    main()
