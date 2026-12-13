#!/usr/bin/env python3
"""
Instagram Cover Optimizer & Reel Keyframe Extractor (v1.0.0)
Utility helper for:
1. Optimizing an existing AI cover image (e.g. from DeepX Google Flow) to exact Instagram
   dimensions (1080x1920 Reel Cover, 1080x1350 4:5 Feed/Carousel, 1080x1440 3:4, 1080x1080 1:1)
   and clean <2MB JPEG without distorting the center Profile Grid Safe Zone.
2. Extracting a crisp keyframe from a local Reel MP4 if the user wants a video-frame cover.
Note: For AI-designed covers, always generate artwork first with DeepX Google Flow (deepx_ig_generate_cover).
"""
import argparse
import json
import os
import subprocess
import sys

TARGETS = {
    "9:16": (1080, 1920),
    "4:5": (1080, 1350),
    "3:4": (1080, 1440),
    "1:1": (1080, 1080)
}


def extract_frame(video_path: str, at_sec: float, out_png: str):
    subprocess.check_call(
        [
            "ffmpeg", "-y", "-ss", str(max(0.0, at_sec)),
            "-i", video_path, "-frames:v", "1", "-q:v", "2", out_png
        ],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL
    )


def fit_cover(src_img: str, aspect: str, out_jpg: str, max_kb: int = 1850):
    from PIL import Image, ImageOps
    tw, th = TARGETS.get(aspect, (1080, 1920))
    with Image.open(src_img) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        # Center-weighted cover fit (keeps 4:5 / 1:1 Profile Grid Safe Zone intact!)
        fitted = ImageOps.fit(im, (tw, th), method=Image.Resampling.LANCZOS, centering=(0.5, 0.45))
        os.makedirs(os.path.dirname(os.path.abspath(out_jpg)), exist_ok=True)
        for q in (94, 90, 86, 82, 76):
            fitted.save(out_jpg, "JPEG", quality=q, optimize=True, progressive=True)
            if os.path.getsize(out_jpg) <= max_kb * 1024:
                break
    return {
        "ok": True,
        "path": os.path.abspath(out_jpg),
        "aspect": aspect,
        "resolution": f"{tw}x{th}",
        "size_kb": round(os.path.getsize(out_jpg) / 1024, 1)
    }


def main():
    p = argparse.ArgumentParser(description="Optimize Instagram cover or extract Reel keyframe.")
    p.add_argument("--image", help="Input cover image path to fit/optimize")
    p.add_argument("--video", help="Input Reel video path to extract a keyframe from")
    p.add_argument("--at", type=float, default=1.0, help="Seconds offset for keyframe extraction")
    p.add_argument("--aspect", choices=list(TARGETS.keys()), default="9:16")
    p.add_argument("--out", required=True, help="Output JPEG path")
    args = p.parse_args()

    src = args.image
    tmp = None
    if not src and args.video:
        tmp = args.out + ".frame.png"
        extract_frame(os.path.expanduser(args.video), args.at, tmp)
        src = tmp
    if not src:
        print(json.dumps({"ok": False, "error": "Provide --image or --video"}))
        sys.exit(1)

    res = fit_cover(os.path.expanduser(src), args.aspect, os.path.expanduser(args.out))
    if tmp and os.path.exists(tmp):
        os.remove(tmp)
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
