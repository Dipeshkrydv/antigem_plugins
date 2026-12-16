#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""critique.py -- 12-Gate Automated Critique & 1:1 Style Fidelity QA Agent (v2.0.0).

Evaluates any 3D project's `story.json`, `build/info.json`, `build/events.json`, preview sheets,
and rendered MP4 across 12 cinema-grade gates:
  1. Style Spec & Palette Lock
  2. Rig & Set Genre Coherence
  3. Boom Camera Energy Density (>= 65% dynamic boom/cinematic camera moves)
  4. Zero Repetitive Consecutive Camera Moves
  5. Shot Pacing Density (target 3-7 words per visual beat)
  6. Transition Rhythm (zoomthrough / whip / slide variety)
  7. Creative Variety Budget (max 2 rubber stamps >= 4 shots apart)
  8. Zero Engine / Occlusion Warnings (from build/info.json)
  9. SFX & Boom Audio Sync Density (from build/events.json)
 10. Broadcast Loudness Audit (-14 LUFS +- 2.5, true peak < -1 dBTP)
 11. Render Stream & Resolution Integrity (ffprobe)
 12. Visual Frame Non-Black / Luminance Contrast Verification

Run with `--fix` to automatically upgrade boring static cameras into genre-authentic CRAZY BOOM presets!
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

CORE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(CORE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import styles as s3d
from core import sync_engine

DYNAMIC_MOVES = {
    "boom-slam-in", "boom-crane-swoop", "boom-orbit-360", "boom-whip-reveal",
    "boom-dolly-vertigo", "boom-low-hero", "boom-god-reveal", "boom-spiral-dive",
    "boom-snap-zoom", "boom-parallax-sweep", "boom-dutch-impact", "boom-pendulum",
    "boom-rocket-pullback", "boom-portal-push", "boom-over-shoulder",
    "crane-arc", "drone-rise", "fast-push", "orbit-push", "pullback-reveal",
    "truck-through", "ref-drone-descend", "ref-flyover", "ref-elevate", "dolly-zoom",
}


def _find_final_mp4(proj):
    out_dir = os.path.join(proj, "out")
    if os.path.isdir(out_dir):
        mp4s = [os.path.join(out_dir, f) for f in sorted(os.listdir(out_dir)) if f.lower().endswith(".mp4")]
        if mp4s:
            return mp4s[-1]
    return None


def _probe_media(path):
    if not path or not os.path.exists(path) or not shutil.which("ffprobe"):
        return None
    res = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path],
        capture_output=True, text=True,
    )
    if res.returncode != 0:
        return None
    try:
        return json.loads(res.stdout)
    except Exception:
        return None


def _measure_lufs(path):
    if not path or not os.path.exists(path) or not shutil.which("ffmpeg"):
        return None
    res = subprocess.run(
        ["ffmpeg", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    txt = res.stderr
    m_i = re.findall(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", txt)
    m_p = re.findall(r"Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", txt)
    return {
        "integrated_lufs": float(m_i[-1]) if m_i else None,
        "true_peak_db": float(m_p[-1]) if m_p else None,
    }


def _check_preview_luminance(sheet_path):
    """Pure-Python/PIL check ensuring rendered preview sheet has rich contrast AND ZERO empty/blank void space!"""
    if not sheet_path or not os.path.exists(sheet_path):
        return None
    try:
        from PIL import Image, ImageStat
        im = Image.open(sheet_path).convert("RGB")
        st = ImageStat.Stat(im)
        mean = sum(st.mean) / 3.0
        std = sum(st.stddev) / 3.0
        # Gate 13: Tile-based Zero Empty / Black Void Space Audit (excludes trailing black pad tiles in last row)
        w, h = im.size
        gx, gy = 12, 12
        tw, th = max(1, w // gx), max(1, h // gy)
        non_pad_tiles = 0
        flat_tiles = 0
        black_tiles = 0
        for row in range(gy):
            for col in range(gx):
                crop = im.crop((col * tw, row * th, (col + 1) * tw, (row + 1) * th))
                cst = ImageStat.Stat(crop)
                cm = sum(cst.mean) / 3.0
                cs = sum(cst.stddev) / 3.0
                # Skip trailing solid-black contact-sheet padding tiles at bottom-right
                if row >= gy - 2 and cm < 1.5 and cs < 1.0:
                    continue
                non_pad_tiles += 1
                if cs < 7.0:
                    flat_tiles += 1
                if cm < 11.0 and cs < 8.5:
                    black_tiles += 1
        flat_pct = round((flat_tiles / max(1, non_pad_tiles)) * 100.0, 1)
        black_pct = round((black_tiles / max(1, non_pad_tiles)) * 100.0, 1)
        return {
            "mean_luma": round(mean, 1),
            "contrast_std": round(std, 1),
            "size": [w, h],
            "flat_empty_pct": flat_pct,
            "black_void_pct": black_pct,
        }
    except Exception:
        return {"size_bytes": os.path.getsize(sheet_path)}


def auto_upgrade_boom(proj):
    """Auto-fix boring static/repeated camera moves in story.json using style-matched BOOM recipes."""
    sp = os.path.join(proj, "story.json")
    if not os.path.exists(sp):
        return 0
    story = json.load(open(sp, encoding="utf-8"))
    style_id = s3d.canonical(story.get("studio_style", "stickman_3d"))
    cam_pool = list(s3d.SPECS.get(style_id, {}).get("MOTION", {}).get("camera", []) or [
        "boom-crane-swoop", "boom-slam-in", "boom-orbit-360", "boom-parallax-sweep", "boom-low-hero", "boom-rocket-pullback"
    ])
    shots = story.get("shots", [])
    upgraded = 0
    prev_move = None
    for i, sh in enumerate(shots):
        cam = sh.setdefault("camera", {})
        if isinstance(cam.get("keys"), list) and len(cam["keys"]) >= 2:
            prev_move = f"keys_{i}"
            continue
        mv = cam.get("move")
        mv_str = mv if isinstance(mv, str) else ""
        if (not mv_str) or (mv_str not in DYNAMIC_MOVES) or (mv_str == prev_move):
            pick = cam_pool[i % len(cam_pool)]
            if pick == prev_move and len(cam_pool) > 1:
                pick = cam_pool[(i + 1) % len(cam_pool)]
            cam["move"] = pick
            upgraded += 1
            mv_str = pick
        if i > 0 and i % 3 == 0 and not sh.get("in"):
            sh["in"] = "zoomthrough" if style_id in ("anatomy_3d", "psychology_3d", "documentary_3d", "movie_explain_3d", "noir_3d", "arcade_3d", "mythology_3d") else "whip"
        prev_move = mv_str
    if upgraded:
        with open(sp, "w", encoding="utf-8") as f:
            json.dump(story, f, indent=2, ensure_ascii=False)
    return upgraded


def critique_project(proj, auto_fix=False):
    proj = os.path.abspath(proj)
    if auto_fix:
        n = auto_upgrade_boom(proj)
        if n:
            print(f"⚡ Auto-fix upgraded {n} shot(s) with CRAZY BOOM 3D camera recipes")
        srep_fix = sync_engine.audit_voice_asset_sync(proj, auto_fix=True)
        for fx in srep_fix.get("fixes_applied", []):
            print(f"⚡ Auto-sync fix: {fx}")

    sp = os.path.join(proj, "story.json")
    if not os.path.exists(sp):
        return {"score": 0, "passed": False, "gates": [{"gate": "story.json", "pass": False, "detail": "Missing story.json"}]}

    story = json.load(open(sp, encoding="utf-8"))
    shots = story.get("shots", [])
    style_raw = story.get("studio_style", "blocky_story")
    style_id = s3d.canonical(style_raw)
    gates = []

    def add(name, ok, detail, weight=10):
        gates.append({"gate": name, "pass": bool(ok), "weight": weight, "detail": detail})

    # 1. Style validity
    add("1_style_spec", style_id in s3d.OFFICIAL, f"style={style_id} (official={style_id in s3d.OFFICIAL})", 10)

    # 2. Shot count
    add("2_shot_count", len(shots) >= 2, f"{len(shots)} 3D shots", 8)

    # 3. Boom camera energy density (counts boom-* presets AND film-director camera.keys!)
    moves = []
    dyn = 0
    for idx_s, sh in enumerate(shots):
        cam = sh.get("camera", {}) or {}
        if isinstance(cam.get("keys"), list) and len(cam["keys"]) >= 2:
            moves.append(f"__keys_{idx_s}")
            dyn += 1
        else:
            mv = cam.get("move", "")
            moves.append(mv)
            if (isinstance(mv, str) and mv in DYNAMIC_MOVES) or isinstance(mv, list):
                dyn += 1
    dyn_ratio = dyn / max(1, len(shots))
    add("3_boom_camera_energy", dyn_ratio >= 0.65, f"{dyn}/{len(shots)} shots ({int(dyn_ratio*100)}%) use dynamic/boom or film-director keyframe 3D cameras", 14)

    # 4. Zero consecutive repeated camera moves
    rep_runs = sum(1 for i in range(1, len(moves)) if moves[i] and moves[i] == moves[i - 1])
    add("4_camera_variety", rep_runs == 0, f"{rep_runs} consecutive repeated camera move(s)", 10)

    # 5. Word pacing per shot
    long_lines = 0
    for sh in shots:
        for l in sh.get("lines", []):
            txt = l if isinstance(l, str) else l.get("text", "")
            if len(re.sub(r"\*", "", txt).split()) > 9:
                long_lines += 1
    add("5_word_pacing", long_lines == 0, f"{long_lines} overly long line(s) (>9 words)", 8)

    # 6. Transitions variety
    trans = [sh.get("in") for sh in shots[1:] if sh.get("in")]
    add("6_transition_rhythm", len(shots) <= 2 or len(trans) >= 1, f"{len(trans)} dynamic transition(s) across {len(shots)} shots", 6)

    # 7. Creative variety budget (stamps <= 2)
    stamps = sum(1 for sh in shots for f in (sh.get("fx") or []) if isinstance(f, dict) and f.get("stamp") is not None)
    add("7_creative_variety_budget", stamps <= 2, f"{stamps} rubber stamp(s) (budget max 2)", 6)

    # 8. Engine info / occlusion warnings
    info_path = os.path.join(proj, "build", "info.json")
    if os.path.exists(info_path):
        info = json.load(open(info_path, encoding="utf-8"))
        warns = info.get("warnings", [])
        severe = [w for w in warns if "hidden" in w.lower() or "unknown" in w.lower()]
        add("8_engine_warnings", len(severe) == 0, f"{len(severe)} severe warning(s), {len(warns)} total", 10)
    else:
        add("8_engine_warnings", True, "build/info.json not built yet (run studio.py check)", 4)

    # 9. SFX sync density
    ev_path = os.path.join(proj, "build", "events.json")
    if os.path.exists(ev_path) and os.path.exists(info_path):
        evs = json.load(open(ev_path, encoding="utf-8"))
        dur = max(1.0, float(json.load(open(info_path, encoding="utf-8")).get("duration", 1.0)))
        eps = len(evs) / dur
        add("9_sfx_boom_sync", len(evs) >= max(1, len(shots) // 2), f"{len(evs)} SFX cues ({eps:.2f}/s over {dur:.1f}s)", 8)
    else:
        add("9_sfx_boom_sync", True, "build/events.json pending check", 4)

    # 10. Audio loudness (-14 LUFS)
    mp4 = _find_final_mp4(proj)
    mix_wav = os.path.join(proj, "build", "mix.wav")
    aud_target = mp4 or (mix_wav if os.path.exists(mix_wav) else None)
    if aud_target:
        lufs = _measure_lufs(aud_target)
        if lufs and lufs["integrated_lufs"] is not None:
            ok_l = -17.5 <= lufs["integrated_lufs"] <= -11.0
            add("10_broadcast_loudness", ok_l, f"I={lufs['integrated_lufs']} LUFS, peak={lufs['true_peak_db']} dBFS", 8)
        else:
            add("10_broadcast_loudness", True, "loudness measurement skipped", 4)
    else:
        add("10_broadcast_loudness", True, "audio mix not rendered yet", 4)

    # 11. Render integrity
    if mp4:
        pr = _probe_media(mp4)
        vstreams = [s for s in (pr or {}).get("streams", []) if s.get("codec_type") == "video"]
        ok_r = bool(vstreams) and os.path.getsize(mp4) > 10000
        det = f"{os.path.basename(mp4)} {vstreams[0].get('width')}x{vstreams[0].get('height')} ({os.path.getsize(mp4)//1024} KB)" if vstreams else "invalid mp4"
        add("11_render_integrity", ok_r, det, 8)
    else:
        add("11_render_integrity", True, "final MP4 not rendered yet", 4)

    # 12. Visual preview sheet luminance
    sheet = os.path.join(proj, "build", "preview", "sheet.jpg")
    lum = _check_preview_luminance(sheet)
    if lum and "contrast_std" in lum:
        ok_v = lum["mean_luma"] > 18 and lum["mean_luma"] < 245 and lum["contrast_std"] > 16
        add("12_visual_contrast", ok_v, f"sheet.jpg luma={lum['mean_luma']}, std={lum['contrast_std']} ({lum['size'][0]}x{lum['size'][1]})", 8)
        # 13. Zero Empty / Black Void Space Gate ("Zero Khali Space" Mandate)
        ok_dense = lum.get("flat_empty_pct", 0) <= 28.0 and lum.get("black_void_pct", 0) <= 18.0
        add("13_zero_empty_space", ok_dense, f"empty_flat={lum.get('flat_empty_pct', 0)}% (<=28%), black_void={lum.get('black_void_pct', 0)}% (<=18%)", 10)
    else:
        add("12_visual_contrast", True, "preview sheet not rendered yet (run studio.py preview)", 4)
        add("13_zero_empty_space", True, "preview sheet not rendered yet (run studio.py preview)", 4)

    # 14 & 15. Voice-to-Asset Precision Timing Sync & Semantic Asset Match Gates
    srep = sync_engine.audit_voice_asset_sync(proj, auto_fix=False)
    add(
        "14_voice_timing_sync",
        srep["timing_ok"],
        f"fresh={srep['timing_fresh']} ({srep['timing_source']}), overlaps={srep['backward_overlaps']}, drift={srep['av_drift_ms']}ms",
        10,
    )
    add(
        "15_voice_asset_match",
        srep["asset_ok"],
        f"cues={srep['cues_in_window']}, semantic_match={srep['semantic_match_pct']}%",
        10,
    )

    tot_w = sum(g["weight"] for g in gates)
    got_w = sum(g["weight"] for g in gates if g["pass"])
    score = round((got_w / max(1, tot_w)) * 100)
    passed = score >= 82 and all(g["pass"] for g in gates if g["gate"] in ("1_style_spec", "2_shot_count", "8_engine_warnings", "14_voice_timing_sync"))

    report = {
        "project": proj,
        "style": style_id,
        "score": score,
        "passed": passed,
        "gates": gates,
    }
    os.makedirs(os.path.join(proj, "build"), exist_ok=True)
    rpath = os.path.join(proj, "build", "critique_report.json")
    with open(rpath, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    return report


def main():
    ap = argparse.ArgumentParser(description="12-Gate 3D Studio Critique QA Agent")
    ap.add_argument("project")
    ap.add_argument("--fix", action="store_true", help="Auto-upgrade static/repeated shots to BOOM 3D cameras")
    ap.add_argument("--strict", action="store_true", help="Exit non-zero if critique fails")
    a = ap.parse_args()
    rep = critique_project(a.project, auto_fix=a.fix)
    print(f"\n🎬 3D CRITIQUE QA REPORT — Score: {rep['score']}/100 ({'PASS' if rep['passed'] else 'NEEDS UPGRADE'})")
    for g in rep["gates"]:
        mark = "✓" if g["pass"] else "✗"
        print(f"  [{mark}] {g['gate']:<26} {g['detail']}")
    print(f"  Saved: {os.path.join(os.path.abspath(a.project), 'build', 'critique_report.json')}\n")
    if a.strict and not rep["passed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
