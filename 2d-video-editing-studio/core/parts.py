# -*- coding: utf-8 -*-
"""parts.py: Long-form 2D video splitter & continuous single-bed joiner (V4.0).

Splits a 5–30 minute project along frame-quantized scene boundaries into `_parts/PARTS.json`
so RAM stays flat (<180 MB on Android/macOS/Linux), renders each chapter slice as a pure
video-only CFR H.264 stream (`render.py video --from/--to --no-audio`, eliminating AAC
priming offsets and seam gaps), and joins all parts losslessly (`-c:v copy`) over ONE
continuous single-bed `-14 LUFS` audio master (`mix.wav` or `VO.wav`).

Usage:
    python3 studio.py split --project <dir> --part-sec 120
    python3 studio.py split --project <dir> --parts 3 --render --preset turbo
    python3 studio.py join  --project <dir> [--out master.mp4]
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple


def _probe_duration(path: str) -> float:
    try:
        out = subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
            text=True,
        ).strip()
        return float(out)
    except Exception:
        return 0.0


def split_edit_into_parts(
    project_dir: str,
    edit_file: str = "EDIT.json",
    part_sec: float = 120.0,
    min_part_sec: float = 35.0,
    parts: Optional[int] = None,
) -> Dict:
    """Partition EDIT.json along exact integer-frame boundaries into `_parts/PARTS.json`.

    Every part boundary `p_t0`, `p_t1` is quantized to an exact integer multiple of `1 / fps`
    (`round(t * fps) / fps`) with `part[i+1].t_from == part[i].t_to` so video-only CFR chunks
    rendered via `--from/--to --no-audio` concatenate with zero PTS drift and zero dropped frames.
    """
    proj = Path(project_dir).resolve()
    edit_path = proj / edit_file
    if not edit_path.is_file():
        raise FileNotFoundError(f"Missing {edit_path}")

    spec = json.loads(edit_path.read_text(encoding="utf-8"))
    scenes = spec.get("scenes") or []
    if not scenes:
        raise ValueError("EDIT.json contains no scenes to split")

    fps = max(1, int(spec.get("fps", 24) or 24))

    # Resolve exact scene timestamps via Engine
    sys.path.insert(0, str(Path(__file__).resolve().parent / "engine"))
    import render  # noqa: E402

    old_cwd = os.getcwd()
    os.chdir(str(proj))
    try:
        eng = render.Engine(str(edit_path), scale=0.25)
        timed = [(sc["t0"], sc["t1"], i) for i, sc in enumerate(eng.scenes)]
        total_dur = float(eng.dur)
    finally:
        os.chdir(old_cwd)

    total_frames = max(1, int(math.ceil(total_dur * fps)))

    requested_parts = int(parts) if parts is not None else None
    if requested_parts is not None and requested_parts < 2:
        return {
            "split": False,
            "reason": f"Requested --parts {requested_parts} (< 2); single-file render suffices.",
            "parts": [],
            "total_dur": round(total_dur, 3),
        }

    # Build frame-quantized (f_from, f_to, scene_indices) spans
    spans: List[Tuple[int, int, List[int]]] = []

    if requested_parts is not None:
        n_parts = min(requested_parts, total_frames)
        if n_parts < 2:
            return {
                "split": False,
                "reason": f"Total duration {total_dur:.2f}s ({total_frames} frames) too short to split.",
                "parts": [],
                "total_dur": round(total_dur, 3),
            }
        if len(timed) >= n_parts:
            # Partition along scene boundaries nearest to even duration targets
            buckets: List[List[Tuple[float, float, int]]] = []
            prev_idx = 0
            for k in range(1, n_parts):
                target_t = total_dur * k / float(n_parts)
                lo = prev_idx + 1
                hi = len(timed) - (n_parts - k)
                best_idx = min(range(lo, hi + 1), key=lambda idx: abs(timed[idx][0] - target_t))
                buckets.append(timed[prev_idx:best_idx])
                prev_idx = best_idx
            buckets.append(timed[prev_idx:])

            f_edges = [0]
            for k in range(1, len(buckets)):
                raw_t = buckets[k][0][0]
                min_f = f_edges[-1] + 1
                max_f = total_frames - (len(buckets) - k)
                fb = max(min_f, min(max_f, int(round(raw_t * fps))))
                f_edges.append(fb)
            f_edges.append(total_frames)

            for k, bucket in enumerate(buckets):
                spans.append((f_edges[k], f_edges[k + 1], [b[2] for b in bucket]))
        else:
            # Fewer scenes than requested parts: split directly on exact integer frame multiples
            f_edges = [0]
            for k in range(1, n_parts):
                min_f = f_edges[-1] + 1
                max_f = total_frames - (n_parts - k)
                fb = max(min_f, min(max_f, int(round(total_frames * k / float(n_parts)))))
                f_edges.append(fb)
            f_edges.append(total_frames)
            for k in range(n_parts):
                fa, fb = f_edges[k], f_edges[k + 1]
                ta, tb = fa / float(fps), fb / float(fps)
                sc_idxs = [idx for s_t0, s_t1, idx in timed if s_t1 > ta and s_t0 < tb] or [0]
                spans.append((fa, fb, sc_idxs))
    else:
        if total_dur <= part_sec * 1.15 or len(scenes) <= 2:
            return {
                "split": False,
                "reason": f"Total duration {total_dur:.1f}s fits cleanly in a single part.",
                "parts": [],
                "total_dur": round(total_dur, 2),
            }

        # Group consecutive scenes into balanced time buckets
        buckets = []
        cur: List[Tuple[float, float, int]] = []
        bucket_start = timed[0][0]
        for item in timed:
            t0, t1, idx = item
            if cur and (t1 - bucket_start) > part_sec and (t0 - bucket_start) >= min_part_sec:
                buckets.append(cur)
                cur = [item]
                bucket_start = t0
            else:
                cur.append(item)
        if cur:
            # Merge a tiny trailing bucket into the previous one
            if len(buckets) >= 1 and (cur[-1][1] - cur[0][0]) < min_part_sec * 0.65:
                buckets[-1].extend(cur)
            else:
                buckets.append(cur)

        f_edges = [0]
        for k in range(1, len(buckets)):
            raw_t = buckets[k][0][0]
            min_f = f_edges[-1] + 1
            max_f = total_frames - (len(buckets) - k)
            fb = max(min_f, min(max_f, int(round(raw_t * fps))))
            f_edges.append(fb)
        f_edges.append(total_frames)

        for k, bucket in enumerate(buckets):
            spans.append((f_edges[k], f_edges[k + 1], [b[2] for b in bucket]))

    parts_root = proj / "_parts"
    parts_root.mkdir(parents=True, exist_ok=True)
    manifest_parts = []

    for pi, (f_from, f_to, scene_idxs) in enumerate(spans, 1):
        p_t0 = f_from / float(fps)
        p_t1 = f_to / float(fps)
        p_name = f"part_{pi:02d}"
        p_video = parts_root / f"{p_name}.mp4"
        manifest_parts.append({
            "part": pi,
            "name": p_name,
            "f_from": f_from,
            "f_to": f_to,
            "frames": f_to - f_from,
            "t_from": round(p_t0, 6),
            "t_to": round(p_t1, 6),
            "duration": round(p_t1 - p_t0, 6),
            "scene_indices": scene_idxs,
            "video": str(p_video),
        })

    manifest = {
        "project": str(proj),
        "edit": edit_file,
        "fps": fps,
        "total_frames": total_frames,
        "total_duration": round(total_frames / float(fps), 6),
        "part_sec_target": part_sec,
        "parts_requested": requested_parts,
        "parts": manifest_parts,
    }
    manifest_path = parts_root / "PARTS.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    return {
        "split": True,
        "manifest": str(manifest_path),
        "fps": fps,
        "count": len(manifest_parts),
        "total_dur": round(total_frames / float(fps), 3),
        "parts": manifest_parts,
    }


# Canonical alias
split_project = split_edit_into_parts


def render_parts(
    project_dir: str,
    preset: str = "fast",
    scale: Optional[float] = None,
    fps: Optional[int] = None,
    crf: Optional[int] = None,
    resume: bool = True,
) -> List[str]:
    """Render every part in `_parts/PARTS.json` as pure video-only CFR H.264 (`--no-audio`)
    for exact zero-drift single-bed concatenation. Skips already-valid parts when `resume=True`."""
    proj = Path(project_dir).resolve()
    manifest_path = proj / "_parts" / "PARTS.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Run `studio.py split` first — missing {manifest_path}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    render_py = Path(__file__).resolve().parent / "engine" / "render.py"
    eff_fps = int(fps or manifest.get("fps", 24) or 24)
    rendered: List[str] = []

    for p in manifest["parts"]:
        out_mp4 = p["video"]
        exp_dur = float(p.get("duration") or 0.0)
        if resume and os.path.isfile(out_mp4) and os.path.getsize(out_mp4) > 8192:
            actual_dur = _probe_duration(out_mp4)
            if actual_dur > 0.0 and (exp_dur <= 0.0 or abs(actual_dur - exp_dur) <= max(0.35, 2.0 / eff_fps)):
                print(f"✓ Skipping already rendered {p['name']} ({actual_dur:.2f}s) — pass --force to re-render", flush=True)
                rendered.append(out_mp4)
                continue
        cmd = [
            sys.executable,
            str(render_py),
            "video",
            "--edit",
            str(proj / manifest["edit"]),
            "--from",
            f"{p['t_from']:.6f}",
            "--to",
            f"{p['t_to']:.6f}",
            "--no-audio",
            "--preset",
            preset,
            "--fps",
            str(eff_fps),
            "--out",
            out_mp4,
        ]
        if scale is not None:
            cmd += ["--scale", str(scale)]
        if crf is not None:
            cmd += ["--crf", str(int(crf))]
        print(f"▶ Rendering {p['name']} ({p['t_from']:.3f}s -> {p['t_to']:.3f}s, {p.get('frames', '?')}f @ {eff_fps}fps, video-only)...", flush=True)
        subprocess.run(cmd, cwd=str(proj), check=True)
        rendered.append(out_mp4)
    return rendered


def join_parts_single_bed(
    project_dir: str,
    out_file: str = "master.mp4",
    audio_file: Optional[str] = None,
) -> str:
    """Concatenate rendered video-only CFR `_parts/part_XX.mp4` streams losslessly and mux ONE
    continuous single-bed `-14 LUFS` audio master (`mix.wav` or `VO.wav`) so music & loudness never seam."""
    proj = Path(project_dir).resolve()
    manifest_path = proj / "_parts" / "PARTS.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Missing {manifest_path}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    parts = manifest.get("parts") or []
    missing = [p["video"] for p in parts if not os.path.isfile(p["video"])]
    if missing:
        raise FileNotFoundError(f"Missing rendered part(s): {', '.join(missing)}")

    concat_txt = proj / "_parts" / "concat.txt"
    with open(concat_txt, "w", encoding="utf-8") as f:
        for p in parts:
            vp = os.path.abspath(p["video"]).replace("'", "'\\''")
            f.write(f"file '{vp}'\n")

    if audio_file is None:
        for cand in ("mix.wav", "VO.wav"):
            if (proj / cand).is_file():
                audio_file = str(proj / cand)
                break

    out_path = Path(out_file)
    if not out_path.is_absolute():
        out_path = proj / out_path

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_txt),
    ]
    if audio_file and os.path.isfile(audio_file):
        cmd += [
            "-i", audio_file,
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
            "-shortest",
        ]
    else:
        cmd += ["-c:v", "copy", "-an"]
    cmd += ["-movflags", "+faststart", str(out_path)]
    subprocess.run(cmd, check=True)
    dur = _probe_duration(str(out_path))
    print(f"✓ Joined {len(parts)} parts over continuous single-bed audio -> {out_path} ({dur:.1f}s)")
    return str(out_path)
