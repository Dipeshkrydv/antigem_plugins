#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""studio.py -- Deepesh Studio V4.6 (v4.6.0): one command line for the whole production.

6 Official Trained Styles (92 recipes): finance · vox (3-Mode Full-World 3D Diorama w/ ground_plane=auto,
auto_wheel & VOX QUALITY VIOLATION gate) · stickman (14-archetype multi-character) · noir (V4.2 Pure
Image-First 35mm, letterbox=0.0) · doodle (V5.1 Broadcast Cinema) · arcade (16-bit Retro + VHS/CRT).
Global Zero-Repetition Anti-Boring Law: ZERO back-to-back repeated transitions (no A->B->A ping-pong),
camera moves (6 rotating 3D diorama paths), layouts, hero sides, or item entrances (ANTI-REPETITION gate).

Run every step from inside a PROJECT folder OR pass `--project <dir>` to any command:

  python studio.py new  ~/videos/my_video          make a project (links engine, fonts, sounds; copies templates)
  python studio.py install-skill [--check|--sync-plugin] install/sync SKILL.md, rules, sub-skills & AntiGem plugin
  python studio.py trends [--style S] [--read]     live trending topic search + deep article reader + Antigravity brief ($0)
  python studio.py read-topic "<topic or URL>"     read full facts on any topic/URL -> TOPIC_RESEARCH.md + JSON
  python studio.py doctor                          full V4.6 system, shaper, 6 styles, fonts, Nano Banana & audio diagnostic
  python studio.py script-audit [LINES.tsv]        0-100 viral hook, pacing & 7-act retention audit
  python studio.py direct [--style finance]        intelligent Script -> Story Analysis -> SHOTS.json + EDIT.json
  python studio.py character [--list|--prompt ...] universal 14-archetype Character & Multi-Cast Designer -> CAST.json
  python studio.py voice   [--voice anuj]          LINES.tsv  -> VO.wav, VO.tsv, WORDS.tsv   (Cartesia / Edge-TTS)
  python studio.py sync    [--lang hi] [--whisper-model auto]  0.0ms Whisper + 2ms acoustic onset lock (VO <-> WORDS <-> EDIT)
  python studio.py sync-audit [--edit EDIT.json]   verify 0.0ms visual == voice == SFX word-onset alignment parity
  python studio.py voice-polish <cmd> [args]       voice cleanup, silence trim, filler surgery, audit & -14 LUFS mastering
  python studio.py remove-silence <in> [--out X]   NeuralFalcon PyDub / Librosa / NumPy silence remover + optional --enhance
  python studio.py voice-director [args]           expressive beat-by-beat Cartesia Sonic 3.6 humanized voiceover director
  python studio.py sfx-spot <vo.wav|vid.mp4> ...   precision voice/cut-driven multi-layer SFX spotting + ducked BGM mixer
  python studio.py sfx-index [--sfx-dir DIR]       build acoustic transient/peak/RMS index for audio/sfx/
  python studio.py ref-audio extract|compare ...   extract & match any creator's vocal EQ, pacing & mix DNA
  python studio.py plan    [--style S] [--pace]    how many images, of what kind, for which line -> PLAN.md
  python studio.py lint                            reject duplicate / repetitive / under-covered shot lists BEFORE Flow
  python studio.py prompts                         SHOTS.json -> ELEMENTS.tsv + PROMPTS.md   (lints first, then writes prompts)
  python studio.py harvest [folder]                autonomously ingest & map downloaded assets into elements/raw/
  python studio.py generate --mode agent|standard [--status|--regen N]  Option 1: Google Flow DeepX MCP (alias: `assets`)
  python studio.py loop-manifest [--style S] [--aspect A]               Option 2: Anti-Gravity Agent Loop manifest
  python studio.py consistency [--style-ref IMG]   V4.6 Cutout Edge Scanner (BOXY_CHOPPED/MAGENTA_BLEED/JAGGED_HALO) + audit
  python studio.py key                             cut-outs + asset sheets (split into objects) -> elements/cut
  python studio.py mix     [cues.tsv] [--no-bgm] [--no-sfx]  cues.tsv + VO.wav -> mix.wav  (-14 LUFS; optional BGM/SFX off)
  python studio.py index-audio                     rebuild calibrated audio/CATALOG.tsv (durations, peaks, loudness offsets)
  python studio.py check   [--edit EDIT.json]      validate EDIT.json (ANTI-REPETITION, VOX QUALITY, cues, slots, missing art)
  python studio.py qc      [--edit EDIT.json]      overlay-landing visual QC contact sheet
  python studio.py pacing  [--edit EDIT.json]      hook <= 2.0s / body <= 3.5s hold pacing auditor
  python studio.py sheet   [--every 6]             contact sheet of the whole edit -> _stills/sheet.jpg
  python studio.py still 12.5 40                   exact frames -> _stills/
  python studio.py preview                         fast 960x540 draft -> preview.mp4
  python studio.py render  [--fast|--turbo|--1080p] final video -> master.mp4 (fast=720p HD mobile default, 1080p=full)
  python studio.py split   [--part-sec 120 | --parts N] split long-form EDIT.json into low-RAM chapter chunks
  python studio.py join    [--out master.mp4]      losslessly join parts over ONE continuous -14 LUFS audio bed
  python studio.py styles [--doc|--lint]           list styles; --doc writes STYLES.md, --lint checks the 6 official specs
  python studio.py recipes <style> [recipe ...]    show scene templates from a style's engine (paste into EDIT.json)
  python studio.py selftest [--quick]              test every V4.6 feature on THIS machine (phone or laptop)
  python studio.py guard [reset]                   Flow pacing status / clear the pause after an unusual-activity stop
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.realpath(__file__))
CORE = os.path.join(ROOT, "core")
PY = sys.executable

# Metadata / diagnostic commands that must NEVER trigger auto pip-install
META_CMDS = frozenset({
    "new", "install-skill", "install_skill", "sync-skills", "sync_skills",
    "trends", "read-topic", "read_topic", "styles", "recipes", "doctor", "guard", "script-audit", "script_audit",
    "voice-polish", "voice_polish", "enhance-voice", "enhance_voice",
    "remove-silence", "remove_silence", "trim-silence", "trim_silence",
    "voice-director", "voice_director", "humanize-voice", "humanize_voice",
    "sfx-spot", "sfx_spot", "sfx-index", "sfx_index", "ref-audio", "ref_audio",
    "help", "-h", "--help",
})
# Commands whose first positional arg is NOT a project folder to chdir into
NO_POS_CHDIR = frozenset({
    "new", "install-skill", "install_skill", "sync-skills", "sync_skills",
    "trends", "read-topic", "read_topic", "harvest", "collect", "styles", "recipes", "doctor", "selftest",
    "index-audio", "index_audio",
    "voice-polish", "voice_polish", "enhance-voice", "enhance_voice",
    "remove-silence", "remove_silence", "trim-silence", "trim_silence",
    "voice-director", "voice_director", "humanize-voice", "humanize_voice",
    "sfx-spot", "sfx_spot", "sfx-index", "sfx_index", "ref-audio", "ref_audio",
})


def is_mobile() -> bool:
    """Detects whether running on an Android / Termux / AntiGem mobile environment."""
    return (
        os.environ.get("IS_MOBILE") in ("1", "true", "True")
        or os.environ.get("ANDROID_ROOT") is not None
        or os.environ.get("ANDROID_DATA") is not None
        or os.path.exists("/data/data/com.termux")
        or os.environ.get("TERMUX_VERSION") is not None
        or os.environ.get("ANTIGEM_MOBILE") is not None
    )


def ensure_prerequisites(cmd: str | None = None) -> None:
    """Guarantees required libraries and ffmpeg are installed before running heavy studio tasks."""
    if cmd in META_CMDS:
        return
    missing = []
    for mod in ("PIL", "numpy", "scipy", "soundfile"):
        try:
            __import__(mod)
        except ImportError:
            missing.append("pillow" if mod == "PIL" else mod)
    if missing:
        if is_mobile():
            print(
                f"⚠ [Prerequisites Notice] Missing: {', '.join(missing)}.\n"
                "  To install on Android / Termux run:\n"
                "    pkg install -y python-numpy python-scipy && pip install pillow soundfile",
                flush=True,
            )
        else:
            print(
                f"📦 [Auto-Install] Missing required dependencies: {', '.join(missing)}. Installing now...",
                flush=True,
            )
            try:
                subprocess.run([PY, "-m", "pip", "install", "--break-system-packages", *missing], check=True)
            except (subprocess.SubprocessError, OSError):
                try:
                    subprocess.run([PY, "-m", "pip", "install", *missing], check=False)
                except OSError as exc:
                    print(f"⚠ [Auto-Install] Could not invoke pip ({exc}). Please install: {', '.join(missing)}", flush=True)
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        try:
            import static_ffmpeg
            static_ffmpeg.add_paths()
        except (ImportError, OSError, Exception):
            pass
    missing_bins = [b for b in ("ffmpeg", "ffprobe") if not shutil.which(b)]
    if missing_bins:
        hint = (
            "pkg install ffmpeg" if is_mobile()
            else ("brew install ffmpeg" if sys.platform == "darwin" else "apt install ffmpeg (or install FFmpeg on PATH)")
        )
        print(
            f"⚠ [Prerequisites Warning] Missing required binary: {', '.join(missing_bins)}.\n"
            f"  Audio mixing, voice mastering, and video rendering require FFmpeg ({hint}).",
            flush=True,
        )


def _cues_is_stub(path: str = "cues.tsv") -> bool:
    """True only when cues.tsv is missing, marked with `# STUB`, has <= 1 non-comment line
    (empty / header-only), or is an untouched copy of templates/v2/cues.tsv.
    Never treats a valid custom 2-5 line cues.tsv as a stub."""
    if not os.path.exists(path):
        return True
    try:
        with open(path, encoding="utf-8") as f:
            raw_lines = f.readlines()
    except OSError:
        return True

    # Explicit stub/template marker in comments
    for ln in raw_lines:
        s = ln.lstrip()
        if s.startswith("#") and ("STUB" in s.upper() or "TEMPLATE" in s.upper()):
            return True

    non_comment = [ln.strip() for ln in raw_lines if ln.strip() and not ln.lstrip().startswith("#")]
    if len(non_comment) <= 1:
        return True

    # Untouched bundled starter template copied by `studio.py new`
    tpl_cues = os.path.join(ROOT, "templates", "v2", "cues.tsv")
    if os.path.isfile(tpl_cues):
        try:
            with open(tpl_cues, encoding="utf-8") as tf:
                tpl_norm = [ln.strip() for ln in tf.readlines() if ln.strip() and not ln.lstrip().startswith("#")]
            if non_comment == tpl_norm:
                return True
        except OSError:
            pass
    return False


def _extract_project_flag(argv: list[str]) -> tuple[str | None, list[str]]:
    """Extract `--project <dir>` or `--project=<dir>` from ANY position in argv."""
    proj: str | None = None
    cleaned: list[str] = []
    i = 0
    n = len(argv)
    while i < n:
        tok = argv[i]
        if tok == "--project":
            if i + 1 >= n:
                sys.exit("✗ --project requires a directory path")
            proj = argv[i + 1]
            i += 2
            continue
        if tok.startswith("--project="):
            proj = tok.split("=", 1)[1]
            if not proj:
                sys.exit("✗ --project= requires a non-empty directory path")
            i += 1
            continue
        cleaned.append(tok)
        i += 1
    return proj, cleaned


def _extract_edit_arg(rest: list[str]) -> str:
    """Return `--edit <file>` (or `--edit=<file>` or positional `.json`) if given, else `EDIT.json`."""
    for i, tok in enumerate(rest):
        if tok == "--edit" and i + 1 < len(rest):
            return rest[i + 1]
        if tok.startswith("--edit="):
            val = tok.split("=", 1)[1]
            if val:
                return val
    for tok in rest:
        if not tok.startswith("-") and tok.endswith(".json") and os.path.isfile(tok):
            return tok
    return "EDIT.json"


def _has_flag(rest: list[str], flag: str) -> bool:
    return any(x == flag or x.startswith(f"{flag}=") for x in rest)


def _find_positional(rest: list[str], value_flags: set[str]) -> str | None:
    """Return the first positional (non-flag, non-flag-value) token in `rest`, or None."""
    skip_next = False
    for tok in rest:
        if skip_next:
            skip_next = False
            continue
        if tok in value_flags:
            skip_next = True
            continue
        if tok.startswith("-"):
            continue
        return tok
    return None


def _filter_legacy_flow_args(rest: list[str]) -> list[str]:
    """Keep only CLI arguments supported by legacy `core/flow_safe.py`."""
    drop_bool = {"--no-lint", "--legacy", "--agent", "--standard", "--allow-paid-api"}
    drop_val = {"--mode", "--thinking-level", "--resolution", "--provider", "--style-lock", "--max-wait", "--engine"}
    out: list[str] = []
    skip_next = False
    for tok in rest:
        if skip_next:
            skip_next = False
            continue
        if tok in drop_bool:
            continue
        if tok in drop_val:
            skip_next = True
            continue
        if any(tok.startswith(f"{f}=") for f in drop_val):
            continue
        out.append(tok)
    return out


def _strip_engine_flag(rest: list[str]) -> tuple[str | None, list[str]]:
    """Extract `--engine <val>` or `--engine=<val>` cleanly from `rest`."""
    eng_val: str | None = None
    out: list[str] = []
    i = 0
    while i < len(rest):
        tok = rest[i]
        if tok == "--engine" and i + 1 < len(rest):
            eng_val = rest[i + 1]
            i += 2
            continue
        if tok.startswith("--engine="):
            eng_val = tok.split("=", 1)[1]
            i += 1
            continue
        out.append(tok)
        i += 1
    return eng_val, out


def run(*args: str) -> None:
    r = subprocess.run([PY, *args])
    if r.returncode:
        sys.exit(r.returncode)


def new(path: str) -> None:
    path = os.path.abspath(os.path.expanduser(path))
    os.makedirs(os.path.join(path, "elements", "raw"), exist_ok=True)
    os.makedirs(os.path.join(path, "elements", "cut"), exist_ok=True)
    # Link ONLY the runtime engine dirs & CLI entry script (no broken CHARACTER_MODE.md or 6 redundant 60 KB rule files)
    for name in ("core", "fonts", "audio", "styles", "skills", "hooks", "studio.py"):
        dst, src = os.path.join(path, name), os.path.join(ROOT, name)
        if os.path.lexists(dst) or not os.path.exists(src):
            continue
        try:
            os.symlink(src, dst)
        except (OSError, NotImplementedError):          # Windows without symlink rights: copy instead
            shutil.copytree(src, dst) if os.path.isdir(src) else shutil.copy2(src, dst)
    c_src = os.path.join(ROOT, ".claude", "settings.json")
    if os.path.exists(c_src):
        claude_dir = os.path.join(path, ".claude")
        os.makedirs(claude_dir, exist_ok=True)
        c_dst = os.path.join(claude_dir, "settings.json")
        if not os.path.exists(c_dst):
            shutil.copy2(c_src, c_dst)
    tpl = os.path.join(ROOT, "templates", "v2")
    if os.path.exists(tpl):
        for f in os.listdir(tpl):
            dst = os.path.join(path, f)
            if not os.path.exists(dst):
                with open(os.path.join(tpl, f), encoding="utf-8") as a, open(dst, "w", encoding="utf-8") as b:
                    b.write(a.read())
    print(
        f"✓ project ready: {path}\n"
        "  next: write LINES.tsv, then run `python studio.py direct --project .` or `python studio.py voice`"
    )


def split_sheet(img, names: list[str], grid: str):
    """Split one keyed multi-object sheet into separate cut-outs, in reading order using cy cluster sorting."""
    import numpy as np
    from scipy import ndimage
    from PIL import Image

    parts_g = grid.lower().split("x")
    if len(parts_g) != 2:
        return []
    rows, cols = int(parts_g[0]), int(parts_g[1])
    if rows <= 0 or cols <= 0:
        return []

    a = np.asarray(img)[..., 3] > 100
    merged = ndimage.binary_dilation(a, iterations=max(4, img.width // 55))   # join fragments of one object
    lab, n = ndimage.label(merged)
    if n == 0:
        return []

    sum_fn = getattr(ndimage, "sum_labels", ndimage.sum)
    areas = sum_fn(np.ones_like(lab), lab, range(1, n + 1))
    keep = [i + 1 for i in np.argsort(areas)[::-1][:len(names)] if areas[i] > 0.004 * a.size]
    if len(keep) < len(names):      # objects touched / one missing: refuse rather than mislabel
        return []

    boxes = ndimage.find_objects(lab)
    objs = []
    for lbl in keep:
        sl = boxes[lbl - 1]
        cy = (sl[0].start + sl[0].stop) / 2.0
        cx = (sl[1].start + sl[1].stop) / 2.0
        objs.append((cy, cx, lbl))

    # Cluster by vertical centroid `cy` (largest vertical gaps separate rows cleanly, even if shifted!)
    objs.sort(key=lambda t: t[0])
    ordered_labels: list[int] = []
    if rows > 1 and len(objs) >= rows:
        gaps = [(objs[k + 1][0] - objs[k][0], k + 1) for k in range(len(objs) - 1)]
        gaps.sort(key=lambda x: x[0], reverse=True)
        splits = sorted(idx for _, idx in gaps[:rows - 1])
        prev = 0
        for sp in [*splits, len(objs)]:
            cluster = sorted(objs[prev:sp], key=lambda t: t[1])
            ordered_labels.extend(lbl for _, _, lbl in cluster)
            prev = sp
    else:
        cluster = sorted(objs, key=lambda t: t[1] if cols > 1 else t[0])
        ordered_labels = [lbl for _, _, lbl in cluster]

    arr = np.asarray(img)
    out = []
    for name, i in zip(names, ordered_labels):
        sl = boxes[i - 1]
        piece = arr[sl].copy()
        piece[..., 3] = np.where(lab[sl] == i, piece[..., 3], 0)
        out.append((name, Image.fromarray(piece)))
    return out


def _index_raw_images(raw_dir: str = "elements/raw") -> tuple[dict[str, str], dict[str, str]]:
    """Scan `elements/raw/` case-insensitively for image files > 512 bytes.
    Returns (exact_stem_map, lower_stem_map) preferring .png > .jpg > .jpeg > .webp."""
    ext_prio = {".png": 0, ".jpg": 1, ".jpeg": 2, ".webp": 3}
    exact: dict[str, tuple[int, str]] = {}
    lower: dict[str, tuple[int, str]] = {}
    if not os.path.isdir(raw_dir):
        return {}, {}
    for fn in sorted(os.listdir(raw_dir)):
        if fn.startswith("."):
            continue
        stem, ext = os.path.splitext(fn)
        el = ext.lower()
        if el not in ext_prio:
            continue
        full = os.path.join(raw_dir, fn)
        try:
            if not os.path.isfile(full) or os.path.getsize(full) <= 512:
                continue
        except OSError:
            continue
        pr = ext_prio[el]
        if stem not in exact or pr < exact[stem][0]:
            exact[stem] = (pr, full)
        sl = stem.lower()
        if sl not in lower or pr < lower[sl][0]:
            lower[sl] = (pr, full)
    return ({k: v[1] for k, v in exact.items()}, {k: v[1] for k, v in lower.items()})


def key_props() -> None:
    if not os.path.exists("ELEMENTS.tsv"):
        sys.exit("✗ Missing ELEMENTS.tsv — run `python studio.py prompts` first.")
    sys.path.insert(0, CORE)
    from key import extract

    with open("ELEMENTS.tsv", encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    os.makedirs("elements/cut", exist_ok=True)
    exact_map, lower_map = _index_raw_images("elements/raw")

    for r in rows:
        kind = (r.get("kind") or "").strip().lower()
        if kind not in ("prop", "asset", "sheet"):
            continue
        n = (r.get("name") or r.get("id") or "").strip()
        if not n:
            continue
        src = exact_map.get(n) or lower_map.get(n.lower())
        if not src:
            print(f"  · {n}: not generated yet (or <= 512 byte stub)")
            continue
        img, how = extract(src)
        if kind in ("prop", "asset"):
            img.save(f"elements/cut/{n}.png")
            print(f"  ✓ {n} ({how})")
            continue
        # kind == "sheet"
        parts_raw = (r.get("parts") or "").strip()
        if "|" not in parts_raw:
            print(f"  ⚠ sheet {n}: malformed parts {parts_raw!r} (expected 'a,b,c,d|2x2') — skipping")
            continue
        names_s, grid_s = parts_raw.split("|", 1)
        names = [x.strip() for x in names_s.split(",") if x.strip()]
        grid_parts = grid_s.strip().lower().split("x")
        if not names or len(grid_parts) != 2 or not all(gp.isdigit() and int(gp) > 0 for gp in grid_parts):
            print(f"  ⚠ sheet {n}: malformed parts/grid {parts_raw!r} — skipping")
            continue
        pieces = split_sheet(img, names, grid_s.strip())
        for name, piece in pieces:
            piece.save(f"elements/cut/{name}.png")
        got = [p[0] for p in pieces]
        miss = [x for x in names if x not in got]
        print(
            f"  ✓ sheet {n}: {len(got)}/{len(names)} objects -> {' '.join(got)}"
            + (f"   ⚠ not separated: {' '.join(miss)} (regenerate the sheet: python studio.py generate --regen {n})" if miss else "")
        )


def _guard_template_shots(shots: str = "SHOTS.json") -> None:
    """`new` copies the sample project (Kathmandu 1846: bg_kot_night, ct_khukuri ...). If the user wrote their
    own LINES.tsv but SHOTS.json is still that sample, every generated asset would be a dummy that has
    nothing to do with the voice-over. Stop with a clear message instead of rendering the wrong video."""
    if not os.path.exists(shots):
        return
    sys.path.insert(0, CORE)
    from auto_edit import TEMPLATE_NAMES

    try:
        with open(shots, encoding="utf-8") as f:
            names = {x.get("name") for x in json.load(f).get("shots", [])}
    except Exception:
        return
    leaked = sorted(n for n in names if n in TEMPLATE_NAMES)
    if not leaked:
        return
    tpl_lines = os.path.join(ROOT, "templates", "v2", "LINES.tsv")
    try:
        with open("LINES.tsv", encoding="utf-8") as f1, open(tpl_lines, encoding="utf-8") as f2:
            same = f1.read().strip() == f2.read().strip()
    except Exception:
        same = False
    if same:        # running the bundled sample on purpose
        return
    sys.exit(
        f"✗ {shots} is still the SAMPLE shot list from the template ({', '.join(leaked)}), but LINES.tsv is your "
        "own script.\n  Those dummy images do not match your voice-over. Write SHOTS.json for YOUR script: "
        "run `python studio.py direct` or `python studio.py plan`, then one shot per beat with \"line\" (the VO line id) "
        "and \"cue\" (the spoken word it lands on)."
    )


def _ensure_edit_ready(edit_path: str = "EDIT.json") -> None:
    sys.path.insert(0, CORE)
    import auto_edit

    if auto_edit.is_edit_stub(edit_path, "SHOTS.json") and os.path.exists("SHOTS.json"):
        print(f"{edit_path} is unpopulated or template stub -> auto-choreographing from SHOTS.json + VO...")
        auto_edit.build_auto_edit("SHOTS.json", edit_path)


def _run_mix_once(rest: list[str], allow_missing_vo_for_meta: bool = True) -> None:
    """Invoke `core/mix.py` cleanly in a single pass without double-running `--autocues`
    and without forcing `cues.tsv` when the user supplied a custom `.tsv` file."""
    if allow_missing_vo_for_meta and (_has_flag(rest, "--selfcheck") or _has_flag(rest, "--index-audio")):
        run(os.path.join(CORE, "mix.py"), *rest)
        return

    has_vo = _has_flag(rest, "--vo")
    if not has_vo and not os.path.exists("VO.wav"):
        sys.exit("mix needs VO.wav -- run `python studio.py voice` first")

    mix_val_flags = {"--vo", "--lines", "--words", "--out", "--dur", "--dip", "--style", "--edit", "--index-audio"}
    user_cues = _find_positional(rest, mix_val_flags)
    cmd_args: list[str] = []

    if user_cues is None:
        cmd_args.append("cues.tsv")
        if not _has_flag(rest, "--autocues") and _cues_is_stub("cues.tsv"):
            print("cues.tsv unpopulated or missing -> auto-generating rich sound design cues (BGM + Foley SFX)...")
            cmd_args.append("--autocues")

    if not has_vo:
        cmd_args += ["--vo", "VO.wav"]
    if not _has_flag(rest, "--lines") and os.path.exists("VO.tsv"):
        cmd_args += ["--lines", "VO.tsv"]
    if not _has_flag(rest, "--words") and os.path.exists("WORDS.tsv"):
        cmd_args += ["--words", "WORDS.tsv"]
    if not _has_flag(rest, "--out"):
        cmd_args += ["--out", "mix.wav"]

    cmd_args.extend(rest)
    run(os.path.join(CORE, "mix.py"), *cmd_args)


def run_autopilot(args: list[str]) -> None:
    """Execute the full V4.6 (v4.6.0) production pipeline in ONE single command with zero loop/deliberation."""
    ap = argparse.ArgumentParser(description="1-Step Autopilot Production Pipeline")
    ap.add_argument("--voice", default="anuj")
    ap.add_argument("--lang", default="hi")
    ap.add_argument("--parallel", type=int, default=2)
    ap.add_argument("--edit", default="EDIT.json")
    ap.add_argument("--preview-only", action="store_true")
    ap.add_argument("--fast", action="store_true")
    ap.add_argument("--turbo", action="store_true")
    ap.add_argument("--1080p", "--full", dest="full_hd", action="store_true")
    ap.add_argument("--agent", action="store_true", help="Generate assets with Google Flow Agent Mode (<=24 prompts per part)")
    ap.add_argument("--standard", action="store_true", help="Generate assets without Agent Mode (auto Agent fallback)")
    ap.add_argument("--mode", choices=["agent", "standard"], default=None)
    ap.add_argument("--no-bgm", "--no-music", dest="no_bgm", action="store_true", help="omit background music bed")
    ap.add_argument("--no-sfx", dest="no_sfx", action="store_true", help="omit sound effects")
    ap.add_argument("--legacy", action="store_true", help="old flow_safe / 8792 bridge path")
    a, extra_render_args = ap.parse_known_args(args)

    eng = os.path.join(CORE, "engine", "render.py")
    print("▶ [1/6] Voiceover synthesis (LINES.tsv -> VO.wav + VO.tsv + WORDS.tsv)...", flush=True)
    need_voice = (
        os.path.exists("LINES.tsv")
        and (
            not os.path.exists("VO.wav")
            or not os.path.exists("VO.tsv")
            or not os.path.exists("WORDS.tsv")
            or os.path.getmtime("LINES.tsv") > os.path.getmtime("VO.wav") + 0.5
        )
    )
    if need_voice:
        run(os.path.join(CORE, "voice.py"), "--voice", a.voice, "--lang", a.lang)
    elif os.path.exists("VO.wav"):
        print("  ✓ VO.wav, VO.tsv & WORDS.tsv up to date")

    print("▶ [2/6] Building & auto-healing Google Flow prompts (SHOTS.json -> ELEMENTS.tsv)...", flush=True)
    _guard_template_shots()
    run(os.path.join(CORE, "prompt_engine.py"), "SHOTS.json")

    mode = "agent" if a.agent else "standard" if a.standard else (a.mode or os.environ.get("FLOW_GENERATION_MODE"))
    if a.legacy:
        print(f"▶ [3/6] Generating visual assets via legacy flow_safe (--parallel {a.parallel})...", flush=True)
        run(os.path.join(CORE, "flow_safe.py"), "--parallel", str(a.parallel))
    else:
        print(f"▶ [3/6] Generating visual assets via DeepX Google Flow engine ({mode or 'mode not chosen'})...", flush=True)
        run(os.path.join(CORE, "deepx_assets.py"), *(["--mode", mode] if mode else []))

    print("▶ [4/6] Keying transparent cutouts (elements/raw -> elements/cut)...", flush=True)
    key_props()

    print(f"▶ [5/6] Verifying / auto-choreographing {a.edit}...", flush=True)
    _ensure_edit_ready(a.edit)
    run(eng, "check", "--edit", a.edit)

    print("▶ [6/6] Mixing broadcast audio (-14 LUFS) & rendering final video...", flush=True)
    if os.path.exists("VO.wav") and (not os.path.exists("mix.wav") or _cues_is_stub("cues.tsv") or a.no_bgm or a.no_sfx):
        mix_flags = ["--edit", a.edit] + (["--no-bgm"] if a.no_bgm else []) + (["--no-sfx"] if a.no_sfx else [])
        _run_mix_once(mix_flags, allow_missing_vo_for_meta=False)
    render_flags = (
        ["--edit", a.edit]
        + (["--fast"] if a.fast else [])
        + (["--turbo"] if a.turbo else [])
        + (["--1080p"] if a.full_hd else [])
        + extra_render_args
    )
    run(eng, "preview" if a.preview_only else "video", *render_flags)


def _cmd_split(rest: list[str]) -> None:
    ap = argparse.ArgumentParser(prog="studio.py split", description="Split long-form EDIT.json into low-RAM parts")
    ap.add_argument("--edit", default="EDIT.json")
    ap.add_argument("--part-sec", dest="part_sec", type=float, default=120.0)
    ap.add_argument("--min-part-sec", dest="min_part_sec", type=float, default=35.0)
    ap.add_argument("--parts", type=int, default=None, help="Split explicitly into N frame-quantized parts")
    ap.add_argument("--render", action="store_true", help="Also render all split chapter chunks immediately")
    ap.add_argument("--force", action="store_true", help="Re-render existing chapter parts instead of resuming")
    ap.add_argument("--preset", default="fast")
    ap.add_argument("--scale", type=float, default=None)
    ap.add_argument("--fps", type=int, default=None)
    ap.add_argument("--crf", type=int, default=None)
    a = ap.parse_args(rest)

    sys.path.insert(0, CORE)
    import parts

    res = parts.split_edit_into_parts(
        os.getcwd(),
        edit_file=a.edit,
        part_sec=a.part_sec,
        min_part_sec=a.min_part_sec,
        parts=a.parts,
    )
    if not res.get("split"):
        print(f"ℹ No split needed: {res.get('reason')} (total {res.get('total_dur')}s)")
        return
    print(f"✓ Split {res['total_dur']}s into {res['count']} part(s) @ {res.get('fps', 24)}fps -> {res['manifest']}")
    for pinfo in res["parts"]:
        print(f"  · {pinfo['name']}: {pinfo['t_from']:.3f}s -> {pinfo['t_to']:.3f}s ({pinfo['duration']:.3f}s, {pinfo.get('frames', '?')}f, {len(pinfo['scene_indices'])} scenes)")
    if a.render:
        parts.render_parts(os.getcwd(), preset=a.preset, scale=a.scale, fps=a.fps, crf=a.crf, resume=not a.force)


def _cmd_join(rest: list[str]) -> None:
    ap = argparse.ArgumentParser(prog="studio.py join", description="Join split chapter chunks over ONE continuous -14 LUFS bed")
    ap.add_argument("--out", default="master.mp4")
    ap.add_argument("--audio", default=None)
    a = ap.parse_args(rest)

    sys.path.insert(0, CORE)
    import parts

    parts.join_parts_single_bed(os.getcwd(), out_file=a.out, audio_file=a.audio)


def _cmd_doctor(rest: list[str]) -> None:
    """Print a clean, honest V4.6 (v4.6.0) diagnostic report for this machine."""
    strict = "--strict" in rest
    issues: list[str] = []

    print("=" * 72)
    print("DEEPESH STUDIO V4.6 (v4.6.0) — SYSTEM & ENGINE DOCTOR")
    print("=" * 72)

    # 1. Python & Platform
    mode_lbl = "Android/Termux Mobile" if is_mobile() else "Desktop"
    print(f"  [OK]   Python          : {sys.version.split()[0]} ({platform.platform()}) | CPUs: {os.cpu_count()} | Mode: {mode_lbl}")

    # 2. Core Python packages (Pillow, NumPy, SciPy, SoundFile, OpenCV)
    pil_ver = None
    try:
        import PIL
        from PIL import features as pil_features
        pil_ver = getattr(PIL, "__version__", "unknown")
        raqm_ok = bool(pil_features.check("raqm"))
        print(f"  [OK]   Pillow          : {pil_ver} (libraqm={'yes' if raqm_ok else 'no'})")
    except ImportError:
        raqm_ok = False
        issues.append("Pillow not installed")
        print("  [FAIL] Pillow          : MISSING (pip install pillow)")

    for mod, pkg, optional in (
        ("numpy", "numpy", False),
        ("scipy", "scipy", False),
        ("soundfile", "soundfile", False),
        ("cv2", "opencv-python-headless", True),
    ):
        try:
            m = __import__(mod)
            ver = getattr(m, "__version__", "installed")
            print(f"  [OK]   {mod:15s} : {ver}")
        except ImportError:
            tag = "[OPT] " if optional else "[FAIL]"
            if not optional:
                issues.append(f"{mod} not installed")
            print(f"  {tag} {mod:15s} : not installed (pip install {pkg})")

    # 3. FFmpeg / ffprobe
    ff = shutil.which("ffmpeg")
    fp = shutil.which("ffprobe")
    if ff and fp:
        ff_ver = ""
        try:
            out = subprocess.check_output([ff, "-version"], text=True, stderr=subprocess.STDOUT, timeout=5)
            ff_ver = out.splitlines()[0].strip() if out else ""
        except Exception:
            ff_ver = ff
        print(f"  [OK]   FFmpeg/ffprobe  : {ff_ver}")
    else:
        issues.append("ffmpeg/ffprobe missing")
        print(f"  [FAIL] FFmpeg/ffprobe  : ffmpeg={'ok' if ff else 'MISSING'}, ffprobe={'ok' if fp else 'MISSING'}")

    # 4. Complex Devanagari Shaping (Pillow RAQM or FFmpeg libass)
    try:
        sys.path.insert(0, os.path.join(CORE, "engine"))
        import kit
        if kit.HAS_COMPLEX_SHAPING:
            backend = "libraqm" if kit.RAQM_OK else "ffmpeg-libass"
            print(f"  [OK]   Complex Shaping : READY (backend={backend}; Hindi/Devanagari conjuncts supported)")
        else:
            issues.append("Complex Devanagari shaping unavailable (need libraqm or ffmpeg libass)")
            print("  [FAIL] Complex Shaping : MISSING (install libraqm or FFmpeg with libass)")
    except Exception as exc:
        issues.append(f"kit import failed: {exc}")
        print(f"  [FAIL] Complex Shaping : kit import error ({exc})")

    # 5. Voiceover Engines (Cartesia + Edge-TTS)
    has_cartesia = bool(os.environ.get("CARTESIA_API_KEY"))
    c_status = "SET (ready)" if has_cartesia else "NOT SET (set CARTESIA_API_KEY for Sonic 3.6 neural VO)"
    print(f"  [{'OK' if has_cartesia else 'INFO':4s}] Cartesia Key    : {c_status}")

    edge_py = importlib.util.find_spec("edge_tts") is not None
    edge_cli = shutil.which("edge-tts") is not None
    if edge_py or edge_cli:
        parts_e = [p for p, ok in (("python edge_tts", edge_py), ("edge-tts CLI", edge_cli)) if ok]
        print(f"  [OK]   Edge-TTS ($0)   : available ({', '.join(parts_e)})")
    else:
        print("  [OPT]  Edge-TTS ($0)   : not installed (optional free TTS fallback: pip install edge-tts)")

    # 6. Nano Banana 3 Flow + Direct API Readiness
    try:
        sys.path.insert(0, CORE)
        import nano_banana
        caps = nano_banana.capabilities()
        chain = " -> ".join(caps.get("flow_fallback_chain") or [])
        print(f"  [OK]   Nano Banana ($0): {caps.get('flow_model')} via DeepX Google Flow (cascade: {chain})")
        api_ready = bool(caps.get("direct_api_ready"))
        sdk_ver = caps.get("direct_api_sdk_version") or "not installed"
        key_lbl = "set" if caps.get("direct_api_has_key") else "unset"
        print(
            f"  [{'OK' if api_ready else 'INFO':4s}] Nano Banana API : "
            f"{'READY' if api_ready else 'standby'} (model={caps.get('direct_api_model')}, "
            f"GEMINI_API_KEY={key_lbl}, google-genai={sdk_ver}, cutout_mode={caps.get('recommended_cutout_mode')})"
        )
    except Exception as exc:
        issues.append(f"nano_banana check failed: {exc}")
        print(f"  [FAIL] Nano Banana     : error ({exc})")

    # 7. 6 Official Styles Lint Status
    try:
        s = _load_engine()
        probs = s.lint_official()
        n_rec = sum(len(s.RECIPES.get(st, {})) for st in s.OFFICIAL)
        if not probs:
            print(f"  [OK]   Official Styles : {len(s.OFFICIAL)}/{len(s.OFFICIAL)} PASS ({', '.join(s.OFFICIAL)}; {n_rec} recipes)")
        else:
            issues.append(f"styles lint failed ({len(probs)} issue(s))")
            print(f"  [FAIL] Official Styles : {len(probs)} issue(s) across {', '.join(s.OFFICIAL)}")
            for st, msg in probs[:5]:
                print(f"         - {st}: {msg}")
    except Exception as exc:
        issues.append(f"styles load failed: {exc}")
        print(f"  [FAIL] Official Styles : error ({exc})")

    # 8. Bundled Static-Bold Fonts Check
    fonts_dir = os.path.join(ROOT, "fonts")
    font_files_disk = 0
    if os.path.isdir(fonts_dir):
        for _, _, fns in os.walk(fonts_dir):
            font_files_disk += sum(1 for fn in fns if fn.lower().endswith((".ttf", ".otf")))
    missing_fonts = []
    try:
        s = _load_engine()
        for role, pair in s.FONT_FILES.items():
            for rel_spec in pair:
                rel = str(rel_spec).split("@", 1)[0]
                if not os.path.isfile(os.path.join(fonts_dir, rel)):
                    missing_fonts.append(f"{role}:{rel}")
    except Exception:
        pass
    if not missing_fonts and font_files_disk > 0:
        print(f"  [OK]   Bundled Fonts   : {font_files_disk} static-bold/studio font files on disk (all FONT_FILES verified)")
    else:
        issues.append(f"missing fonts: {', '.join(missing_fonts[:5])}")
        print(f"  [FAIL] Bundled Fonts   : {font_files_disk} on disk, {len(missing_fonts)} missing ({', '.join(missing_fonts[:4])})")

    # 9. Audio Catalog Check (232-file calibrated audio/CATALOG.tsv)
    audio_dir = os.path.join(ROOT, "audio")
    cat_path = os.path.join(audio_dir, "CATALOG.tsv")
    if os.path.isfile(cat_path):
        try:
            with open(cat_path, encoding="utf-8") as cf:
                cat_rows = list(csv.DictReader(cf, delimiter="\t"))
            n_total = len(cat_rows)
            n_music = sum(1 for r in cat_rows if str(r.get("file", "")).startswith("music/"))
            n_sfx = sum(1 for r in cat_rows if str(r.get("file", "")).startswith("sfx/"))
            missing_aud = [r["file"] for r in cat_rows if not os.path.isfile(os.path.join(audio_dir, r.get("file", "")))]
            if not missing_aud and n_total > 0:
                print(f"  [OK]   Audio Catalog   : {n_total} indexed files verified ({n_music} music, {n_sfx} SFX) -> audio/CATALOG.tsv")
            else:
                issues.append(f"audio catalog missing {len(missing_aud)} file(s)")
                print(f"  [WARN] Audio Catalog   : {n_total} indexed ({n_music} music, {n_sfx} SFX), {len(missing_aud)} missing on disk")
        except Exception as exc:
            issues.append(f"audio catalog unreadable: {exc}")
            print(f"  [FAIL] Audio Catalog   : read error ({exc})")
    else:
        issues.append("audio/CATALOG.tsv missing")
        print("  [FAIL] Audio Catalog   : MISSING (run `python studio.py index-audio`)")

    print("-" * 72)
    if not issues:
        print("✓ DOCTOR PASS: Deepesh Studio V4.6 (v4.6.0) is healthy and production-ready.")
    else:
        print(f"⚠ DOCTOR FOUND {len(issues)} ISSUE(S): " + "; ".join(issues))
    print("=" * 72)
    if strict and issues:
        sys.exit(1)


def main() -> None:
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help", "help"):
        print(__doc__.strip())
        sys.exit(0)

    # Parse universal `--project <dir>` / `--project=<dir>` BEFORE dispatching any subcommand
    proj_flag, argv_clean = _extract_project_flag(sys.argv[1:])
    if not argv_clean or argv_clean[0] in ("-h", "--help", "help"):
        print(__doc__.strip())
        sys.exit(0)

    cmd, rest = argv_clean[0], argv_clean[1:]
    ensure_prerequisites(cmd)

    if proj_flag is not None:
        if cmd == "new":
            if not rest:
                rest = [proj_flag]
        else:
            proj_abs = os.path.abspath(os.path.expanduser(proj_flag))
            if not os.path.isdir(proj_abs):
                sys.exit(f"✗ --project directory does not exist: {proj_abs}")
            os.chdir(proj_abs)
            print(f"📁 Working inside project directory: {proj_abs}")
    elif cmd not in NO_POS_CHDIR and rest and not rest[0].startswith("-") and os.path.isdir(rest[0]):
        proj_dir = rest.pop(0)
        os.chdir(proj_dir)
        print(f"📁 Working inside project directory: {proj_dir}")

    eng = os.path.join(CORE, "engine", "render.py")
    if cmd == "new":
        new(rest[0] if rest else "my_video")
    elif cmd in ("install-skill", "install_skill", "sync-skills", "sync_skills"):
        run(os.path.join(ROOT, "scripts", "sync_all_rules.py"), *rest)
    elif cmd == "trends":
        run(os.path.join(CORE, "trends.py"), *rest)
    elif cmd in ("read-topic", "read_topic"):
        run(os.path.join(CORE, "trends.py"), "--read", *rest)
    elif cmd == "doctor":
        _cmd_doctor(rest)
    elif cmd == "direct":
        run(os.path.join(CORE, "story_director.py"), "--project", os.getcwd(), *rest)
    elif cmd in ("script-audit", "script_audit"):
        sa_val_flags = {"--target-sec", "--lang", "--style"}
        script_pos = _find_positional(rest, sa_val_flags)
        if script_pos is None:
            script_pos = next((f for f in ("LINES.tsv", "VO.tsv", "SCRIPT.txt") if os.path.isfile(f)), None)
            if script_pos is None:
                sys.exit("✗ script-audit needs a script file (LINES.tsv, VO.tsv, or SCRIPT.txt)")
            run(os.path.join(CORE, "script_audit.py"), script_pos, *rest)
        else:
            run(os.path.join(CORE, "script_audit.py"), *rest)
    elif cmd == "consistency":
        ca_val_flags = {"--style-ref", "--out"}
        dir_pos = _find_positional(rest, ca_val_flags)
        if dir_pos is None:
            run(os.path.join(CORE, "consistency_audit.py"), os.getcwd(), *rest)
        else:
            run(os.path.join(CORE, "consistency_audit.py"), *rest)
    elif cmd == "split":
        _cmd_split(rest)
    elif cmd == "join":
        _cmd_join(rest)
    elif cmd in ("index-audio", "index_audio"):
        run(os.path.join(CORE, "mix.py"), "--index-audio", *rest)
    elif cmd in ("autopilot", "run", "build"):
        run_autopilot(rest)
    elif cmd in ("auto-edit", "auto_edit"):
        run(os.path.join(CORE, "auto_edit.py"), *rest)
    elif cmd == "voice":
        run(os.path.join(CORE, "voice.py"), *rest)
    elif cmd in ("voice-polish", "voice_polish", "enhance-voice", "enhance_voice"):
        run(os.path.join(ROOT, "skills", "voice-polish-silence", "scripts", "voice-polish.py"), *rest)
    elif cmd in ("remove-silence", "remove_silence", "trim-silence", "trim_silence"):
        run(os.path.join(ROOT, "skills", "voice-polish-silence", "scripts", "remove-silence.py"), *rest)
    elif cmd in ("voice-director", "voice_director", "humanize-voice", "humanize_voice"):
        run(os.path.join(ROOT, "skills", "humanized-voice", "scripts", "voice-director.py"), *rest)
    elif cmd in ("sfx-spot", "sfx_spot"):
        run(os.path.join(ROOT, "skills", "voice-sfx-studio", "scripts", "sfx-spotter.py"), *rest)
    elif cmd in ("sfx-index", "sfx_index"):
        run(os.path.join(ROOT, "skills", "voice-sfx-studio", "scripts", "sfx-indexer.py"), *rest)
    elif cmd in ("ref-audio", "ref_audio"):
        run(os.path.join(ROOT, "skills", "voice-sfx-studio", "scripts", "ref-audio-matcher.py"), *rest)
    elif cmd == "plan":
        run(os.path.join(CORE, "asset_planner.py"), *rest)
    elif cmd == "lint":
        run(os.path.join(CORE, "shot_lint.py"), *rest)
    elif cmd == "prompts":
        target_shots = rest[0] if rest and not rest[0].startswith("-") else "SHOTS.json"
        _guard_template_shots(target_shots)
        if "--no-lint" in rest:
            rest = [x for x in rest if x != "--no-lint"]
        elif os.path.exists(target_shots):
            run(os.path.join(CORE, "shot_lint.py"), *(rest[:1] if rest and not rest[0].startswith("-") else []), "--warn-only")
        run(os.path.join(CORE, "prompt_engine.py"), *(rest or ["SHOTS.json"]))
    elif cmd == "loop-manifest":
        run(os.path.join(CORE, "antigravity_loop.py"), *rest)
    elif cmd in ("generate", "assets"):
        _guard_template_shots()
        if os.path.exists("SHOTS.json") and "--status" not in rest and "--no-lint" not in rest:
            run(os.path.join(CORE, "shot_lint.py"), "--warn-only")
        eng_opt, rest_no_eng = _strip_engine_flag(rest)
        if eng_opt == "antigravity":
            run(os.path.join(CORE, "antigravity_loop.py"), *[x for x in rest_no_eng if x != "--no-lint"])
            print(
                "\n🚀 Option 2 (Anti-Gravity Agent Loop) ready! Run via run_workflow:\n"
                f"   ScriptPath: {os.path.join(ROOT, 'scripts', 'antigravity-bulk-loop.py')}\n"
                f"   Args: {{\"project\": \"{os.getcwd()}\", \"concurrency\": 12}}"
            )
        elif "--legacy" in rest_no_eng:
            run(os.path.join(CORE, "flow_safe.py"), *_filter_legacy_flow_args(rest_no_eng))
        else:
            run(os.path.join(CORE, "deepx_assets.py"), *[x for x in rest_no_eng if x != "--no-lint"])
    elif cmd == "character":
        run(os.path.join(CORE, "character_designer.py"), *rest)
    elif cmd == "sync":
        run(os.path.join(CORE, "voice.py"), "--sync-existing", *rest)
    elif cmd == "key":
        key_props()
    elif cmd == "mix":
        _run_mix_once(rest, allow_missing_vo_for_meta=True)
    elif cmd in ("check", "sheet", "still", "qc", "pacing", "sync-audit"):
        _ensure_edit_ready(_extract_edit_arg(rest))
        run(eng, cmd, *rest)
    elif cmd in ("preview", "render"):
        edit_arg = _extract_edit_arg(rest)
        _ensure_edit_ready(edit_arg)
        # Extract audio toggle flags so render.py doesn't reject them, and forward to core/mix.py
        no_bgm = ("--no-bgm" in rest) or ("--no-music" in rest)
        no_sfx = "--no-sfx" in rest
        render_rest = [x for x in rest if x not in ("--no-bgm", "--no-music", "--no-sfx")]
        # Auto-mix sound if VO.wav exists and mix.wav is missing (skip when --no-audio requested)
        if "--no-audio" not in render_rest and os.path.exists("VO.wav") and (
            not os.path.exists("mix.wav") or _cues_is_stub("cues.tsv") or no_bgm or no_sfx
        ):
            print("Auto-mixing broadcast audio (-14 LUFS)...")
            mix_flags = ["--edit", edit_arg] + (["--no-bgm"] if no_bgm else []) + (["--no-sfx"] if no_sfx else [])
            _run_mix_once(mix_flags, allow_missing_vo_for_meta=False)
        run(eng, "video" if cmd == "render" else cmd, *render_rest)
    elif cmd in ("harvest", "collect"):
        run(os.path.join(CORE, "flow_harvest.py"), *rest)
    elif cmd == "guard":
        run(os.path.join(CORE, "flow_guard.py"), *(rest or ["status"]))
    elif cmd == "selftest":
        run(os.path.join(CORE, "selftest.py"), *rest)
    elif cmd == "styles":
        if "--doc" in rest:
            _write_styles_doc()
        elif "--lint" in rest:
            _lint_styles()
        else:
            _list_styles()
    elif cmd == "recipes":
        _show_recipes(*rest)
    else:
        sys.exit(f"unknown command {cmd!r}\n" + __doc__)


def _load_engine():
    eng_dir = os.path.join(CORE, "engine")
    if eng_dir not in sys.path:
        sys.path.insert(0, eng_dir)
    import layouts  # noqa: F401  (order matters: layouts first so styles can register into it)
    import styles
    return styles


def _list_styles() -> None:
    s = _load_engine()
    print("Creative style engines (edit EDIT.json's \"style\" field):\n")
    for name, aliases in s.list_styles():
        rec = list(s.RECIPES.get(name, {}))
        head = s.DESIGN.get(name, "").split("\n")[0].strip() if s.DESIGN.get(name) else ""
        print(f"  {name:12}  aliases: {', '.join(aliases) or '—'}")
        if head:
            print(f"               {head}")
        if rec:
            print(f"               recipes: {', '.join(rec)}  (see `studio.py recipes {name}`)")
        print()


def _first_sentences(text: str, limit: int) -> str:
    out = ""
    for sent in text.replace("? ", "?|").replace(". ", ".|").split("|"):
        if out and len(out) + len(sent) + 1 > limit:
            break
        out = f"{out} {sent}".strip()
    return out


def _lint_styles() -> None:
    s = _load_engine()
    probs = s.lint_official()
    for st, m in probs:
        print(f"✗ {st}: {m}")
    if probs:
        sys.exit(f"{len(probs)} style-spec problem(s)")
    print(f"✓ {len(s.OFFICIAL)} official styles pass the spec lint: {', '.join(s.OFFICIAL)}")


def _write_styles_doc(path: str | None = None) -> None:
    """STYLES.md is GENERATED from styles/<name>.py, never hand-edited: the hex values, fonts and recipes in the
    docs are exactly what the renderer and prompt engine use."""
    s = _load_engine()
    path = path or os.path.join(ROOT, "STYLES.md")
    L = [
        f"# Deepesh Studio: the {len(s.OFFICIAL)} official styles",
        "",
        "> GENERATED by `python studio.py styles --doc` from `styles/<name>.py`. Do not edit by hand: change the style "
        "module and regenerate. `python studio.py styles --lint` checks every style against the contract.",
        "",
        "| # | Style | Use in SHOTS.json / EDIT.json | Aliases |",
        "|---|---|---|---|",
    ]
    canon_aliases = dict(s.list_styles())
    for i, name in enumerate(s.OFFICIAL, 1):
        c = s.canonical(name)
        alias_list = [f"`{a}`" for a in sorted(set(canon_aliases.get(c, []) + [c])) if a != name]
        L.append(f"| {i} | **{s.SPECS[name]['LABEL']}** | `\"style\": \"{name}\"` | {', '.join(alias_list)} |")
    for name in s.OFFICIAL:
        spec, st = s.SPECS[name], s.STYLES[name]
        L += ["", "---", "", f"## {spec['LABEL']}  (`{name}`)", ""]
        L += ["```text", s.DESIGN.get(name, "").strip(), "```", "", "### Palette", "",
              "| Role | Hex | Use |", "|---|---|---|"]
        for role, v in spec["PALETTE"].items():
            if isinstance(v, dict):
                L.append(f"| {role} | `{v['hex']}` | {v.get('use', '')} |")
        if spec["PALETTE"].get("rule"):
            L += ["", f"**Colour rule:** {spec['PALETTE']['rule']}"]
        T = spec.get("TYPE", {})
        max_w_str = ", ".join(f"{k} {v}" for k, v in T.get("max_words", {}).items())
        box_str = ", ".join(f"`{b}`" for b in T.get("boxes", []))
        L += [
            "", "### Typography", "",
            f"- Font roles: title `{T.get('title')}`, label `{T.get('label')}`, number `{T.get('number')}`, caption `{T.get('caption')}`"
            + (f", case: {T['case']}" if T.get("case") else ""),
            f"- Max words: {max_w_str}",
            f"- Keyword treatments: {box_str}",
        ]
        M = spec.get("MOTION", {})
        L += [
            "", "### Motion", "",
            f"- Entrances: {', '.join(M.get('entrances', []))}",
            f"- Camera: {', '.join(M.get('camera', []))}",
            f"- Transitions: {', '.join(M.get('transitions', []))}",
            f"- Never: {', '.join(M.get('never', []))}",
        ]
        pr = st["prompt"]
        L += [
            "", "### Image prompt contract (added to every Flow prompt)", "",
            f"- **Style lock:** {pr['lock']}",
            f"- **Scenes:** {pr['medium']}; {pr['clarity']}",
            f"- **Cut-outs:** {pr['asset_medium']}",
            f"- **Avoid:** {pr['negative']}",
        ]
        plan = s.plan_for(name)
        mix_str = ", ".join(f"{k} {int(v * 100)}%" for k, v in plan["mix"].items())
        L += [
            "", "### Asset plan", "",
            f"- One visual beat every {plan['beat_s']}s; mix: {mix_str}",
            f"- Scene menu: {'; '.join(plan['menu'].get('scene', []))}",
            f"- Cut-out menu: {'; '.join(plan['menu'].get('asset', []))}",
        ]
        L += [
            "", "### Recipes (scene templates; autopilot fills them from each voice line)", "",
            "| Recipe | Use for | Layout |", "|---|---|---|",
        ]
        for rn, r in s.RECIPES.get(name, {}).items():
            L.append(f"| `{rn}` | {', '.join(r.get('use_for', []))} | `{r['layout']}` |")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print(f"✓ wrote {path}")

    # Regenerate short per-style skill cards from the same source (V4.0.0)
    cards = {
        "finance": "finance_editorial.md",
        "vox": "vox_documentary.md",
        "stickman": "stickman_hybrid.md",
        "noir": "suspense_noir_crime.md",
        "doodle": "hand_drawn_doodle.md",
        "arcade": "retro_8bit_arcade.md",
    }
    skills_dir = os.path.join(ROOT, "skills")
    os.makedirs(skills_dir, exist_ok=True)
    written = 0
    for name, fn in cards.items():
        if name not in s.SPECS or name not in s.STYLES:
            continue
        spec, st = s.SPECS[name], s.STYLES[name]
        ident = (
            s.DESIGN.get(name, "").split("IDENTITY", 1)[-1].split("\n\n")[0].strip()
            if "IDENTITY" in s.DESIGN.get(name, "")
            else s.DESIGN.get(name, "").strip().split("\n")[0]
        )
        ident = " ".join(ident.split())
        pal = ", ".join(f"{r} `{v['hex']}`" for r, v in spec["PALETTE"].items() if isinstance(v, dict))
        recs = ", ".join(f"`{k}`" for k in s.RECIPES.get(name, {}))
        lk = st.get("look") or {}
        mot = spec.get("MOTION") or {}
        c_key = s.canonical(name)
        card_aliases = [f"`{a}`" for a in sorted(set(canon_aliases.get(c_key, []) + [c_key])) if a != name]
        design_full = s.DESIGN.get(name, "").strip()
        extra_cmd = (
            f"python3 studio.py direct --project projects/<name> --style {name} --visual-mode auto --aspect 16:9"
            if name == "finance"
            else f"python3 studio.py direct --project projects/<name> --style {name} --aspect 16:9"
        )
        body = [
            "---",
            f"name: {spec['LABEL']}",
            f"description: {_first_sentences(ident, 220)}",
            "version: 4.6.0",
            "---",
            "",
            f"# {spec['LABEL']} (`\"style\": \"{name}\"`)",
            "",
            "> Generated by `python studio.py styles --doc` from `styles/` — full spec in STYLES.md.",
            "",
            f"- **Aliases:** {', '.join(card_aliases) if card_aliases else f'`{name}`'}",
            f"- **Identity:** {ident}",
            f"- **Palette:** {pal}. Rule: {spec['PALETTE'].get('rule', '')}",
            f"- **Compositing & Typography:** `asset_frame={lk.get('asset_frame', 'clean')}`, "
            f"`seamless_cutouts={bool(lk.get('seamless_cutouts', False))}`, "
            f"`title_font={lk.get('title_font', 'headline')}`, "
            f"`underline_style={lk.get('underline_style', 'squiggle')}`, "
            f"`kicker_prefix={lk.get('kicker_prefix', '')!r}`",
            f"- **Motion:** entrances `{', '.join(mot.get('entrances', []))}` · transitions `{', '.join(mot.get('transitions', []))}` · camera `{', '.join(mot.get('camera', []))}`",
            f"- **Prompt lock (added to every image):** {st['prompt']['lock']}",
            f"- **Cut-out contract:** {st['prompt']['asset_medium']}",
            f"- **Recipes ({len(s.RECIPES.get(name, {}))}):** {recs}",
            f"- **Avoid:** {st['prompt']['negative']}",
            "",
            "## Full Execution Spec (Mandatory Whenever This Style Is Selected)",
            "",
            "```text",
            design_full,
            "```",
            "",
            "## Execution Pipeline (Zero-Hardcoding · Phase-1 Consistency · Parallel Sub-Agents · $0 Free-Plan Ready)",
            f"- **Direct:** `{extra_cmd}`",
            "- **Consistency Lock:** Automatically generates Phase-1 `STYLE_REF` + dynamic script-derived `CHAR_01` + recurring `LOC_01..LOC_06` at 2K (`High` thinking) and attaches multi-refs to every shot (never pruned).",
            "- **Parallel Sub-Agents & $0 Free-Plan Stack:** Fan out parallel sub-agents (`invoke_subagent` / `run_workflow`) for chapter writing, motion-graphic builds, and asset generation; runs 100% on $0 Free Edge TTS + DeepX Google Flow MCP (`Nano Banana 3 -> Pro -> 2.1 -> Anti-Gravity Loop` / `--route hybrid`) + `studio.py render --fast` (or `split --part-sec 120 --render` + `join` for 5–20+ min videos).",
        ]
        with open(os.path.join(skills_dir, fn), "w", encoding="utf-8") as f:
            f.write("\n".join(body) + "\n")
        written += 1
    print(f"✓ regenerated {written} style cards in skills/")


def _show_recipes(*args: str) -> None:
    pos = [a for a in args if not a.startswith("-")]
    style = pos[0] if pos else None
    requested = pos[1:] if len(pos) > 1 else []
    if not style:
        _list_styles()
        sys.exit("\npick a style: python studio.py recipes <name> [recipe ...]")
    s = _load_engine()
    recs = s.RECIPES.get(style) or s.RECIPES.get(s.canonical(style))
    if not recs:
        sys.exit(f"style {style!r} has no recipes (or unknown style)")
    if requested:
        for recipe in requested:
            if recipe not in recs:
                sys.exit(f"recipe {recipe!r} not in {style!r}; have: {', '.join(recs)}")
            print(f"# {style}: {recipe}\n")
            print(json.dumps(recs[recipe], ensure_ascii=False, indent=2))
            if len(requested) > 1:
                print()
        return
    print(f"# recipes in style {style!r}:\n")
    for name, body in recs.items():
        print(f"## {name}\n")
        print(json.dumps(body, ensure_ascii=False, indent=2))
        print()


if __name__ == "__main__":
    main()
