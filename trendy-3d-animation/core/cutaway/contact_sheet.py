"""Contact Sheet Visual Director (Zero NumPy, Pure Python + PIL + FFmpeg).

Ported from digitalsamba/agent-video-toolkit `contact_sheet.py`.
Samples either evenly spaced frames (`--count N`) or color-aware scene-cut
settled frames, and tiles them with crisp timestamp labels into one PNG so the
agent and user can critique the entire film at a glance.
"""

from __future__ import annotations
import math
import os
import subprocess
import tempfile
from typing import List, Optional

from PIL import Image, ImageDraw, ImageFont


def ffprobe_duration(video_path: str) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video_path)],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return float(out)


def detect_color_cuts(video_path: str, threshold: float = 0.14, fps: int = 6) -> List[float]:
    w, h = 32, 48
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(video_path), "-an", "-vf", f"fps={fps},scale={w}:{h}",
         "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
        capture_output=True, check=True,
    ).stdout
    fsize = w * h * 3
    n = len(raw) // fsize
    frames = [raw[i * fsize:(i + 1) * fsize] for i in range(n)]
    cuts: List[float] = []
    for i in range(1, n):
        a, b = frames[i - 1], frames[i]
        diff = sum(abs(x - y) for x, y in zip(a, b)) / (fsize * 255.0)
        if diff > threshold:
            cuts.append(round(i / fps, 3))
    return cuts


def build_contact_sheet(
    video_path: str,
    out_png: str,
    count: int = 10,
    cols: int = 5,
    tile_w: int = 360,
    times: Optional[List[float]] = None,
) -> str:
    dur = ffprobe_duration(video_path)
    margin = min(0.35, dur * 0.05)

    if times is None:
        if count <= 0:
            cuts = detect_color_cuts(video_path)
            bounds = [0.0] + [c for c in cuts if c > 0.8] + [dur]
            times = [round(min(dur - margin, (a + b) * 0.5), 2) for a, b in zip(bounds, bounds[1:]) if b - a >= 0.8]
            if len(times) < 4:
                count = 8
        if count > 0:
            usable = max(0.2, dur - margin)
            times = [round(usable * i / max(1, count - 1), 2) for i in range(count)]

    thumbs = []
    with tempfile.TemporaryDirectory(prefix="cutaway_sheet_") as td:
        for idx, t in enumerate(times):
            fp = os.path.join(td, f"f_{idx:03d}.png")
            subprocess.run(
                ["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.3f}", "-i", str(video_path),
                 "-frames:v", "1", "-vf", f"scale={tile_w}:-2", fp],
                check=True,
            )
            if os.path.exists(fp):
                thumbs.append((t, Image.open(fp).convert("RGB")))

    if not thumbs:
        raise RuntimeError(f"Could not extract frames from {video_path}")

    tw, th = thumbs[0][1].size
    cols = max(1, min(cols, len(thumbs)))
    rows = math.ceil(len(thumbs) / cols)
    pad = 12
    hdr = 34
    sheet = Image.new("RGB", (pad + cols * (tw + pad), pad + rows * (th + hdr + pad)), (18, 20, 25))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Verdana Bold.ttf", 18)
    except Exception:
        font = ImageFont.load_default()

    for idx, (t, im) in enumerate(thumbs):
        r, c = divmod(idx, cols)
        x = pad + c * (tw + pad)
        y = pad + r * (th + hdr + pad)
        draw.text((x + 6, y + 6), f"#{idx + 1}  {t:.2f}s", font=font, fill=(238, 242, 248))
        sheet.paste(im, (x, y + hdr))

    os.makedirs(os.path.dirname(os.path.abspath(out_png)), exist_ok=True)
    sheet.save(out_png, optimize=True)
    return out_png
