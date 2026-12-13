#!/usr/bin/env python3
"""
Instagram Media & Profile-Grid Spec Inspector (v1.0.0)
Checks resolution, aspect ratio, duration, codecs, file size (<8MB cover target),
and flags third-party watermarks or IG crop mismatches.
"""
import argparse
import json
import os
import re
import subprocess
import sys


def probe_ffprobe(path: str) -> dict:
    try:
        out = subprocess.check_output(
            [
                "ffprobe", "-v", "error", "-print_format", "json",
                "-show_format", "-show_streams", path
            ],
            stderr=subprocess.DEVNULL,
            timeout=15
        )
        return json.loads(out.decode("utf-8", errors="replace"))
    except Exception:
        return {}


def probe_pil(path: str) -> dict:
    try:
        from PIL import Image
        with Image.open(path) as im:
            return {"width": im.width, "height": im.height, "format": im.format}
    except Exception:
        return {}


def classify_aspect(w: int, h: int) -> str:
    if not w or not h:
        return "unknown"
    r = w / h
    if abs(r - 9 / 16) < 0.08:
        return "9:16"
    if abs(r - 4 / 5) < 0.07:
        return "4:5"
    if abs(r - 3 / 4) < 0.07:
        return "3:4"
    if abs(r - 1.0) < 0.06:
        return "1:1"
    if abs(r - 16 / 9) < 0.10:
        return "16:9"
    if abs(r - 1.91) < 0.12:
        return "1.91:1"
    return f"{r:.2f}:1"


def inspect_file(path: str) -> dict:
    abs_path = os.path.abspath(os.path.expanduser(path))
    if not os.path.isfile(abs_path):
        return {"ok": False, "path": abs_path, "error": "file_not_found"}

    size = os.path.getsize(abs_path)
    ext = os.path.splitext(abs_path)[1].lower().lstrip(".")
    is_video = ext in {"mp4", "mov", "m4v", "webm", "mkv"}
    width = height = duration = vcodec = acodec = None
    has_audio = None
    warnings = []

    if is_video:
        info = probe_ffprobe(abs_path)
        streams = info.get("streams") or []
        v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
        a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
        if v_stream:
            width = int(v_stream.get("width") or 0) or None
            height = int(v_stream.get("height") or 0) or None
            vcodec = v_stream.get("codec_name")
            # Respect phone rotation side_data/tags
            rot = 0
            tags = v_stream.get("tags") or {}
            if "rotate" in tags:
                try:
                    rot = abs(int(tags["rotate"])) % 360
                except Exception:
                    rot = 0
            for sd in v_stream.get("side_data_list") or []:
                if "rotation" in sd:
                    try:
                        rot = abs(int(sd["rotation"])) % 360
                    except Exception:
                        pass
            if rot in (90, 270) and width and height:
                width, height = height, width
        has_audio = a_stream is not None
        acodec = a_stream.get("codec_name") if a_stream else None
        fmt = info.get("format") or {}
        if fmt.get("duration"):
            try:
                duration = round(float(fmt["duration"]), 2)
            except Exception:
                pass
    else:
        im = probe_pil(abs_path)
        width = im.get("width")
        height = im.get("height")
        vcodec = im.get("format")

    aspect = classify_aspect(width or 0, height or 0)
    name = os.path.basename(abs_path)

    if is_video:
        if duration is not None and duration < 3:
            warnings.append("Video under 3s: Instagram Reels require >= 3 seconds.")
        if duration is not None and duration > 180:
            warnings.append(f"Video is {duration}s (>180s): consider trimming to 15-90s for best Reels watch-time.")
        if has_audio is False:
            warnings.append("No audio stream detected; Reels perform significantly better with clean audio.")
        if vcodec and vcodec not in ("h264", "hevc"):
            warnings.append(f"Video codec '{vcodec}': H.264 MP4 + AAC audio gives cleanest Instagram quality.")
    else:
        if size > 8 * 1024 * 1024:
            warnings.append(f"Image is {size / 1048576:.1f} MB (>8 MB Instagram Graph API limit).")
        if width and height:
            r = width / height
            if r < 0.72 or r > 1.95:
                warnings.append(f"Aspect {aspect} is outside Instagram Feed 4:5..1.91:1 (best suited for Story or Reel Cover).")

    if re.search(r"(?:^|[^a-z0-9])(tiktok|snaptik|ssstik|savetik|musically|capcut_wm|reelsave)(?:$|[^a-z0-9])", name, re.I):
        warnings.append("Possible third-party watermark source in filename: Instagram demotes watermarked clips.")

    return {
        "ok": True,
        "path": abs_path,
        "filename": name,
        "type": "video" if is_video else "image",
        "size_mb": round(size / 1048576, 2),
        "width": width,
        "height": height,
        "aspect_ratio": aspect,
        "duration_seconds": duration,
        "codec": vcodec,
        "audio_codec": acodec,
        "has_audio": has_audio,
        "recommended_ig_format": "reel" if is_video else ("story_or_reel_cover" if aspect == "9:16" else "photo"),
        "warnings": warnings
    }


def main():
    p = argparse.ArgumentParser(description="Inspect media files for Instagram specs.")
    p.add_argument("files", nargs="+", help="Local image or video file paths")
    args = p.parse_args()
    results = [inspect_file(f) for f in args.files]
    print(json.dumps({"count": len(results), "items": results}, indent=2))


if __name__ == "__main__":
    main()
