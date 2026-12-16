#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""router.py -- Unified 4-Engine Omni-Video Studio Router (v2.0.0).

Routes ANY of the 13 official 3D styles across ALL 4 production engines on the machine:
  1. `code_3d`       -- Pure-Code Three.js WebGL PBR + 6 Rigs + 22 Worlds + 15 Boom Cameras + Mobile Software 3D ($0 AI cost)
  2. `ai_image`      -- Routes to `deepdoc` / `image-story-director` (AI Image-Only 5-Lock Animation with 3D-converted style prompts)
  3. `ai_video_flow` -- Routes to `deepx-google-flow` / `video-project` (4s-6s scene-split Flow Video & <=24 Agent batches with 3D boom prompts)
  4. `hybrid_3d`     -- Real Blender (`blender-forge` / `Blender.app`) or `sculta` .glb 3D objects mounted inside Three.js boom-camera scenes
"""
import argparse
import csv
import json
import os
import re
import shutil
import sys

CORE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(CORE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import styles as s3d

EXT_ROOT = os.path.dirname(ROOT)
USER_EXT = os.path.expanduser("~/extensions")
def _first_existing(*paths):
    for p in paths:
        if os.path.exists(p):
            return p
    return paths[0]

DEEPDOC_ENGINE = _first_existing(
    os.path.join(EXT_ROOT, "deepdoc", "skills", "deepdoc", "engine.py"),
    os.path.join(USER_EXT, "deepdoc", "skills", "deepdoc", "engine.py"),
)
DEEPX_FLOW_DIR = _first_existing(
    os.path.join(EXT_ROOT, "deepx-google-flow"),
    os.path.join(USER_EXT, "deepx-google-flow"),
)
VIDEO_PROJECT_DIR = _first_existing(
    os.path.join(EXT_ROOT, "video-project"),
    os.path.join(USER_EXT, "video-project"),
)
BLENDER_FORGE_DIR = _first_existing(
    os.path.join(EXT_ROOT, "blender-forge"),
    os.path.join(USER_EXT, "blender-forge"),
)
BLENDER_APP = os.path.expanduser("~/Applications/Blender.app/Contents/MacOS/Blender")
MOTION_GRAPHIC_DIR = os.path.expanduser("~/Desktop/motion graphic")

ENGINES = ("code_3d", "ai_image", "ai_video_flow", "hybrid_3d")

BOOM_PROMPT_CUES = [
    "explosive 35mm low-angle crane boom swoop sweeping smoothly around the hero with crisp volumetric rim light",
    "dynamic boom slam-in push with subtle depth-of-field rack focus and floating atmospheric particles",
    "cinematic 180-degree 3D orbit revealing foreground parallax and deeply lit 3D world geometry",
    "dramatic Hitchcock dolly-zoom pushing into hero expression while warping 3D background depth",
    "sweeping lateral Z-parallax boom glide passing foreground 3D props into crisp hero reveal",
    "majestic ascending rocket-pullback crane revealing the full scale of the textured 3D world",
]


def detect_backends():
    """Detect all installed video/3D engines on this computer or phone."""
    blender_bin = BLENDER_APP if os.path.exists(BLENDER_APP) else (shutil.which("blender") or "")
    return {
        "code_3d": {
            "available": True,
            "engine": "Three.js WebGL PBR + Pure-Python Software 3D Mobile Fallback",
            "cost": "$0 (100% local code)",
            "entry": os.path.join(ROOT, "studio.py"),
        },
        "ai_image": {
            "available": os.path.exists(DEEPDOC_ENGINE),
            "engine": "deepdoc / image-story-director (5-Lock Consistency Image-Only Animation)",
            "entry": DEEPDOC_ENGINE,
            "skill": "image-story-director",
        },
        "ai_video_flow": {
            "available": os.path.isdir(DEEPX_FLOW_DIR) or os.path.isdir(VIDEO_PROJECT_DIR),
            "engine": "extension_deepx-google-flow + video-project (Nano Banana 3 + Omni Flash 1.2 / Veo 3.1 Lite)",
            "flow_dir": DEEPX_FLOW_DIR,
            "video_project_dir": VIDEO_PROJECT_DIR,
        },
        "hybrid_3d": {
            "available": bool(blender_bin) or os.path.isdir(BLENDER_FORGE_DIR),
            "engine": "Blender 4.5+ / blender-forge / sculta .glb -> Three.js glb-loader.js Stage",
            "blender_bin": blender_bin or None,
            "blender_forge_dir": BLENDER_FORGE_DIR if os.path.isdir(BLENDER_FORGE_DIR) else None,
            "motion_graphic_studio": MOTION_GRAPHIC_DIR if os.path.isdir(MOTION_GRAPHIC_DIR) else None,
        },
    }


def convert_2d_prompt_to_3d(raw_prompt, style_id="stickman_3d", aspect="9:16", boom_idx=0):
    """Upgrade any 2D style prompt into a rich 3D PBR + volumetric lighting + boom-camera prompt."""
    canon = s3d.canonical(style_id)
    st = s3d.get(canon)
    pr = st.get("prompt", {})
    cleaned = re.sub(r"\b(flat 2D|2D vector|2D flat|2d illustration)\b", "stylized 3D volumetric", str(raw_prompt or ""), flags=re.I).strip()
    boom = BOOM_PROMPT_CUES[boom_idx % len(BOOM_PROMPT_CUES)]
    parts = [
        cleaned if cleaned else pr.get("lock", ""),
        f"STYLE LOCK: {pr.get('lock', '')}",
        f"LIGHTING: {pr.get('lighting', '')}",
        f"PALETTE: {pr.get('palette', '')}",
        f"CAMERA: {boom}, {aspect} framing",
        f"QUALITY: {pr.get('quality', '')}, zero on-screen text, zero subtitles, zero watermarks",
    ]
    return ". ".join(p.strip().rstrip(".") for p in parts if p and p.strip()) + "."


def _load_lines(proj, lines_file="LINES.tsv"):
    lpath = lines_file if os.path.isabs(lines_file) else os.path.join(proj, lines_file)
    out = []
    if lpath.endswith(".tsv") and os.path.exists(lpath):
        with open(lpath, encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                txt = (r.get("text") or "").strip()
                if txt:
                    out.append(txt)
    elif os.path.exists(lpath):
        with open(lpath, encoding="utf-8") as f:
            for line in f:
                t = line.strip()
                if t:
                    out.append(t)
    return out or [
        "Look closer at this 3D world,",
        "because everything changes in one second.",
        "Watch how depth and camera boom energy transform the story.",
    ]


def _load_measured_line_timings(proj):
    """Read real voice timings from build/timing.json if present (eliminates word-count duration guesswork!)."""
    tpath = os.path.join(proj, "build", "timing.json")
    if os.path.exists(tpath):
        try:
            tf = json.load(open(tpath, encoding="utf-8"))
            if isinstance(tf.get("lines"), list) and tf["lines"]:
                return tf["lines"], tf.get("source", "timing.json")
        except Exception:
            pass
    return None, None


def export_ai_image_pack(proj, style="stickman_3d", aspect="9:16", title="Untitled 3D Story", lines_file="LINES.tsv"):
    """Export a voice-synced 3D-style prompt brief & shot list ready for `deepdoc` / `image-story-director`."""
    canon = s3d.canonical(style)
    st = s3d.get(canon)
    spec = s3d.SPECS[canon]
    pr = st["prompt"]
    measured, tsrc = _load_measured_line_timings(proj)
    lines = [l.get("text", "") for l in measured] if measured else _load_lines(proj, lines_file)
    os.makedirs(proj, exist_ok=True)

    beats = []
    cur_t = 0.0
    for i, line in enumerate(lines):
        clean_line = re.sub(r"\*", "", line).strip()
        if measured and i < len(measured):
            t0 = round(float(measured[i]["start"]), 3)
            t1 = round(float(measured[i]["end"]), 3)
            dur_s = round(max(0.35, t1 - t0), 3)
        else:
            dur_s = round(max(2.0, min(2.8, len(clean_line.split()) / 2.6)), 2)
            t0, t1 = round(cur_t, 3), round(cur_t + dur_s, 3)
            cur_t = t1
        beats.append({
            "beat_id": f"BEAT_{i + 1:03d}",
            "spoken_line": clean_line,
            "start_s": t0,
            "end_s": t1,
            "duration_s": dur_s,
            "voice_synced": bool(measured),
            "camera_motion": (spec["MOTION"].get("camera") or ["boom-crane-swoop"])[i % max(1, len(spec["MOTION"].get("camera") or ["boom-crane-swoop"]))],
            "image_prompt_3d": convert_2d_prompt_to_3d(f"Visualizing: {clean_line}", canon, aspect, i),
            "negative_prompt": pr.get("negative", ""),
        })

    brief = {
        "router_engine": "ai_image",
        "target_skill": "image-story-director (deepdoc)",
        "target_cli": DEEPDOC_ENGINE,
        "title": title,
        "style_3d": canon,
        "style_label": spec["LABEL"],
        "aspect": aspect,
        "voice_synced": bool(measured),
        "timing_source": tsrc or "estimated",
        "palette": {k: v["hex"] for k, v in spec["PALETTE"].items() if isinstance(v, dict)},
        "master_style_lock_3d": pr["lock"],
        "beats": beats,
        "next_commands": [
            f'python3 "{DEEPDOC_ENGINE}" doctor',
            f'python3 "{DEEPDOC_ENGINE}" script-audit --project "{proj}"',
            f'python3 "{DEEPDOC_ENGINE}" timeline --project "{proj}" --sfx-intensity cinema --transition-mode mixed --caption-style cinema_clean',
            f'python3 "{DEEPDOC_ENGINE}" qa --project "{proj}" --strict',
            f'python3 "{DEEPDOC_ENGINE}" render --project "{proj}"',
            f'python3 "{DEEPDOC_ENGINE}" verify-output --project "{proj}"',
        ],
    }
    out_path = os.path.join(proj, "image_story_brief_3d.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(brief, f, indent=2, ensure_ascii=False)
    print(f"✓ Exported AI Image-Only 3D Brief ({len(beats)} beats, style={canon}, voice_synced={bool(measured)}) -> {out_path}")
    return out_path


def export_ai_video_flow_pack(proj, style="stickman_3d", aspect="9:16", title="Untitled 3D Film", lines_file="LINES.tsv"):
    """Export voice-synced 4s-6s scene-split Google Flow 3D Video shots + <=24 Agent batch packs."""
    canon = s3d.canonical(style)
    st = s3d.get(canon)
    spec = s3d.SPECS[canon]
    pr = st["prompt"]
    measured, tsrc = _load_measured_line_timings(proj)
    lines = [l.get("text", "") for l in measured] if measured else _load_lines(proj, lines_file)
    os.makedirs(proj, exist_ok=True)

    # Group spoken lines into tight 4s-6s video clips locked to actual measured voice windows (NEVER 15s monoliths)
    scenes = []
    buf, wc, s_t0, s_t1 = [], 0, None, None
    for idx, line in enumerate(lines):
        clean = re.sub(r"\*", "", line).strip()
        w = len(clean.split())
        lt0 = float(measured[idx]["start"]) if (measured and idx < len(measured)) else None
        lt1 = float(measured[idx]["end"]) if (measured and idx < len(measured)) else None
        span_dur = (lt1 - s_t0) if (s_t0 is not None and lt1 is not None) else 0.0
        if buf and ((measured and span_dur > 5.8) or (not measured and wc + w > 14)):
            scenes.append((" ".join(buf), s_t0, s_t1))
            buf, wc, s_t0, s_t1 = [clean], w, lt0, lt1
        else:
            if s_t0 is None:
                s_t0 = lt0
            s_t1 = lt1
            buf.append(clean)
            wc += w
    if buf:
        scenes.append((" ".join(buf), s_t0, s_t1))

    shots = []
    cur_t = 0.0
    for i, (sc_text, t0, t1) in enumerate(scenes):
        if t0 is not None and t1 is not None:
            dur = round(max(1.0, t1 - t0), 2)
            st0, st1 = round(t0, 3), round(t1, 3)
        else:
            dur = max(4.0, min(6.0, round(len(sc_text.split()) / 2.6, 1)))
            st0, st1 = round(cur_t, 3), round(cur_t + dur, 3)
            cur_t = st1
        shots.append({
            "scene_id": f"SC_{i + 1:02d}",
            "start_s": st0,
            "end_s": st1,
            "duration_s": dur,
            "voice_synced": bool(measured),
            "narration": sc_text,
            "video_model": "Omni Flash 1.2 (or Veo 3.1 - Lite)",
            "image_anchor_model": "Nano Banana 3 (fallback: 2.1 -> Pro -> 2 Lite)",
            "camera_boom": (spec["MOTION"].get("camera") or ["boom-crane-swoop"])[i % max(1, len(spec["MOTION"].get("camera") or ["boom-crane-swoop"]))],
            "prompt": convert_2d_prompt_to_3d(f"Dynamic 3D action scene for: {sc_text}", canon, aspect, i),
            "negative": pr.get("negative", ""),
        })

    pack = {
        "router_engine": "ai_video_flow",
        "target_mcp": "extension_deepx-google-flow",
        "title": title,
        "style_3d": canon,
        "style_label": spec["LABEL"],
        "aspect": aspect,
        "voice_synced": bool(measured),
        "timing_source": tsrc or "estimated",
        "scene_split_law": "Strict 4s-6s clips per generation (<=24 prompts per Flow Agent batch)",
        "style_lock_3d": pr["lock"],
        "shots": shots,
    }
    out_json = os.path.join(proj, "SHOTS_3D_FLOW.json")
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(pack, f, indent=2, ensure_ascii=False)

    # Write <=24-prompt batch text files ready for Flow Agent Mode
    batch_dir = os.path.join(proj, "flow_batches")
    os.makedirs(batch_dir, exist_ok=True)
    batch_files = []
    for b_idx in range(0, len(shots), 24):
        chunk = shots[b_idx:b_idx + 24]
        bp = os.path.join(batch_dir, f"flow_batch_{(b_idx // 24) + 1:02d}.txt")
        with open(bp, "w", encoding="utf-8") as f:
            f.write(f"# DeepX Google Flow 3D Batch {(b_idx // 24) + 1} | Style: {spec['LABEL']} ({aspect})\n\n")
            for s in chunk:
                f.write(f"[{s['scene_id']} | {s['duration_s']}s | {s['camera_boom']}]\n{s['prompt']}\n\n")
        batch_files.append(bp)

    print(f"✓ Exported Google Flow 3D Video Pack ({len(shots)} 4s-6s scenes, {len(batch_files)} batch file(s)) -> {out_json}")
    return out_json


def export_hybrid_glb_manifest(proj, style="documentary_3d", glb_files=None):
    """Register real Blender / blender-forge / sculta .glb assets for mounting in Three.js story.json."""
    os.makedirs(os.path.join(proj, "assets"), exist_ok=True)
    found = list(glb_files or [])
    for fn in sorted(os.listdir(os.path.join(proj, "assets"))):
        if fn.lower().endswith(".glb"):
            rel = f"assets/{fn}"
            if rel not in found:
                found.append(rel)
    manifest = {
        "router_engine": "hybrid_3d",
        "style_3d": s3d.canonical(style),
        "glb_assets": found,
        "blender_bin": BLENDER_APP if os.path.exists(BLENDER_APP) else None,
        "usage_in_story_json": [
            {"type": "glb", "path": p, "at": [0, 0, 0], "size": 3.6, "spin": 0.6, "float": True}
            for p in (found or ["assets/hero_model.glb"])
        ],
    }
    out = os.path.join(proj, "hybrid_glb_manifest.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    print(f"✓ Wrote Hybrid 3D GLB Manifest ({len(found)} .glb found) -> {out}")
    return out


def main():
    ap = argparse.ArgumentParser(description="Unified 4-Engine 3D Video Studio Router")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("backends", help="Inspect all 4 available rendering/generation backends")

    p_exp = sub.add_parser("export", help="Export 3D style prompt packs for ai_image / ai_video_flow / hybrid_3d")
    p_exp.add_argument("project")
    p_exp.add_argument("--engine", choices=ENGINES, required=True)
    p_exp.add_argument("--style", default="stickman_3d")
    p_exp.add_argument("--aspect", default="9:16")
    p_exp.add_argument("--title", default="My 3D Video")
    p_exp.add_argument("--lines", default="LINES.tsv")

    p_conv = sub.add_parser("convert-prompt", help="Upgrade any 2D prompt into a 3D PBR + Boom Camera prompt")
    p_conv.add_argument("prompt")
    p_conv.add_argument("--style", default="stickman_3d")
    p_conv.add_argument("--aspect", default="9:16")

    a = ap.parse_args()
    if a.cmd == "backends":
        print(json.dumps(detect_backends(), indent=2))
    elif a.cmd == "convert-prompt":
        print(convert_2d_prompt_to_3d(a.prompt, style_id=a.style, aspect=a.aspect))
    elif a.cmd == "export":
        proj = os.path.abspath(a.project)
        if a.engine == "ai_image":
            export_ai_image_pack(proj, style=a.style, aspect=a.aspect, title=a.title, lines_file=a.lines)
        elif a.engine == "ai_video_flow":
            export_ai_video_flow_pack(proj, style=a.style, aspect=a.aspect, title=a.title, lines_file=a.lines)
        elif a.engine == "hybrid_3d":
            export_hybrid_glb_manifest(proj, style=a.style)
        else:
            from core import planner
            planner.plan_from_lines(proj, style=a.style, aspect=a.aspect, title=a.title, lines_file=a.lines)


if __name__ == "__main__":
    main()
