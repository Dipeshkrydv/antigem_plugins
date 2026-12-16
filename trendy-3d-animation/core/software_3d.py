#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""software_3d.py: Zero-Chrome, Zero-NumPy, Phone-First 2.5D/3D Cinema Renderer (Android Termux / Desktop Fallback).

Runs smoothly on ANY Android phone (Termux / AntiGem Mobile, <80 MB RAM) and Desktop WITHOUT Chrome,
WITHOUT Node.js, and WITHOUT numpy — parsing the exact same `story.json` + `build/timing.json` to render:
  - Hand-painted / shaded style-authentic 3D worlds (`pirate_ship`, `bridge_town` w/ live collapsing bridge,
    `memory_alley`, `anatomy_tunnel`, `mind_chamber`, `fern_diorama`, `movie_set_3d`, `anime_*`,
    `mythology_temple`, `stickman_cliff`, `puppet_stage`, `sticker_mat`, `vox_diorama`, `arcade_arena`, etc.)
  - Style-matched characters: Hand-inked 2D bean-head actors (`toon2d`, 15 costumes + hats + held props),
    Smooth sculpted & glowing X-Ray human (`sculpted`/`anatomical`), curved `chibi`, `puppet`, `sticker`,
    and `blocky`/`voxel` ONLY for Roblox/Arcade!
  - Action 3D props (`cannon_3d` firing + recoil, `furnace_3d`, `cauldron_3d`, `giant_wave_3d`, `heart_3d`,
    `globe_3d`, `synapse_3d`, `clapperboard_3d`, `sacred_chakra`, `bigphone`, `trophy`)
  - All 9 in-world cartoon action `worldFx` (`explosion`, `splash`, `fire`, `smoke`, `burst`, `creak`, `stars`, `notes`, `ring`)
  - Film-director `camera.keys` smootherstep glides + `boom-*` camera vectors + 7-frame alternating impact `kick`
  - Full `check`, `preview` (`build/preview/sheet.jpg`), and direct RGB24 -> FFmpeg pipe `render`!
"""
import argparse
import gc
import json
import math
import os
import re
import subprocess
import sys
import time

CORE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(CORE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core import align, sync_engine
from core.mobile_config import apply_eco_nice, get_video_encoder_args, is_mobile, resolve_font_path

INK = (26, 18, 34)

MOOD_BG = {
    "day":         ((42, 128, 224), (195, 228, 255), (98, 158, 92)),
    "sunset":      ((88, 48, 118),  (255, 166, 98),  (92, 98, 72)),
    "night":       ((8, 14, 34),    (28, 44, 82),    (24, 32, 48)),
    "editorial":   ((244, 240, 230),(248, 244, 235), (224, 216, 202)),
    "studio_dark": ((12, 16, 34),   (28, 34, 66),    (16, 20, 38)),
    "divine":      ((42, 22, 86),   (255, 168, 76),  (176, 132, 78)),
    "neon":        ((14, 10, 36),   (54, 20, 96),    (20, 16, 48)),
    "noir":        ((10, 14, 24),   (28, 38, 56),    (20, 24, 34)),
    "toon_day":    ((52, 128, 214), (196, 224, 248), (112, 152, 194)),
    "toon_golden": ((104, 78, 140), (255, 188, 120), (168, 126, 86)),
    "toon_storm":  ((18, 32, 68),   (48, 78, 126),   (26, 52, 88)),
}

STYLE_THEMES = {
    "toon_short_3d":    {"rig": "toon2d",   "hl": (244, 188, 66),  "cap": (255, 255, 255), "letterbox": 0.0,   "bg_override": None},
    "cutaway_3d":       {"rig": "sculpted", "hl": (255, 208, 49),  "cap": (255, 255, 255), "letterbox": 0.0,   "bg_override": ((119, 171, 210), (195, 224, 245), (131, 68, 43))},
    "anatomy_3d":       {"rig": "sculpted", "hl": (255, 77, 109),  "cap": (255, 255, 255), "letterbox": 0.0,   "bg_override": ((96, 14, 36), (148, 24, 54), (78, 10, 28))},
    "psychology_3d":    {"rig": "sculpted", "hl": (56, 189, 248),  "cap": (255, 255, 255), "letterbox": 0.0,   "bg_override": ((16, 24, 48), (34, 30, 82), (44, 42, 118))},
    "documentary_3d":   {"rig": "sculpted", "hl": (250, 204, 21),  "cap": (255, 255, 255), "letterbox": 0.025, "bg_override": ((86, 158, 206), (198, 228, 252), (34, 82, 114))},
    "movie_explain_3d": {"rig": "sculpted", "hl": (251, 191, 36),  "cap": (255, 255, 255), "letterbox": 0.055, "bg_override": ((10, 18, 38), (28, 44, 78), (30, 36, 48))},
    "mythology_3d":     {"rig": "chibi",    "hl": (255, 215, 0),   "cap": (253, 243, 225), "letterbox": 0.03,  "bg_override": ((46, 24, 86), (255, 168, 72), (186, 142, 86))},
    "anime_3d":         {"rig": "toon2d",   "hl": (255, 224, 102), "cap": (255, 255, 255), "letterbox": 0.0,   "bg_override": ((42, 112, 202), (242, 196, 148), (104, 156, 68))},
    "stickman_3d":      {"rig": "stickman", "hl": (240, 175, 15),  "cap": (255, 255, 255), "letterbox": 0.0,   "bg_override": ((95, 116, 142), (225, 216, 198), (92, 126, 86))},
    "puppet_3d":        {"rig": "puppet",   "hl": (255, 183, 3),   "cap": (255, 253, 247), "letterbox": 0.0,   "bg_override": ((110, 198, 255), (175, 226, 255), (146, 98, 62))},
    "sticker_3d":       {"rig": "sticker",  "hl": (255, 183, 3),   "cap": (255, 255, 255), "letterbox": 0.0,   "bg_override": ((248, 236, 206), (235, 238, 234), (29, 111, 106))},
    "vox_3d":           {"rig": "sticker",  "hl": (236, 102, 36),  "cap": (24, 22, 20),    "letterbox": 0.0,   "bg_override": ((244, 240, 230), (247, 242, 232), (226, 218, 202))},
    "doodle_3d":        {"rig": "stickman", "hl": (229, 72, 47),   "cap": (31, 28, 24),    "letterbox": 0.0,   "bg_override": ((248, 246, 239), (248, 246, 239), (236, 232, 222))},
    "noir_3d":          {"rig": "sculpted", "hl": (215, 38, 61),   "cap": (236, 232, 222), "letterbox": 0.055, "bg_override": ((10, 12, 18), (24, 30, 44), (22, 25, 32))},
    "arcade_3d":        {"rig": "voxel",    "hl": (0, 225, 255),   "cap": (255, 255, 255), "letterbox": 0.0,   "bg_override": ((14, 12, 36), (52, 20, 96), (22, 24, 58))},
    "survival_3d":      {"rig": "sculpted", "hl": (255, 69, 0),    "cap": (255, 255, 255), "letterbox": 0.0,   "bg_override": ((42, 18, 18), (185, 68, 28), (45, 48, 56))},
    "blocky_story":     {"rig": "blocky",   "hl": (255, 224, 27),  "cap": (255, 255, 255), "letterbox": 0.0,   "bg_override": None},
}

PRESET_COLORS = {
    "toon_captain":   ((250, 238, 220), (36, 56, 112),  (28, 36, 58)),
    "toon_chef":      ((252, 242, 228), (246, 246, 248),(46, 52, 64)),
    "toon_pirate":    ((246, 228, 206), (206, 56, 46),  (58, 44, 38)),
    "toon_sailor":    ((248, 234, 214), (240, 245, 252),(42, 92, 162)),
    "toon_soldier":   ((248, 232, 212), (24, 116, 68),  (32, 42, 64)),
    "toon_officer":   ((248, 232, 212), (184, 36, 42),  (34, 42, 68)),
    "toon_hoodie":    ((250, 238, 222), (226, 108, 42), (38, 46, 68)),
    "toon_hooded":    ((24, 20, 32),    (32, 26, 44),   (22, 18, 30)),
    "toon_kid":       ((250, 238, 222), (235, 108, 48), (46, 92, 158)),
    "toon_doctor":    ((248, 232, 214), (244, 248, 252),(42, 98, 156)),
    "toon_detective": ((242, 220, 196), (92, 74, 58),   (42, 36, 32)),
    "toon_king":      ((248, 232, 212), (148, 36, 86),  (244, 188, 52)),
    "toon_villager":  ((248, 232, 212), (118, 146, 82), (76, 62, 48)),
    "toon_scientist": ((248, 232, 212), (238, 244, 252),(52, 64, 92)),
    "toon_sage":      ((242, 204, 166), (236, 120, 42), (196, 84, 28)),
    "anatomical":     ((115, 208, 252), (56, 182, 248), (18, 145, 224)),
    "psych_human":    ((232, 196, 168), (58, 76, 118),  (30, 41, 68)),
    "fern_figure":    ((235, 230, 220), (217, 107, 56), (51, 65, 85)),
    "cinema_hero":    ((229, 184, 149), (42, 54, 78),   (22, 30, 48)),
    "narrator_3d":    ((240, 200, 168), (37, 99, 235),  (30, 41, 59)),
    "kid":            ((255, 209, 102), (235, 87, 87),  (47, 128, 237)),
    "girl":           ((246, 204, 166), (224, 86, 152), (52, 73, 94)),
    "boy":            ((248, 206, 160), (41, 128, 185), (34, 49, 63)),
    "doctor":         ((242, 201, 165), (242, 245, 248),(45, 110, 168)),
    "worker":         ((240, 195, 140), (242, 132, 34), (47, 79, 130)),
    "cop":            ((242, 198, 155), (32, 68, 138),  (24, 34, 58)),
    "detective":      ((226, 180, 138), (68, 62, 56),   (32, 30, 28)),
    "gamer":          ((244, 204, 162), (142, 68, 214), (24, 28, 44)),
    "boss":           ((235, 190, 145), (48, 52, 62),   (24, 28, 36)),
    "mayor":          ((238, 196, 152), (48, 64, 92),   (26, 32, 48)),
    "stickman":       ((255, 255, 255), (42, 107, 209), (31, 41, 55)),
    "stick_hoodie":   ((255, 255, 255), (236, 102, 36), (39, 76, 119)),
    "stick_explorer": ((255, 255, 255), (186, 136, 78), (62, 54, 44)),
    "puppet_host":    ((116, 198, 157), (255, 183, 3),  (29, 53, 87)),
    "puppet_hero":    ((244, 199, 156), (230, 57, 70),  (38, 70, 83)),
    "puppet_professor":((242, 206, 172),(82, 112, 164), (48, 52, 66)),
    "deity":          ((78, 168, 222),  (244, 180, 0),  (217, 83, 30)),
    "sage":           ((232, 186, 142), (232, 111, 44), (217, 83, 30)),
    "warrior":        ((232, 182, 142), (196, 46, 46),  (244, 180, 28)),
    "devotee":        ((244, 204, 174), (232, 88, 146), (244, 192, 64)),
    "sticker_star":   ((255, 224, 102), (255, 46, 99),  (6, 214, 160)),
    "paper_anchor":   ((230, 225, 214), (43, 41, 38),   (24, 22, 20)),
    "voxel_hero":     ((255, 209, 102), (0, 225, 255),  (255, 50, 95)),
    "grandpa":        ((238, 200, 170), (148, 118, 92), (82, 74, 68)),
    "teacher":        ((242, 200, 162), (62, 132, 110), (54, 58, 68)),
}


class _LazyBgCache:
    """On-demand 2-slot LRU background cache (<55 MB peak RAM on 2-4 GB Android phones!)."""

    def __init__(self, width, height, theme, max_items=2):
        self.width = width
        self.height = height
        self.theme = theme
        self.max_items = max(1, int(max_items))
        self._items = {}
        self._order = []

    def get(self, mood, fallback="day"):
        key = mood if mood in MOOD_BG else fallback
        if key in self._items:
            return self._items[key]
        mvals = MOOD_BG.get(key, MOOD_BG["day"])
        c_top, c_hor, c_gnd = self.theme["bg_override"] if (self.theme["bg_override"] and key in ("day", "studio_dark")) else mvals
        im = _make_grad_bg(self.width, self.height, c_top, c_hor, c_gnd)
        self._items[key] = im
        self._order.append(key)
        while len(self._order) > self.max_items:
            old = self._order.pop(0)
            self._items.pop(old, None)
        return im


def _hex_to_rgb(hx, fallback=(225, 38, 44)):
    try:
        s = str(hx).lstrip("#")
        if len(s) == 3:
            s = "".join(c * 2 for c in s)
        return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))
    except Exception:
        return fallback


def _lerp(a, b, t):
    return a + (b - a) * t


def _smoothstep5(x):
    c = max(0.0, min(1.0, x))
    return c * c * c * (c * (6.0 * c - 15.0) + 10.0)


def _resolve_local_t(ref, sh, all_lines, all_words, default=0.0):
    if ref is None:
        return float(default)
    if isinstance(ref, (int, float)):
        return float(ref)
    abs_t = sync_engine.resolve_time_ref(ref, sh, all_lines=all_lines, all_words=all_words, default=sh["start"] + float(default))
    return max(0.0, abs_t - sh["start"])


def compute_timeline(proj, story):
    bdir = os.path.join(proj, "build")
    tpath = os.path.join(bdir, "timing.json")
    tfile = json.load(open(tpath, encoding="utf-8")) if os.path.exists(tpath) else None
    lines = align.lines_of(story)
    tl = tfile.get("lines") if tfile and len(tfile.get("lines", [])) == len(lines) else None

    speed = float(story.get("speed", 1.0))
    t = float(story.get("lead", 0.0))
    out_lines = []
    if tl:
        for l, entry in zip(lines, tl):
            o = dict(l)
            o["start"] = float(entry["start"])
            o["end"] = float(entry["end"])
            out_lines.append(o)
    else:
        for si, sh in enumerate(story.get("shots", [])):
            ls = [l for l in lines if l["shot"] == si]
            for l in ls:
                d = float(l.get("dur") or align.est_line(l.get("text", ""), speed))
                o = dict(l)
                o["start"] = t
                o["end"] = t + d
                out_lines.append(o)
                t += d + float(l.get("pause", 0.0))
            t += float(sh.get("hold", 0.0) if ls else sh.get("dur", 1.2))

    # Canonical shot boundaries (100% identical to align.py and engine.js — 0ms drift!)
    explicit_shots = tfile.get("shots") if tfile and isinstance(tfile.get("shots"), list) and len(tfile.get("shots")) == len(story.get("shots", [])) else None
    shot_bounds = align.compute_shot_bounds(
        story,
        out_lines,
        total=(tfile.get("total") if tfile else None),
        explicit_shots=explicit_shots,
    )
    shots = []
    for si, (sh, sb) in enumerate(zip(story.get("shots", []), shot_bounds)):
        ls = [l for l in out_lines if l["shot"] == si]
        s = dict(sh)
        s["si"] = si
        s["start"] = float(sb["start"])
        s["end"] = float(sb["end"])
        s["lines_"] = ls
        shots.append(s)

    dur = shots[-1]["end"] if shots else 1.0

    # Word caption windows (preserves *highlight* markup & Unicode/Hindi cleanly!)
    cap_words = []
    twords = tfile.get("words") if tfile else None
    if twords:
        # Build fallback highlight lookup per line in case timing.json came from an older run without `hl`
        line_hl_map = {li: [tk["hl"] for tk in align.word_tokens_with_hl(l.get("text", ""))] for li, l in enumerate(out_lines)}
        per_line_idx = {}
        for i, w in enumerate(twords):
            nxt = twords[i + 1]["start"] if i + 1 < len(twords) else float(w["end"]) + 0.3
            raw = str(w.get("w", ""))
            clean = raw.replace("*", "")
            li = int(w.get("line", 0))
            k_in_line = per_line_idx.get(li, 0)
            per_line_idx[li] = k_in_line + 1
            hl_list = line_hl_map.get(li) or []
            is_hl = bool(w["hl"]) if "hl" in w else (("*" in raw) or (k_in_line < len(hl_list) and hl_list[k_in_line]))
            if clean:
                cap_words.append({
                    "w": clean,
                    "hl": is_hl,
                    "line": li,
                    "start": float(w["start"]),
                    "end": float(w["end"]),
                    "show": max(float(w["end"]), min(float(nxt), float(w["end"]) + 0.32)),
                })
    else:
        for li, l in enumerate(out_lines):
            toks = align.word_tokens_with_hl(l.get("text", ""))
            if not toks:
                continue
            dt = max(0.05, (l["end"] - l["start"]) / len(toks))
            for k, tk in enumerate(toks):
                s0 = l["start"] + k * dt
                cap_words.append({
                    "w": tk["w"],
                    "hl": tk["hl"],
                    "line": li,
                    "start": s0,
                    "end": s0 + dt,
                    "show": s0 + dt,
                })

    # Extract SFX events for mix.py using voice-anchored cue resolution!
    events = []
    for sh in shots:
        if sh["si"] > 0:
            tr = sh.get("in")
            if tr in ("whip", "slide-left", "slide-right", "slide-up", "slide-down", "zoomthrough", "spin", "push"):
                events.append({"t": round(sh["start"], 3), "sfx": "whoosh_long" if tr == "zoomthrough" else "whoosh", "gain": 0.6})
        for f in sh.get("fx", []):
            if not isinstance(f, dict):
                continue
            ft = sh["start"] + _resolve_local_t(f.get("at", 0), sh, out_lines, cap_words, default=0.15)
            if f.get("sfx"):
                events.append({"t": round(ft, 3), "sfx": f["sfx"], "gain": float(f.get("gain", 1.0))})
            elif f.get("kick") is not None:
                events.append({"t": round(ft, 3), "sfx": "impact", "gain": 0.95})
            elif f.get("stamp"):
                events.append({"t": round(ft, 3), "sfx": "stamp", "gain": 0.9})
            elif f.get("sign"):
                events.append({"t": round(ft, 3), "sfx": "pop", "gain": 0.7})
            elif f.get("bulb"):
                events.append({"t": round(ft, 3), "sfx": "ding", "gain": 0.85})
            elif f.get("flash"):
                events.append({"t": round(ft, 3), "sfx": "flash", "gain": 0.7})
        for w in sh.get("worldFx", []) or []:
            if isinstance(w, dict):
                wt = sh["start"] + _resolve_local_t(w.get("start", 0), sh, out_lines, cap_words, default=0.0)
                k = w.get("type", "")
                if k in ("explosion", "burst"):
                    events.append({"t": round(wt, 3), "sfx": "impact", "gain": 0.95})
                elif k == "splash":
                    events.append({"t": round(wt, 3), "sfx": "whoosh_long", "gain": 0.85})
    events.sort(key=lambda e: e["t"])

    return {
        "duration": dur,
        "fps": int(story.get("fps", 30)),
        "width": int(story.get("width", 720)),
        "height": int(story.get("height", 1280)),
        "shots": shots,
        "lines": out_lines,
        "cap_words": cap_words,
        "events": events,
    }


def write_check_files(proj):
    story = align.load_story(proj)
    tl = compute_timeline(proj, story)
    bdir = os.path.join(proj, "build")
    os.makedirs(bdir, exist_ok=True)
    info = {
        "fps": tl["fps"],
        "frames": int(round(tl["duration"] * tl["fps"])),
        "duration": round(tl["duration"], 3),
        "width": tl["width"],
        "height": tl["height"],
        "renderer": "software_3d_cinema_v4",
        "isSoftGL": True,
        "shots": [
            {"i": s["si"], "start": round(s["start"], 3), "end": round(s["end"], 3), "set": s.get("set", "pirate_ship")}
            for s in tl["shots"]
        ],
        "warnings": [],
    }
    with open(os.path.join(bdir, "info.json"), "w", encoding="utf-8") as f:
        json.dump(info, f, indent=1)
    with open(os.path.join(bdir, "events.json"), "w", encoding="utf-8") as f:
        json.dump(tl["events"], f, indent=1)
    print(f"OK (software 3D cinema) duration {info['duration']:.2f}s  {len(info['shots'])} shots  {len(tl['events'])} sound events")
    return info, tl


def _proj_pt(x, y, z, cam_x, cam_y, cam_z, W, H, f, roll_rad=0.0):
    dx, dy, dz = x - cam_x, y - cam_y, cam_z - z
    if dz <= 0.35:
        dz = 0.35
    rx = dx / dz
    ry = dy / dz
    if roll_rad:
        cr, sr = math.cos(roll_rad), math.sin(roll_rad)
        rx, ry = rx * cr - ry * sr, rx * sr + ry * cr
    sx = W * 0.5 + rx * f
    sy = H * 0.57 - ry * f
    return sx, sy, dz


def _draw_prism(draw, cx, cy, cz, bw, bh, bd, col_front, cam, W, H, f, outline=INK, width=2):
    col_top = tuple(min(255, int(c * 1.18)) for c in col_front)
    col_side = tuple(max(0, int(c * 0.70)) for c in col_front)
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
    draw.polygon(front, fill=col_front, outline=outline)
    draw.polygon(top, fill=col_top, outline=outline)
    if cx + hx < cam[0]:
        br = _proj_pt(cx + hx, cy, cz - hz, *cam, W, H, f)
        side = [(pts[1][0], pts[1][1]), (br[0], br[1]), (pts[5][0], pts[5][1]), (pts[2][0], pts[2][1])]
        draw.polygon(side, fill=col_side, outline=outline)
    elif cx - hx > cam[0]:
        bl = _proj_pt(cx - hx, cy, cz - hz, *cam, W, H, f)
        side = [(bl[0], bl[1]), (pts[0][0], pts[0][1]), (pts[3][0], pts[3][1]), (pts[4][0], pts[4][1])]
        draw.polygon(side, fill=col_side, outline=outline)


def _make_grad_bg(W, H, c_top, c_hor, c_gnd):
    """Pure-PIL gradient sky + ground (ZERO numpy required!)."""
    from PIL import Image, ImageDraw
    im = Image.new("RGB", (W, H), c_top)
    dr = ImageDraw.Draw(im)
    hy = int(H * 0.55)
    for y in range(hy):
        k = y / max(1, hy - 1)
        col = (int(_lerp(c_top[0], c_hor[0], k)), int(_lerp(c_top[1], c_hor[1], k)), int(_lerp(c_top[2], c_hor[2], k)))
        dr.line([(0, y), (W, y)], fill=col)
    for y in range(hy, H):
        k = (y - hy) / max(1, H - hy - 1)
        mul = 1.0 - 0.28 * k
        col = (int(c_gnd[0] * mul), int(c_gnd[1] * mul), int(c_gnd[2] * mul))
        dr.line([(0, y), (W, y)], fill=col)
    return im


def _eval_camera(sh, t, u, fps, tl=None):
    """Supports film-director `camera.keys` (incl. `cue:` refs) + `boom-*` moves + 7-frame impact `kick`."""
    cam_spec = sh.get("camera") or {}
    lt = max(0.0, t - sh["start"])
    all_lines = (tl or {}).get("lines")
    all_words = (tl or {}).get("cap_words")
    roll = 0.0
    if isinstance(cam_spec.get("keys"), list) and cam_spec["keys"]:
        keys = cam_spec["keys"]
        k0 = keys[0]
        px, py, pz = map(float, k0.get("pos", [0, 3.2, 11]))
        roll = float(k0.get("roll", 0))
        for k in keys[1:]:
            kt = _resolve_local_t(k.get("at", 0), sh, all_lines, all_words, default=0.0)
            if lt < kt:
                break
            nx, ny, nz = map(float, k.get("pos", [px, py, pz]))
            nr = float(k.get("roll", 0))
            if k.get("cut"):
                px, py, pz, roll = nx, ny, nz, nr
            else:
                dur = max(0.08, float(k.get("dur", 0.8)))
                m = _smoothstep5((lt - kt) / dur)
                px, py, pz, roll = _lerp(px, nx, m), _lerp(py, ny, m), _lerp(pz, nz, m), _lerp(roll, nr, m)
        cam_x, cam_y, cam_z = px * 0.45, max(1.4, py * 0.85), max(4.8, min(14.5, pz * 0.88))
    else:
        shot_sz = cam_spec.get("shot", "full")
        base_z = {"wide": 11.4, "full": 9.2, "medium": 6.8, "close": 5.0, "cowboy": 7.8}.get(shot_sz, 9.2)
        mv = str(cam_spec.get("move", ""))
        cam_x = math.sin(u * 2.1 + sh["si"] * 0.8) * (1.4 if "orbit" in mv or "sweep" in mv else 0.55)
        cam_y = (3.6 if cam_spec.get("angle") == "high" else (1.7 if cam_spec.get("angle") == "low" else 2.5)) + (1.0 - u) * 0.45
        if "pullback" in mv or "god" in mv:
            cam_z = base_z * 0.85 + u * 2.4
        elif "slam" in mv or "portal" in mv or "vertigo" in mv:
            cam_z = base_z * 1.12 - u * 2.3
        else:
            cam_z = base_z - u * 1.3
        if "dutch" in mv:
            roll = 6.0 * math.sin(u * math.pi)

    # 7-frame alternating impact flip-kick
    for f in sh.get("fx", []) or []:
        if isinstance(f, dict) and f.get("kick") is not None:
            ft = _resolve_local_t(f.get("at", 0), sh, all_lines, all_words, default=0.0)
            df = int(round((lt - ft) * fps))
            if 0 <= df < 7:
                amp = (0.38 if f["kick"] is True else float(f["kick"])) * ((1.0 - df / 7.0) ** 1.4)
                sgn = 1.0 if (df % 2 == 0) else -1.0
                cam_x += sgn * amp * 0.75
                cam_y += sgn * amp * 0.55
                roll += sgn * amp * 4.0

    return (cam_x, cam_y, cam_z), math.radians(roll)


def _draw_world_backdrop(draw, set_name, sh, t, lt, mood, cam, W, H, f, f_sign, tl=None):
    """Draws rich 360° style-authentic cinema worlds — ZERO empty/blank space on Android phones!"""
    hy = int(H * 0.55)
    opts = sh.get("setOpts") or {}

    if set_name == "pirate_ship":
        storm = bool(opts.get("storm")) or mood == "toon_storm"
        # Painted puffy clouds + dramatic rolling sea waves
        ccol = (152, 168, 196, 210) if storm else (255, 250, 240, 235)
        for i in range(5):
            cx = ((i * 190 + t * (26 if storm else 10)) % (W + 180)) - 90
            cy = int(H * (0.12 + (i % 3) * 0.06))
            draw.ellipse([cx - 64, cy - 22, cx + 64, cy + 22], fill=ccol, outline=INK, width=2)
            draw.ellipse([cx - 32, cy - 36, cx + 38, cy + 12], fill=ccol, outline=INK, width=2)
        # Ocean waves band
        sea_col = (24, 64, 118) if storm else (46, 152, 224)
        draw.rectangle([0, hy - 18, W, hy + 56], fill=sea_col)
        for k in range(10):
            wx = ((k * 92 + t * 48) % (W + 90)) - 45
            draw.arc([wx - 36, hy - 12 + (k % 2) * 16, wx + 36, hy + 18 + (k % 2) * 16], 180, 360, fill=(216, 242, 255), width=3)
        # Towering wooden mast & billowing red-and-white striped sail
        mx = int(W * 0.52 - cam[0] * 18)
        draw.rectangle([mx - 10, int(H * 0.06), mx + 10, hy + 28], fill=(122, 72, 38), outline=INK, width=3)
        sw = int(W * 0.44)
        sx0 = mx - sw // 2
        sy0, sy1 = int(H * 0.14), int(H * 0.42)
        stripes = 6
        for s in range(stripes):
            x0 = sx0 + int(s * sw / stripes)
            x1 = sx0 + int((s + 1) * sw / stripes)
            draw.rectangle([x0, sy0, x1, sy1], fill=(246, 238, 222) if s % 2 == 0 else (206, 52, 42))
        draw.rectangle([sx0, sy0, sx0 + sw, sy1], outline=INK, width=4)
        # Painted wooden plank deck + crimson/gold ship gunwale railing
        draw.rectangle([0, hy + 16, W, H], fill=(186, 126, 68))
        draw.rectangle([0, hy + 4, W, hy + 22], fill=(202, 52, 42), outline=INK, width=3)
        draw.rectangle([0, hy + 22, W, hy + 30], fill=(238, 188, 56), outline=INK, width=2)
        for gz in (-3, -1, 1, 3, 5):
            p1 = _proj_pt(-10, 0, gz, *cam, W, H, f)
            p2 = _proj_pt(10, 0, gz, *cam, W, H, f)
            draw.line([(p1[0], p1[1]), (p2[0], p2[1])], fill=(118, 74, 34), width=2)
        return

    if set_name == "bridge_town":
        # Painted 1831 European riverside houses with pitched roofs & warm shuttered windows
        houses = [
            (-5.8, 4.8, (235, 214, 182), (186, 78, 58)),
            (-2.8, 5.8, (226, 194, 156), (72, 86, 108)),
            (2.8, 5.4,  (240, 224, 198), (192, 88, 56)),
            (5.8, 4.9,  (216, 194, 162), (82, 92, 112)),
        ]
        for bx, bh, wcol, rcol in houses:
            _draw_prism(draw, bx, 0.2, -5.8, 2.4, bh, 1.8, wcol, cam, W, H, f)
            pL = _proj_pt(bx - 1.35, bh + 0.2, -5.0, *cam, W, H, f)
            pR = _proj_pt(bx + 1.35, bh + 0.2, -5.0, *cam, W, H, f)
            pT = _proj_pt(bx, bh + 2.0, -5.4, *cam, W, H, f)
            draw.polygon([(pL[0], pL[1]), (pR[0], pR[1]), (pT[0], pT[1])], fill=rcol, outline=INK)
        # River below bridge
        draw.rectangle([0, hy + 8, W, H], fill=(64, 166, 218))
        for k in range(12):
            wx = ((k * 82 + t * 32) % (W + 80)) - 40
            draw.line([(wx, hy + 28 + (k % 4) * 32), (wx + 38, hy + 28 + (k % 4) * 32)], fill=(182, 232, 255), width=3)
        # Twin stone suspension bridge towers + live bouncing / collapsing deck (voice-cue aware!)
        collapse_raw = opts.get("collapseAt")
        collapse_at = _resolve_local_t(collapse_raw, sh, (tl or {}).get("lines"), (tl or {}).get("cap_words"), default=0.72) if collapse_raw is not None else None
        bounce = float(opts.get("bounce", 0.35))
        drop = 0.0
        if collapse_at is not None and lt >= collapse_at:
            d = min(1.0, (lt - collapse_at) * 1.9)
            drop = -d * d * 3.8
        else:
            drop = math.sin(t * 6.28) * bounce * 0.5
        _draw_prism(draw, -4.4, -0.5, -2.2, 1.3, 7.6, 1.3, (166, 158, 146), cam, W, H, f)
        _draw_prism(draw, 4.4, -0.5, -2.2, 1.3, 7.6, 1.3, (166, 158, 146), cam, W, H, f)
        # Suspension cables
        for sx in (-3.8, 3.8):
            a = _proj_pt(sx, 6.8, -2.2, *cam, W, H, f)
            b = _proj_pt(sx, 1.8 + drop, 1.8, *cam, W, H, f)
            draw.line([(a[0], a[1]), (b[0], b[1])], fill=INK, width=4)
        # Wooden bridge deck
        _draw_prism(draw, 0.0, -0.4 + drop, 0.8, 7.6, 0.55, 6.4, (192, 134, 72), cam, W, H, f)
        return

    if set_name == "memory_alley":
        # Twilight brick city alley + warm amber glowing "MEMORIES BOUGHT & SOLD" pawnshop window & counter!
        _draw_prism(draw, -6.2, 0.0, -2.0, 3.8, 9.5, 6.0, (124, 68, 56), cam, W, H, f)
        _draw_prism(draw, 6.2, 0.0, -2.0, 3.8, 9.5, 6.0, (66, 70, 98), cam, W, H, f)
        _draw_prism(draw, 0.0, 0.0, -5.8, 9.4, 8.8, 2.2, (132, 74, 58), cam, W, H, f)
        # Glowing warm amber display window
        wl = _proj_pt(-3.5, 4.8, -4.6, *cam, W, H, f)
        wr = _proj_pt(3.5, 1.2, -4.6, *cam, W, H, f)
        x0, y0, x1, y1 = min(wl[0], wr[0]), min(wl[1], wr[1]), max(wl[0], wr[0]), max(wl[1], wr[1])
        draw.rectangle([x0, y0, x1, y1], fill=(238, 174, 68), outline=INK, width=4)
        for sy in (0.35, 0.68):
            ly = int(_lerp(y0, y1, sy))
            draw.line([(x0 + 4, ly), (x1 - 4, ly)], fill=(92, 48, 20), width=4)
        # Pawnshop marquee sign
        s_h = max(24, int((y1 - y0) * 0.24))
        draw.rectangle([x0 - 8, y0 - s_h - 6, x1 + 8, y0 - 2], fill=(28, 22, 38), outline=(250, 204, 21), width=3)
        draw.text(((x0 + x1) * 0.5, y0 - s_h * 0.5 - 4), "MEMORIES BOUGHT & SOLD", font=f_sign, fill=(254, 240, 138), anchor="mm")
        # Wooden counter
        _draw_prism(draw, 0.0, 0.0, -2.0, 6.4, 1.6, 1.4, (138, 88, 48), cam, W, H, f)
        return

    if set_name == "anatomy_tunnel":
        # 360° glowing crimson arterial rings + floating red blood cells & cyan oxygen orbs
        cx, cy = W * 0.5, H * 0.48
        for i in range(7):
            phase = (i / 7.0 + (t * 0.28) % 1.0) % 1.0
            rad = int((0.16 + phase * 0.62) * max(W, H))
            draw.ellipse([cx - rad, cy - rad * 0.72, cx + rad, cy + rad * 0.72], outline=(224, 38, 86, 190), width=max(5, int(14 * phase)))
        for i in range(14):
            a = i * 0.9 + t * 0.5
            r = (0.18 + ((i * 0.13 + t * 0.22) % 0.42)) * W
            rx, ry = cx + math.cos(a) * r, cy + math.sin(a) * r * 0.78
            col = (56, 189, 248) if i % 4 == 0 else (225, 29, 72)
            draw.ellipse([rx - 14, ry - 10, rx + 14, ry + 10], fill=col, outline=(255, 180, 195), width=2)
        # Holographic cyan stage disk
        draw.ellipse([W * 0.12, H * 0.62, W * 0.88, H * 0.76], fill=(14, 165, 233, 120), outline=(56, 189, 248), width=4)
        return

    if set_name == "mind_chamber":
        # 360° neural web + pulsing glowing neurons + axon bridges
        pts = []
        for i in range(16):
            a = (i / 16.0) * math.pi * 2.0 + t * 0.12
            r = (0.24 + (i % 3) * 0.12) * W
            pts.append((W * 0.5 + math.cos(a) * r, H * 0.44 + math.sin(a) * r * 0.65))
        for i in range(len(pts)):
            a, b = pts[i], pts[(i + 3) % len(pts)]
            draw.line([a, b], fill=(96, 165, 250, 130), width=2)
        for i, (px, py) in enumerate(pts):
            rad = 9 + int(4 * math.sin(t * 4.0 + i))
            col = (56, 189, 248) if i % 3 == 0 else ((192, 132, 252) if i % 3 == 1 else (250, 204, 21))
            draw.ellipse([px - rad, py - rad, px + rad, py + rad], fill=col)
        return

    if set_name.startswith("anime_"):
        # Painterly sunlit hills + cumulus clouds + swaying stylized trees + drifting petals
        for i in range(4):
            cx = ((i * 210 + t * 14) % (W + 180)) - 90
            cy = int(H * (0.14 + (i % 2) * 0.08))
            draw.ellipse([cx - 72, cy - 26, cx + 72, cy + 26], fill=(255, 244, 224, 220))
        draw.ellipse([-W * 0.3, hy - 48, W * 0.85, H + 60], fill=(96, 148, 62))
        draw.ellipse([W * 0.18, hy - 26, W * 1.35, H + 80], fill=(124, 174, 72))
        # Swaying painted trees left & right
        sway = math.sin(t * 2.1) * 8
        for tx, col in [(W * 0.16, (218, 126, 48)), (W * 0.84, (98, 148, 56))]:
            draw.rectangle([tx - 10, hy - 95, tx + 10, hy + 25], fill=(96, 62, 40))
            draw.ellipse([tx - 62 + sway, hy - 185, tx + 62 + sway, hy - 65], fill=col, outline=(62, 42, 28), width=3)
            draw.ellipse([tx - 44 + sway, hy - 210, tx + 48 + sway, hy - 115], fill=(246, 184, 72))
        for i in range(14):
            px = ((i * 73 + t * 55) % W)
            py = int(H * 0.25 + ((i * 97 + math.sin(t * 2 + i) * 35) % (H * 0.55)))
            draw.ellipse([px - 4, py - 2, px + 4, py + 2], fill=(255, 236, 172))
        return

    if set_name in ("mythology_temple", "cosmic_realm"):
        # Glowing golden chakra halo + sandstone temple pillars + golden fireflies
        cx, cy = int(W * 0.5), int(H * 0.38)
        rad = int(W * 0.28)
        draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], outline=(255, 215, 0), width=6)
        for i in range(12):
            a = t * 0.5 + (i / 12.0) * math.pi * 2
            draw.line([(cx, cy), (cx + math.cos(a) * rad, cy + math.sin(a) * rad)], fill=(255, 215, 0, 160), width=3)
        for px in (-5.2, 5.2):
            _draw_prism(draw, px, 0.0, -4.5, 1.4, 7.2, 1.4, (224, 174, 102), cam, W, H, f)
        return

    # Rich multi-color cinema city / diorama backdrop for all other worlds (zero empty sky!)
    b_cols = [(98, 122, 158), (168, 134, 104), (118, 146, 174), (92, 108, 138)] if mood not in ("night", "noir") else [(32, 44, 72), (52, 62, 94), (38, 52, 82), (28, 38, 62)]
    for (bx, bh), col in zip([(-6.4, 5.6), (-3.0, 4.2), (3.4, 4.8), (6.6, 6.2)], b_cols):
        _draw_prism(draw, bx, 0.0, -5.6, 2.3, bh, 2.0, col, cam, W, H, f)
    for gz in (-4, -2, 0, 2, 4):
        p1 = _proj_pt(-9, 0, gz, *cam, W, H, f)
        p2 = _proj_pt(9, 0, gz, *cam, W, H, f)
        draw.line([(p1[0], p1[1]), (p2[0], p2[1])], fill=(255, 255, 255, 64), width=1)


def _draw_prop(draw, pr, t, lt, cam, W, H, f, f_sign, sh=None, tl=None):
    pt = pr.get("type", "box")
    at = pr.get("at") or [1.6, 0.0, 1.2]
    px, py, pz = float(at[0]), float(at[1]), float(at[2])
    sc = float(pr.get("scale", 1.0))

    if pt == "furnace_3d":
        _draw_prism(draw, px, py, pz, 2.6 * sc, 2.1 * sc, 1.8 * sc, (186, 78, 54), cam, W, H, f)
        _draw_prism(draw, px, py + 2.1 * sc, pz - 0.2, 0.8 * sc, 1.6 * sc, 0.8 * sc, (164, 68, 48), cam, W, H, f)
        p1 = _proj_pt(px - 0.8 * sc, py + 1.3 * sc, pz + 0.92 * sc, *cam, W, H, f)
        p2 = _proj_pt(px + 0.8 * sc, py + 0.3 * sc, pz + 0.92 * sc, *cam, W, H, f)
        draw.rectangle([min(p1[0], p2[0]), min(p1[1], p2[1]), max(p1[0], p2[0]), max(p1[1], p2[1])], fill=(242, 98, 28), outline=INK, width=3)
        ptxt = _proj_pt(px, py + 1.85 * sc, pz + 0.95 * sc, *cam, W, H, f)
        draw.text((ptxt[0], ptxt[1]), "HOT SHOT", font=f_sign, fill=(255, 240, 180), anchor="mm")
    elif pt == "cannon_3d":
        fire_at = _resolve_local_t(pr.get("fireAt", 0.9), sh, (tl or {}).get("lines"), (tl or {}).get("cap_words"), default=0.9) if sh else float(pr.get("fireAt", 0.9))
        dt = lt - fire_at
        recoil = -0.5 * math.exp(-dt * 8.0) * math.sin(min(dt * 16.0, math.pi)) if dt >= 0 else 0.0
        _draw_prism(draw, px + recoil, py, pz, 1.2 * sc, 0.65 * sc, 1.6 * sc, (158, 98, 52), cam, W, H, f)
        _draw_prism(draw, px + recoil, py + 0.65 * sc, pz + 0.2, 0.65 * sc, 0.65 * sc, 2.2 * sc, (58, 66, 82), cam, W, H, f)
        if dt >= 0:
            bx = px + dt * 5.0
            by = py + 1.0 - 0.3 * dt * dt * 4.0
            bp = _proj_pt(bx, by, pz + 1.2 + dt * 6.0, *cam, W, H, f)
            r = max(6, int(14 * sc))
            draw.ellipse([bp[0] - r, bp[1] - r, bp[0] + r, bp[1] + r], fill=(255, 92, 18), outline=INK, width=2)
    elif pt == "cauldron_3d":
        cp = _proj_pt(px, py + 0.9 * sc, pz, *cam, W, H, f)
        r = max(14, int(36 * sc * (9.0 / max(3.5, cp[2]))))
        draw.ellipse([cp[0] - r, cp[1] - r * 0.85, cp[0] + r, cp[1] + r * 0.85], fill=(38, 44, 58), outline=INK, width=3)
        draw.ellipse([cp[0] - r * 0.78, cp[1] - r * 0.62, cp[0] + r * 0.78, cp[1] - r * 0.24], fill=(250, 204, 21), outline=INK, width=2)
        draw.polygon([(cp[0] + r * 0.4, cp[1] - r * 0.3), (cp[0] + r * 1.1, cp[1] + r * 1.4), (cp[0] + r * 0.7, cp[1] + r * 1.4)], fill=(253, 224, 71))
    elif pt == "giant_wave_3d":
        wp = _proj_pt(px, py + 2.5, pz, *cam, W, H, f)
        rad = int(W * 0.42 * sc)
        bob = int(math.sin(t * 2.5) * 10)
        draw.pieslice([wp[0] - rad, wp[1] - rad * 0.7 + bob, wp[0] + rad, wp[1] + rad * 0.9 + bob], 180, 360, fill=(28, 114, 198), outline=INK, width=4)
        draw.arc([wp[0] - rad, wp[1] - rad * 0.7 + bob, wp[0] + rad, wp[1] + rad * 0.9 + bob], 195, 345, fill=(232, 248, 255), width=10)
    elif pt in ("heart_3d", "voxel_heart"):
        ph = (t * 1.2) % 1.0
        beat = 1.0 + 0.16 * math.exp(-((ph - 0.15) / 0.06) ** 2)
        hp = _proj_pt(px, py + 1.4, pz, *cam, W, H, f)
        r = max(16, int(34 * sc * beat * (9.0 / max(3.5, hp[2]))))
        draw.ellipse([hp[0] - r, hp[1] - r, hp[0] + r * 0.15, hp[1] + r * 0.25], fill=(225, 29, 72), outline=(255, 165, 185), width=3)
        draw.ellipse([hp[0] - r * 0.15, hp[1] - r, hp[0] + r, hp[1] + r * 0.25], fill=(225, 29, 72), outline=(255, 165, 185), width=3)
        draw.polygon([(hp[0] - r, hp[1] - r * 0.15), (hp[0] + r, hp[1] - r * 0.15), (hp[0], hp[1] + r * 1.15)], fill=(225, 29, 72))
    elif pt == "brain_3d":
        bp = _proj_pt(px, py + 1.5, pz, *cam, W, H, f)
        r = max(18, int(38 * sc * (1.0 + 0.05 * math.sin(t * 4.0)) * (9.0 / max(3.5, bp[2]))))
        draw.ellipse([bp[0] - r, bp[1] - r * 0.72, bp[0] + r * 0.1, bp[1] + r * 0.72], fill=(244, 143, 177), outline=INK, width=3)
        draw.ellipse([bp[0] - r * 0.1, bp[1] - r * 0.72, bp[0] + r, bp[1] + r * 0.72], fill=(236, 118, 162), outline=INK, width=3)
        draw.arc([bp[0] - r * 0.75, bp[1] - r * 0.45, bp[0] - r * 0.05, bp[1] + r * 0.35], 30, 210, fill=(142, 42, 82), width=3)
        draw.arc([bp[0] + r * 0.05, bp[1] - r * 0.45, bp[0] + r * 0.75, bp[1] + r * 0.35], 330, 150, fill=(142, 42, 82), width=3)
    elif pt == "lungs_3d":
        lp = _proj_pt(px, py + 1.4, pz, *cam, W, H, f)
        breathe = 1.0 + 0.08 * math.sin(t * 2.4)
        r = max(16, int(32 * sc * breathe * (9.0 / max(3.5, lp[2]))))
        draw.line([(lp[0], lp[1] - r * 1.1), (lp[0], lp[1] - r * 0.1)], fill=(226, 232, 240), width=5)
        draw.ellipse([lp[0] - r * 1.15, lp[1] - r * 0.7, lp[0] - r * 0.08, lp[1] + r * 0.9], fill=(244, 114, 152), outline=INK, width=3)
        draw.ellipse([lp[0] + r * 0.08, lp[1] - r * 0.7, lp[0] + r * 1.15, lp[1] + r * 0.9], fill=(244, 114, 152), outline=INK, width=3)
    elif pt == "dna_helix":
        dp = _proj_pt(px, py + 1.6, pz, *cam, W, H, f)
        h_px = max(48, int(96 * sc * (9.0 / max(3.5, dp[2]))))
        w_px = max(14, int(24 * sc * (9.0 / max(3.5, dp[2]))))
        for k in range(9):
            u = k / 8.0
            yy = dp[1] - h_px * 0.5 + u * h_px
            dx = math.sin(u * math.pi * 2.5 + t * 2.8) * w_px
            draw.line([(dp[0] - dx, yy), (dp[0] + dx, yy)], fill=(250, 204, 21), width=3)
            draw.ellipse([dp[0] - dx - 5, yy - 5, dp[0] - dx + 5, yy + 5], fill=(56, 189, 248), outline=INK, width=2)
            draw.ellipse([dp[0] + dx - 5, yy - 5, dp[0] + dx + 5, yy + 5], fill=(244, 63, 94), outline=INK, width=2)
    elif pt == "pill_capsule_3d":
        pp = _proj_pt(px, py + 1.4, pz, *cam, W, H, f)
        r = max(14, int(28 * sc * (9.0 / max(3.5, pp[2]))))
        draw.rounded_rectangle([pp[0] - r * 1.3, pp[1] - r * 0.55, pp[0], pp[1] + r * 0.55], radius=int(r * 0.5), fill=(239, 68, 68), outline=INK, width=3)
        draw.rounded_rectangle([pp[0] - 2, pp[1] - r * 0.55, pp[0] + r * 1.3, pp[1] + r * 0.55], radius=int(r * 0.5), fill=(248, 250, 252), outline=INK, width=3)
    elif pt == "synapse_3d":
        sp = _proj_pt(px, py + 1.6, pz, *cam, W, H, f)
        r = max(14, int(34 * sc * (9.0 / max(3.5, sp[2]))))
        for i in range(6):
            a = i * (math.pi / 3.0) + t * 0.4
            ex, ey = sp[0] + math.cos(a) * r * 1.5, sp[1] + math.sin(a) * r * 1.1
            draw.line([(sp[0], sp[1]), (ex, ey)], fill=(56, 189, 248), width=3)
            draw.ellipse([ex - 6, ey - 6, ex + 6, ey + 6], fill=(192, 132, 252))
        draw.ellipse([sp[0] - 12, sp[1] - 12, sp[0] + 12, sp[1] + 12], fill=(250, 204, 21), outline=INK, width=2)
    elif pt in ("globe_3d", "color_orb"):
        gp = _proj_pt(px, py + 1.5, pz, *cam, W, H, f)
        r = max(18, int(40 * sc * (9.0 / max(3.5, gp[2]))))
        col = _hex_to_rgb(pr.get("color"), (34, 132, 198)) if pt == "color_orb" else (34, 132, 198)
        draw.ellipse([gp[0] - r, gp[1] - r, gp[0] + r, gp[1] + r], fill=col, outline=INK, width=3)
        if pt == "globe_3d":
            draw.ellipse([gp[0] - r * 0.45, gp[1] - r, gp[0] + r * 0.45, gp[1] + r], outline=(186, 230, 253), width=2)
            draw.line([(gp[0] - r, gp[1]), (gp[0] + r, gp[1])], fill=(186, 230, 253), width=2)
            draw.ellipse([gp[0] - r * 0.55, gp[1] - r * 0.45, gp[0] + r * 0.15, gp[1] + r * 0.18], fill=(74, 184, 112))
    elif pt == "bar_chart_3d":
        vals = pr.get("values") or [0.3, 0.55, 0.8, 1.0]
        base_c = _hex_to_rgb(pr.get("color"), (29, 78, 216))
        hi_c = _hex_to_rgb(pr.get("highlight"), (236, 102, 36))
        grow = min(1.0, lt / 0.55)
        for bi, bv in enumerate(vals[:4]):
            bx = px - 0.9 + bi * 0.62
            bh = max(0.2, float(bv) * 2.2 * grow * sc)
            _draw_prism(draw, bx, py, pz, 0.42, bh, 0.42, hi_c if bi == len(vals[:4]) - 1 else base_c, cam, W, H, f)
    elif pt in ("giant_numeral", "comic_word_3d"):
        np_pt = _proj_pt(px, py + 1.7, pz, *cam, W, H, f)
        txt = str(pr.get("text") or "100%")[:12]
        bg = _hex_to_rgb(pr.get("bg"), (255, 183, 3) if pt == "comic_word_3d" else (24, 22, 20))
        fg = _hex_to_rgb(pr.get("color"), (24, 22, 20) if pt == "comic_word_3d" else (247, 196, 36))
        bw, bh = max(56, len(txt) * 14 + 24), 46
        draw.rounded_rectangle([np_pt[0] - bw * 0.5, np_pt[1] - bh * 0.5, np_pt[0] + bw * 0.5, np_pt[1] + bh * 0.5], radius=12, fill=bg, outline=INK, width=3)
        draw.text((np_pt[0], np_pt[1]), txt, font=f_sign, fill=fg, anchor="mm")
    elif pt == "clock_3d" or pt == "alarm":
        cp = _proj_pt(px, py + 1.5, pz, *cam, W, H, f)
        r = max(16, int(34 * sc * (9.0 / max(3.5, cp[2]))))
        draw.ellipse([cp[0] - r, cp[1] - r, cp[0] + r, cp[1] + r], fill=(250, 248, 242), outline=INK, width=4)
        a_min = t * 2.5
        a_hr = t * 0.35
        draw.line([(cp[0], cp[1]), (cp[0] + math.sin(a_min) * r * 0.72, cp[1] - math.cos(a_min) * r * 0.72)], fill=(220, 38, 38), width=3)
        draw.line([(cp[0], cp[1]), (cp[0] + math.sin(a_hr) * r * 0.48, cp[1] - math.cos(a_hr) * r * 0.48)], fill=INK, width=4)
    elif pt == "clapperboard_3d":
        _draw_prism(draw, px, py + 0.5, pz, 1.8 * sc, 1.3 * sc, 0.25 * sc, (30, 34, 46), cam, W, H, f)
        _draw_prism(draw, px, py + 1.8 * sc, pz, 1.8 * sc, 0.35 * sc, 0.28 * sc, (245, 245, 248), cam, W, H, f)
        ptxt = _proj_pt(px, py + 1.15 * sc, pz + 0.2, *cam, W, H, f)
        draw.text((ptxt[0], ptxt[1]), str(pr.get("label") or "SCENE 01")[:10], font=f_sign, fill=(250, 204, 21), anchor="mm")
    elif pt == "chess_king_3d":
        _draw_prism(draw, px, py, pz, 0.9 * sc, 0.35 * sc, 0.9 * sc, (238, 198, 72), cam, W, H, f)
        _draw_prism(draw, px, py + 0.35 * sc, pz, 0.52 * sc, 1.5 * sc, 0.52 * sc, (246, 214, 96), cam, W, H, f)
        _draw_prism(draw, px, py + 1.85 * sc, pz, 0.72 * sc, 0.32 * sc, 0.72 * sc, (238, 198, 72), cam, W, H, f)
    elif pt == "sacred_chakra":
        cp = _proj_pt(px, py + 1.4, pz, *cam, W, H, f)
        r = max(22, int(46 * sc * (9.0 / max(3.5, cp[2]))))
        draw.ellipse([cp[0] - r, cp[1] - r, cp[0] + r, cp[1] + r], outline=(255, 215, 0), width=5)
        for i in range(12):
            a = t * 0.9 + i * (math.pi / 6.0)
            draw.line([(cp[0], cp[1]), (cp[0] + math.cos(a) * r, cp[1] + math.sin(a) * r)], fill=(255, 215, 0), width=3)
    elif pt == "divine_lotus":
        lp = _proj_pt(px, py + 0.6, pz, *cam, W, H, f)
        r = max(14, int(30 * sc * (9.0 / max(3.5, lp[2]))))
        for dx in (-0.8, 0.0, 0.8):
            draw.ellipse([lp[0] + dx * r - r * 0.5, lp[1] - r * 0.7, lp[0] + dx * r + r * 0.5, lp[1] + r * 0.5], fill=(244, 114, 182), outline=INK, width=2)
    elif pt == "diya_lamp":
        dp = _proj_pt(px, py + 0.6, pz, *cam, W, H, f)
        r = max(12, int(24 * sc * (9.0 / max(3.5, dp[2]))))
        draw.pieslice([dp[0] - r, dp[1] - r * 0.3, dp[0] + r, dp[1] + r * 0.8], 0, 180, fill=(196, 98, 42), outline=INK, width=2)
        draw.ellipse([dp[0] - r * 0.25, dp[1] - r * 0.9, dp[0] + r * 0.25, dp[1] - r * 0.15], fill=(253, 224, 71))
    elif pt == "evidence_board_3d":
        _draw_prism(draw, px, py + 0.8, pz, 3.2 * sc, 2.2 * sc, 0.2 * sc, (166, 124, 82), cam, W, H, f)
        p1 = _proj_pt(px - 0.9, py + 2.2, pz + 0.15, *cam, W, H, f)
        p2 = _proj_pt(px + 0.9, py + 1.5, pz + 0.15, *cam, W, H, f)
        draw.line([(p1[0], p1[1]), (p2[0], p2[1])], fill=(220, 38, 38), width=3)
    elif pt == "signpost_3d":
        _draw_prism(draw, px, py, pz, 0.22 * sc, 2.5 * sc, 0.22 * sc, (124, 82, 46), cam, W, H, f)
        _draw_prism(draw, px, py + 1.9 * sc, pz + 0.05, 1.9 * sc, 0.52 * sc, 0.18 * sc, (245, 228, 178), cam, W, H, f)
    elif pt == "voxel_coin":
        cp = _proj_pt(px, py + 1.5 + math.sin(t * 3.0) * 0.15, pz, *cam, W, H, f)
        r = max(14, int(28 * sc * (9.0 / max(3.5, cp[2]))))
        draw.ellipse([cp[0] - r, cp[1] - r, cp[0] + r, cp[1] + r], fill=(250, 204, 21), outline=INK, width=3)
        draw.text((cp[0], cp[1]), "$", font=f_sign, fill=(146, 64, 14), anchor="mm")
    elif pt in ("bigphone", "phone", "laptop"):
        _draw_prism(draw, px, py, pz, 1.3 * sc, 2.4 * sc if pt != "laptop" else 1.2 * sc, 0.25 * sc, (28, 32, 44), cam, W, H, f)
        _draw_prism(draw, px, py + 0.2 * sc, pz + 0.08, 1.1 * sc, 2.0 * sc if pt != "laptop" else 0.9 * sc, 0.14 * sc, (74, 152, 255), cam, W, H, f)
    elif pt == "money":
        _draw_prism(draw, px, py + 0.3, pz, 1.2 * sc, 0.5 * sc, 0.7 * sc, (34, 197, 94), cam, W, H, f)
    elif pt == "book":
        _draw_prism(draw, px, py + 0.4, pz, 1.1 * sc, 1.4 * sc, 0.35 * sc, (37, 99, 235), cam, W, H, f)
    elif pt == "trophy":
        _draw_prism(draw, px, py, pz, 0.65 * sc, 0.95 * sc, 0.65 * sc, (244, 192, 32), cam, W, H, f)
    else:
        _draw_prism(draw, px, py, pz, 0.95 * sc, 0.95 * sc, 0.95 * sc, (166, 118, 72), cam, W, H, f)


def _draw_toon_actor(draw, x, y, z, preset, face, act, prop, t, cam, W, H, f, rig):
    """Draws expressive hand-inked 2D bean-head actors, smooth X-Ray/sculpted humans, chibi, or blocky (ONLY for blocky_story!)."""
    skin, shirt, pants = PRESET_COLORS.get(preset, PRESET_COLORS["toon_hoodie"])
    hop = abs(math.sin(t * 7.2)) * (0.32 if act in ("jump", "cheer") else (0.14 if act in ("walk", "run") else 0.03))
    shiver = math.sin(t * 44) * 0.05 if act in ("shake", "tremble") else 0.0
    fall_rot = 1.0 if act == "fall" else 0.0

    # Soft ground contact shadow
    sp = _proj_pt(x, y, z, *cam, W, H, f)
    scale = (9.0 / max(3.2, sp[2])) * (H / 960.0)
    rx, ry = int(34 * scale), int(11 * scale)
    draw.ellipse([sp[0] - rx, sp[1] - ry, sp[0] + rx, sp[1] + ry], fill=(16, 14, 24, 84))

    if rig in ("blocky", "voxel"):
        # Only Roblox blocky_story / voxel arcade draw blocky characters
        leg_h = 0.85
        swing = math.sin(t * 9.0) * 0.18 if act in ("walk", "run") else 0.0
        _draw_prism(draw, x - 0.22 + shiver, y + hop, z + swing, 0.36, leg_h, 0.38, pants, cam, W, H, f)
        _draw_prism(draw, x + 0.22 + shiver, y + hop, z - swing, 0.36, leg_h, 0.38, pants, cam, W, H, f)
        _draw_prism(draw, x + shiver, y + leg_h + hop, z, 0.92, 0.95, 0.48, shirt, cam, W, H, f)
        _draw_prism(draw, x + shiver, y + leg_h + 0.96 + hop, z, 0.82, 0.82, 0.78, skin, cam, W, H, f)
        return

    # Expressive Hand-Inked 2D Bean-Head / Sculpted / X-Ray / Chibi actor!
    cx, foot_y = sp[0] + shiver * 35, sp[1] - hop * 45 * scale
    if fall_rot:
        foot_y -= 24 * scale
    hr = max(14, int(30 * scale))
    tw = max(12, int(24 * scale))
    th = max(20, int(46 * scale))
    lh = max(18, int(44 * scale))
    ow = max(2, int(3.5 * scale))
    torso_bot = foot_y - lh
    torso_top = torso_bot - th
    head_cy = torso_top - hr * 0.88

    # Vinyl white sticker die-cut outline if sticker rig
    if rig == "sticker":
        draw.ellipse([cx - hr - 8, head_cy - hr - 8, cx + hr + 8, head_cy + hr + 8], fill=(255, 255, 255))
        draw.rounded_rectangle([cx - tw - 8, torso_top - 8, cx + tw + 8, foot_y + 4], radius=18, fill=(255, 255, 255))

    # Golden divine halo behind head for mythology deity
    if preset == "deity":
        draw.ellipse([cx - hr * 1.5, head_cy - hr * 1.5, cx + hr * 1.5, head_cy + hr * 1.5], fill=(255, 215, 0, 110), outline=(255, 232, 110), width=3)

    # Legs (swinging or kicking in fall!)
    sw = math.sin(t * 9.5) * 14 * scale if act in ("walk", "run") else 0.0
    if fall_rot:
        draw.line([(cx - tw * 0.35, torso_bot), (cx - tw * 1.3, torso_bot - 16 * scale)], fill=INK, width=ow + 2)
        draw.line([(cx + tw * 0.35, torso_bot), (cx + tw * 1.3, torso_bot - 12 * scale)], fill=INK, width=ow + 2)
    else:
        draw.line([(cx - tw * 0.35, torso_bot), (cx - tw * 0.45 - sw, foot_y)], fill=INK, width=ow + 2)
        draw.line([(cx + tw * 0.35, torso_bot), (cx + tw * 0.45 + sw, foot_y)], fill=INK, width=ow + 2)

    # Arms (cheer / point / fall / relaxed)
    arm_up = act in ("cheer", "wave", "jump", "fall", "shock")
    al_end = (cx - tw * 1.75, torso_top - (26 * scale if arm_up else -28 * scale))
    ar_end = (cx + tw * 1.85, torso_top - (26 * scale if arm_up else (-4 * scale if act == "point" else -28 * scale)))
    draw.line([(cx - tw * 0.85, torso_top + 6 * scale), al_end], fill=INK, width=ow + 1)
    draw.line([(cx + tw * 0.85, torso_top + 6 * scale), ar_end], fill=INK, width=ow + 1)

    # Rounded contoured torso + costume trim
    draw.rounded_rectangle([cx - tw, torso_top, cx + tw, torso_bot], radius=max(8, int(14 * scale)), fill=shirt, outline=INK, width=ow)
    if preset == "toon_pirate":
        for sy in range(int(torso_top + 8), int(torso_bot - 4), max(8, int(12 * scale))):
            draw.line([(cx - tw + 3, sy), (cx + tw - 3, sy)], fill=(246, 242, 234), width=max(3, int(4 * scale)))
    elif preset in ("toon_soldier", "toon_officer"):
        draw.line([(cx - tw + 4, torso_top + 4), (cx + tw - 4, torso_bot - 4)], fill=(245, 245, 248), width=max(2, int(3.5 * scale)))
        draw.line([(cx + tw - 4, torso_top + 4), (cx - tw + 4, torso_bot - 4)], fill=(245, 245, 248), width=max(2, int(3.5 * scale)))
    elif preset == "anatomical":
        # Glowing X-Ray ribcage + pulsing red heart inside torso!
        for rby in range(int(torso_top + 8), int(torso_bot - 10), max(5, int(7 * scale))):
            draw.line([(cx - tw * 0.65, rby), (cx + tw * 0.65, rby)], fill=(224, 246, 255), width=2)
        hr_i = max(4, int(7 * scale * (1.0 + 0.16 * abs(math.sin(t * 3.8)))))
        draw.ellipse([cx - hr_i, torso_top + th * 0.3 - hr_i, cx + hr_i, torso_top + th * 0.3 + hr_i], fill=(255, 42, 85))

    # Held story props
    hx, hy = ar_end
    if prop == "sword":
        draw.line([(hx, hy), (hx + 22 * scale, hy - 34 * scale)], fill=(214, 224, 236), width=max(3, int(4 * scale)))
        draw.line([(hx - 6 * scale, hy - 6 * scale), (hx + 8 * scale, hy + 4 * scale)], fill=(244, 192, 42), width=max(3, int(4 * scale)))
    elif prop == "torch":
        draw.line([(hx, hy + 6 * scale), (hx + 8 * scale, hy - 22 * scale)], fill=(122, 74, 38), width=max(3, int(4 * scale)))
        draw.ellipse([hx + 2 * scale, hy - 38 * scale, hx + 16 * scale, hy - 18 * scale], fill=(255, 108, 24), outline=INK, width=2)
    elif prop == "rifle":
        draw.line([(hx - 4 * scale, hy + 18 * scale), (hx + 10 * scale, head_cy - hr * 0.9)], fill=(122, 76, 44), width=max(3, int(4 * scale)))
    elif prop == "money_bag":
        draw.ellipse([hx - 10 * scale, hy, hx + 16 * scale, hy + 26 * scale], fill=(212, 180, 130), outline=INK, width=2)

    # Bean-head / smooth rounded head + hats + expressive blinking face!
    draw.ellipse([cx - hr, head_cy - hr * 0.94, cx + hr, head_cy + hr * 0.94], fill=skin, outline=INK, width=ow)
    if preset == "toon_chef":
        draw.rounded_rectangle([cx - hr * 0.72, head_cy - hr * 1.9, cx + hr * 0.72, head_cy - hr * 0.72], radius=8, fill=(252, 252, 255), outline=INK, width=ow)
    elif preset == "toon_captain":
        draw.pieslice([cx - hr * 1.25, head_cy - hr * 1.55, cx + hr * 1.25, head_cy - hr * 0.45], 180, 360, fill=(32, 48, 96), outline=INK, width=ow)
        draw.line([(cx - hr * 1.2, head_cy - hr * 0.95), (cx + hr * 1.2, head_cy - hr * 0.95)], fill=(244, 192, 42), width=3)
    elif preset in ("toon_soldier", "toon_officer"):
        draw.rectangle([cx - hr * 0.82, head_cy - hr * 1.85, cx + hr * 0.82, head_cy - hr * 0.72], fill=(32, 36, 46), outline=INK, width=ow)
    elif preset == "toon_pirate":
        draw.pieslice([cx - hr * 1.02, head_cy - hr * 1.05, cx + hr * 1.02, head_cy - hr * 0.15], 180, 360, fill=(204, 48, 42), outline=INK, width=ow)
    elif preset == "toon_hooded":
        draw.ellipse([cx - hr * 1.18, head_cy - hr * 1.15, cx + hr * 1.18, head_cy + hr * 1.05], fill=(28, 22, 38), outline=INK, width=ow)

    # Expressive face (blinking eyes + emotions)
    ey = head_cy - hr * 0.12
    er = max(2, int(4.2 * scale))
    eye_col = (255, 246, 200) if preset == "toon_hooded" else INK
    blink = ((t + abs(x) * 0.37) % 3.1) > 2.97
    if blink:
        draw.line([(cx - hr * 0.42, ey), (cx - hr * 0.14, ey)], fill=eye_col, width=2)
        draw.line([(cx + hr * 0.14, ey), (cx + hr * 0.42, ey)], fill=eye_col, width=2)
    else:
        draw.ellipse([cx - hr * 0.32 - er, ey - er, cx - hr * 0.32 + er, ey + er], fill=eye_col)
        draw.ellipse([cx + hr * 0.32 - er, ey - er, cx + hr * 0.32 + er, ey + er], fill=eye_col)
    my = head_cy + hr * 0.36
    if face in ("shock", "surprised", "scared"):
        draw.ellipse([cx - er * 1.4, my - er * 1.3, cx + er * 1.4, my + er * 1.3], fill=eye_col)
    elif face in ("angry", "furious", "strain"):
        draw.line([(cx - hr * 0.35, my), (cx + hr * 0.35, my)], fill=eye_col, width=max(2, int(2.5 * scale)))
    else:
        draw.arc([cx - hr * 0.36, my - er * 1.2, cx + hr * 0.36, my + er * 1.4], 15, 165, fill=eye_col, width=max(2, int(2.8 * scale)))


def _draw_world_fx(draw, sh, t, lt, cam, W, H, f, tl=None):
    """Renders ALL 9 in-world 3D cartoon action FX sprites (voice-cue aware!)."""
    items = list(sh.get("worldFx") or [])
    for fx in sh.get("fx") or []:
        if isinstance(fx, dict) and fx.get("worldFx"):
            items.append({"type": fx["worldFx"], "at": fx.get("pos", [0, 2.5, 0]), "start": fx.get("at", 0), "dur": fx.get("dur", 1.1), "scale": fx.get("scale", 4.0), "loop": fx.get("loop")})
    all_lines = (tl or {}).get("lines")
    all_words = (tl or {}).get("cap_words")
    for w in items:
        if not isinstance(w, dict):
            continue
        start = _resolve_local_t(w.get("start", 0), sh, all_lines, all_words, default=0.0)
        dur = float(w.get("dur", 1.2))
        u = (lt - start) / max(0.05, dur)
        if u < 0 or u > 1:
            continue
        if w.get("loop"):
            u = (u * (2 if w["loop"] is True else float(w["loop"]))) % 1.0
        at = w.get("at") or [0, 2.5, 0]
        p = _proj_pt(float(at[0]), float(at[1]), float(at[2]), *cam, W, H, f)
        rad = max(18, int(float(w.get("scale", 4.0)) * 13 * (9.0 / max(3.5, p[2]))))
        k = w.get("type", "burst")
        if k == "explosion":
            grow = min(1.0, u * 2.5)
            R = int(rad * (0.45 + 0.75 * grow))
            for i in range(7):
                a = (i / 7.0) * math.pi * 2 + 0.3
                cx, cy = p[0] + math.cos(a) * R * 0.55, p[1] + math.sin(a) * R * 0.55
                r2 = int(R * 0.45)
                col = (253, 224, 71) if u < 0.45 else (100, 116, 139)
                draw.ellipse([cx - r2, cy - r2, cx + r2, cy + r2], fill=col, outline=INK, width=3)
            draw.ellipse([p[0] - R * 0.55, p[1] - R * 0.55, p[0] + R * 0.55, p[1] + R * 0.55], fill=(249, 115, 22), outline=INK, width=3)
        elif k == "splash":
            rise = math.sin(min(1.0, u * 1.2) * math.pi)
            sh_h = int(rad * 1.15 * rise)
            pts = [(p[0] - rad + (2 * rad * i) / 8, p[1] - (sh_h if i % 2 else sh_h * 0.45)) for i in range(9)]
            pts += [(p[0] + rad, p[1] + 16), (p[0] - rad, p[1] + 16)]
            draw.polygon(pts, fill=(191, 232, 255), outline=INK)
        elif k == "fire":
            fl = math.sin(t * 24) * 8
            pts = [(p[0] - rad * 0.5, p[1] + rad * 0.4), (p[0] - rad * 0.3, p[1] - rad * 0.3 + fl), (p[0], p[1] - rad * 0.9 - fl), (p[0] + rad * 0.3, p[1] - rad * 0.3 + fl), (p[0] + rad * 0.5, p[1] + rad * 0.4)]
            draw.polygon(pts, fill=(249, 115, 22), outline=INK)
            draw.ellipse([p[0] - rad * 0.24, p[1] - rad * 0.2, p[0] + rad * 0.24, p[1] + rad * 0.35], fill=(254, 240, 138))
        elif k == "smoke":
            for i in range(4):
                yy = p[1] - u * 70 - i * 16
                r2 = int(rad * (0.35 + i * 0.1))
                draw.ellipse([p[0] - r2, yy - r2, p[0] + r2, yy + r2], fill=(148, 163, 184, 210), outline=INK, width=2)
        elif k == "stars":
            for i in range(4):
                a = u * math.pi * 2 + i * math.pi * 0.5
                sx, sy = p[0] + math.cos(a) * rad * 0.7, p[1] + math.sin(a) * rad * 0.25
                draw.ellipse([sx - 7, sy - 7, sx + 7, sy + 7], fill=(255, 216, 74), outline=INK, width=2)
        elif k == "creak":
            for a in (-0.4, 0.0, 0.4):
                draw.line([(p[0] + math.sin(a) * 18, p[1]), (p[0] + math.sin(a) * 44, p[1] - 32)], fill=INK, width=4)
        elif k == "ring":
            rr = int(rad * (0.3 + 0.8 * u))
            draw.ellipse([p[0] - rr, p[1] - rr * 0.3, p[0] + rr, p[1] + rr * 0.3], outline=(230, 248, 255), width=4)
        else:  # burst / notes
            for i in range(8):
                a = (i / 8.0) * math.pi * 2
                draw.line([(p[0], p[1]), (p[0] + math.cos(a) * rad, p[1] + math.sin(a) * rad)], fill=(254, 240, 138), width=5)


def _render_frame_pil(story, tl, t, width, height, fps, bg_cache, f_cap, f_sign, theme, hl_rgb, cap_rgb, lb_ratio):
    from PIL import ImageDraw

    sh = next((s for s in tl["shots"] if t < s["end"]), tl["shots"][-1])
    lt = max(0.0, t - sh["start"])
    u = min(1.0, max(0.0, lt / max(0.1, sh["end"] - sh["start"])))
    mood = sh.get("mood", "toon_day" if story.get("studio_style") == "toon_short_3d" else "day")
    img = bg_cache.get(mood, "day").copy()
    draw = ImageDraw.Draw(img, "RGBA")

    focal = height * (0.82 if height > width else 0.96)
    cam, _ = _eval_camera(sh, t, u, fps, tl=tl)
    set_name = sh.get("set", "pirate_ship")

    _draw_world_backdrop(draw, set_name, sh, t, lt, mood, cam, width, height, focal, f_sign, tl=tl)

    for pr in sh.get("props", []) or []:
        if isinstance(pr, dict):
            _draw_prop(draw, pr, t, lt, cam, width, height, focal, f_sign, sh=sh, tl=tl)

    # Style-matched characters (Hand-inked toon2d / X-ray sculpted / chibi / stickman / puppet / sticker / blocky)
    top_cast = story.get("cast", {})
    default_rig = (story.get("look") or {}).get("rig") or theme.get("rig", "toon2d")
    cast = sh.get("cast") or {"hero": {"preset": "toon_captain", "spot": "center"}}
    spots = {"left": -2.0, "center": 0.0, "front": 0.0, "desk": 0.0, "right": 2.0}
    for idx, (cid, cs) in enumerate(cast.items()):
        spec = cs if isinstance(cs, dict) else {}
        preset = spec.get("preset") or (top_cast.get(cid, {}) or {}).get("preset", "toon_hoodie")
        rig = "toon2d" if str(preset).startswith("toon_") else ("sculpted" if preset in ("anatomical", "psych_human", "fern_figure", "cinema_hero", "narrator_3d", "detective") else default_rig)
        at = spec.get("at")
        if isinstance(at, (list, tuple)) and len(at) >= 3:
            ax, ay, az = float(at[0]), float(at[1]), float(at[2])
        else:
            ax = spots.get(spec.get("spot", "center"), (idx - (len(cast) - 1) * 0.5) * 2.2)
            ay, az = 0.0, 1.2
        acts = [a.get("do") for a in (spec.get("do") or []) if isinstance(a, dict)]
        act = acts[0] if acts else "idle"
        for a in (spec.get("do") or []):
            if isinstance(a, dict) and lt >= _resolve_local_t(a.get("at", 0), sh, tl["lines"], tl["cap_words"], default=0.0):
                act = a.get("do", act)
        _draw_toon_actor(draw, ax, ay, az, preset, spec.get("face", "smile"), act, spec.get("prop"), t, cam, width, height, focal, rig)

    _draw_world_fx(draw, sh, t, lt, cam, width, height, focal, tl=tl)

    # Overlay FX (sign / stamp / title)
    is_vert = height > width
    cap_y = int(height * (0.78 if is_vert else 0.84))
    sign_y = int(height * (0.17 if is_vert else 0.15))
    for f in sh.get("fx", []) or []:
        if not isinstance(f, dict):
            continue
        if isinstance(f.get("sign"), dict) and f["sign"].get("text"):
            txt = str(f["sign"]["text"])
            ac = _hex_to_rgb(f["sign"].get("color"), (225, 38, 44))
            bw = int(width * 0.66)
            x0 = (width - bw) // 2
            draw.rounded_rectangle([x0, sign_y - 30, x0 + bw, sign_y + 30], radius=14, fill=(251, 248, 241), outline=ac, width=4)
            draw.text((width // 2, sign_y), txt, font=f_sign, fill=ac, anchor="mm")
        elif isinstance(f.get("stamp"), dict) and f["stamp"].get("text"):
            stxt = str(f["stamp"]["text"])
            scol = _hex_to_rgb(f["stamp"].get("color"), (225, 38, 44))
            bw = int(width * 0.48)
            x0 = (width - bw) // 2
            sy = int(height * 0.36)
            draw.rounded_rectangle([x0, sy - 26, x0 + bw, sy + 26], radius=10, outline=scol, width=4)
            draw.text((width // 2, sy), stxt, font=f_sign, fill=scol, anchor="mm")
        elif f.get("title"):
            ttxt = f["title"]["text"] if isinstance(f["title"], dict) else str(f["title"])
            draw.rounded_rectangle([int(width * 0.14), sign_y - 26, int(width * 0.86), sign_y + 26], radius=12, fill=(255, 224, 27), outline=INK, width=3)
            draw.text((width // 2, sign_y), ttxt, font=f_sign, fill=INK, anchor="mm")

    if lb_ratio > 0:
        bar = int(height * lb_ratio)
        draw.rectangle([0, 0, width, bar], fill=(6, 7, 10))
        draw.rectangle([0, height - bar, width, height], fill=(6, 7, 10))

    cw = next((w for w in tl["cap_words"] if w["start"] <= t <= w["show"]), None)
    if cw:
        col = hl_rgb if cw["hl"] else cap_rgb
        for ox, oy in ((-3, 0), (3, 0), (0, -3), (0, 3), (3, 4)):
            draw.text((width // 2 + ox, cap_y + oy), cw["w"].lower(), font=f_cap, fill=(10, 10, 14), anchor="mm")
        draw.text((width // 2, cap_y), cw["w"].lower(), font=f_cap, fill=col, anchor="mm")

    return img.convert("RGB")


def _prepare_renderer_context(story, width, height):
    from PIL import ImageFont
    style_id = story.get("studio_style", "toon_short_3d")
    theme = STYLE_THEMES.get(style_id, STYLE_THEMES["toon_short_3d"])
    st_obj = story.get("style") or story.get("look") or {}
    cap_obj = st_obj.get("caption") or {}
    hl_rgb = _hex_to_rgb(cap_obj.get("highlight") or st_obj.get("highlight_color"), theme["hl"])
    cap_rgb = _hex_to_rgb(cap_obj.get("color") or st_obj.get("caption_color"), theme["cap"])
    lb_ratio = float(st_obj.get("letterbox", theme["letterbox"]) or 0.0)
    font_path = resolve_font_path("InterDisplay") or resolve_font_path("Anton") or resolve_font_path("Roboto") or resolve_font_path("Bold")
    f_cap = ImageFont.truetype(font_path, max(18, int(height * (0.048 if height > width else 0.056)))) if font_path else ImageFont.load_default()
    f_sign = ImageFont.truetype(font_path, max(12, int(height * (0.026 if height > width else 0.032)))) if font_path else ImageFont.load_default()
    bg_cache = _LazyBgCache(width, height, theme, max_items=2)
    return theme, hl_rgb, cap_rgb, lb_ratio, f_cap, f_sign, bg_cache


def render_software_preview(proj, every=1.0, cols=5):
    """Generates build/preview/sheet.jpg with ZERO Chrome & ZERO numpy (Android Phone visual verification!)."""
    from PIL import Image, ImageDraw

    story = align.load_story(proj)
    _, tl = write_check_files(proj)
    tw, th = (240, 426) if tl["height"] >= tl["width"] else (320, 180)
    theme, hl_rgb, cap_rgb, lb_ratio, f_cap, f_sign, bg_cache = _prepare_renderer_context(story, tw, th)

    times = []
    t = 0.0
    while t < tl["duration"] and len(times) < 36:
        times.append(round(t, 2))
        t += max(0.35, float(every))
    if not times:
        times = [0.0]

    rows = (len(times) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * tw, rows * th), (12, 14, 20))
    dr = ImageDraw.Draw(sheet)
    for i, ts in enumerate(times):
        fr = _render_frame_pil(story, tl, ts, tw, th, tl["fps"], bg_cache, f_cap, f_sign, theme, hl_rgb, cap_rgb, lb_ratio)
        r, c = divmod(i, cols)
        sheet.paste(fr, (c * tw, r * th))
        dr.rectangle([c * tw + 4, r * th + 4, c * tw + 68, r * th + 22], fill=(0, 0, 0))
        dr.text((c * tw + 8, r * th + 7), f"{ts:.2f}s", fill=(255, 224, 90))

    pdir = os.path.join(proj, "build", "preview")
    os.makedirs(pdir, exist_ok=True)
    out = os.path.join(pdir, "sheet.jpg")
    sheet.save(out, quality=88)
    print(f"contact sheet ({len(times)} frames, software 3D): {out}")
    return out


def render_software_mp4(proj, width=540, height=960, fps=24, out_path=None, eco=False):
    if eco:
        apply_eco_nice(10)
    story = align.load_story(proj)
    _, tl = write_check_files(proj)
    fps = int(fps or (24 if eco else tl["fps"]))
    frames_n = max(1, int(round(tl["duration"] * fps)))
    theme, hl_rgb, cap_rgb, lb_ratio, f_cap, f_sign, bg_cache = _prepare_renderer_context(story, width, height)

    title = re.sub(r"[^\w-]+", "_", story.get("title", "short")).strip("_").lower() or "short"
    out_mp4 = out_path or os.path.join(proj, "out", f"{title}.mp4")
    os.makedirs(os.path.dirname(out_mp4), exist_ok=True)
    os.makedirs(os.path.join(proj, "build"), exist_ok=True)
    with open(os.path.join(proj, "build", "render.json"), "w", encoding="utf-8") as rf:
        json.dump({"fps": fps, "frames": frames_n, "duration": tl["duration"], "width": width, "height": height, "eco": bool(eco)}, rf)

    mix_wav = os.path.join(proj, "build", "mix.wav")
    has_audio = os.path.exists(mix_wav)
    vcodec_args = get_video_encoder_args(width, height, eco=eco)
    aac_br = "128k" if eco else "192k"
    cmd = [
        "ffmpeg", "-v", "error", "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{width}x{height}", "-r", str(fps), "-i", "-",
        *(["-i", mix_wav] if has_audio else []),
        *vcodec_args, "-movflags", "+faststart",
        *(["-c:a", "aac", "-b:a", aac_br, "-shortest"] if has_audio else []),
        out_mp4,
    ]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    mobile_yield = bool(eco and is_mobile())
    prev_si = -1
    for fi in range(frames_n):
        ts = fi / fps
        fr = _render_frame_pil(story, tl, ts, width, height, fps, bg_cache, f_cap, f_sign, theme, hl_rgb, cap_rgb, lb_ratio)
        ff.stdin.write(fr.tobytes())
        if eco:
            cur_si = next((s["si"] for s in tl["shots"] if ts < s["end"]), prev_si)
            if cur_si != prev_si:
                prev_si = cur_si
                gc.collect()
            if mobile_yield and fi > 0 and fi % 15 == 0:
                time.sleep(0.012)

    ff.stdin.close()
    rc = ff.wait()
    if rc:
        raise RuntimeError(f"ffmpeg exited with code {rc}")
    mode_lbl = "eco software 3D pipe" if eco else "software 3D cinema pipe"
    print(f"✓ video ({mode_lbl}): {out_mp4} ({width}x{height} @ {fps}fps, {tl['duration']:.2f}s)")
    return out_mp4


def main():
    ap = argparse.ArgumentParser(description="Zero-Chrome, Zero-NumPy Phone-First 2.5D/3D Cinema Renderer")
    ap.add_argument("cmd", choices=["check", "preview", "render"])
    ap.add_argument("project")
    ap.add_argument("--width", type=int, default=540)
    ap.add_argument("--height", type=int, default=960)
    ap.add_argument("--fps", type=int, default=24)
    ap.add_argument("--every", type=float, default=1.0)
    ap.add_argument("--cols", type=int, default=5)
    ap.add_argument("--out", default=None)
    ap.add_argument("--eco", action="store_true", help="Battery/thermal/ultra-low-RAM eco render mode")
    a = ap.parse_args()
    proj = os.path.abspath(a.project)
    if a.cmd == "check":
        write_check_files(proj)
    elif a.cmd == "preview":
        render_software_preview(proj, every=a.every, cols=a.cols)
    else:
        render_software_mp4(proj, width=a.width, height=a.height, fps=a.fps, out_path=a.out, eco=a.eco)


if __name__ == "__main__":
    main()
