#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mix.py: Zero-Dependency Universal 3D Studio Audio Mixer (-14 LUFS loudnorm + sidechain music ducking).

Works everywhere — Android Termux, Windows, macOS, Linux — with ZERO numpy/scipy required!
Uses numpy fast-path automatically if installed, and pure Python stdlib `array('f')` otherwise.
"""
import argparse
from array import array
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
    "toon": "action_drums.mp3",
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


def _try_numpy():
    try:
        import numpy as np
        return np
    except Exception:
        return None


def ffmpeg_decode(path, sr=SR, mono=True):
    cmd = ["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1" if mono else "2", "-ar", str(sr), "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    np = _try_numpy()
    if np is not None:
        a = np.frombuffer(raw, dtype=np.float32).copy()
        return a if mono else a.reshape(-1, 2)
    arr = array("f")
    arr.frombytes(raw[: (len(raw) // 4) * 4])
    return arr


def write_wav(path, x, sr=SR):
    np = _try_numpy()
    if np is not None and isinstance(x, np.ndarray):
        x = np.clip(x, -1, 1)
        if x.ndim == 1:
            x = np.stack([x, x], 1)
        data = (x * 32767).astype("<i2").tobytes()
    else:
        pcm = array("h")
        for v in x:
            s = int(max(-1.0, min(1.0, v)) * 32767.0)
            pcm.append(s)
            pcm.append(s)
        if sys.byteorder != "little":
            pcm.byteswap()
        data = pcm.tobytes()
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data)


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
        "toon_short_3d": "action_drums.mp3",
        "cutaway_3d": "tech_modern.mp3",
        "anatomy_3d": "tech_modern.mp3",
        "psychology_3d": "tech_modern.mp3",
        "documentary_3d": "history_serious.mp3",
        "movie_explain_3d": "tension_build.mp3",
        "mythology_3d": "history_serious.mp3",
        "noir_3d": "tension_build.mp3",
        "survival_3d": "tension_build.mp3",
        "arcade_3d": "action_drums.mp3",
        "blocky_story": "viral_beat.mp3",
    }
    if style and style in style_map:
        p = os.path.join(PLUGIN_ROOT, "audio", "music", style_map[style])
        if os.path.exists(p):
            return p
    default = os.path.join(PLUGIN_ROOT, "audio", "music", "tech_modern.mp3")
    return default if os.path.exists(default) else None


def _mix_pure_python(proj, B, events, dur, n, vo_path, no_vo, vo_db, no_sfx, sfx_db, no_music, music, music_db, style, work_sr=SR):
    db = lambda x: 10.0 ** (float(x) / 20.0)
    mix = array("f", [0.0]) * n
    vo = None
    if vo_path and not no_vo:
        vo = ffmpeg_decode(vo_path, sr=work_sr)
        vg = db(vo_db)
        lim = min(n, len(vo))
        for i in range(lim):
            mix[i] += vo[i] * vg
        print(f"VO: {os.path.relpath(vo_path, proj)} ({lim / work_sr:.2f}s)")

    cache, rnd, missing, placed = {}, random.Random(7), set(), 0
    if not no_sfx:
        for e in events:
            sfx_name = e["sfx"]
            files = cache.get(sfx_name)
            if files is None:
                paths = find_sfx(sfx_name, proj)
                files = [ffmpeg_decode(p, sr=work_sr) for p in paths]
                cache[sfx_name] = files
            if not files:
                missing.add(sfx_name)
                continue
            x = files[rnd.randrange(len(files))]
            idx = max(0, min(n - 1, int(float(e["t"]) * work_sr)))
            g = float(e.get("gain", 1.0)) * db(sfx_db) * (0.55 if vo is not None else 0.8)
            lim = min(len(x), n - idx)
            for i in range(lim):
                mix[idx + i] += x[i] * g
            placed += 1
    print(f"SFX: {placed} placed" + (f" (skipped unknown: {', '.join(sorted(missing))})" if missing else ""))

    if not no_music:
        mpath = resolve_music(proj, music, style=style)
        if mpath and os.path.exists(mpath):
            m = ffmpeg_decode(mpath, sr=work_sr)
            ml = len(m)
            if ml > 0:
                mg = db(music_db)
                hop = max(1, work_sr // 100)
                env_blocks = []
                if vo is not None:
                    vlen = len(vo)
                    a = 0.0
                    for b0 in range(0, n, hop):
                        b1 = min(vlen, b0 + hop)
                        mean_abs = (sum(abs(vo[k]) for k in range(b0, b1)) / hop) if b1 > b0 else 0.0
                        val = 1.0 if mean_abs > 0.02 else 0.0
                        a = a + (val - a) * (0.5 if val > a else 0.06)
                        env_blocks.append(1.0 - 0.55 * a)
                fade = min(n, int(work_sr * 1.0))
                fade_start = n - fade
                for i in range(n):
                    duck = env_blocks[i // hop] if env_blocks else 1.0
                    fmul = ((n - i) / fade) if (fade > 0 and i >= fade_start) else 1.0
                    mix[i] += m[i % ml] * mg * duck * fmul
                print(f"music: {os.path.basename(mpath)} ({music_db} dB, sidechain ducked)")

    peak = max((abs(v) for v in mix), default=0.0)
    if peak > 0.98:
        inv_t = 1.0 / math.tanh(1.1)
        for i in range(n):
            mix[i] = math.tanh(mix[i] * 1.1) * inv_t
    return mix[: int(dur * work_sr)]


def mix_project(proj, music=None, music_db=-20.0, sfx_db=0.0, vo_db=0.0, no_sfx=False, no_vo=False, no_music=False, style=None, eco=False):
    B = os.path.join(proj, "build")
    os.makedirs(B, exist_ok=True)
    ev_path = os.path.join(B, "events.json")
    rj_path = os.path.join(B, "render.json")
    inf_path = os.path.join(B, "info.json")
    if not os.path.exists(ev_path):
        raise SystemExit("build/events.json missing — run `python3 studio.py check` first")

    events = json.load(open(ev_path, encoding="utf-8"))
    # Always prefer fresh build/info.json (from `studio.py check`) over potentially stale build/render.json!
    if os.path.exists(inf_path):
        dur = float(json.load(open(inf_path, encoding="utf-8"))["duration"])
    elif os.path.exists(rj_path):
        dur = float(json.load(open(rj_path, encoding="utf-8"))["duration"])
    else:
        raise SystemExit("build/info.json missing — run `python3 studio.py check` first")

    if not style and os.path.exists(os.path.join(proj, "story.json")):
        try:
            style = json.load(open(os.path.join(proj, "story.json"), encoding="utf-8")).get("studio_style")
        except Exception:
            pass

    work_sr = 24000 if eco else SR
    vo_dir = os.path.join(proj, "audio")
    vo_path = None
    if os.path.isdir(vo_dir):
        vo_path = next(
            (os.path.join(vo_dir, f) for f in sorted(os.listdir(vo_dir))
             if f.lower().startswith("vo") and f.lower().endswith((".mp3", ".wav", ".m4a", ".ogg", ".flac", ".aac"))),
            None,
        )
    # Never truncate voiceover if audio/vo.* is slightly longer than info.json duration!
    if vo_path and not no_vo:
        try:
            vo_probe = subprocess.run(
                ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", vo_path],
                capture_output=True, text=True, timeout=15,
            )
            if vo_probe.returncode == 0 and vo_probe.stdout.strip():
                vo_dur = float(vo_probe.stdout.strip())
                if vo_dur > dur:
                    print(f"ℹ Extending mix duration {dur:.2f}s -> {vo_dur + 0.15:.2f}s so voiceover is never cut off")
                    dur = vo_dur + 0.15
        except Exception:
            pass
    n = int(math.ceil(dur * work_sr)) + work_sr // 2

    np = _try_numpy()
    if np is None:
        final_pcm = _mix_pure_python(proj, B, events, dur, n, vo_path, no_vo, vo_db, no_sfx, sfx_db, no_music, music, music_db, style, work_sr=work_sr)
    else:
        mix = np.zeros(n, dtype=np.float32)
        db = lambda x: 10.0 ** (float(x) / 20.0)
        vo = None
        if vo_path and not no_vo:
            vo = ffmpeg_decode(vo_path, sr=work_sr) * db(vo_db)
            vo = vo[:n]
            mix[:len(vo)] += vo
            print(f"VO: {os.path.relpath(vo_path, proj)} ({len(vo) / work_sr:.2f}s)")

        cache, rnd, missing, placed = {}, random.Random(7), set(), 0
        if not no_sfx:
            for e in events:
                sfx_name = e["sfx"]
                files = cache.get(sfx_name)
                if files is None:
                    paths = find_sfx(sfx_name, proj)
                    files = [ffmpeg_decode(p, sr=work_sr) for p in paths]
                    cache[sfx_name] = files
                if not files:
                    missing.add(sfx_name)
                    continue
                x = files[rnd.randrange(len(files))]
                if len(files) == 1 and sfx_name in ("clap", "pop_small", "blip", "tick"):
                    r = rnd.uniform(0.93, 1.07)
                    x = np.interp(np.arange(0, len(x), r), np.arange(len(x)), x).astype(np.float32)
                idx = max(0, min(n - 1, int(float(e["t"]) * work_sr)))
                g = float(e.get("gain", 1.0)) * db(sfx_db) * (0.55 if vo is not None else 0.8)
                seg = x[:max(0, n - idx)] * g
                mix[idx:idx + len(seg)] += seg
                placed += 1
        print(f"SFX: {placed} placed" + (f" (skipped unknown: {', '.join(sorted(missing))})" if missing else ""))

        if not no_music:
            mpath = resolve_music(proj, music, style=style)
            if mpath and os.path.exists(mpath):
                m = ffmpeg_decode(mpath, sr=work_sr)
                reps = int(math.ceil(n / max(1, len(m))))
                m = np.tile(m, reps)[:n] * db(music_db)
                if vo is not None:
                    v = np.abs(np.pad(vo, (0, max(0, n - len(vo)))))[:n]
                    hop = max(1, work_sr // 100)
                    e_arr = np.array([v[i:i + hop].mean() for i in range(0, n, hop)])
                    on = (e_arr > 0.02).astype(float)
                    sm, a = np.zeros_like(on), 0.0
                    for i, val in enumerate(on):
                        a = a + (val - a) * (0.5 if val > a else 0.06)
                        sm[i] = a
                    env = np.repeat(sm, hop)[:n]
                    m *= (1.0 - 0.55 * env)
                fade = min(len(m), int(work_sr * 1.0))
                if fade > 0:
                    m[-fade:] *= np.linspace(1.0, 0.0, fade)
                mix += m
                print(f"music: {os.path.basename(mpath)} ({music_db} dB, sidechain ducked)")

        peak = float(np.max(np.abs(mix))) + 1e-9
        if peak > 0.98:
            mix = np.tanh(mix * 1.1) / np.tanh(1.1)
        final_pcm = mix[:int(dur * work_sr)]

    raw = os.path.join(B, "mix_raw.wav")
    write_wav(raw, final_pcm, sr=work_sr)
    out = os.path.join(B, "mix.wav")
    try:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", "loudnorm=I=-14:TP=-1.0:LRA=11", "-ar", str(SR), out], check=True)
    finally:
        # Auto-clean uncompressed intermediate mix_raw.wav to save 10-40 MB phone storage!
        try:
            if os.path.exists(raw) and os.path.exists(out):
                os.remove(raw)
        except OSError:
            pass
    eco_tag = ", eco low-RAM 24kHz mix" if eco else ""
    print(f"✓ mix: {os.path.relpath(out, proj)} ({dur:.2f}s, -14 LUFS{eco_tag})")
    return out


def main():
    ap = argparse.ArgumentParser(description="Trendy 3D Animation Audio Mixer (Zero-Dependency & Mobile Eco)")
    ap.add_argument("project")
    ap.add_argument("--music", default=None)
    ap.add_argument("--music-db", type=float, default=-20.0)
    ap.add_argument("--sfx-db", type=float, default=0.0)
    ap.add_argument("--vo-db", type=float, default=0.0)
    ap.add_argument("--no-sfx", action="store_true")
    ap.add_argument("--no-vo", action="store_true")
    ap.add_argument("--no-music", action="store_true")
    ap.add_argument("--eco", action="store_true", help="Low-RAM 24kHz internal audio mix (auto-upsampled to 44.1kHz -14 LUFS)")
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
        eco=a.eco,
    )


if __name__ == "__main__":
    main()
