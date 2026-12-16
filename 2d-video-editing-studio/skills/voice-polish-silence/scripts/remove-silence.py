#!/usr/bin/env python3
"""
remove-silence.py — Universal Silence Remover & Anti-Robot Broadcast Vocal Enhancer
for 2D Video Editing Studio (Desktop + Android Termux).

Stacks THREE silence-removal engines with smooth crossfade stitching (zero robotic chops):
  1. `pydub` (NeuralFalcon core): `pydub.silence.split_on_silence` with min_silence_len=100ms,
     silence_thresh=-45 dBFS, automatic dynamic fallback `sound.dBFS - 16`, configurable
     `--keep-silence` (default 0.05s), and 10ms crossfade chunk joining.
  2. `librosa` (Adaptive Breath-Aware): calls `voice-polish.py trim` with smart pause presets
     (`tight`, `reel`, `youtube`, `podcast`, `documentary`) preserving dramatic beats & breaths.
  3. `numpy` (Zero-Dependency Mobile Fallback): pure-NumPy + FFmpeg RMS silence tightener with
     12ms raised-cosine crossfades — works cleanly even on Android Termux without pydub/librosa!

Plus optional `--enhance` anti-robot studio vocal enhancement stack (via `voice-polish.py`):
  - De-click, gentle anti-metallic FFT de-noise, soft room de-reverb, de-esser, smooth breath taming
  - True 2-pass linear EBU R128 mastering (-14.0 LUFS / -1.0 dBTP, default preset `human-warm`)
  - Optional Creator Audio DNA EQ match + 0-100 Anti-Boring Expression Score audit

Usage:
  # Fast NeuralFalcon PyDub silence removal (keep 0.05s per edge)
  python3 studio.py remove-silence input.wav --out clean.wav --keep-silence 0.05

  # Adaptive breath-aware YouTube/Reel silence removal
  python3 studio.py remove-silence input.wav --out clean.wav --engine librosa --pace reel

  # Full stack: raw mic cleanup + silence removal + anti-robot `human-warm` -14 LUFS master
  python3 studio.py remove-silence raw-vo.mp3 --out VO.wav --keep-silence 0.06 --enhance --mic usb-mic --preset human-warm
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import subprocess
import sys
import tempfile
import wave
from pathlib import Path
from typing import Any

import numpy as np

STUDIO_ROOT = Path(__file__).resolve().parents[3]
VP_SCRIPT = Path(__file__).resolve().parent / "voice-polish.py"


def _load_vp():
    if not VP_SCRIPT.is_file():
        return None
    spec = importlib.util.spec_from_file_location("voice_polish", str(VP_SCRIPT))
    if not spec or not spec.loader:
        return None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _ensure_wav_48k(src: Path, tmp_dir: Path) -> Path:
    wav = tmp_dir / f"{src.stem}_48k.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-loglevel", "error",
            "-i", str(src), "-vn",
            "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le",
            str(wav),
        ],
        check=True,
    )
    return wav


def _write_pcm16_wav(path: Path, samples: np.ndarray, sr: int = 48000) -> None:
    arr = np.asarray(samples, dtype=np.float32)
    if arr.ndim > 1:
        arr = arr.mean(axis=-1)
    pcm = (np.clip(arr, -1.0, 1.0) * 32767.0).astype("<i2")
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(int(sr))
        wf.writeframes(pcm.tobytes())


def remove_silence_numpy(
    file_path: str | Path,
    out_path: str | Path,
    keep_silence_sec: float = 0.06,
    min_silence_ms: int = 180,
    silence_thresh: float = -45.0,
    crossfade_ms: float = 12.0,
) -> dict[str, Any]:
    """Zero-dependency pure-NumPy + FFmpeg breath-aware silence remover with smooth cosine crossfades."""
    src = Path(file_path).resolve()
    dst = Path(out_path).resolve()
    dst.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        w48 = _ensure_wav_48k(src, Path(tmp))
        with wave.open(str(w48), "rb") as wf:
            sr = wf.getframerate()
            raw = wf.readframes(wf.getnframes())
        y = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768.0
        orig_dur = len(y) / float(sr) if sr else 0.0
        if y.size < int(sr * 0.25):
            _write_pcm16_wav(dst, y, sr)
            return {
                "engine": "numpy-breath-aware",
                "source": str(src),
                "output": str(dst),
                "original_duration": round(orig_dur, 3),
                "trimmed_duration": round(orig_dur, 3),
                "silence_removed_sec": 0.0,
                "reduction_pct": 0.0,
                "keep_silence_sec": keep_silence_sec,
                "min_silence_ms": min_silence_ms,
                "threshold_db": silence_thresh,
                "chunks_count": 1,
            }

        hop = max(160, int(sr * 0.010))  # 10ms frames
        win = max(480, int(sr * 0.025))
        n_frames = max(1, (len(y) - win) // hop + 1)
        rms = np.empty(n_frames, dtype=np.float32)
        for i in range(n_frames):
            seg = y[i * hop : i * hop + win]
            rms[i] = float(np.sqrt(np.mean(seg * seg)) + 1e-9)
        rms_db = 20.0 * np.log10(rms)

        # Auto-calibrate threshold relative to active speech (never eats quiet breaths/consonants)
        speech_db = float(np.percentile(rms_db, 85))
        used_thresh = max(float(silence_thresh), speech_db - 28.0)
        if used_thresh > speech_db - 12.0:
            used_thresh = speech_db - 18.0

        active = rms_db >= used_thresh
        min_sil_frames = max(2, int(round(min_silence_ms / 10.0)))
        keep_frames = max(1, int(round(max(0.02, keep_silence_sec) / 0.010)))

        # Find contiguous speech spans, merging short micro-pauses < min_sil_frames
        spans: list[tuple[int, int]] = []
        i = 0
        while i < n_frames:
            if active[i]:
                s = i
                while i < n_frames:
                    if active[i]:
                        i += 1
                    else:
                        j = i
                        while j < n_frames and not active[j]:
                            j += 1
                        if (j - i) < min_sil_frames and j < n_frames:
                            i = j
                        else:
                            break
                e = i
                s_pad = max(0, s - keep_frames)
                e_pad = min(n_frames, e + keep_frames)
                if spans and s_pad <= spans[-1][1]:
                    spans[-1] = (spans[-1][0], max(spans[-1][1], e_pad))
                else:
                    spans.append((s_pad, e_pad))
            else:
                i += 1

        if not spans:
            _write_pcm16_wav(dst, y, sr)
            return {
                "engine": "numpy-breath-aware",
                "source": str(src),
                "output": str(dst),
                "original_duration": round(orig_dur, 3),
                "trimmed_duration": round(orig_dur, 3),
                "silence_removed_sec": 0.0,
                "reduction_pct": 0.0,
                "keep_silence_sec": keep_silence_sec,
                "min_silence_ms": min_silence_ms,
                "threshold_db": round(used_thresh, 2),
                "chunks_count": 1,
            }

        # Stitch spans with smooth 12ms raised-cosine crossfade (zero clicks or robotic chops)
        xf = max(16, int(sr * crossfade_ms / 1000.0))
        chunks = [y[s * hop : min(len(y), e * hop + win)] for s, e in spans]
        out = chunks[0].copy()
        for ch in chunks[1:]:
            ol = min(xf, len(out) // 3, len(ch) // 3)
            if ol > 8:
                ramp = (0.5 - 0.5 * np.cos(np.linspace(0.0, math.pi, ol, dtype=np.float32))).astype(np.float32)
                blended = out[-ol:] * (1.0 - ramp) + ch[:ol] * ramp
                out = np.concatenate([out[:-ol], blended, ch[ol:]])
            else:
                out = np.concatenate([out, ch])

        # Gentle 10ms fade at start/end
        edge = min(int(sr * 0.010), len(out) // 4)
        if edge > 4:
            r = (0.5 - 0.5 * np.cos(np.linspace(0.0, math.pi, edge, dtype=np.float32))).astype(np.float32)
            out[:edge] *= r
            out[-edge:] *= r[::-1]

        new_dur = len(out) / float(sr)
        if dst.suffix.lower() == ".wav":
            _write_pcm16_wav(dst, out, sr)
        else:
            tmp_out = Path(tmp) / "out.wav"
            _write_pcm16_wav(tmp_out, out, sr)
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(tmp_out), str(dst)], check=True)

    removed = max(0.0, round(orig_dur - new_dur, 3))
    pct = round((removed / orig_dur * 100.0) if orig_dur > 0 else 0.0, 2)
    return {
        "engine": "numpy-breath-aware",
        "source": str(src),
        "output": str(dst),
        "original_duration": round(orig_dur, 3),
        "trimmed_duration": round(new_dur, 3),
        "silence_removed_sec": removed,
        "reduction_pct": pct,
        "keep_silence_sec": round(keep_silence_sec, 4),
        "min_silence_ms": int(min_silence_ms),
        "threshold_db": round(used_thresh, 2),
        "chunks_count": len(spans),
    }


def remove_silence_pydub(
    file_path: str | Path,
    out_path: str | Path,
    keep_silence_sec: float = 0.05,
    min_silence_ms: int = 100,
    silence_thresh: float = -45.0,
) -> dict[str, Any]:
    """NeuralFalcon PyDub split_on_silence with automatic dBFS-16 fallback & 10ms smooth crossfade join."""
    from pydub import AudioSegment
    from pydub.silence import split_on_silence

    src = Path(file_path).resolve()
    dst = Path(out_path).resolve()
    dst.parent.mkdir(parents=True, exist_ok=True)
    keep_ms = max(0, int(round(max(0.0, float(keep_silence_sec)) * 1000)))
    used_thresh = float(silence_thresh)

    with tempfile.TemporaryDirectory() as tmp:
        loadable = src if src.suffix.lower() in (".wav", ".mp3") else _ensure_wav_48k(src, Path(tmp))
        sound = AudioSegment.from_file(str(loadable))
        orig_dur = len(sound) / 1000.0

        audio_chunks = split_on_silence(
            sound,
            min_silence_len=int(min_silence_ms),
            silence_thresh=used_thresh,
            keep_silence=keep_ms,
        )
        if not audio_chunks:
            used_thresh = round(float(sound.dBFS) - 16.0, 2)
            audio_chunks = split_on_silence(
                sound,
                min_silence_len=int(min_silence_ms),
                silence_thresh=used_thresh,
                keep_silence=keep_ms,
            )

        if not audio_chunks:
            combined = sound
        else:
            combined = audio_chunks[0]
            for chunk in audio_chunks[1:]:
                xf = min(10, len(combined) // 4, len(chunk) // 4)
                combined = combined.append(chunk, crossfade=xf) if xf >= 2 else (combined + chunk)

        fmt = dst.suffix.lower().lstrip(".") or "wav"
        if fmt == "m4a":
            fmt = "ipod"
        combined.export(str(dst), format=fmt)
        new_dur = len(combined) / 1000.0

    removed = max(0.0, round(orig_dur - new_dur, 3))
    pct = round((removed / orig_dur * 100.0) if orig_dur > 0 else 0.0, 2)
    return {
        "engine": "pydub-neuralfalcon",
        "source": str(src),
        "output": str(dst),
        "original_duration": round(orig_dur, 3),
        "trimmed_duration": round(new_dur, 3),
        "silence_removed_sec": removed,
        "reduction_pct": pct,
        "keep_silence_sec": round(keep_ms / 1000.0, 4),
        "min_silence_ms": int(min_silence_ms),
        "threshold_db": used_thresh,
        "chunks_count": len(audio_chunks),
    }


def remove_silence_core(
    file_path: str | Path,
    out_path: str | Path,
    engine: str = "auto",
    pace: str = "youtube",
    keep_silence_sec: float = 0.05,
    min_silence_ms: int = 100,
    silence_thresh: float = -45.0,
) -> dict[str, Any]:
    """Dispatch silence removal across pydub / librosa / zero-dep numpy seamlessly."""
    eng = (engine or "auto").strip().lower()
    if eng == "librosa":
        vp = _load_vp()
        if vp is not None:
            try:
                return vp.trim_silences(Path(file_path), Path(out_path), pace=pace)
            except ImportError:
                pass
        return remove_silence_numpy(file_path, out_path, keep_silence_sec, max(140, min_silence_ms), silence_thresh)

    if eng in ("pydub", "auto"):
        try:
            import pydub  # noqa: F401
            return remove_silence_pydub(file_path, out_path, keep_silence_sec, min_silence_ms, silence_thresh)
        except ImportError:
            if eng == "pydub":
                print("[remove-silence] pydub not installed -> falling back to zero-dep numpy breath-aware engine", file=sys.stderr)
            # In auto mode try librosa adaptive engine next, then pure numpy
            vp = _load_vp()
            if vp is not None:
                try:
                    import librosa  # noqa: F401
                    return vp.trim_silences(Path(file_path), Path(out_path), pace=pace)
                except ImportError:
                    pass
    return remove_silence_numpy(file_path, out_path, keep_silence_sec, max(140, min_silence_ms), silence_thresh)


def remove_silence_and_enhance(
    file_path: str | Path,
    out_path: str | Path,
    engine: str = "auto",
    pace: str = "youtube",
    keep_silence_sec: float = 0.05,
    min_silence_ms: int = 100,
    silence_thresh: float = -45.0,
    enhance: bool = False,
    clean_mic: str | None = None,
    master_preset: str = "human-warm",
    match_profile: str | Path | None = None,
    target_lufs: float | None = None,
    report_path: str | Path | None = None,
) -> dict[str, Any]:
    """Run silence removal + optional anti-robot studio vocal cleanup, 2-pass -14 LUFS master & audit."""
    src = Path(file_path).resolve()
    dst = Path(out_path).resolve()
    dst.parent.mkdir(parents=True, exist_ok=True)

    if not enhance:
        rep = remove_silence_core(src, dst, engine, pace, keep_silence_sec, min_silence_ms, silence_thresh)
        if report_path:
            Path(report_path).resolve().write_text(json.dumps(rep, indent=2) + "\n", encoding="utf-8")
        return rep

    vp = _load_vp()
    if vp is None:
        sys.exit(f"remove-silence: voice-polish.py not found at {VP_SCRIPT}")

    with tempfile.TemporaryDirectory() as tmp:
        tdir = Path(tmp)
        stage = src
        clean_rep = None

        if clean_mic:
            cleaned = tdir / "cleaned.wav"
            clean_rep = vp.clean_raw_voice(stage, cleaned, mic=clean_mic, tame_breaths=True)
            stage = cleaned

        nosil = tdir / "nosilence.wav"
        sil_rep = remove_silence_core(stage, nosil, engine, pace, keep_silence_sec, min_silence_ms, silence_thresh)

        mp = Path(match_profile).resolve() if match_profile else None
        master_rep = vp.master_audio(nosil, dst, preset=master_preset, target_lufs=target_lufs, match_profile=mp)
        audit_rep = None
        try:
            audit_rep = vp.audit_audio(dst)
        except Exception:
            audit_rep = None

    full = {
        "source": str(src),
        "output": str(dst),
        "clean": clean_rep,
        "silence_remove": sil_rep,
        "master": master_rep,
        "audit": audit_rep,
    }
    if report_path:
        rp = Path(report_path).resolve()
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(json.dumps(full, indent=2) + "\n", encoding="utf-8")
    return full


def main() -> None:
    ap = argparse.ArgumentParser(
        description="2D Studio Silence Remover (PyDub / Librosa / Zero-Dep NumPy) + Anti-Robot Broadcast Enhancer."
    )
    ap.add_argument("input", help="Input audio or video file")
    ap.add_argument("--out", default=None, help="Output audio path (default: <stem>_nosilence.wav)")
    ap.add_argument("--engine", choices=["auto", "pydub", "librosa", "numpy"], default="auto",
                    help="Silence removal engine (default: auto -> pydub/librosa/numpy)")
    ap.add_argument("--pace", choices=["tight", "reel", "youtube", "podcast", "documentary"], default="youtube",
                    help="Breath-aware pace preset for librosa engine (default: youtube)")
    ap.add_argument("--keep-silence", type=float, default=0.05,
                    help="Keep silence up to N seconds per chunk edge (default 0.05s)")
    ap.add_argument("--min-silence-ms", type=int, default=100, help="Min silence duration ms (default 100ms)")
    ap.add_argument("--thresh", type=float, default=-45.0,
                    help="Silence threshold dBFS (default -45; auto dBFS-16 fallback)")
    ap.add_argument("--enhance", action="store_true",
                    help="Also run anti-robot studio enhancement (optional mic clean + true 2-pass -14 LUFS master)")
    ap.add_argument("--mic", choices=["phone-bedroom", "usb-mic", "studio-condenser", "ai-tts"], default=None,
                    help="Raw mic cleanup preset (runs before silence split when --enhance is set)")
    ap.add_argument("--preset", default="human-warm",
                    help="Mastering preset (human-warm, sm7b-podcast, narrator, hookrex-mentor, punchy-reel, warm-doc, bedroom-rescue, clear-tutorial, raw-clean)")
    ap.add_argument("--match-profile", default=None, help="Optional Creator Audio DNA profile JSON to match EQ & LUFS")
    ap.add_argument("--target-lufs", type=float, default=None)
    ap.add_argument("--report", default=None, help="Optional JSON report path")
    args = ap.parse_args()

    src = Path(args.input).resolve()
    out = Path(args.out).resolve() if args.out else src.with_name(f"{src.stem}_nosilence.wav")

    rep = remove_silence_and_enhance(
        src, out,
        engine=args.engine,
        pace=args.pace,
        keep_silence_sec=args.keep_silence,
        min_silence_ms=args.min_silence_ms,
        silence_thresh=args.thresh,
        enhance=args.enhance,
        clean_mic=args.mic,
        master_preset=args.preset,
        match_profile=args.match_profile,
        target_lufs=args.target_lufs,
        report_path=args.report,
    )
    if args.enhance:
        s = rep["silence_remove"]
        m = rep["master"]
        a = rep.get("audit") or {}
        if rep.get("clean"):
            c = rep["clean"]
            print(f"[remove-silence] Cleaned ({c['mic_preset']}): SNR +{c['snr_gain_db']}dB | breaths tamed={c['breath_taming']['breaths_tamed']}")
        print(f"[remove-silence] Trimmed ({s.get('engine', args.engine)}): {s['original_duration']}s -> {s['trimmed_duration']}s (-{s['silence_removed_sec']}s / {s.get('reduction_pct', 0)}%)")
        sc = f" | Score={a['expression_score']}/100 ({a['verdict']})" if a.get("expression_score") is not None else ""
        print(f"[remove-silence] Mastered ({m['preset']}, 2-pass) I={m['measured_lufs']} LUFS | TP={m['measured_tp_db']} dBFS{sc} -> {out}")
    else:
        print(
            f"[remove-silence] ({rep.get('engine', args.engine)}) {rep['original_duration']}s -> {rep['trimmed_duration']}s "
            f"(-{rep['silence_removed_sec']}s / {rep.get('reduction_pct', 0)}% | keep={rep.get('keep_silence_sec', args.keep_silence)}s) -> {out}"
        )


if __name__ == "__main__":
    main()
