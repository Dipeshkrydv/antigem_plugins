#!/usr/bin/env python3
"""CartoonX CLI v1.1.0 - Zero-dependency project, validator, prompt compiler, mix-check, sheet & self-test tool."""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = ROOT / "templates"

REQUIRED_TSV_COLS = (
    "shot_id",
    "start_sec",
    "end_sec",
    "act",
    "audio_mode",
    "voice1_narration",
    "voice2_diegetic_foley_char",
    "music_cue",
    "camera_scale",
    "camera_move",
    "refs",
    "continuity_state",
    "prompt",
)

VALID_AUDIO_MODES = {"STORYTELLER_LEAD", "WORLD_SPEAKS", "SILENT_WEIGHT"}
VALID_SCALES = {
    "EXTREME_WIDE",
    "EYE_LEVEL_TWO_SHOT",
    "EXTREME_MACRO_REACTION",
    "OVER_THE_SHOULDER_DISCOVERY",
}
VALID_DENSITIES = {"LOW", "MEDIUM", "HIGH"}

HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
CHAR_VOCAL_RE = re.compile(
    r"(?<!\w)(?:hmm\??|eh!|uh-oh|quacks?|peeps?|giggles?|sniffles?|laughs?|sobs?|cries|cry|exhales?|sighs?|chirps?|speaks?|talks?|gasps?|chuckles?|whimpers?)(?!\w)",
    re.IGNORECASE,
)

# Phrases checked ONLY when not explicitly negated (e.g., "zero whip-zooms", "no glossy plastic").
BANNED_SLOP_PATTERNS = [
    ("whip-zoom", r"whip[- ]?zooms?"),
    ("glitch transition", r"glitch\s+transitions?"),
    ("tick-tock", r"tick[- ]?tock"),
    ("airhorn", r"airhorns?"),
    ("neon captions", r"neon\s+captions?"),
    ("turnaround grid", r"turnaround\s+(?:grid|sheet)s?"),
    ("4-panel sheet", r"4[- ]panel\s+(?:sheet|grid|turnaround)s?"),
    ("split-panel", r"split[- ]panel"),
    ("glossy plastic", r"(?:glossy|shiny)\s+plastic"),
    ("hype buzzword", r"(?:masterpiece|jaw[- ]dropping|mind[- ]blowing|breathtaking)"),
]

NEGATION_PREFIX_RE = re.compile(
    r"(?:^|[,;:.(\[])\s*(?:strictly\s+)?(?:no|zero|without|never|avoid|forbid|ban|free\s+of)(?:\s+[\w-]+){0,4}\s+$",
    re.IGNORECASE,
)

STATE_RANK = {
    "clean": 0,
    "dry_fluffy": 0,
    "dusty": 1,
    "dusty_cheek": 1,
    "damp": 2,
    "damp_muddy": 2,
    "wet": 3,
    "wet_pond": 3,
    "soaked": 4,
    "soaked_cave": 4,
    "warm_dry": 5,
    "golden_dry": 5,
}


def _read_json(path: Path) -> tuple[Any, str | None]:
    try:
        raw = path.read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as exc:
        return None, f"cannot read {path.name}: {exc}"
    try:
        return json.loads(raw), None
    except json.JSONDecodeError as exc:
        return None, f"invalid JSON in {path.name} (line {exc.lineno}, col {exc.colno}): {exc.msg}"


def _is_negated(text: str, match_start: int) -> bool:
    """Return True if an explicit negation clause directly governs the matched term."""
    window_start = max(0, match_start - 48)
    prefix = text[window_start:match_start]
    return bool(NEGATION_PREFIX_RE.search(prefix))


def _find_unnegated_slop(prompt: str) -> list[str]:
    hits: list[str] = []
    for label, pat in BANNED_SLOP_PATTERNS:
        for m in re.finditer(r"(?<!\w)" + pat + r"(?!\w)", prompt, re.IGNORECASE):
            if not _is_negated(prompt, m.start()):
                hits.append(f"{label} ('{m.group(0)}')")
                break
    return hits


def _load_tsv(path: Path) -> tuple[list[str], list[tuple[int, dict[str, str]]], list[str]]:
    errors: list[str] = []
    rows: list[tuple[int, dict[str, str]]] = []
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f, delimiter="\t")
            fieldnames = [h.strip() for h in (reader.fieldnames or []) if h is not None]
            if not fieldnames:
                return [], [], [f"SHOT_LIST.tsv has empty or missing header row: {path}"]
            missing_cols = [c for c in REQUIRED_TSV_COLS if c not in fieldnames]
            if missing_cols:
                errors.append(f"TSV_SCHEMA: SHOT_LIST.tsv missing required column(s): {missing_cols}")
            for line_no, raw_row in enumerate(reader, start=2):
                if raw_row is None:
                    continue
                if None in raw_row:
                    errors.append(
                        f"TSV_SCHEMA: line {line_no} has extra tab-separated column(s) beyond header ({len(fieldnames)} cols)."
                    )
                cleaned: dict[str, str] = {}
                non_empty = False
                for k, v in raw_row.items():
                    if k is None:
                        continue
                    val = (v or "").strip()
                    if val:
                        non_empty = True
                    cleaned[k.strip()] = val
                if not non_empty:
                    continue
                rows.append((line_no, cleaned))
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        return [], [], [f"cannot parse {path.name}: {exc}"]
    return fieldnames, rows, errors


def _validate_hex_values(obj: Any) -> list[str]:
    bad: list[str] = []
    if isinstance(obj, dict):
        for v in obj.values():
            if not (isinstance(v, str) and HEX_RE.match(v.strip())):
                bad.append(str(v))
    elif isinstance(obj, list):
        for v in obj:
            if not (isinstance(v, str) and HEX_RE.match(v.strip())):
                bad.append(str(v))
    else:
        bad.append(str(obj))
    return bad


def _is_safe_rel_ref(ref_path: str) -> bool:
    if not ref_path or ref_path.startswith(("/", "\\")):
        return False
    if re.match(r"^[A-Za-z]:[\\/]", ref_path):
        return False
    parts = Path(ref_path.replace("\\", "/")).parts
    return ".." not in parts


def _parse_bool(val: str) -> bool:
    return val.strip().lower() in {"1", "true", "yes", "y", "star", "signature"}


def _check_project(proj: Path, require_files: bool = False) -> tuple[list[str], list[str], dict[str, Any]]:
    errors: list[str] = []
    warnings: list[str] = []
    summary: dict[str, Any] = {}

    cast_p = proj / "CAST.json"
    story_p = proj / "STORY_BIBLE.json"
    shots_p = proj / "SHOT_LIST.tsv"
    for p in (cast_p, story_p, shots_p):
        if not p.exists():
            return [f"MISSING_FILE: required file not found: {p.name}"], [], summary

    cast, err = _read_json(cast_p)
    if err:
        errors.append(f"G02_JSON: {err}")
    elif not isinstance(cast, dict):
        errors.append("G02_JSON: CAST.json root must be a JSON object.")

    story, err = _read_json(story_p)
    if err:
        errors.append(f"G01_JSON: {err}")
    elif not isinstance(story, dict):
        errors.append("G01_JSON: STORY_BIBLE.json root must be a JSON object.")

    _, shot_rows, tsv_errs = _load_tsv(shots_p)
    errors.extend(tsv_errs)

    if errors and (not isinstance(cast, dict) or not isinstance(story, dict)):
        return errors, warnings, summary

    # G01: Soul thesis
    thesis = str(story.get("soul_thesis", "")).strip()
    if len(thesis) < 12:
        errors.append("G01 CARTOONX_MISSING_THESIS: STORY_BIBLE.json needs a clear soul_thesis sentence (>=12 chars).")

    # Collect valid act music cues from STORY_BIBLE.json
    defined_cues: set[str] = set()
    acts_list = story.get("acts", [])
    if isinstance(acts_list, list):
        for act_obj in acts_list:
            if isinstance(act_obj, dict) and act_obj.get("music_cue"):
                defined_cues.add(str(act_obj["music_cue"]).strip())

    # G02: Character & location Bible completeness
    char_ids: set[str] = set()
    char_map: dict[str, dict[str, Any]] = {}
    chars_raw = cast.get("characters")
    req_char_fields = (
        "id",
        "name",
        "height_ratio",
        "silhouette",
        "palette_hex",
        "material_lock",
        "face_lock",
        "voice_tag",
        "single_frame_ref",
    )
    if not isinstance(chars_raw, list) or not chars_raw:
        errors.append("G02 CARTOONX_INCOMPLETE_CAST: CAST.json must define a non-empty 'characters' list.")
    else:
        for idx, ch in enumerate(chars_raw, start=1):
            if not isinstance(ch, dict):
                errors.append(f"G02 CARTOONX_INCOMPLETE_CAST: characters[{idx}] must be an object.")
                continue
            cid = str(ch.get("id", "")).strip()
            if not cid:
                errors.append(f"G02 CARTOONX_INCOMPLETE_CAST: characters[{idx}] missing id.")
                continue
            if cid in char_ids:
                errors.append(f"G02 CARTOONX_INCOMPLETE_CAST: duplicate character id '{cid}'.")
            char_ids.add(cid)
            char_map[cid] = ch
            missing = [k for k in req_char_fields if ch.get(k) in (None, "", [], {})]
            if missing:
                errors.append(f"G02 CARTOONX_INCOMPLETE_CAST: {cid} missing {missing}")
            # height_ratio must be finite positive float
            hr = ch.get("height_ratio")
            if hr is not None:
                try:
                    hr_f = float(hr)
                    if not math.isfinite(hr_f) or hr_f <= 0:
                        errors.append(f"G02 CARTOONX_INCOMPLETE_CAST: {cid} height_ratio must be > 0 (got {hr!r}).")
                except (TypeError, ValueError):
                    errors.append(f"G02 CARTOONX_INCOMPLETE_CAST: {cid} height_ratio not numeric ({hr!r}).")
            # palette_hex validation
            if ch.get("palette_hex"):
                bad_hex = _validate_hex_values(ch["palette_hex"])
                if bad_hex:
                    errors.append(f"G02 CARTOONX_INCOMPLETE_CAST: {cid} invalid hex value(s): {bad_hex}")
            # single_frame_ref safety
            sref = str(ch.get("single_frame_ref", "")).strip()
            if sref:
                if not _is_safe_rel_ref(sref):
                    errors.append(f"G02 CARTOONX_INCOMPLETE_CAST: {cid} single_frame_ref must be a safe relative path (got {sref!r}).")
                elif require_files and not (proj / sref).exists():
                    errors.append(f"G03 CARTOONX_MISSING_CHAR_REF: {cid} ref file missing on disk: {sref}")

    loc_ids: set[str] = set()
    locs_raw = cast.get("locations", [])
    if isinstance(locs_raw, list):
        for loc in locs_raw:
            if not isinstance(loc, dict):
                continue
            lid = str(loc.get("id", "")).strip()
            if not lid:
                continue
            if lid in loc_ids:
                errors.append(f"G02 CARTOONX_INCOMPLETE_CAST: duplicate location id '{lid}'.")
            loc_ids.add(lid)
            if loc.get("palette_hex"):
                bad_hex = _validate_hex_values(loc["palette_hex"])
                if bad_hex:
                    errors.append(f"G02 CARTOONX_INCOMPLETE_CAST: {lid} invalid hex value(s): {bad_hex}")
            lref = str(loc.get("single_frame_ref", "")).strip()
            if lref:
                if not _is_safe_rel_ref(lref):
                    errors.append(f"G02 CARTOONX_INCOMPLETE_CAST: {lid} single_frame_ref must be relative (got {lref!r}).")
                elif require_files and not (proj / lref).exists():
                    errors.append(f"G03 CARTOONX_MISSING_CHAR_REF: {lid} ref file missing on disk: {lref}")

    if not shot_rows:
        errors.append("SHOT_LIST.tsv has 0 shot rows.")

    # Shot-level checks (G03-G11)
    world_or_silent = 0
    silent_weight_ok = 0
    music_cues: set[str] = set()
    acts_seen: set[str] = set()
    seen_shot_ids: set[str] = set()
    same_scale_run = 0
    prev_scale = ""
    prev_end: float | None = None
    # Track physical wear PER CHARACTER ID so clean intercuts of CHAR_03 never false-alarm,
    # and a recovery (warm_dry=5) followed by a second wet->clean crisis IS caught!
    char_state: dict[str, int] = {}
    shots_parsed: list[dict[str, str]] = []

    for line_no, row in shot_rows:
        shots_parsed.append(row)
        sid = row.get("shot_id", "")
        if not sid:
            errors.append(f"TIMING_ERROR: line {line_no} missing shot_id.")
            sid = f"LINE_{line_no}"
        elif sid in seen_shot_ids:
            errors.append(f"TIMING_ERROR: duplicate shot_id '{sid}' (line {line_no}).")
        seen_shot_ids.add(sid)

        mode = row.get("audio_mode", "").upper()
        scale = row.get("camera_scale", "").upper()
        v1 = row.get("voice1_narration", "")
        v2 = row.get("voice2_diegetic_foley_char", "")
        mc = row.get("music_cue", "")
        act = row.get("act", "")
        refs = [r.strip() for r in row.get("refs", "").split(",") if r.strip()]
        prompt = row.get("prompt", "")
        cstate = row.get("continuity_state", "").lower()
        density = row.get("density", "").upper()

        # Timing validation
        dur = 0.0
        try:
            t0 = float(row.get("start_sec", ""))
            t1 = float(row.get("end_sec", ""))
            if not (math.isfinite(t0) and math.isfinite(t1)):
                errors.append(f"TIMING_ERROR: {sid} has non-finite start_sec/end_sec.")
            elif t0 < 0 or t1 <= t0:
                errors.append(f"TIMING_ERROR: {sid} requires 0 <= start_sec < end_sec (got {t0}..{t1}).")
            else:
                dur = t1 - t0
                if prev_end is not None:
                    if t0 < prev_end - 0.05:
                        errors.append(
                            f"TIMING_ERROR: {sid} overlaps or is out of order (starts {t0}s < prev end {prev_end}s)."
                        )
                    elif t0 - prev_end > 0.5:
                        warnings.append(f"TIMING_GAP: {sid} starts {t0 - prev_end:.2f}s after previous shot.")
                prev_end = t1
        except ValueError:
            errors.append(f"TIMING_ERROR: {sid} has non-numeric start_sec/end_sec.")

        if act:
            acts_seen.add(act)
        if mc:
            music_cues.add(mc)
            if defined_cues and mc not in defined_cues:
                warnings.append(f"G07: {sid} music_cue '{mc}' is not defined in STORY_BIBLE.json acts[].")

        # Optional density validation
        if density and density not in VALID_DENSITIES:
            warnings.append(f"DENSITY: {sid} uses unknown density '{density}' (expected LOW/MEDIUM/HIGH).")

        # G03: Reference anchors attached
        if not refs:
            errors.append(f"G03 CARTOONX_MISSING_CHAR_REF: {sid} has empty refs column.")
        else:
            for r in refs:
                if r.startswith("CHAR_") and r not in char_ids:
                    errors.append(f"G03 CARTOONX_MISSING_CHAR_REF: {sid} references unknown {r}.")
                if r.startswith("LOC_") and r not in loc_ids:
                    warnings.append(f"G03: {sid} references {r} not listed in CAST.json locations.")

        # G04 / G08: Un-negated slop & split-grid check
        for hit in _find_unnegated_slop(prompt):
            errors.append(f"G04/G08 CARTOONX_BANNED_SLOP: {sid} prompt contains banned phrase {hit}.")

        # G05: Audio mode & clash check
        if mode not in VALID_AUDIO_MODES:
            errors.append(f"G05 CARTOONX_AUDIO_CLASH: {sid} invalid audio_mode '{mode}'.")
        elif mode in ("WORLD_SPEAKS", "SILENT_WEIGHT"):
            world_or_silent += 1
            if mode == "SILENT_WEIGHT" and dur >= 3.0:
                silent_weight_ok += 1
        elif mode == "STORYTELLER_LEAD":
            if v1 and not v1.startswith("(") and CHAR_VOCAL_RE.search(v2):
                warnings.append(
                    f"G05 CARTOONX_AUDIO_CLASH: {sid} has Voice 1 speaking AND character vocal '{v2}' in Voice 2; move vocal to WORLD_SPEAKS pause."
                )

        # G09: Camera scale rotation
        if scale not in VALID_SCALES:
            warnings.append(f"G09: {sid} uses custom camera_scale '{scale}'.")
        if scale == prev_scale and scale:
            same_scale_run += 1
            if same_scale_run >= 3:
                errors.append(f"G09 CARTOONX_STATIC_FRAMING: {sid} repeats '{scale}' 3+ times consecutively.")
        else:
            prev_scale = scale
            same_scale_run = 1

        # G10: Per-character forward-only dirt/wetness wear
        char_refs = [r for r in refs if r.startswith("CHAR_")]
        if char_refs:
            if not cstate:
                warnings.append(f"G10: {sid} includes {char_refs} with blank continuity_state.")
            elif cstate in STATE_RANK:
                rk = STATE_RANK[cstate]
                for cid in char_refs:
                    prev_rk = char_state.get(cid)
                    if prev_rk is not None and 1 <= prev_rk <= 4 and rk == 0:
                        errors.append(
                            f"G10 CARTOONX_STATE_REGRESSION: {sid} resets {cid} to '{cstate}' straight after dirty/wet state without drying."
                        )
                    # Always update to current state rank so warm_dry(5) -> wet(3) -> clean(0) is caught properly!
                    char_state[cid] = rk
            else:
                warnings.append(f"G10: {sid} uses custom continuity_state '{cstate}'.")

        # G11: Prompt hygiene (English visual prompt + audio exclusion + no text)
        pl = prompt.lower()
        if DEVANAGARI_RE.search(prompt):
            errors.append(f"G11 CARTOONX_PROMPT_HYGIENE: {sid} leaks Devanagari text into visual prompt (keep in voice1_narration only).")
        if not re.search(r"\b(?:no|zero|without)\s+(?:background\s+)?music\b", pl):
            warnings.append(f"G11 CARTOONX_PROMPT_HYGIENE: {sid} prompt missing 'no background music'.")
        if not re.search(r"\b(?:no|zero|without)\s+narrator\b", pl):
            warnings.append(f"G11 CARTOONX_PROMPT_HYGIENE: {sid} prompt missing 'no narrator'.")
        if not re.search(r"\b(?:no|zero|without)\s+text\b", pl):
            warnings.append(f"G11 CARTOONX_PROMPT_HYGIENE: {sid} prompt missing 'no text'.")
        if not re.search(r"\b(?:48\s*khz|diegetic|foley|ambient|audio|sound)\b", pl):
            warnings.append(f"G11 CARTOONX_PROMPT_HYGIENE: {sid} prompt missing native diegetic audio specification.")

    if shots_parsed:
        ratio = world_or_silent / len(shots_parsed)
        if ratio < 0.25:
            errors.append(
                f"G05 CARTOONX_AUDIO_CLASH: only {ratio*100:.0f}% of shots are WORLD_SPEAKS/SILENT_WEIGHT (need >= 25%)."
            )
    if silent_weight_ok < 1:
        errors.append("G06 CARTOONX_NO_SILENCE_DROP: add at least 1 SILENT_WEIGHT shot lasting >= 3.0s.")
    if len(acts_seen) >= 2 and len(music_cues) < 2:
        errors.append("G07 CARTOONX_FLAT_MUSIC: multiple acts share 1 music_cue; use distinct per-act stems.")

    summary = {
        "project": proj.name,
        "shots": len(shots_parsed),
        "cast": len(char_ids),
        "locations": len(loc_ids),
        "acts": sorted(acts_seen),
        "music_cues": len(music_cues),
        "world_or_silent": world_or_silent,
        "silent_weight_3s": silent_weight_ok,
        "cast_obj": cast,
        "story_obj": story,
        "shot_rows": shots_parsed,
        "char_map": char_map,
    }
    return errors, warnings, summary


def cmd_new(args: argparse.Namespace) -> int:
    proj = Path(args.project).expanduser().resolve()
    if not TEMPLATES.is_dir():
        print(f"FAIL: templates directory not found: {TEMPLATES}")
        return 1
    for sub in ("refs", "clips", "music", "voice1", "output", "plans"):
        (proj / sub).mkdir(parents=True, exist_ok=True)
    copies = [
        ("CAST.template.json", "CAST.json"),
        ("STORY_BIBLE.template.json", "STORY_BIBLE.json"),
        ("project_state.template.json", "project_state.json"),
        ("SHOT_LIST.template.tsv", "SHOT_LIST.tsv"),
    ]
    for src_name, dst_name in copies:
        dst = proj / dst_name
        if dst.exists() and not args.force:
            print(f"[skip] {dst} already exists (use --force to overwrite)")
            continue
        shutil.copy2(TEMPLATES / src_name, dst)
        print(f"[created] {dst}")
    print(f"\nCartoonX project ready: {proj}")
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    proj = Path(args.project).expanduser().resolve()
    errors, warnings, summary = _check_project(proj, require_files=args.require_files)
    if args.json:
        print(
            json.dumps(
                {
                    "result": "PASS" if not errors else "FAIL",
                    "errors": errors,
                    "warnings": warnings,
                    "shots": summary.get("shots", 0),
                    "cast": summary.get("cast", 0),
                    "acts": summary.get("acts", []),
                    "music_cues": summary.get("music_cues", 0),
                },
                indent=2,
            )
        )
        return 0 if not errors else 1

    print(f"=== CartoonX Validate: {proj.name} ===")
    if summary:
        print(
            f"Shots: {summary['shots']} | Cast: {summary['cast']} | "
            f"Acts: {summary['acts']} | Music cues: {summary['music_cues']}"
        )
        print(
            f"WORLD_SPEAKS/SILENT_WEIGHT: {summary['world_or_silent']}/{summary['shots']} | "
            f"SILENT_WEIGHT >=3s: {summary['silent_weight_3s']}"
        )
    for w in warnings:
        print(f"  WARN  {w}")
    for e in errors:
        print(f"  FAIL  {e}")
    if errors:
        print(f"\nRESULT: FAIL ({len(errors)} error(s), {len(warnings)} warning(s))")
        return 1
    print(f"\nRESULT: PASS (0 errors, {len(warnings)} warning(s))")
    return 0


def _fmt_mmss(sec: float) -> str:
    sec = max(0.0, sec)
    m = int(sec // 60)
    s = sec - m * 60
    return f"{m:02d}:{s:04.1f}"


def cmd_compile_prompts(args: argparse.Namespace) -> int:
    proj = Path(args.project).expanduser().resolve()
    errors, warnings, summary = _check_project(proj, require_files=False)
    if errors and not args.allow_errors:
        print(f"FAIL: fix validation errors before compiling prompts ({len(errors)} error(s)):")
        for e in errors:
            print(f"  FAIL  {e}")
        return 1

    cast = summary["cast_obj"]
    story = summary["story_obj"]
    shots = summary["shot_rows"]
    char_map = summary["char_map"]
    style_lock = str(cast.get("style_lock", "tactile 3D miniature storybook, hand-painted matte clay skin, zero glossy plastic sheen")).strip()
    fmt_obj = story.get("format", {}) if isinstance(story.get("format"), dict) else {}
    aspect = str(fmt_obj.get("aspect_ratio", "2.39:1"))
    fps = fmt_obj.get("fps", 24)

    # Phase 1: Single-frame character & location prompts
    p1_chars = []
    for ch in cast.get("characters", []):
        pal = ch.get("palette_hex", {})
        pal_str = ", ".join(f"{k} {v}" for k, v in pal.items()) if isinstance(pal, dict) else str(pal)
        p1_chars.append(
            {
                "id": ch["id"],
                "name": ch["name"],
                "save_to": ch["single_frame_ref"],
                "prompt": (
                    f"[STYLE ANCHOR] {style_lock}, {aspect}, {fps}fps filmic still. "
                    f"[SUBJECT - SINGLE FRAME] One single character standing centered full-body in a gentle 3/4 pose: "
                    f"{ch['name']}, {ch['silhouette']}. Palette: {pal_str}. Height ratio: {ch['height_ratio']}x. "
                    f"Materials: {ch['material_lock']}. Face: {ch['face_lock']}. Grounded contact shadow on clean matte neutral studio ground. "
                    f"[GUARDRAILS] Strictly one character only, zero split panels, zero turnaround grid, zero text, zero watermark."
                ),
            }
        )

    p1_locs = []
    for loc in cast.get("locations", []):
        if not isinstance(loc, dict) or not loc.get("id"):
            continue
        pal = loc.get("palette_hex", [])
        pal_str = ", ".join(pal) if isinstance(pal, list) else str(pal)
        p1_locs.append(
            {
                "id": loc["id"],
                "name": loc.get("name", loc["id"]),
                "act": loc.get("act"),
                "save_to": loc.get("single_frame_ref", f"refs/{loc['id']}.png"),
                "prompt": (
                    f"[WORLD PLATE] {style_lock}, {aspect}, 50mm lens with soft foreground bokeh depth. "
                    f"Setting: {loc.get('name', loc['id'])}. Color script palette: {pal_str}. "
                    f"One motivated natural key light. [GUARDRAILS] Empty of characters, no text, no signs, no watermark."
                ),
            }
        )

    # Phase 2: Clip prompts with verbatim Character Lock injected
    p2_clips = []
    mode_counts: Counter[str] = Counter()
    density_counts: Counter[str] = Counter()
    cue_usage: dict[str, list[str]] = {}
    act_shots: dict[str, list[str]] = {}
    blueprint_lines = [
        f"# Director Prompt Blueprint - {story.get('title', proj.name)}",
        "",
        f"- **Soul Thesis:** {story.get('soul_thesis', '')}",
        f"- **Format:** `{aspect}` | `{fps} fps` | `{len(shots)}` shots",
        f"- **Audio Bus:** Voice 1 (User) + Voice 2 (Google Vids 48kHz diegetic) + Layer 3 (Per-Act Google Vids Music)",
        "",
        "## Section 1: Shot-by-Shot Emotional, Dual-Voice & Prompt Timeline",
        "",
    ]

    for row in shots:
        sid = row["shot_id"]
        t0, t1 = float(row["start_sec"]), float(row["end_sec"])
        act = row.get("act", "1")
        mode = row.get("audio_mode", "").upper()
        scale = row.get("camera_scale", "").upper()
        move = row.get("camera_move", "calm_hold")
        cstate = row.get("continuity_state", "clean")
        mc = row.get("music_cue", "")
        refs = [r.strip() for r in row.get("refs", "").split(",") if r.strip()]
        bridge = row.get("vo_visual_bridge", "").strip() or "(add 1-line logical connection to narration/emotion)"
        density = (row.get("density", "").strip().upper() or ("LOW" if mode == "SILENT_WEIGHT" else "MEDIUM"))
        is_sig = _parse_bool(row.get("signature", ""))
        trans = row.get("transition_logic", "").strip() or "Clean straight cut on eye-line / breath valley."

        mode_counts[mode] += 1
        density_counts[density] += 1
        cue_usage.setdefault(mc or "(none)", []).append(sid)
        act_shots.setdefault(act, []).append(sid)

        char_locks = []
        for r in refs:
            if r in char_map:
                c = char_map[r]
                char_locks.append(f"{r} ({c['name']}, {c['height_ratio']}x, {c['silhouette']}; {c['material_lock']})")
        char_block = " | ".join(char_locks) if char_locks else "No characters (environment establishing plate)"

        compiled_prompt = (
            f"[CHARACTER LOCK] {char_block}. State: {cstate}. "
            f"[CAMERA] {scale}, {move}. "
            f"{row['prompt']}"
        )

        p2_clips.append(
            {
                "shot_id": sid,
                "start_sec": t0,
                "end_sec": t1,
                "duration_sec": round(t1 - t0, 3),
                "act": act,
                "audio_mode": mode,
                "density": density,
                "signature": is_sig,
                "attach_refs": refs,
                "continuity_state": cstate,
                "music_cue": mc,
                "voice1_narration": row.get("voice1_narration", ""),
                "voice2_diegetic_foley_char": row.get("voice2_diegetic_foley_char", ""),
                "vo_visual_bridge": bridge,
                "transition_logic": trans,
                "compiled_prompt": compiled_prompt,
            }
        )

        sig_badge = "  * SIGNATURE EMOTIONAL BEAT" if is_sig else ""
        blueprint_lines.extend(
            [
                f"### SHOT {sid} ({_fmt_mmss(t0)} - {_fmt_mmss(t1)}) [{mode} | {density}]{sig_badge}",
                f"- **Voice 1 (Narrator):** {row.get('voice1_narration', '')}",
                f"- **Voice 2 (Google Vids 48kHz):** {row.get('voice2_diegetic_foley_char', '')}",
                f"- **Music Cue:** `{mc}`",
                f"- **VO-to-Visual Logic:** {bridge}",
                f"- **Camera & State:** `{scale}` / `{move}` | state: `{cstate}`",
                f"- **Transition Logic:** {trans}",
                f"- **Locked Refs:** {', '.join(f'`{r}`' for r in refs)}",
                f"- **Compiled Prompt:** {compiled_prompt}",
                "",
            ]
        )

    # Phase 3: Per-act music stem prompts
    p3_music = []
    for act_obj in story.get("acts", []):
        if isinstance(act_obj, dict) and act_obj.get("music_cue"):
            p3_music.append(
                {
                    "act": act_obj.get("act"),
                    "name": act_obj.get("name", ""),
                    "music_cue": act_obj["music_cue"],
                    "palette_hex": act_obj.get("palette_hex", []),
                    "prompt": act_obj.get("music_prompt", ""),
                }
            )

    blueprint_lines.extend(
        [
            "## Section 2: Master Acting, Audio & Music Inventory",
            "",
            f"- **Audio Modes:** `STORYTELLER_LEAD`: {mode_counts['STORYTELLER_LEAD']}, "
            f"`WORLD_SPEAKS`: {mode_counts['WORLD_SPEAKS']}, `SILENT_WEIGHT`: {mode_counts['SILENT_WEIGHT']}",
            "",
        ]
    )
    for cue, sids in sorted(cue_usage.items()):
        blueprint_lines.append(f"- Music cue `{cue}`: used {len(sids)}x ({', '.join(sids)})")

    blueprint_lines.extend(
        [
            "",
            "## Section 3: Emotional & Pacing Density Map",
            "",
            f"- **LOW (breathing / silence / holds):** {density_counts['LOW']} shot(s)",
            f"- **MEDIUM (curiosity / journey / dialogue beats):** {density_counts['MEDIUM']} shot(s)",
            f"- **HIGH (bursts / falls / rescue climax):** {density_counts['HIGH']} shot(s)",
            "",
            "## Section 4: Act-by-Act Energy & Color-Temperature Arc",
            "",
        ]
    )
    for act_obj in story.get("acts", []):
        if isinstance(act_obj, dict):
            akey = str(act_obj.get("act", ""))
            used = ", ".join(act_shots.get(akey, [])) or "(no shots assigned yet)"
            pals = ", ".join(act_obj.get("palette_hex", []))
            blueprint_lines.append(
                f"- **Act {akey} - {act_obj.get('name', '')}** ({act_obj.get('share_pct', '?')}%): "
                f"palette `{pals}` | cue `{act_obj.get('music_cue', '')}` | shots: {used}"
            )

    plans_dir = proj / "plans"
    plans_dir.mkdir(parents=True, exist_ok=True)
    md_out = plans_dir / "director_prompt_blueprint.md"
    json_out = plans_dir / "google_vids_prompts.json"

    md_out.write_text("\n".join(blueprint_lines) + "\n", encoding="utf-8")
    payload = {
        "schema": "cartoonx.google_vids_prompts.v1",
        "title": story.get("title", proj.name),
        "aspect_ratio": aspect,
        "fps": fps,
        "style_lock": style_lock,
        "warnings": warnings,
        "phase1_character_prompts": p1_chars,
        "phase1_location_prompts": p1_locs,
        "phase2_clip_prompts": p2_clips,
        "phase3_act_music_prompts": p3_music,
    }
    json_out.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"[saved] {md_out}")
    print(f"[saved] {json_out} ({len(p1_chars)} chars, {len(p1_locs)} locs, {len(p2_clips)} clips, {len(p3_music)} music stems)")
    return 0


def _parse_ebur128(stderr_text: str) -> tuple[float, float, float] | tuple[None, None, None]:
    # Restrict parsing to final Summary block to avoid grabbing per-timestamp lines.
    idx = stderr_text.rfind("Summary:")
    block = stderr_text[idx:] if idx != -1 else stderr_text[-1800:]
    m_i = re.search(r"I:\s+(-?\d+(?:\.\d+)?|-inf)\s+LUFS", block)
    m_lra = re.search(r"LRA:\s+(\d+(?:\.\d+)?)\s+LU", block)
    m_tp = re.search(r"Peak:\s+(-?\d+(?:\.\d+)?|-inf)\s+dBFS", block)
    if not (m_i and m_lra and m_tp):
        return None, None, None
    lufs = float("-inf") if m_i.group(1) == "-inf" else float(m_i.group(1))
    lra = float(m_lra.group(1))
    tp = float("-inf") if m_tp.group(1) == "-inf" else float(m_tp.group(1))
    return lufs, lra, tp


def cmd_mix_check(args: argparse.Namespace) -> int:
    media = Path(args.media).expanduser().resolve()
    if not media.exists():
        print(f"FAIL: file not found: {media}")
        return 1
    if not shutil.which("ffmpeg"):
        print("FAIL: ffmpeg not found on PATH.")
        return 1
    proc = subprocess.run(
        ["ffmpeg", "-hide_banner", "-i", str(media), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        print(f"FAIL: ffmpeg failed (code {proc.returncode}) - check file has a valid audio stream.")
        return 1
    lufs, lra, tp = _parse_ebur128(proc.stderr)
    if lufs is None or lra is None or tp is None:
        print("FAIL: could not parse ebur128 summary (file may have no audio stream).")
        return 1

    mode = args.mode
    if mode == "short":
        lufs_min, lufs_max = -15.5, -13.5
        lra_min, lra_max = 8.0, 14.0
    else:
        lufs_min, lufs_max = -17.5, -15.5
        lra_min, lra_max = 10.0, 18.0

    lufs_ok = math.isfinite(lufs) and (lufs_min <= lufs <= lufs_max)
    lra_ok = lra_min <= lra <= lra_max
    tp_ok = math.isfinite(tp) and (tp <= -1.0)
    passed = lufs_ok and lra_ok and tp_ok

    if args.json:
        print(
            json.dumps(
                {
                    "file": media.name,
                    "mode": mode,
                    "lufs": None if not math.isfinite(lufs) else lufs,
                    "lra_lu": lra,
                    "true_peak_dbfs": None if not math.isfinite(tp) else tp,
                    "lufs_ok": lufs_ok,
                    "lra_ok": lra_ok,
                    "true_peak_ok": tp_ok,
                    "result": "PASS" if passed else "FAIL",
                },
                indent=2,
            )
        )
        return 0 if passed else 1

    print(f"=== CartoonX Mix Check ({mode}): {media.name} ===")
    print(f"Integrated Loudness: {lufs:.1f} LUFS  [{'OK' if lufs_ok else f'CHECK target {lufs_min}..{lufs_max}'}]")
    print(f"Loudness Range (LRA): {lra:.1f} LU   [{'OK' if lra_ok else f'CHECK target {lra_min}..{lra_max}'}]")
    print(f"True Peak:           {tp:.1f} dBFS  [{'OK' if tp_ok else 'CLIP_RISK > -1.0'}]")
    return 0 if passed else 1


def _probe_video(media: Path) -> tuple[float, int, int] | tuple[None, None, None]:
    proc = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream=width,height:format=duration",
            "-of",
            "json",
            str(media),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        return None, None, None
    try:
        info = json.loads(proc.stdout)
        streams = info.get("streams", [])
        if not streams:
            return None, None, None
        w = int(streams[0].get("width", 0))
        h = int(streams[0].get("height", 0))
        dur_raw = info.get("format", {}).get("duration", "0")
        dur = float(dur_raw)
        if not (math.isfinite(dur) and dur > 0 and w > 0 and h > 0):
            return None, None, None
        return dur, w, h
    except (json.JSONDecodeError, ValueError, TypeError):
        return None, None, None


def cmd_sheet(args: argparse.Namespace) -> int:
    media = Path(args.media).expanduser().resolve()
    out = Path(args.out).expanduser().resolve()
    if not media.exists():
        print(f"FAIL: file not found: {media}")
        return 1
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        print("FAIL: ffmpeg and ffprobe must be installed on PATH.")
        return 1
    dur, w, h = _probe_video(media)
    if dur is None or w is None or h is None:
        print(f"FAIL: {media.name} does not contain a readable video stream.")
        return 1

    count = max(1, args.count)
    cols = max(1, args.cols)
    rows = (count + cols - 1) // cols
    tw = 280 if h > w else 400
    # Sample evenly across [3%, 97%] of duration so frame 0 black fades & end tails are avoided and tiles stay full.
    t_start = dur * 0.03
    t_end = dur * 0.97
    if count == 1:
        timestamps = [dur * 0.5]
    else:
        step = (t_end - t_start) / (count - 1)
        timestamps = [t_start + i * step for i in range(count)]

    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="cx_sheet_") as td:
        tmp = Path(td)
        for i, ts in enumerate(timestamps):
            frame_p = tmp / f"f_{i:04d}.png"
            r = subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-ss",
                    f"{ts:.3f}",
                    "-i",
                    str(media),
                    "-frames:v",
                    "1",
                    "-vf",
                    f"scale={tw}:-2",
                    str(frame_p),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            if r.returncode != 0 or not frame_p.exists():
                print(f"FAIL: could not extract frame at {ts:.2f}s from {media.name}.")
                return 1
        r_tile = subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-framerate",
                "1",
                "-i",
                str(tmp / "f_%04d.png"),
                "-vf",
                f"tile={cols}x{rows}",
                "-frames:v",
                "1",
                "-q:v",
                "3",
                str(out),
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if r_tile.returncode != 0 or not out.exists() or out.stat().st_size == 0:
            print(f"FAIL: failed to assemble contact sheet {out.name}.")
            return 1
    print(f"[saved] {out} ({count} frames, {cols}x{rows}, native {'portrait' if h > w else 'landscape'})")
    return 0


def cmd_self_test(_: argparse.Namespace) -> int:
    """Run 10-check automated verification suite."""
    results: list[tuple[str, bool, str]] = []

    def check(name: str, ok: bool, detail: str = "") -> None:
        results.append((name, ok, detail))
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" - {detail}" if detail else ""))

    # 1. Manifest & JSON templates valid
    try:
        m = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
        for tn in ("CAST.template.json", "STORY_BIBLE.template.json", "project_state.template.json"):
            json.loads((TEMPLATES / tn).read_text(encoding="utf-8"))
        check("01_manifest_and_templates_json", m.get("id") == "cartoonx" and (ROOT / m.get("icon", "")).exists(), m.get("version", ""))
    except Exception as exc:
        check("01_manifest_and_templates_json", False, str(exc))

    # 2. Agent doc sync
    skill_txt = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    sync_ok = all((ROOT / fn).exists() and (ROOT / fn).read_text(encoding="utf-8") == skill_txt for fn in ("AGENT.md", "AGENTS.md", "CLAUDE.md", "GEMINI.md"))
    check("02_agent_docs_synced", sync_ok)

    # 3. Zero personal paths & secret leaks across entire plugin
    leak_hits = []
    secret_re = re.compile(r"(?:sk-[A-Za-z0-9]{20,}|AIza[0-9A-Za-z\-_]{30,}|ghp_[A-Za-z0-9]{30,}|gho_[A-Za-z0-9]{30,}|/Users/[A-Za-z0-9._-]+|C:\\Users\\[A-Za-z0-9._-]+)")
    for fp in ROOT.rglob("*"):
        if not fp.is_file() or fp.suffix.lower() not in {".md", ".json", ".tsv", ".py", ".svg", ".txt"}:
            continue
        if fp.name == "cartoonx.py":
            continue
        txt = fp.read_text(encoding="utf-8", errors="ignore")
        hit = secret_re.search(txt)
        if hit:
            leak_hits.append(f"{fp.relative_to(ROOT)}:{hit.group(0)[:20]}")
    check("03_zero_personal_paths_or_secrets", not leak_hits, ", ".join(leak_hits) if leak_hits else "clean")

    with tempfile.TemporaryDirectory(prefix="cx_selftest_") as td:
        proj = Path(td) / "demo"
        rc_new = cmd_new(argparse.Namespace(project=str(proj), force=False))
        check("04_scaffold_new", rc_new == 0 and (proj / "CAST.json").exists() and (proj / "SHOT_LIST.tsv").exists())

        # 5. Default template passes with 0 errors and 0 warnings
        errs, warns, _ = _check_project(proj)
        check("05_default_template_clean_pass", not errs and not warns, f"errors={len(errs)}, warnings={len(warns)}")

        # 6. Negated slop + clean CHAR_03 intercut + warm_dry recovery pass cleanly
        sh_txt = (proj / "SHOT_LIST.tsv").read_text(encoding="utf-8")
        good_ext = (
            sh_txt.rstrip()
            + "\nS06\t31.0\t36.0\t5\tSTORYTELLER_LEAD\tThen came a quiet smile.\tsoft water ripple\tACT5_GOLDEN_FLUTE\tEYE_LEVEL_TWO_SHOT\tcalm_hold\tCHAR_01,LOC_04\twet\tBridge ok\tLOW\tfalse\tStraight cut.\t2.39:1 24fps, zero whip-zooms, zero glossy plastic sheen, no background music, no narrator, no text, 48kHz diegetic audio.\n"
            + "S07\t36.0\t40.0\t5\tWORLD_SPEAKS\t(pause)\tsoft chirp\tACT5_GOLDEN_FLUTE\tEXTREME_MACRO_REACTION\tcalm_hold\tCHAR_03,LOC_04\tdry_fluffy\tCHAR_03 never got wet\tLOW\tfalse\tStraight cut.\t2.39:1 24fps, no background music, no narrator, no text, 48kHz diegetic audio.\n"
        )
        p_good = Path(td) / "good_proj"
        shutil.copytree(proj, p_good)
        (p_good / "SHOT_LIST.tsv").write_text(good_ext, encoding="utf-8")
        errs6, warns6, _ = _check_project(p_good)
        check("06_negated_slop_and_per_char_intercut", not errs6 and not warns6, f"errors={len(errs6)}, warnings={len(warns6)}")

        # 7. Fault injection catches ALL edge cases
        p_bad = Path(td) / "bad_proj"
        shutil.copytree(proj, p_bad)
        bad_cast = json.loads((p_bad / "CAST.json").read_text(encoding="utf-8"))
        bad_cast["characters"][0]["palette_hex"]["skin"] = "NOTHEX"
        bad_cast["characters"][0]["single_frame_ref"] = "/abs/path/bad.png"
        (p_bad / "CAST.json").write_text("\ufeff" + json.dumps(bad_cast), encoding="utf-8")
        bad_shots = (
            "\t".join(REQUIRED_TSV_COLS) + "\n"
            "S01\t0.0\t4.0\t1\tSTORYTELLER_LEAD\tSpeaking line.\ttiny hmm? giggle\tACT1_DAWN_HARP\tEXTREME_WIDE\tdrift\tCHAR_01,LOC_01\twarm_dry\tGlossy plastic turnaround grid \u0928\u092e\u0938\u094d\u0924\u0947\n"
            "S01\t3.0\t2.0\t2\tSTORYTELLER_LEAD\tBad timing.\tfootsteps\tACT1_DAWN_HARP\tEXTREME_WIDE\tdrift\tCHAR_01\twet\tPlain prompt\n"
            "S02\t2.0\t5.0\t2\tSTORYTELLER_LEAD\tEmpty ref.\tfootsteps\tACT1_DAWN_HARP\tEXTREME_WIDE\tdrift\t\twet\tPlain prompt\n"
            "S03\t5.0\t8.0\t2\tSTORYTELLER_LEAD\tRegression.\tfootsteps\tACT1_DAWN_HARP\tEXTREME_WIDE\tdrift\tCHAR_01\tclean\tPlain prompt\textra_tab\n"
        )
        (p_bad / "SHOT_LIST.tsv").write_text(bad_shots, encoding="utf-8")
        errs7, warns7, _ = _check_project(p_bad)
        joined = "\n".join(errs7 + warns7)
        fault_keys = [
            "invalid hex",
            "safe relative path",
            "duplicate shot_id",
            "start_sec < end_sec",
            "empty refs",
            "extra tab",
            "turnaround grid",
            "glossy plastic",
            "Devanagari",
            "hmm?",
            "EXTREME_WIDE",
            "CARTOONX_STATE_REGRESSION",
            "CARTOONX_NO_SILENCE_DROP",
            "CARTOONX_FLAT_MUSIC",
        ]
        missed = [k for k in fault_keys if k not in joined]
        check("07_fault_injection_all_gates", not missed, f"missed={missed}" if missed else f"{len(fault_keys)}/14 faults caught")

        # 8. Compile prompts generates 4-section Markdown + JSON
        rc_cp = cmd_compile_prompts(argparse.Namespace(project=str(proj), allow_errors=False))
        md_p = proj / "plans" / "director_prompt_blueprint.md"
        js_p = proj / "plans" / "google_vids_prompts.json"
        cp_ok = False
        if rc_cp == 0 and md_p.exists() and js_p.exists():
            md_t = md_p.read_text(encoding="utf-8")
            js_o = json.loads(js_p.read_text(encoding="utf-8"))
            cp_ok = (
                all(sec in md_t for sec in ("Section 1:", "Section 2:", "Section 3:", "Section 4:"))
                and len(js_o.get("phase1_character_prompts", [])) == 3
                and len(js_o.get("phase2_clip_prompts", [])) == 5
                and len(js_o.get("phase3_act_music_prompts", [])) == 6
            )
        check("08_compile_prompts_blueprint_and_json", cp_ok)

        # 9 & 10. Real FFmpeg mix-check + sheet (landscape + portrait + audio-only rejection)
        if shutil.which("ffmpeg") and shutil.which("ffprobe"):
            mix_film = Path(td) / "film.wav"
            mix_clip = Path(td) / "clip.wav"
            mix_silent = Path(td) / "silent.wav"
            # 24s audio with 6s quiet (-28dB) / 6s loud (-12dB) blocks -> real EBU R128 LRA ~13-15 LU
            subprocess.run(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-f", "lavfi", "-i",
                    "aevalsrc=if(lt(mod(t\\,12)\\,6)\\,0.035*sin(2*PI*220*t)\\,0.22*sin(2*PI*330*t)):s=48000:d=24",
                    str(mix_film),
                ],
                check=True,
            )
            subprocess.run(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-f", "lavfi", "-i", "aevalsrc=0.98*sin(2*PI*440*t):s=48000:d=2",
                    str(mix_clip),
                ],
                check=True,
            )
            subprocess.run(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo:d=2",
                    str(mix_silent),
                ],
                check=True,
            )
            # Check loudness parsing cleanly on valid, clipping, silent, and missing files
            p_raw = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(mix_film), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
            lufs_f, lra_f, tp_f = _parse_ebur128(p_raw.stderr)
            # Create normalized film master targeting -16.5 LUFS
            mix_norm = Path(td) / "film_norm.wav"
            gain = (-16.5 - lufs_f) if (lufs_f is not None and math.isfinite(lufs_f)) else 0.0
            subprocess.run(
                ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(mix_film), "-af", f"volume={gain:.2f}dB,alimiter=limit=-1.2dB:level=false", str(mix_norm)],
                check=True,
            )
            rc_film = cmd_mix_check(argparse.Namespace(media=str(mix_norm), mode="film", json=True))
            rc_clip = cmd_mix_check(argparse.Namespace(media=str(mix_clip), mode="film", json=True))
            rc_sil = cmd_mix_check(argparse.Namespace(media=str(mix_silent), mode="film", json=True))
            rc_miss = cmd_mix_check(argparse.Namespace(media=str(Path(td) / "nope.wav"), mode="film", json=False))
            check("09_mix_check_ffmpeg_real", rc_film == 0 and rc_clip == 1 and rc_sil == 1 and rc_miss == 1, f"film={rc_film}, clip={rc_clip}, sil={rc_sil}, miss={rc_miss}")

            vid_land = Path(td) / "land.mp4"
            vid_port = Path(td) / "port.mp4"
            for out_v, sz in ((vid_land, "640x360"), (vid_port, "360x640")):
                subprocess.run(
                    ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc=duration=4:size={sz}:rate=24", "-pix_fmt", "yuv420p", str(out_v)],
                    check=True,
                )
            sh_land = Path(td) / "land.jpg"
            sh_port = Path(td) / "port.jpg"
            r1 = cmd_sheet(argparse.Namespace(media=str(vid_land), out=str(sh_land), count=8, cols=4))
            r2 = cmd_sheet(argparse.Namespace(media=str(vid_port), out=str(sh_port), count=6, cols=3))
            r3 = cmd_sheet(argparse.Namespace(media=str(mix_film), out=str(Path(td) / "audio.jpg"), count=4, cols=2))
            check("10_sheet_land_port_and_reject_audio", r1 == 0 and sh_land.stat().st_size > 1000 and r2 == 0 and sh_port.stat().st_size > 1000 and r3 == 1)
        else:
            check("09_mix_check_ffmpeg_real", False, "ffmpeg missing on PATH")
            check("10_sheet_land_port_and_reject_audio", False, "ffprobe missing on PATH")

    passed = sum(1 for _, ok, _ in results if ok)
    print(f"\nSELF-TEST SUMMARY: {passed}/{len(results)} PASS")
    return 0 if passed == len(results) else 1


def main() -> int:
    p = argparse.ArgumentParser(description="CartoonX v1.1.0 - Character-Consistent Emotional Video CLI")
    sp = p.add_subparsers(dest="cmd", required=True)

    p_new = sp.add_parser("new", help="Create a new CartoonX project scaffold")
    p_new.add_argument("project", help="Project directory path")
    p_new.add_argument("--force", action="store_true", help="Overwrite existing templates")
    p_new.set_defaults(func=cmd_new)

    p_val = sp.add_parser("validate", help="Run Gates G01-G11 on CAST.json, STORY_BIBLE.json, SHOT_LIST.tsv")
    p_val.add_argument("project", help="Project directory path")
    p_val.add_argument("--require-files", action="store_true", help="Also verify refs/*.png exist on disk")
    p_val.add_argument("--json", action="store_true", help="Output structured JSON")
    p_val.set_defaults(func=cmd_validate)

    p_cp = sp.add_parser("compile-prompts", help="Compile 4-section blueprint Markdown + Google Vids JSON")
    p_cp.add_argument("project", help="Project directory path")
    p_cp.add_argument("--allow-errors", action="store_true", help="Compile even if validation reports errors")
    p_cp.set_defaults(func=cmd_compile_prompts)

    p_mix = sp.add_parser("mix-check", help="Check EBU R128 LUFS, LRA cinema dynamics & True Peak")
    p_mix.add_argument("media", help="Final MP4/WAV/MP3 path")
    p_mix.add_argument("--mode", choices=["film", "short"], default="film")
    p_mix.add_argument("--json", action="store_true", help="Output structured JSON")
    p_mix.set_defaults(func=cmd_mix_check)

    p_sh = sp.add_parser("sheet", help="Generate evenly spaced native-aspect consistency QA sheet")
    p_sh.add_argument("media", help="Video file path")
    p_sh.add_argument("-o", "--out", required=True, help="Output JPG path")
    p_sh.add_argument("--count", type=int, default=12)
    p_sh.add_argument("--cols", type=int, default=4)
    p_sh.set_defaults(func=cmd_sheet)

    p_st = sp.add_parser("self-test", help="Run 10-check automated verification suite")
    p_st.set_defaults(func=cmd_self_test)

    args = p.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
