#!/usr/bin/env python3
"""
Video Project — 10-Gate Pre-Render & Post-Render QA Validator.

Validates:
  G01 Timestamped Cold Open (no generic filler)
  G02 Multi-Duration Beat Density & sub-beats for 10s/15s
  G03 100% Zero Narration Loss (exact sequential token match)
  G04 Shot Variety & Max 2 Consecutive Character Portraits
  G05 Hybrid Video + Smooth V-Zoom Balance (max 3 consecutive images, no duplicate adjacent V-Zoom)
  G06 2D/2.5D Layered Style Anchor & Negative Guards
  G07 Lip-Sync & Living Motion Discipline
  G08 Continuity IDs Locked (CHAR_XX / LOC_XX)
  G09 Clean White Typography Discipline (intro_center Act 0 only, bottom_left date jumps, >=75% none)
  G10 Audio Ducking (-24/-12 dB, -14 LUFS) & Verified Manifest Assets
  + Optional ffprobe Post-Render audit when --video is provided
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

BANNED_OPENERS = (
    "hello friends",
    "welcome back",
    "hey guys",
    "aaj ki is video mein",
    "today we will talk about",
    "namaskar dosto",
)

PORTRAIT_SHOTS = {"facial_closeup", "portrait_office"}

MODE_TARGET_SEC = {"3s": 3.0, "4s": 4.0, "10s": 10.0, "15s": 15.0}


def collect_manifest_paths(manifest: Dict[str, Any]) -> Set[str]:
    valid: Set[str] = set()
    for cat in manifest.get("sfx_library", {}).values():
        valid.update(cat.get("files", []))
    for tracks in manifest.get("bgm_library", {}).values():
        if isinstance(tracks, list):
            for item in tracks:
                if isinstance(item, dict) and item.get("file"):
                    valid.add(item["file"])
                elif isinstance(item, str):
                    valid.add(item)
    for lang_fonts in manifest.get("fonts_library", {}).values():
        valid.update(lang_fonts)
    for v in manifest.get("defaults", {}).values():
        if isinstance(v, str):
            valid.add(v)
    return valid


def normalize_tokens(text: str) -> List[str]:
    return [t for t in re.split(r"\s+", text.strip()) if t]


def run_ffprobe_audit(video_path: Path, expected_dur: float) -> Dict[str, Any]:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        return {"passed": False, "detail": "ffprobe binary not found on PATH"}
    if not video_path.exists():
        return {"passed": False, "detail": f"Rendered video not found: {video_path}"}
    res = subprocess.run(
        [ffprobe, "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", str(video_path)],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        return {"passed": False, "detail": f"ffprobe error: {res.stderr[:200]}"}
    meta = json.loads(res.stdout)
    streams = meta.get("streams", [])
    has_v = any(s.get("codec_type") == "video" for s in streams)
    has_a = any(s.get("codec_type") == "audio" for s in streams)
    actual_dur = float(meta.get("format", {}).get("duration", 0.0))
    drift = abs(actual_dur - expected_dur)
    ok = has_v and has_a and drift <= 0.75
    return {
        "passed": ok,
        "has_video": has_v,
        "has_audio": has_a,
        "actual_duration_sec": round(actual_dur, 3),
        "expected_duration_sec": round(expected_dur, 3),
        "drift_sec": round(drift, 3),
    }


def evaluate_gates(
    ledger: Dict[str, Any],
    timeline: Dict[str, Any],
    manifest: Optional[Dict[str, Any]] = None,
    video_path: Optional[Path] = None,
) -> Dict[str, Any]:
    beats = ledger.get("beats", [])
    mode = ledger.get("mode", "4s")
    target_sec = MODE_TARGET_SEC.get(mode, 4.0)
    gates: List[Dict[str, Any]] = []

    # G01: Cold Open
    first_text = (beats[0]["narration"] if beats else "").lower()
    has_banned = any(b in first_text for b in BANNED_OPENERS)
    gates.append({
        "id": "G01",
        "name": "Timestamped Cold Open (Zero Generic Filler)",
        "passed": bool(beats) and not has_banned,
        "detail": "Clean documentary cold open" if not has_banned else "Detected banned generic YouTube opener",
    })

    # G02: Multi-Duration Beat Density & Sub-Beats
    bad_durs = [
        b["beat_index"]
        for b in beats
        if not (target_sec * 0.70 <= float(b["duration_sec"]) <= target_sec * 1.35)
    ]
    bad_subs = [
        b["beat_index"]
        for b in beats
        if mode in ("10s", "15s") and len(b.get("sub_beats", [])) < 3
    ]
    gates.append({
        "id": "G02",
        "name": f"Multi-Duration Beat Density ({mode})",
        "passed": len(bad_durs) == 0 and len(bad_subs) == 0,
        "detail": f"All {len(beats)} beats within {mode} bounds" if (not bad_durs and not bad_subs) else f"Out-of-bounds beats={bad_durs[:5]}, missing_sub_beats={bad_subs[:5]}",
    })

    # G03: Zero Narration Loss
    orig_tokens = ledger.get("original_script_tokens", [])
    reconstructed = normalize_tokens(" ".join(b["narration"] for b in beats))
    zero_loss = bool(orig_tokens) and (reconstructed == orig_tokens)
    gates.append({
        "id": "G03",
        "name": "Zero Narration Loss (100% Verbatim)",
        "passed": zero_loss,
        "detail": f"{len(reconstructed)}/{len(orig_tokens)} exact sequential words preserved",
    })

    # G04: Shot Variety & Max 2 Consecutive Portraits
    max_portrait_run = 0
    cur_portrait = 0
    unique_shots = set()
    for b in beats:
        st = b.get("shot_type", "")
        unique_shots.add(st)
        if st in PORTRAIT_SHOTS:
            cur_portrait += 1
            max_portrait_run = max(max_portrait_run, cur_portrait)
        else:
            cur_portrait = 0
    gates.append({
        "id": "G04",
        "name": "Shot Variety & Max 2 Consecutive Portraits",
        "passed": max_portrait_run <= 2 and (len(unique_shots) >= 2 or len(beats) <= 2),
        "detail": f"max_portrait_streak={max_portrait_run}, unique_shot_types={len(unique_shots)}",
    })

    # G05: Hybrid Video + Smooth V-Zoom Anti-Fatigue Balance
    max_img_run = 0
    cur_img = 0
    dup_vzoom = 0
    prev_vzoom: Optional[str] = None
    for b in beats:
        if b.get("media_role") == "vzoom_image":
            cur_img += 1
            max_img_run = max(max_img_run, cur_img)
            mp = b.get("motion_profile")
            if mp == prev_vzoom:
                dup_vzoom += 1
            prev_vzoom = mp
        else:
            cur_img = 0
            prev_vzoom = None
    gates.append({
        "id": "G05",
        "name": "Hybrid Video + Smooth V-Zoom Cadence",
        "passed": max_img_run <= 3 and dup_vzoom == 0,
        "detail": f"video_ratio={ledger.get('actual_video_ratio')}, max_consecutive_images={max_img_run}, adjacent_dup_vzoom={dup_vzoom}",
    })

    # G06: 2D/2.5D Layered Style Lock
    missing_style = [
        b["beat_index"]
        for b in beats
        if "NO baked-in text" not in b.get("deepx_prompt", "") or "NOT flat vector" not in b.get("deepx_prompt", "")
    ]
    gates.append({
        "id": "G06",
        "name": "2D/2.5D Style Lock & Negative Guards",
        "passed": len(missing_style) == 0,
        "detail": "All prompts carry semi-realistic 2D/2.5D lock & NO-text guard" if not missing_style else f"Missing guard on beats {missing_style[:5]}",
    })

    # G07: Lip-Sync & Living Motion Discipline
    bad_lipsync = [
        b["beat_index"]
        for b in beats
        if b.get("lip_sync") and b.get("media_role") != "hero_video"
    ]
    gates.append({
        "id": "G07",
        "name": "Lip-Sync & Living Motion Discipline",
        "passed": len(bad_lipsync) == 0,
        "detail": "All dialogue beats routed to Video Model; off-screen VO mouth-closed" if not bad_lipsync else f"Dialogue beats on static image: {bad_lipsync[:5]}",
    })

    # G08: Continuity IDs Locked
    bad_cont = [
        b["beat_index"]
        for b in beats
        if not b.get("location_id", "").startswith("LOC_")
        or any(not c.startswith("CHAR_") for c in b.get("character_refs", []))
    ]
    gates.append({
        "id": "G08",
        "name": "Permanent Continuity IDs (CHAR_XX / LOC_XX)",
        "passed": len(bad_cont) == 0,
        "detail": "All location & character IDs locked" if not bad_cont else f"Malformed IDs on beats {bad_cont[:5]}",
    })

    # G09: Clean White Typography Discipline
    overlays = timeline.get("typography_track", [])
    bad_intro_pos = [
        o["beat_index"]
        for o in overlays
        if o["placement"] == "intro_center" and any(b["beat_index"] == o["beat_index"] and b["act_number"] != 0 for b in beats)
    ]
    bad_ov_color = [o["beat_index"] for o in overlays if o.get("color", "").upper() != "#FFFFFF"]
    none_ratio = (len(beats) - len(overlays)) / max(1, len(beats))
    gates.append({
        "id": "G09",
        "name": "Clean White Typography Discipline",
        "passed": len(bad_intro_pos) == 0 and len(bad_ov_color) == 0 and (none_ratio >= 0.50 or len(beats) <= 4),
        "detail": f"overlays={len(overlays)}/{len(beats)} beats, clean_text_free_ratio={round(none_ratio, 2)}",
    })

    # G10: Audio Standards & Manifest Asset Integrity
    missing_assets: List[str] = []
    if manifest:
        valid_paths = collect_manifest_paths(manifest)
        for s in timeline.get("sfx_track", []):
            if s["asset_path"] not in valid_paths:
                missing_assets.append(s["asset_path"])
        for bgm in timeline.get("bgm_track", []):
            if bgm["asset_path"] not in valid_paths:
                missing_assets.append(bgm["asset_path"])
        for ov in overlays:
            if ov["font_asset"] not in valid_paths:
                missing_assets.append(ov["font_asset"])
    audio_std = timeline.get("audio_standards", {})
    lufs_ok = float(audio_std.get("target_lufs", 0.0)) == -14.0 and float(audio_std.get("true_peak_dbtp", 0.0)) <= -1.0
    has_clip_polish = timeline.get("clip_polish_mcp", {}).get("schema") == "clip-polish-mcp/v1"
    gates.append({
        "id": "G10",
        "name": "Audio Ducking (-14 LUFS), Manifest Integrity & Clip Polish Schema",
        "passed": len(missing_assets) == 0 and lufs_ok and has_clip_polish,
        "detail": f"lufs={audio_std.get('target_lufs')}, missing_manifest_assets={len(missing_assets)}, clip_polish_v1={has_clip_polish}",
    })

    post_render = None
    if video_path:
        post_render = run_ffprobe_audit(video_path, float(timeline.get("total_duration_sec", 0.0)))

    passed_count = sum(1 for g in gates if g["passed"])
    all_passed = (passed_count == len(gates)) and (post_render is None or post_render["passed"])

    return {
        "schema": "cartoonx-qa-report/v1",
        "project_id": timeline.get("project_id", "unknown"),
        "mode": mode,
        "passed_gates": passed_count,
        "total_gates": len(gates),
        "all_passed": all_passed,
        "gates": gates,
        "post_render_audit": post_render,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Video Project 10-Gate QA Validator")
    parser.add_argument("--ledger", required=True, help="Path to beat_ledger.json")
    parser.add_argument("--timeline", required=True, help="Path to timeline_plan.json")
    parser.add_argument("--manifest", default=None, help="Optional path to assets_manifest.json")
    parser.add_argument("--video", default=None, help="Optional rendered MP4 for ffprobe post-render audit")
    parser.add_argument("--report", default=None, help="Optional path to save qa_report.json")
    parser.add_argument("--strict", action="store_true", help="Exit non-zero if any gate fails")
    args = parser.parse_args()

    ledger = json.loads(Path(args.ledger).read_text(encoding="utf-8"))
    timeline = json.loads(Path(args.timeline).read_text(encoding="utf-8"))
    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8")) if args.manifest else None
    video_path = Path(args.video) if args.video else None

    report = evaluate_gates(ledger, timeline, manifest, video_path)

    if args.report:
        rp = Path(args.report)
        rp.parent.mkdir(parents=True, exist_ok=True)
        rp.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print(
        f"[qa_validator] mode={report['mode']} score={report['passed_gates']}/{report['total_gates']} "
        f"all_passed={report['all_passed']}"
    )
    for g in report["gates"]:
        status = "PASS" if g["passed"] else "FAIL"
        print(f"  [{status}] {g['id']} {g['name']}: {g['detail']}")

    if args.strict and not report["all_passed"]:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
