#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mix.py: 3D Studio Audio Mixer (-14 LUFS loudnorm + sidechain music ducking).

Sources SFX in priority order (zero symlinks needed inside plugin):
  1. <project>/sfx/                      (custom project sounds)
  2. <plugin>/audio/sfx_blocky/          (33 crisp synthesized 3D storytime WAVs)
  3. <plugin>/audio/sfx/                 (curated crisp risers/whooshes/clicks/ui)

Supports named music presets via MUSIC_PRESETS dict (no symlinks so ZIP/GitHub installs work everywhere).
"""
import argparse
import json
import math
import os
import random
import re
import subprocess
import sys
import wave

CORE = os.path.dirname(os.path.realpath(__file__))
PLUGIN_ROOT = os.path.dirname(CORE)
SR = 44100

MUSIC_PRESETS = {
    "tech": "tech_modern.mp3",
    "modern": "tech_modern.mp3",
    "documentary": "history_serious.mp3",
    "history": "history_serious.mp3",
    "mythology": "history_serious.mp3",
    "suspense": "tension_build.mp3",
    "noir": "tension_build.mp3",
    "tension": "tension_build.mp3",
    "viral": "viral_beat.mp3",
    "blocky": "viral_beat.mp3",
    "action": "action_drums.mp3",
    "arcade": "action_drums.mp3",
}

SFX_ALIASES = {
    "whoosh": ["whoosh", "fast_whoosh", "short_whoosh"],
    "whoosh_long": ["whoosh_long", "fast_whoosh"],
    "swish": ["swish", "whip_whoosh"],
    "riser": ["riser", "riser_suction", "cinematic_riser"],
    "pop": ["pop", "icon_pop", "pop_bubble"],
    "pop_small": ["pop_small", "pop_bubble"],
    "tick": ["tick", "mac_click"],
    "blip": ["blip", "mac_click"],
    "clap": ["clap_1", "clap_2", "clap_3", "clap"],
    "swipe": ["swipe_1", "swipe_2", "swipe_3", "swipe"],
}


def ffmpeg_decode(path, sr=SR, mono=True):
    import numpy as np
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1" if mono else "2", "-ar", str(sr), "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    a = np.frombuffer(raw, dtype=np.float32).copy()
    return a if mono else a.reshape(-1, 2)


def write_wav(path, x, sr=SR):
    import numpy as np
    x = np.clip(x, -1, 1)
    if x.ndim == 1:
        x = np.stack([x, x], 1)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((x * 32767).astype("<i2").tobytes())


def find_sfx(name, proj):
    dirs = [
        os.path.join(proj, "sfx"),
        os.path.join(PLUGIN_ROOT, "audio", "sfx_blocky"),
        os.path.join(PLUGIN_ROOT, "audio", "sfx"),
    ]
    candidates = SFX_ALIASES.get(name, [name])
    for cand in candidates:
        for d in dirs:
            if not os.path.isdir(d):
                continue
            files = sorted(
                f for f in os.listdir(d)
                if re.match(rf"^{re.escape(cand)}(_\d+)?\.(wav|mp3|ogg|m4a|flac|aac)$", f, re.I)
            )
            if files:
                return [os.path.join(d, f) for f in files]
    return []


def resolve_music(proj, music_arg=None, style=None):
    if music_arg:
        key = str(music_arg).strip().lower()
        if key in MUSIC_PRESETS:
            cand = os.path.join(PLUGIN_ROOT, "audio", "music", MUSIC_PRESETS[key])
            if os.path.exists(cand):
                return cand
        p = music_arg if os.path.isabs(music_arg) else os.path.join(proj, music_arg)
        if os.path.exists(p):
            return p
        p2 = os.path.join(PLUGIN_ROOT, "audio", "music", os.path.basename(music_arg))
        if os.path.exists(p2):
            return p2
    for fn in ("music.mp3", "bgm.mp3", "music.wav"):
        p = os.path.join(proj, "audio", fn)
        if os.path.exists(p):
            return p
    style_map = {
        "noir_3d": "tension_build.mp3",
        "survival_3d": "tension_build.mp3",
        "clinic_explainer": "tech_modern.mp3",
        "toon_mythology": "history_serious.mp3",
        "arcade_3d": "action_drums.mp3",
        "blocky_story": "viral_beat.mp3",
    }
    if style and style in style_map:
        p = os.path.join(PLUGIN_ROOT, "audio", "music", style_map[style])
        if os.path.exists(p):
            return p
    default = os.path.join(PLUGIN_ROOT, "audio", "music", "tech_modern.mp3")
    return default if os.path.exists(default) else None


def mix_project(proj, music=None, music_db=-20.0, sfx_db=0.0, vo_db=0.0, no_sfx=False, no_vo=False, no_music=False, style=None):
    import numpy as np
    B = os.path.join(proj, "build")
    os.makedirs(B, exist_ok=True)
    ev_path = os.path.join(B, "events.json")
    rj_path = os.path.join(B, "render.json")
    inf_path = os.path.join(B, "info.json")
    if not os.path.exists(ev_path):
        raise SystemExit("build/events.json missing — run `python3 studio.py check` first")

    events = json.load(open(ev_path, encoding="utf-8"))
    if os.path.exists(rj_path):
        dur = float(json.load(open(rj_path, encoding="utf-8"))["duration"])
    else:
        dur = float(json.load(open(inf_path, encoding="utf-8"))["duration"])

    n = int(math.ceil(dur * SR)) + SR // 2
    mix = np.zeros(n, dtype=np.float32)
    db = lambda x: 10.0 ** (float(x) / 20.0)

    vo = None
    vo_dir = os.path.join(proj, "audio")
    vo_path = None
    if os.path.isdir(vo_dir):
        vo_path = next(
            (os.path.join(vo_dir, f) for f in sorted(os.listdir(vo_dir))
             if f.lower().startswith("vo") and f.lower().endswith((".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac"))),
            None,
        )
    if vo_path and not no_vo:
        vo = ffmpeg_decode(vo_path) * db(vo_db)
        vo = vo[:n]
        mix[:len(vo)] += vo
        print(f"VO: {os.path.relpath(vo_path, proj)} ({len(vo) / SR:.2f}s)")

    cache, rnd, missing, placed = {}, random.Random(7), set(), 0
    if not no_sfx:
        for e in events:
            sfx_name = e["sfx"]
            files = cache.get(sfx_name)
            if files is None:
                paths = find_sfx(sfx_name, proj)
                files = [ffmpeg_decode(p) for p in paths]
                cache[sfx_name] = files
            if not files:
                missing.add(sfx_name)
                continue
            x = files[rnd.randrange(len(files))]
            if len(files) == 1 and sfx_name in ("clap", "pop_small", "blip", "tick"):
                r = rnd.uniform(0.93, 1.07)
                x = np.interp(np.arange(0, len(x), r), np.arange(len(x)), x).astype(np.float32)
            idx = max(0, min(n - 1, int(float(e["t"]) * SR)))
            g = float(e.get("gain", 1.0)) * db(sfx_db) * (0.55 if vo is not None else 0.8)
            seg = x[:max(0, n - idx)] * g
            mix[idx:idx + len(seg)] += seg
            placed += 1
    print(f"SFX: {placed} placed" + (f" (skipped unknown: {', '.join(sorted(missing))})" if missing else ""))

    if not no_music:
        if not style and os.path.exists(os.path.join(proj, "story.json")):
            try:
                style = json.load(open(os.path.join(proj, "story.json"), encoding="utf-8")).get("studio_style")
            except Exception:
                pass
        mpath = resolve_music(proj, music, style=style)
        if mpath and os.path.exists(mpath):
            m = ffmpeg_decode(mpath)
            reps = int(math.ceil(n / max(1, len(m))))
            m = np.tile(m, reps)[:n] * db(music_db)
            if vo is not None:
                v = np.abs(np.pad(vo, (0, max(0, n - len(vo)))))[:n]
                hop = 441
                e = np.array([v[i:i + hop].mean() for i in range(0, n, hop)])
                on = (e > 0.02).astype(float)
                sm, a = np.zeros_like(on), 0.0
                for i, val in enumerate(on):
                    a = a + (val - a) * (0.5 if val > a else 0.06)
                    sm[i] = a
                env = np.repeat(sm, hop)[:n]
                m *= (1.0 - 0.55 * env)
            fade = min(len(m), int(SR * 1.0))
            if fade > 0:
                m[-fade:] *= np.linspace(1.0, 0.0, fade)
            mix += m
            print(f"music: {os.path.basename(mpath)} ({music_db} dB, sidechain ducked)")

    peak = np.max(np.abs(mix)) + 1e-9
    if peak > 0.98:
        mix = np.tanh(mix * 1.1) / np.tanh(1.1)

    raw = os.path.join(B, "mix_raw.wav")
    write_wav(raw, mix[:int(dur * SR)])
    out = os.path.join(B, "mix.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", "loudnorm=I=-14:TP=-1.0:LRA=11", "-ar", str(SR), out], check=True)
    print(f"✓ mix: {os.path.relpath(out, proj)} ({dur:.2f}s, -14 LUFS)")
    return out


def main():
    ap = argparse.ArgumentParser(description="3D Studio Audio Mixer")
    ap.add_argument("project")
    ap.add_argument("--music", default=None)
    ap.add_argument("--music-db", type=float, default=-20.0)
    ap.add_argument("--sfx-db", type=float, default=0.0)
    ap.add_argument("--vo-db", type=float, default=0.0)
    ap.add_argument("--no-sfx", action="store_true")
    ap.add_argument("--no-vo", action="store_true")
    ap.add_argument("--no-music", action="store_true")
    a = ap.parse_args()
    mix_project(
        os.path.abspath(a.project),
        music=a.music,
        music_db=a.music_db,
        sfx_db=a.sfx_db,
        vo_db=a.vo_db,
        no_sfx=a.no_sfx,
        no_vo=a.no_vo,
        no_music=a.no_music,
    )


if __name__ == "__main__":
    main()
