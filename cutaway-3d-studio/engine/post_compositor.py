"""Cross-platform Pure-PIL Post-Compositor & Frame-Synced Studio SFX Mixer.

Zero numpy dependency (runs cleanly on Android Termux & Desktop). Handles:
  - Animated storm rain / snowfall overlays
  - Pop-in yellow screen number labels (7f back-out pop + 6f fade-out)
  - 4 caption styles (A_bold, A_thin, A_phrase, B_neon_wave)
  - Frame-exact studio SFX + optional Voiceover audio mixing (-14 LUFS)
  - Android-safe CPU libx264 MP4 encoding (`CUTAWAY3D_MOBILE=1`)
"""

from __future__ import annotations
import concurrent.futures
import json
import math
import os
import random
import subprocess
from typing import Any, Dict, List, Optional

from PIL import Image, ImageDraw, ImageFont, ImageFilter

NEON_CYCLE = ["#fc3b3e", "#38f94e", "#fc6bb8", "#f2fc35", "#38f8ec"]


def find_font(bold: bool = True, rounded: bool = True) -> Optional[str]:
    candidates = []
    if rounded:
        candidates += [
            "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/system/fonts/Roboto-Bold.ttf",
            "/data/data/com.termux/files/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        ]
    candidates += [
        "/System/Library/Fonts/Supplemental/Verdana Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/system/fonts/Roboto-Bold.ttf",
        "C:/Windows/Fonts/verdanab.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ]
    for p in candidates:
        if os.path.exists(p):
            return p
    return None


def _load_font(path: Optional[str], size: int):
    if path and os.path.exists(path):
        try:
            return ImageFont.truetype(path, max(10, int(round(size))))
        except Exception:
            pass
    return ImageFont.load_default()


def draw_outlined_text(img, text, y_frac, font_path, font_size, fill_hex, stroke_w=7, stroke_hex="#141414", opacity=1.0, shadow=True):
    if opacity <= 0.01 or font_size < 10:
        return img
    w, h = img.size
    base = img.convert("RGBA")
    font = _load_font(font_path, font_size)
    bbox = font.getbbox(text)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    x = (w - tw) // 2 - bbox[0]
    y = int(h * y_frac) - th // 2 - bbox[1]

    a_sh = int(165 * opacity)
    a_fg = int(255 * opacity)
    if shadow:
        sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.text((x + 4, y + 7), text, font=font, fill=(10, 10, 12, a_sh), stroke_width=stroke_w + 2, stroke_fill=(10, 10, 12, a_sh))
        sh = sh.filter(ImageFilter.GaussianBlur(radius=7))
        base = Image.alpha_composite(base, sh)

    tl = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    td = ImageDraw.Draw(tl)
    fc = tuple(int(fill_hex.lstrip("#")[i:i+2], 16) for i in (0, 2, 4)) + (a_fg,)
    sc = tuple(int(stroke_hex.lstrip("#")[i:i+2], 16) for i in (0, 2, 4)) + (a_fg,)
    td.text((x, y), text, font=font, fill=fc, stroke_width=stroke_w, stroke_fill=sc)
    return Image.alpha_composite(base, tl).convert("RGB")


def draw_neon_two_word(img, text, y_frac, font_path, font_size, neon_hex):
    """3d-if-you §13 Variant B two-word caps: first word white, last word neon, fixed letter wave."""
    w, h = img.size
    base = img.convert("RGBA")
    font = _load_font(font_path, font_size)
    words = text.upper().split()
    full = " ".join(words)
    bbox = font.getbbox(full)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    cx = (w - tw) // 2
    cy = int(h * y_frac) - th // 2

    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    tl = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sd, td = ImageDraw.Draw(sh), ImageDraw.Draw(tl)
    neon_rgb = tuple(int(neon_hex.lstrip("#")[i:i+2], 16) for i in (0, 2, 4)) + (255,)

    cur_x = cx
    last_idx = len(words) - 1
    for wi, word in enumerate(words):
        col = neon_rgb if wi == last_idx else (252, 252, 255, 255)
        for ci, ch in enumerate(word):
            wave_y = int(round(math.sin((wi * 5 + ci) * 0.85) * 5.0))
            sd.text((cur_x + 4, cy + wave_y + 7), ch, font=font, fill=(0, 0, 0, 195))
            td.text((cur_x, cy + wave_y), ch, font=font, fill=col)
            cb = font.getbbox(ch)
            cur_x += (cb[2] - cb[0]) + 2
        cur_x += int(font_size * 0.30)

    sh = sh.filter(ImageFilter.GaussianBlur(radius=6))
    base = Image.alpha_composite(base, sh)
    return Image.alpha_composite(base, tl).convert("RGB")


def _make_rain_tracks(count=260, seed=77):
    rng = random.Random(seed)
    return [
        (rng.uniform(-80, 1240), rng.uniform(0, 2100), rng.uniform(86, 116),
         rng.choice([3, 3, 4]), rng.uniform(0.20, 0.34), rng.uniform(78, 106))
        for _ in range(count)
    ]


_GLOBAL_CFG: Dict[str, Any] = {}


def _init_worker(cfg):
    global _GLOBAL_CFG
    _GLOBAL_CFG = cfg


def _process_frame(f: int) -> int:
    cfg = _GLOBAL_CFG
    in_p = os.path.join(cfg["raw_dir"], f"frame_{f:04d}.png")
    out_p = os.path.join(cfg["comp_dir"], f"frame_{f:04d}.png")
    img = Image.open(in_p).convert("RGB")
    w, h = img.size
    scale_f = w / 1080.0

    # 1. Animated storm rain streaks
    for ev in cfg["weather_events"]:
        if ev.get("kind") == "storm" and ev.get("rain", True):
            fs, fe = int(ev["start"]), int(ev["end"])
            if fs <= f <= fe:
                rf = (f - fs) / 10.0 if f < fs + 10 else ((fe - f) / 8.0 if f > fe - 8 else 1.0)
                if rf > 0.02:
                    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                    dr = ImageDraw.Draw(ov)
                    ang = math.radians(6.5)
                    dxu, dyu = -math.sin(ang), math.cos(ang)
                    dt = f - fs
                    for (xi, yi, ln, wd, ba, spd) in cfg["rain_tracks"]:
                        y0 = (((yi + dt * spd) % 2140) - 120) * (h / 1920.0)
                        x0 = (((xi + dt * spd * dxu) % 1260) - 90) * scale_f
                        dr.line([(x0, y0), (x0 + dxu * ln * scale_f, y0 + dyu * ln * (h / 1920.0))],
                                fill=(236, 244, 255, int(ba * rf * 255)), width=max(1, int(round(wd * scale_f))))
                    ov = ov.filter(ImageFilter.GaussianBlur(radius=0.5))
                    img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")

    # 2. Pop-in yellow stat labels
    for lb in cfg["stat_labels"]:
        fs, fe = int(lb["start"]), int(lb["end"])
        if fs <= f <= fe:
            if f <= fs + 4:
                u = (f - fs) / 4.0
                sc = 0.75 + 0.35 * (1.0 - (1.0 - u) ** 2)
            elif f <= fs + 7:
                sc = 1.10 - 0.10 * ((f - (fs + 4)) / 3.0)
            else:
                sc = 1.0
            op = 1.0 if f <= fe - 6 else max(0.0, (fe - f) / 6.0)
            img = draw_outlined_text(
                img, lb["text"], float(lb.get("y", 0.20)),
                cfg["font_bold"], int(66 * sc * scale_f),
                lb.get("color", "#ffd031"), max(3, int(7 * scale_f)), "#141414", op, True
            )

    # 3. Captions
    cstyle = cfg["caption_style"]
    for ci, cp in enumerate(cfg["captions"]):
        if int(cp["start"]) <= f <= int(cp["end"]):
            yf = float(cp.get("y", 0.80))
            if cstyle == "B_neon_wave":
                img = draw_neon_two_word(img, cp["text"], yf, cfg["font_rounded"], int(72 * scale_f), NEON_CYCLE[ci % len(NEON_CYCLE)])
            elif cstyle == "A_phrase":
                img = draw_outlined_text(img, cp["text"], yf, cfg["font_bold"], int(62 * scale_f), "#fcfbfb", max(2, int(4 * scale_f)), "#141414", 1.0, True)
            else:
                img = draw_outlined_text(img, cp["text"], yf, cfg["font_rounded"], int(82 * scale_f), "#fafafc", max(3, int(7 * scale_f)), "#141414", 1.0, True)
            break

    img.save(out_p, compress_level=3)
    return f


def resolve_sfx_path(name_or_path: str) -> Optional[str]:
    if os.path.exists(name_or_path):
        return name_or_path
    plugin_root = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
    repo_root = os.path.dirname(plugin_root)
    roots = [
        os.path.join(plugin_root, "audio", "sfx"),
        os.path.join(repo_root, "trendy-3d-animation", "audio", "sfx_blocky"),
        os.path.join(repo_root, "trendy-3d-animation", "audio", "sfx"),
        os.path.expanduser("~/extensions/trendy-3d-animation/audio/sfx_blocky"),
        os.path.expanduser("~/extensions/trendy-3d-animation/audio/sfx"),
        os.path.expanduser("~/extensions/2d-video-editing-studio/audio/sfx"),
        os.path.expanduser("~/.gemini/config/skills/2d-video-editing-studio/audio/sfx"),
    ]
    aliases = {
        "thud": ["thud.wav", "impact.wav", "pop/mixkit_hard_pop_click_2364.wav"],
        "pop1": ["pop.wav", "icon_pop.mp3", "pop/pop_up.wav"],
        "pop2": ["pop_small.wav", "pop_bubble.mp3", "pop/pop_up_2.wav"],
        "pop3": ["pop.wav", "icon_pop.mp3", "pop/pop_up_3.wav"],
        "pop4": ["pop_small.wav", "pop_bubble.mp3", "pop/pop_up_4.wav"],
        "pop5": ["pop.wav", "icon_pop.mp3", "pop/pop_up_5.wav"],
        "pop6": ["pop_small.wav", "pop_bubble.mp3", "pop/pop_up_6.wav"],
        "bubble": ["pop_bubble.mp3", "pop_small.wav", "pop/pop_bubble.mp3"],
        "whoosh_soft": ["short_whoosh.mp3", "whoosh.wav", "whoosh/01_simple_whoosh_a.wav"],
        "whoosh_cinematic": ["whoosh_long.wav", "fast_whoosh.mp3", "whoosh/cinematic_whoosh.wav"],
        "whoosh_deep": ["whoosh_long.wav", "whip_whoosh.mp3", "whoosh/deep_mini_whoosh_15.wav"],
        "whoosh_big": ["whoosh_long.wav", "fast_whoosh.mp3", "whoosh/whoosh_big_04.wav"],
        "click": ["mac_click.mp3", "tick.wav", "click/click.wav"],
        "slide": ["slide_in.mp3", "swish.wav", "ui/slide_in_ui_sfx_02.mp3"],
        "reveal": ["icon_reveal.mp3", "sparkle.wav", "ui/many_icon_reveal_ui_sfx_07.mp3"],
        "win": ["day_chime.wav", "ding.wav", "ui/quick_win.mp3"],
        "thunder": ["cinematic_riser.mp3", "riser.wav", "riser/bass_riser.wav"],
    }
    rels = aliases.get(name_or_path, [name_or_path])
    for rel in rels:
        for r in roots:
            p = os.path.join(r, rel)
            if os.path.exists(p):
                return p
    return None


def _probe_audio_dur(path: Optional[str]) -> float:
    if not path or not os.path.exists(path):
        return 0.0
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
            capture_output=True, text=True, timeout=20, check=True,
        ).stdout.strip()
        return float(out)
    except Exception:
        return 0.0


def mix_audio(bp: Dict[str, Any], out_wav: str, vo_path: Optional[str] = None) -> float:
    total_frames = int(bp["meta"]["total_frames"])
    fps = int(bp["meta"].get("fps", 30))
    video_dur = total_frames / fps
    vo_dur = _probe_audio_dur(vo_path) if vo_path else 0.0
    dur = max(video_dur, vo_dur + 0.12 if vo_dur > video_dur else video_dur)

    events = []
    for s in bp.get("sfx", []):
        p = resolve_sfx_path(s["sound"])
        if p:
            events.append((int(s["frame"]), p, float(s.get("volume", 0.72))))

    # Check storm rain intervals
    storms = [(int(e["start"]) / fps, int(e["end"]) / fps) for e in bp.get("weather_events", []) if e.get("kind") == "storm" and e.get("rain", True)]

    cmd = ["ffmpeg", "-y", "-f", "lavfi", "-i", f"anoisesrc=d={dur:.3f}:c=pink:r=48000:a=0.12"]
    for _, p, _ in events:
        cmd += ["-i", p]
    vo_idx = None
    if vo_path and os.path.exists(vo_path):
        vo_idx = 1 + len(events)
        cmd += ["-i", vo_path]

    filters = []
    if storms:
        conds = "+".join([f"between(t,{s0:.2f},{s1:.2f})" for (s0, s1) in storms])
        filters.append(f"[0:a]highpass=f=420,lowpass=f=4800,volume='if(gt({conds},0),1.0,0.0)':eval=frame,pan=stereo|c0=c0|c1=c0[bed]")
    else:
        filters.append("[0:a]volume=0.0,pan=stereo|c0=c0|c1=c0[bed]")

    mix_labels = ["[bed]"]
    for idx, (frame, _, vol) in enumerate(events, start=1):
        ms = int(round((frame / fps) * 1000.0))
        lbl = f"[e{idx}]"
        filters.append(f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:1.6,volume={vol:.2f},adelay={ms}|{ms}{lbl}")
        mix_labels.append(lbl)
    if vo_idx is not None:
        filters.append(f"[{vo_idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume=1.15[vo]")
        mix_labels.append("[vo]")

    filters.append(
        f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=first:normalize=0,"
        f"atrim=0:{dur:.3f},apad=whole_dur={dur:.3f},loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
    )
    cmd += ["-filter_complex", ";".join(filters), "-map", "[aout]", "-ar", "48000", "-ac", "2", out_wav]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return dur


def composite_and_encode(bp_path: str, raw_dir: str, out_mp4: str, vo_path: Optional[str] = None, mobile: bool = False):
    with open(bp_path, "r", encoding="utf-8") as f:
        bp = json.load(f)

    total_frames = int(bp["meta"]["total_frames"])
    fps = int(bp["meta"].get("fps", 30))
    video_dur = total_frames / fps
    work_dir = os.path.dirname(os.path.abspath(raw_dir))
    comp_dir = os.path.join(work_dir, "frames_comp")
    os.makedirs(comp_dir, exist_ok=True)

    cfg = {
        "raw_dir": raw_dir,
        "comp_dir": comp_dir,
        "weather_events": bp.get("weather_events", []),
        "stat_labels": bp.get("stat_labels", []),
        "captions": bp.get("captions", []),
        "caption_style": bp.get("meta", {}).get("caption_style", "A_bold"),
        "font_rounded": find_font(True, True),
        "font_bold": find_font(True, False),
        "rain_tracks": _make_rain_tracks(),
    }

    workers = 2 if mobile else min(8, os.cpu_count() or 4)
    print(f"[post_compositor] Compositing {total_frames} frames with {workers} workers (pure PIL)...")
    with concurrent.futures.ProcessPoolExecutor(max_workers=workers, initializer=_init_worker, initargs=(cfg,)) as ex:
        list(ex.map(_process_frame, range(1, total_frames + 1)))

    wav_path = os.path.join(work_dir, "audio_mix.wav")
    print("[post_compositor] Mixing frame-synced studio SFX (-14 LUFS)...")
    target_dur = mix_audio(bp, wav_path, vo_path=vo_path)
    extra_pad = max(0.0, target_dur - video_dur)

    os.makedirs(os.path.dirname(os.path.abspath(out_mp4)), exist_ok=True)
    enc_cmd = [
        "ffmpeg", "-y",
        "-framerate", str(fps),
        "-i", os.path.join(comp_dir, "frame_%04d.png"),
        "-i", wav_path,
    ]
    if extra_pad > 0.04:
        print(f"[post_compositor] Holding final frame +{extra_pad:.2f}s so voiceover is never cut off")
        enc_cmd += ["-vf", f"tpad=stop_mode=clone:stop_duration={extra_pad:.3f}"]
    enc_cmd += [
        "-c:v", "libx264",
        "-preset", "veryfast" if mobile else "slow",
        "-crf", "20" if mobile else "17",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-shortest", "-movflags", "+faststart",
    ]
    if mobile:
        enc_cmd += ["-threads", "2"]
    enc_cmd.append(out_mp4)
    print(f"[post_compositor] Encoding MP4 -> {out_mp4}")
    subprocess.run(enc_cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    print(f"[post_compositor] DONE: {out_mp4}")
