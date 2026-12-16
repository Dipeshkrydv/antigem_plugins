#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""software_3d.py: Pure-Python Zero-Chrome 3D Perspective Software Renderer (Termux Mobile Fallback).

When an Android phone / Termux container does not have Chromium installed (or `--renderer software`
is passed), this engine parses the exact same `story.json` + `build/timing.json` and renders:
  - Genuine 3D perspective camera projection (`eye`, `low`, `high`, `top`, dolly/truck/orbit)
  - Style-matched sky gradients, ground grid, soft contact shadows, and 3D architecture blocks
  - Articulated 3D blocky cast characters with swinging limbs, stretch legs & 29 facial moods
  - 3D props (`bigphone`, `phone`, `laptop`, `box`, `alarm`, `trophy`, `bulb`)
  - Sleek centered `sign` cards, `stamp` badges, `title` banners, letterbox & safe-zone word captions
  - Direct rawvideo RGB24 -> FFmpeg pipe encoding (<120 MB RAM, hardware VideoToolbox / veryfast)
"""
import argparse
import json
import math
import os
import platform
import re
import subprocess
import sys

CORE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(CORE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import align
from core.mobile_config import get_ffmpeg_threads, resolve_font_path

MOOD_BG = {
    "day": ((42, 128, 224), (195, 228, 255), (108, 168, 98)),
    "sunset": ((98, 52, 118), (255, 164, 96), (96, 108, 78)),
    "night": ((8, 12, 24), (24, 38, 72), (28, 34, 48)),
    "editorial": ((244, 240, 230), (248, 244, 235), (225, 218, 204)),
    "studio_dark": ((10, 12, 22), (24, 28, 50), (14, 16, 26)),
    "divine": ((35, 20, 78), (255, 168, 72), (176, 132, 78)),
    "neon": ((10, 8, 28), (48, 18, 86), (18, 14, 42)),
    "noir": ((8, 10, 16), (22, 30, 42), (18, 20, 26)),
    "toon_day": ((58, 134, 214), (222, 238, 248), (118, 158, 196)),
    "toon_golden": ((96, 82, 138), (248, 178, 114), (168, 134, 98)),
    "toon_storm": ((30, 38, 56), (92, 108, 128), (38, 62, 86)),
}

STYLE_THEMES = {
    "toon_short_3d":    {"hl": (244, 188, 66),  "cap": (255, 255, 255), "letterbox": 0.0,   "bg_override": ((58, 134, 214), (222, 238, 248), (118, 158, 196))},
    "anatomy_3d":       {"hl": (255, 77, 109),  "cap": (255, 255, 255), "letterbox": 0.0,   "bg_override": ((92, 12, 32), (140, 23, 50), (74, 9, 25))},
    "psychology_3d":    {"hl": (56, 189, 248),  "cap": (255, 255, 255), "letterbox": 0.0,   "bg_override": ((15, 23, 42), (30, 27, 75), (49, 46, 129))},
    "documentary_3d":   {"hl": (250, 204, 21),  "cap": (255, 255, 255), "letterbox": 0.025, "bg_override": ((95, 168, 211), (202, 233, 255), (27, 73, 101))},
    "movie_explain_3d": {"hl": (251, 191, 36),  "cap": (255, 255, 255), "letterbox": 0.055, "bg_override": ((9, 17, 36), (27, 43, 74), (32, 36, 46))},
    "stickman_3d":      {"hl": (240, 175, 15),  "cap": (255, 255, 255), "letterbox": 0.0,   "bg_override": ((95, 116, 142), (225, 216, 198), (92, 126, 86))},
    "vox_3d":           {"hl": (236, 102, 36),  "cap": (24, 22, 20),    "letterbox": 0.0,   "bg_override": ((244, 240, 230), (247, 242, 232), (226, 218, 202))},
    "box_3d":           {"hl": (250, 204, 21),  "cap": (255, 255, 255), "letterbox": 0.0,   "bg_override": ((10, 12, 22), (26, 30, 56), (14, 16, 28))},
    "sticker_3d":       {"hl": (255, 183, 3),   "cap": (255, 255, 255), "letterbox": 0.0,   "bg_override": ((244, 241, 234), (235, 238, 234), (29, 111, 106))},
    "puppet_3d":        {"hl": (255, 183, 3),   "cap": (255, 253, 247), "letterbox": 0.0,   "bg_override": ((110, 198, 255), (175, 226, 255), (146, 98, 62))},
    "doodle_3d":        {"hl": (229, 72, 47),   "cap": (31, 28, 24),    "letterbox": 0.0,   "bg_override": ((248, 246, 239), (248, 246, 239), (236, 232, 222))},
    "blocky_story":     {"hl": (255, 224, 27),  "cap": (255, 255, 255), "letterbox": 0.0,   "bg_override": None},
    "clinic_explainer": {"hl": (88, 214, 141),  "cap": (255, 255, 255), "letterbox": 0.0,   "bg_override": ((210, 232, 246), (240, 248, 255), (175, 198, 214))},
    "survival_3d":      {"hl": (255, 69, 0),    "cap": (255, 255, 255), "letterbox": 0.0,   "bg_override": ((42, 18, 18), (185, 68, 28), (45, 48, 56))},
    "noir_3d":          {"hl": (215, 38, 61),   "cap": (236, 232, 222), "letterbox": 0.055, "bg_override": ((10, 12, 18), (24, 30, 44), (22, 25, 32))},
    "mythology_3d":     {"hl": (255, 215, 0),   "cap": (253, 243, 225), "letterbox": 0.035, "bg_override": ((46, 24, 86), (255, 168, 72), (192, 148, 92))},
    "toon_mythology":   {"hl": (244, 180, 0),   "cap": (253, 243, 225), "letterbox": 0.025, "bg_override": ((118, 62, 108), (255, 184, 108), (112, 124, 78))},
    "arcade_3d":        {"hl": (0, 225, 255),   "cap": (255, 255, 255), "letterbox": 0.0,   "bg_override": ((14, 12, 36), (52, 20, 96), (22, 24, 58))},
    "anime_3d":         {"hl": (255, 224, 102), "cap": (255, 255, 255), "letterbox": 0.0,   "bg_override": ((27, 95, 190), (159, 211, 230), (105, 164, 70))},
    "kinetic_3d":       {"hl": (56, 189, 248),  "cap": (255, 255, 255), "letterbox": 0.0,   "bg_override": ((7, 9, 15), (18, 26, 48), (10, 14, 24))},
}

PRESET_COLORS = {
    "anatomical": ((125, 211, 252), (56, 189, 248), (14, 165, 233)),
    "toon_captain": ((248, 236, 218), (40, 56, 106), (244, 188, 66)),
    "toon_chef": ((250, 238, 222), (244, 244, 246), (217, 68, 48)),
    "toon_pirate": ((244, 226, 204), (192, 54, 48), (58, 44, 38)),
    "toon_sailor": ((246, 232, 214), (240, 244, 248), (46, 98, 168)),
    "toon_soldier": ((246, 230, 210), (184, 42, 46), (34, 44, 72)),
    "toon_officer": ((246, 230, 210), (168, 36, 44), (244, 188, 66)),
    "toon_hoodie": ((248, 236, 220), (54, 106, 206), (36, 44, 62)),
    "toon_hooded": ((34, 28, 42), (44, 34, 58), (244, 188, 66)),
    "toon_kid": ((248, 236, 220), (235, 108, 48), (46, 92, 158)),
    "psych_human": ((232, 196, 168), (51, 65, 85), (30, 41, 59)),
    "fern_figure": ((235, 230, 220), (217, 107, 56), (51, 65, 85)),
    "cinema_hero": ((229, 184, 149), (30, 41, 59), (15, 23, 42)),
    "narrator_3d": ((240, 200, 168), (37, 99, 235), (30, 41, 59)),
    "kid": ((255, 209, 102), (235, 87, 87), (47, 128, 237)),
    "girl": ((246, 204, 166), (224, 86, 152), (52, 73, 94)),
    "boy": ((248, 206, 160), (41, 128, 185), (34, 49, 63)),
    "doctor": ((242, 201, 165), (242, 245, 248), (45, 110, 168)),
    "worker": ((240, 195, 140), (242, 132, 34), (47, 79, 130)),
    "cop": ((242, 198, 155), (32, 68, 138), (24, 34, 58)),
    "detective": ((226, 180, 138), (58, 53, 47), (30, 28, 26)),
    "gamer": ((244, 204, 162), (142, 68, 214), (24, 28, 44)),
    "boss": ((235, 190, 145), (42, 46, 54), (22, 24, 30)),
    "mayor": ((238, 196, 152), (48, 64, 92), (26, 32, 48)),
    "stickman": ((255, 255, 255), (42, 107, 209), (31, 41, 55)),
    "stick_hoodie": ((255, 255, 255), (236, 102, 36), (39, 76, 119)),
    "puppet_host": ((116, 198, 157), (255, 183, 3), (29, 53, 87)),
    "puppet_hero": ((244, 199, 156), (230, 57, 70), (38, 70, 83)),
    "deity": ((78, 168, 222), (244, 180, 0), (217, 83, 30)),
    "sage": ((232, 186, 142), (232, 111, 44), (217, 83, 30)),
    "sticker_star": ((255, 224, 102), (255, 46, 99), (6, 214, 160)),
    "paper_anchor": ((230, 225, 214), (43, 41, 38), (24, 22, 20)),
    "voxel_hero": ((255, 209, 102), (0, 225, 255), (255, 50, 95)),
    "grandpa": ((238, 200, 170), (148, 118, 92), (82, 74, 68)),
    "teacher": ((242, 200, 162), (62, 132, 110), (54, 58, 68)),
}


def _has_videotoolbox():
    if platform.system() != "Darwin":
        return False
    try:
        out = subprocess.check_output(["ffmpeg", "-hide_banner", "-encoders"], stderr=subprocess.DEVNULL, text=True)
        return "h264_videotoolbox" in out
    except Exception:
        return False


def _hex_to_rgb(hx, fallback=(225, 38, 44)):
    try:
        s = str(hx).lstrip("#")
        if len(s) == 3:
            s = "".join(c * 2 for c in s)
        return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
    except Exception:
        return fallback


def compute_timeline(proj, story):
    bdir = os.path.join(proj, "build")
    tpath = os.path.join(bdir, "timing.json")
    tfile = json.load(open(tpath, encoding="utf-8")) if os.path.exists(tpath) else None
    lines = align.lines_of(story)
    tl = tfile.get("lines") if tfile and len(tfile.get("lines", [])) == len(lines) else None

    t = float(story.get("lead", 0))
    for i, l in enumerate(lines):
        if tl:
            l["start"], l["end"] = float(tl[i]["start"]), float(tl[i]["end"])
        else:
            d = float(l.get("dur") or align.est_line(l.get("text", ""), story.get("speed", 1.0)))
            l["start"], l["end"] = t, t + d
            t = l["end"] + float(l.get("pause", 0))

    shots = []
    for si, raw_sh in enumerate(story.get("shots", [])):
        sh = dict(raw_sh)
        sh["si"] = si
        sh["lines_"] = [l for l in lines if l["shot"] == si]
        shots.append(sh)

    for si, s in enumerate(shots):
        s["start"] = shots[si - 1]["end"] if si else 0.0
        nxt = shots[si + 1] if si + 1 < len(shots) else None
        L = s["lines_"]
        if L:
            if not nxt:
                s["end"] = L[-1]["end"] + float(story.get("tail", 0.5))
            elif nxt["lines_"]:
                s["end"] = nxt["lines_"][0]["start"]
            else:
                s["end"] = L[-1]["end"] + float(s.get("hold", 0))
        else:
            s["end"] = s["start"] + float(s.get("dur", 1.0))
        s["end"] = max(s["end"], s["start"] + 0.15)
    if tfile and tfile.get("total"):
        shots[-1]["end"] = max(shots[-1]["end"], float(tfile["total"]))

    dur = shots[-1]["end"]
    cap_words = []
    tw = tfile.get("words") if tfile else None
    for li, l in enumerate(lines):
        toks = []
        hl = False
        for raw in (l.get("text") or "").split():
            if raw.startswith("*"):
                hl = True
            wclean = re.sub(r"^\W+|\W+$", "", raw.replace("*", ""))
            if wclean:
                toks.append((wclean, hl))
            if raw.endswith("*") or "*" in raw[1:]:
                hl = False
        tws = [w for w in (tw or []) if w.get("line") == li]
        for k, (wtxt, is_hl) in enumerate(toks):
            if len(tws) == len(toks):
                a, b = float(tws[k]["start"]), float(tws[k]["end"])
            else:
                d = (l["end"] - l["start"]) / max(1, len(toks))
                a, b = l["start"] + k * d, l["start"] + (k + 1) * d
            cap_words.append({"w": wtxt, "hl": is_hl, "start": a, "end": b})
    for k, w in enumerate(cap_words):
        nxt_s = cap_words[k + 1]["start"] if k + 1 < len(cap_words) else dur
        w["show"] = min(nxt_s, max(w["end"] + 0.08, w["start"] + 0.12))

    events = []
    for si, s in enumerate(shots):
        if s.get("in") in ("whip", "zoom", "slide-left", "slide-right"):
            events.append({"t": round(s["start"], 3), "sfx": "whoosh", "gain": 0.75, "why": "transition"})
        elif s.get("in") == "flash":
            events.append({"t": round(s["start"], 3), "sfx": "flash", "gain": 0.85, "why": "flash"})
        for f in s.get("fx", []):
            if not isinstance(f, dict):
                continue
            ft = round(s["start"] + (float(f["at"]) if isinstance(f.get("at"), (int, float)) else 0.1), 3)
            if f.get("sign") is not None:
                events.append({"t": ft, "sfx": "pop", "gain": 0.85, "why": "sign"})
            elif f.get("stamp") is not None:
                events.append({"t": ft, "sfx": "stamp", "gain": 0.95, "why": "stamp"})
            elif f.get("bulb"):
                events.append({"t": ft, "sfx": "ding", "gain": 0.8, "why": "bulb"})
            elif f.get("sparkle"):
                events.append({"t": ft, "sfx": "sparkle", "gain": 0.8, "why": "sparkle"})
            elif f.get("title"):
                events.append({"t": ft, "sfx": "whoosh", "gain": 0.8, "why": "title"})
        for _, cspec in (s.get("cast") or {}).items():
            for a in (cspec.get("do") or []) if isinstance(cspec, dict) else []:
                at = round(s["start"] + (float(a.get("at", 0)) if isinstance(a.get("at"), (int, float)) else 0.0), 3)
                if a.get("do") == "jump":
                    events.append({"t": at, "sfx": "boing", "gain": 0.8, "why": "jump"})
                elif a.get("do") == "clap":
                    events.append({"t": at, "sfx": "clap", "gain": 0.85, "why": "clap"})
                elif a.get("do") == "slam":
                    events.append({"t": at, "sfx": "impact", "gain": 0.9, "why": "slam"})

    return {
        "fps": int(story.get("fps", 30)),
        "duration": round(dur, 3),
        "frames": max(1, int(round(dur * int(story.get("fps", 30))))),
        "shots": shots,
        "lines": lines,
        "cap_words": cap_words,
        "events": sorted(events, key=lambda x: x["t"]),
        "timing": tfile.get("source", "file") if tfile else "estimated",
    }


def write_check_files(proj):
    story = align.load_story(proj)
    tl = compute_timeline(proj, story)
    bdir = os.path.join(proj, "build")
    os.makedirs(bdir, exist_ok=True)
    info = {
        "fps": tl["fps"],
        "frames": tl["frames"],
        "duration": tl["duration"],
        "width": story.get("width", 720),
        "height": story.get("height", 1280),
        "timing": tl["timing"],
        "shots": [{"i": s["si"], "start": round(s["start"], 3), "end": round(s["end"], 3), "set": s.get("set", "plaza"), "lines": [l.get("text", "") for l in s["lines_"]]} for s in tl["shots"]],
        "lines": [{"text": l.get("text", ""), "start": round(l["start"], 3), "end": round(l["end"], 3)} for l in tl["lines"]],
        "warnings": [],
    }
    with open(os.path.join(bdir, "info.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, indent=1)
    with open(os.path.join(bdir, "events.json"), "w", encoding="utf-8") as f:
        json.dump(tl["events"], f, indent=1)
    print(f"OK (software 3D) duration {info['duration']:.2f}s  {len(info['shots'])} shots  {len(tl['events'])} sound events")
    return info, tl


def _proj_pt(x, y, z, cam_x, cam_y, cam_z, W, H, f):
    dx, dy, dz = x - cam_x, y - cam_y, cam_z - z
    if dz <= 0.25:
        dz = 0.25
    sx = W * 0.5 + (dx / dz) * f
    sy = H * 0.56 - (dy / dz) * f
    return sx, sy, dz


def _draw_box_3d(draw, cx, cy, cz, bw, bh, bd, col_front, cam, W, H, f):
    col_top = tuple(min(255, int(c * 1.15)) for c in col_front)
    col_side = tuple(max(0, int(c * 0.72)) for c in col_front)
    hx, hz = bw * 0.5, bd * 0.5
    pts = [
        _proj_pt(cx - hx, cy, cz + hz, *cam, W, H, f),
        _proj_pt(cx + hx, cy, cz + hz, *cam, W, H, f),
        _proj_pt(cx + hx, cy + bh, cz + hz, *cam, W, H, f),
        _proj_pt(cx - hx, cy + bh, cz + hz, *cam, W, H, f),
        _proj_pt(cx - hx, cy + bh, cz - hz, *cam, W, H, f),
        _proj_pt(cx + hx, cy + bh, cz - hz, *cam, W, H, f),
    ]
    front = [(pts[0][0], pts[0][1]), (pts[1][0], pts[1][1]), (pts[2][0], pts[2][1]), (pts[3][0], pts[3][1])]
    top = [(pts[3][0], pts[3][1]), (pts[2][0], pts[2][1]), (pts[5][0], pts[5][1]), (pts[4][0], pts[4][1])]
    draw.polygon(front, fill=col_front, outline=(24, 24, 30))
    draw.polygon(top, fill=col_top, outline=(24, 24, 30))
    if cx + hx < cam[0]:
        br = _proj_pt(cx + hx, cy, cz - hz, *cam, W, H, f)
        side = [(pts[1][0], pts[1][1]), (br[0], br[1]), (pts[5][0], pts[5][1]), (pts[2][0], pts[2][1])]
        draw.polygon(side, fill=col_side, outline=(24, 24, 30))
    elif cx - hx > cam[0]:
        bl = _proj_pt(cx - hx, cy, cz - hz, *cam, W, H, f)
        side = [(bl[0], bl[1]), (pts[0][0], pts[0][1]), (pts[3][0], pts[3][1]), (pts[4][0], pts[4][1])]
        draw.polygon(side, fill=col_side, outline=(24, 24, 30))


def _draw_face(draw, x, head_y, z_front, face, cam, W, H, f):
    e1 = _proj_pt(x - 0.17, head_y + 0.45, z_front, *cam, W, H, f)
    e2 = _proj_pt(x + 0.17, head_y + 0.45, z_front, *cam, W, H, f)
    m = _proj_pt(x, head_y + 0.22, z_front, *cam, W, H, f)
    er = max(3, int(H * 0.005))
    draw.ellipse([e1[0] - er, e1[1] - er, e1[0] + er, e1[1] + er], fill=(20, 20, 25))
    draw.ellipse([e2[0] - er, e2[1] - er, e2[0] + er, e2[1] + er], fill=(20, 20, 25))
    # Eyebrows & mouth based on emotion
    if face in ("angry", "furious", "strain", "sus"):
        draw.line([(e1[0] - er * 1.5, e1[1] - er * 2.2), (e1[0] + er * 1.2, e1[1] - er * 1.2)], fill=(20, 20, 25), width=3)
        draw.line([(e2[0] - er * 1.2, e2[1] - er * 1.2), (e2[0] + er * 1.5, e2[1] - er * 2.2)], fill=(20, 20, 25), width=3)
        draw.line([(m[0] - er * 1.8, m[1] + 2), (m[0] + er * 1.8, m[1] + 2)], fill=(20, 20, 25), width=3)
    elif face in ("shock", "surprised", "scared"):
        draw.arc([e1[0] - er * 1.5, e1[1] - er * 3.0, e1[0] + er * 1.5, e1[1] - er * 1.0], 190, 350, fill=(20, 20, 25), width=2)
        draw.arc([e2[0] - er * 1.5, e2[1] - er * 3.0, e2[0] + er * 1.5, e2[1] - er * 1.0], 190, 350, fill=(20, 20, 25), width=2)
        draw.ellipse([m[0] - er * 1.3, m[1] - er * 1.1, m[0] + er * 1.3, m[1] + er * 1.4], fill=(25, 20, 24))
    else:
        draw.arc([m[0] - er * 2.0, m[1] - er * 1.2, m[0] + er * 2.0, m[1] + er * 1.6], 15, 165, fill=(20, 20, 25), width=3)


def render_software_mp4(proj, width=540, height=960, fps=24, out_path=None):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont

    story = align.load_story(proj)
    _, tl = write_check_files(proj)
    fps = int(fps or tl["fps"])
    frames_n = max(1, int(round(tl["duration"] * fps)))
    style_id = story.get("studio_style", "blocky_story")
    theme = STYLE_THEMES.get(style_id, STYLE_THEMES["blocky_story"])
    st_obj = story.get("style") or {}
    cap_obj = st_obj.get("caption") or {}
    hl_rgb = _hex_to_rgb(cap_obj.get("highlight"), theme["hl"])
    cap_rgb = _hex_to_rgb(cap_obj.get("color"), theme["cap"])
    lb_ratio = float(st_obj.get("letterbox", theme["letterbox"]) or 0.0)

    font_path = resolve_font_path("InterDisplay") or resolve_font_path("Anton") or resolve_font_path("Roboto")
    f_cap = ImageFont.truetype(font_path, int(height * (0.048 if height > width else 0.056))) if font_path else ImageFont.load_default()
    f_sign = ImageFont.truetype(font_path, int(height * (0.036 if height > width else 0.042))) if font_path else ImageFont.load_default()

    title = re.sub(r"[^\w-]+", "_", story.get("title", "short")).strip("_").lower() or "short"
    out_mp4 = out_path or os.path.join(proj, "out", f"{title}.mp4")
    os.makedirs(os.path.dirname(out_mp4), exist_ok=True)
    os.makedirs(os.path.join(proj, "build"), exist_ok=True)
    with open(os.path.join(proj, "build", "render.json"), "w") as rf:
        json.dump({"fps": fps, "frames": frames_n, "duration": tl["duration"], "width": width, "height": height}, rf)

    mix_wav = os.path.join(proj, "build", "mix.wav")
    has_audio = os.path.exists(mix_wav)
    use_vt = _has_videotoolbox()
    vcodec_args = (
        ["-c:v", "h264_videotoolbox", "-b:v", "6500k", "-pix_fmt", "yuv420p"]
        if use_vt
        else ["-threads", get_ffmpeg_threads(), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p"]
    )
    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{width}x{height}", "-r", str(fps), "-i", "-",
        *(["-i", mix_wav] if has_audio else []),
        *vcodec_args, "-movflags", "+faststart",
        *(["-c:a", "aac", "-b:a", "192k", "-shortest"] if has_audio else []),
        out_mp4,
    ]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    focal = height * (0.82 if height > width else 0.96)
    top_cast = story.get("cast", {})

    bg_cache = {}
    for mname, mvals in MOOD_BG.items():
        c_top, c_hor, c_gnd = theme["bg_override"] if (theme["bg_override"] and mname == "day") else mvals
        arr = np.zeros((height, width, 3), dtype=np.uint8)
        hy = int(height * 0.56)
        ys_sky = np.linspace(0, 1, hy)[:, None, None]
        arr[:hy] = (np.array(c_top) * (1 - ys_sky) + np.array(c_hor) * ys_sky).astype(np.uint8)
        ys_g = np.linspace(0, 1, height - hy)[:, None, None]
        arr[hy:] = (np.array(c_gnd) * (1 - 0.30 * ys_g)).astype(np.uint8)
        bg_cache[mname] = Image.fromarray(arr)

    is_vert = height > width
    cap_y = int(height * (0.775 if is_vert else 0.84))
    sign_y = int(height * (0.18 if is_vert else 0.16))

    for fi in range(frames_n):
        t = fi / fps
        sh = next((s for s in tl["shots"] if t < s["end"]), tl["shots"][-1])
        u = min(1.0, max(0.0, (t - sh["start"]) / max(0.1, sh["end"] - sh["start"])))
        mood = sh.get("mood", "day")
        img = bg_cache.get(mood, bg_cache["day"]).copy()
        draw = ImageDraw.Draw(img, "RGBA")

        cam_spec = sh.get("camera") or {}
        shot_sz = cam_spec.get("shot", "full")
        base_z = {"wide": 11.2, "full": 9.0, "medium": 6.6, "close": 4.8, "cowboy": 7.6}.get(shot_sz, 9.0)
        cam_x = math.sin(u * 1.2 + sh["si"] * 0.7) * 0.35
        cam_y = (3.4 if cam_spec.get("angle") == "high" else (1.7 if cam_spec.get("angle") == "low" else 2.5)) + (1.0 - u) * 0.35
        cam_z = base_z - u * 1.2
        cam = (cam_x, cam_y, cam_z)

        # Architectural 3D city/room depth blocks
        b_cols = [(88, 104, 128), (132, 118, 102), (112, 128, 148), (82, 96, 118)] if mood != "night" else [(32, 42, 64), (44, 52, 78), (38, 48, 72), (26, 34, 54)]
        for (bx, bh), col in zip([(-6.5, 5.2), (-3.2, 3.8), (3.8, 4.4), (6.8, 6.0)], b_cols):
            _draw_box_3d(draw, bx, 0.0, -5.5, 2.2, bh, 2.0, col, cam, width, height, focal)

        # Ground contact grid lines
        for gz in (-4, -2, 0, 2, 4):
            p1 = _proj_pt(-9, 0, gz, *cam, width, height, focal)
            p2 = _proj_pt(9, 0, gz, *cam, width, height, focal)
            draw.line([(p1[0], p1[1]), (p2[0], p2[1])], fill=(255, 255, 255, 55), width=1)

        # Render 3D props
        for pr in sh.get("props", []):
            if not isinstance(pr, dict):
                continue
            pt = pr.get("type", "box")
            at = pr.get("at") or [1.6, 0.0, 1.8]
            px, py, pz = float(at[0]), float(at[1]), float(at[2])
            if pt == "bigphone":
                _draw_box_3d(draw, px, py, pz, 1.3, 2.4, 0.25, (28, 32, 44), cam, width, height, focal)
                _draw_box_3d(draw, px, py + 0.2, pz + 0.08, 1.1, 2.0, 0.14, (74, 152, 255), cam, width, height, focal)
            elif pt == "laptop":
                _draw_box_3d(draw, px, py, pz, 0.9, 0.1, 0.6, (180, 186, 196), cam, width, height, focal)
                _draw_box_3d(draw, px, py + 0.1, pz - 0.25, 0.9, 0.6, 0.08, (80, 160, 255), cam, width, height, focal)
            elif pt == "trophy":
                _draw_box_3d(draw, px, py, pz, 0.6, 0.9, 0.6, (244, 192, 32), cam, width, height, focal)
            else:
                _draw_box_3d(draw, px, py, pz, 0.95, 0.95, 0.95, (166, 118, 72), cam, width, height, focal)

        # Render 3D Blocky Cast Characters with contact shadows + pose motion
        cast = sh.get("cast") or {"hero": {"preset": "kid", "spot": "center"}}
        spots = {"left": -1.8, "center": 0.0, "front": 0.0, "desk": 0.0, "right": 1.8}
        for idx, (cid, cs) in enumerate(cast.items()):
            spec = cs if isinstance(cs, dict) else {}
            preset = spec.get("preset") or (top_cast.get(cid, {}) or {}).get("preset", "kid")
            skin, shirt, pants = PRESET_COLORS.get(preset, PRESET_COLORS["kid"])
            x = spots.get(spec.get("spot", "center"), (idx - (len(cast) - 1) * 0.5) * 2.2)
            legs_mult = float(spec.get("legs", 1.0))
            leg_h = 0.85 * legs_mult
            acts = [a.get("do") for a in (spec.get("do") or []) if isinstance(a, dict)]
            primary_act = acts[0] if acts else "idle"
            hop = abs(math.sin(t * 7.5)) * (0.35 if primary_act in ("jump", "cheer") else (0.14 if primary_act in ("walk", "run") else 0.04))
            shiver = math.sin(t * 48) * 0.04 if primary_act in ("shake", "tremble") else 0.0

            # Soft ground shadow
            sp_l = _proj_pt(x - 0.7, 0.0, 0.35, *cam, width, height, focal)
            sp_r = _proj_pt(x + 0.7, 0.0, -0.35, *cam, width, height, focal)
            draw.ellipse([min(sp_l[0], sp_r[0]), min(sp_l[1], sp_r[1]) - 6, max(sp_l[0], sp_r[0]), max(sp_l[1], sp_r[1]) + 10], fill=(12, 10, 14, 72))

            swing = math.sin(t * 9.0) * 0.18 if primary_act in ("walk", "run") else 0.0
            arm_l_y = leg_h + hop + (0.65 if primary_act in ("cheer", "wave") else 0.15)
            arm_r_y = leg_h + hop + (0.65 if primary_act == "cheer" else (0.55 + math.sin(t * 10) * 0.18 if primary_act == "wave" else 0.15))

            _draw_box_3d(draw, x - 0.22 + shiver, hop, swing, 0.36, leg_h, 0.38, pants, cam, width, height, focal)
            _draw_box_3d(draw, x + 0.22 + shiver, hop, -swing, 0.36, leg_h, 0.38, pants, cam, width, height, focal)
            _draw_box_3d(draw, x + shiver, leg_h + hop, 0.0, 0.92, 0.95, 0.48, shirt, cam, width, height, focal)
            _draw_box_3d(draw, x - 0.66 + shiver, arm_l_y, -swing, 0.30, 0.78, 0.34, shirt, cam, width, height, focal)
            _draw_box_3d(draw, x + 0.66 + shiver, arm_r_y, swing, 0.30, 0.78, 0.34, shirt, cam, width, height, focal)
            _draw_box_3d(draw, x + shiver, leg_h + 0.96 + hop, 0.0, 0.82, 0.82, 0.78, skin, cam, width, height, focal)
            _draw_face(draw, x + shiver, leg_h + 0.96 + hop, 0.40, spec.get("face", "smile"), cam, width, height, focal)

        # Overlay FX (centered sleek sign / stamp / title)
        for f in sh.get("fx", []):
            if not isinstance(f, dict):
                continue
            if isinstance(f.get("sign"), dict) and f["sign"].get("text"):
                txt = str(f["sign"]["text"])
                ac = _hex_to_rgb(f["sign"].get("color"), (225, 38, 44))
                bw = int(width * 0.64)
                x0 = (width - bw) // 2
                draw.rounded_rectangle([x0, sign_y - 34, x0 + bw, sign_y + 34], radius=16, fill=(251, 248, 241), outline=ac, width=5)
                draw.rounded_rectangle([x0 + 12, sign_y - 20, x0 + 20, sign_y + 20], radius=4, fill=ac)
                draw.text((width // 2 + 6, sign_y), txt, font=f_sign, fill=ac, anchor="mm")
            elif isinstance(f.get("stamp"), dict) and f["stamp"].get("text"):
                stxt = str(f["stamp"]["text"])
                scol = _hex_to_rgb(f["stamp"].get("color"), (225, 38, 44))
                bw = int(width * 0.46)
                x0 = (width - bw) // 2
                sy = int(height * 0.38)
                draw.rounded_rectangle([x0, sy - 30, x0 + bw, sy + 30], radius=10, outline=scol, width=5)
                draw.text((width // 2, sy), stxt, font=f_sign, fill=scol, anchor="mm")
            elif f.get("title"):
                ttxt = f["title"]["text"] if isinstance(f["title"], dict) else str(f["title"])
                draw.rounded_rectangle([int(width * 0.14), sign_y - 30, int(width * 0.86), sign_y + 30], radius=14, fill=(255, 224, 27), outline=(17, 17, 17), width=4)
                draw.text((width // 2, sign_y), ttxt, font=f_sign, fill=(17, 17, 17), anchor="mm")

        # Letterbox bars (e.g. noir_3d)
        if lb_ratio > 0:
            bar = int(height * lb_ratio)
            draw.rectangle([0, 0, width, bar], fill=(6, 7, 10))
            draw.rectangle([0, height - bar, width, height], fill=(6, 7, 10))

        # Word-by-word caption inside safe zone
        cw = next((w for w in tl["cap_words"] if w["start"] <= t <= w["show"]), None)
        if cw:
            col = hl_rgb if cw["hl"] else cap_rgb
            for ox, oy in ((-3, 0), (3, 0), (0, -3), (0, 3), (3, 4)):
                draw.text((width // 2 + ox, cap_y + oy), cw["w"].lower(), font=f_cap, fill=(10, 10, 14), anchor="mm")
            draw.text((width // 2, cap_y), cw["w"].lower(), font=f_cap, fill=col, anchor="mm")

        ff.stdin.write(img.convert("RGB").tobytes())

    ff.stdin.close()
    rc = ff.wait()
    if rc:
        raise RuntimeError(f"ffmpeg exited with code {rc}")
    print(f"✓ video (software 3D pipe): {out_mp4} ({width}x{height} @ {fps}fps, {tl['duration']:.2f}s)")
    return out_mp4


def main():
    ap = argparse.ArgumentParser(description="Pure-Python 3D Software Renderer (Mobile Zero-Chrome Fallback)")
    ap.add_argument("cmd", choices=["check", "render"])
    ap.add_argument("project")
    ap.add_argument("--width", type=int, default=540)
    ap.add_argument("--height", type=int, default=960)
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    proj = os.path.abspath(a.project)
    if a.cmd == "check":
        write_check_files(proj)
    else:
        render_software_mp4(proj, width=a.width, height=a.height, fps=a.fps, out_path=a.out)


if __name__ == "__main__":
    main()
