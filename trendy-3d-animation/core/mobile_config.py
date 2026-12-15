# -*- coding: utf-8 -*-
"""mobile_config.py: Mobile-Responsive & Battery/Thermal Eco-Friendly Engine for Trendy 3D Animation.

Provides unified screen geometry (9:16 / 16:9 / 1:1 / 4:5), safe-zone bounding checks
(TikTok/Reels/Shorts UI), live Android RAM/battery eco detection, hardware H.264 encoder
probing (`h264_mediacodec` / `h264_videotoolbox` / `h264_nvenc` -> `libx264`),
Termux & Chrome discovery helpers, portable font discovery, and Anti-LMK worker/thread clamps.
"""
import json
import os
import platform
import shutil
import subprocess
from typing import List, Optional, Tuple


_HW_ENCODER_CACHE: Optional[str] = None


def _even(n: float) -> int:
    v = max(2, int(round(n)))
    return v if v % 2 == 0 else v + 1


def is_mobile() -> bool:
    """Detects whether running on Android / Termux / AntiGem mobile."""
    return (
        os.environ.get("IS_MOBILE") in ("1", "true", "True")
        or os.environ.get("ANDROID_ROOT") is not None
        or os.environ.get("ANDROID_DATA") is not None
        or os.path.exists("/data/data/com.termux")
        or os.environ.get("TERMUX_VERSION") is not None
        or os.environ.get("ANTIGEM_MOBILE") is not None
    )


def get_available_ram_mb() -> int:
    """Returns available/total system RAM in MB (zero external deps, Android/Linux/macOS/Windows)."""
    try:
        if os.path.exists("/proc/meminfo"):
            info = {}
            with open("/proc/meminfo", encoding="utf-8", errors="ignore") as f:
                for line in f:
                    parts = line.split()
                    if len(parts) >= 2 and parts[0].endswith(":"):
                        info[parts[0][:-1]] = int(parts[1]) // 1024
            if "MemAvailable" in info:
                return max(256, info["MemAvailable"])
            if "MemTotal" in info:
                return max(256, info["MemTotal"])
    except Exception:
        pass
    if platform.system() == "Darwin":
        try:
            out = subprocess.check_output(["sysctl", "-n", "hw.memsize"], stderr=subprocess.DEVNULL, text=True).strip()
            return max(512, int(out) // (1024 * 1024))
        except Exception:
            pass
    return 4096


def get_battery_percent() -> Optional[int]:
    """Read-only battery percentage check on Android/Linux/macOS (returns None if unavailable/desktop)."""
    for p in (
        "/sys/class/power_supply/battery/capacity",
        "/sys/class/power_supply/BAT0/capacity",
        "/sys/class/power_supply/BAT1/capacity",
    ):
        try:
            if os.path.exists(p):
                return max(0, min(100, int(open(p, encoding="utf-8").read().strip())))
        except Exception:
            pass
    if shutil.which("termux-battery-status"):
        try:
            out = subprocess.check_output(["termux-battery-status"], stderr=subprocess.DEVNULL, text=True, timeout=1.5)
            pct = json.loads(out).get("percentage")
            if pct is not None:
                return max(0, min(100, int(pct)))
        except Exception:
            pass
    return None


def get_eco_profile(requested: Optional[str] = None) -> str:
    """Resolves thermal/battery/RAM eco profile: 'eco', 'balanced', or 'performance'."""
    if requested and requested.lower() in ("eco", "balanced", "performance"):
        return requested.lower()
    if os.environ.get("TRENDY3D_ECO") in ("1", "true", "True"):
        return "eco"
    ram = get_available_ram_mb()
    bat = get_battery_percent()
    if is_mobile():
        if ram <= 4500 or (bat is not None and bat <= 25):
            return "eco"
        return "balanced"
    if ram <= 2500 or (bat is not None and bat <= 15):
        return "eco"
    return "performance"


def apply_eco_nice(increment: int = 10) -> bool:
    """Lowers CPU scheduling priority gently so Android phones stay responsive and cool."""
    if not hasattr(os, "nice"):
        return False
    try:
        os.nice(increment)
        return True
    except Exception:
        return False


def probe_hw_encoder(force_refresh: bool = False) -> str:
    """Live 1-frame FFmpeg hardware H.264 probe (MediaCodec on Android, VideoToolbox on macOS, NVENC, or libx264)."""
    global _HW_ENCODER_CACHE
    if _HW_ENCODER_CACHE is not None and not force_refresh:
        return _HW_ENCODER_CACHE
    if os.environ.get("TRENDY3D_ENCODER") == "libx264" or not shutil.which("ffmpeg"):
        _HW_ENCODER_CACHE = "libx264"
        return _HW_ENCODER_CACHE

    sys_name = platform.system()
    candidates: List[str] = []
    if sys_name == "Darwin":
        candidates.append("h264_videotoolbox")
    elif is_mobile():
        candidates.append("h264_mediacodec")
    elif sys_name in ("Linux", "Windows"):
        candidates.append("h264_nvenc")

    try:
        enc_list = subprocess.check_output(
            ["ffmpeg", "-hide_banner", "-encoders"], stderr=subprocess.DEVNULL, text=True, timeout=4.0
        )
    except Exception:
        _HW_ENCODER_CACHE = "libx264"
        return _HW_ENCODER_CACHE

    for enc in candidates:
        if enc not in enc_list:
            continue
        try:
            r = subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-y",
                    "-f", "lavfi", "-i", "color=c=black:s=256x256:d=0.05",
                    "-frames:v", "1", "-c:v", enc, "-pix_fmt", "yuv420p", "-f", "null", "-",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=4.0,
            )
            if r.returncode == 0:
                _HW_ENCODER_CACHE = enc
                return _HW_ENCODER_CACHE
        except Exception:
            continue

    _HW_ENCODER_CACHE = "libx264"
    return _HW_ENCODER_CACHE


def get_video_encoder_args(width: int = 720, height: int = 1280, eco: bool = False) -> List[str]:
    """Returns battery- & thermal-friendly FFmpeg H.264 encoder flags."""
    enc = probe_hw_encoder()
    long_side = max(width, height)
    if enc == "h264_videotoolbox":
        br = "3200k" if eco else ("9000k" if long_side >= 1800 else ("6500k" if long_side >= 1200 else "4500k"))
        return ["-c:v", "h264_videotoolbox", "-b:v", br, "-pix_fmt", "yuv420p"]
    if enc == "h264_mediacodec":
        br = "2400k" if eco else ("4500k" if long_side >= 1200 else "3200k")
        return ["-c:v", "h264_mediacodec", "-b:v", br, "-pix_fmt", "yuv420p"]
    if enc == "h264_nvenc":
        br = "3200k" if eco else "6000k"
        return ["-c:v", "h264_nvenc", "-preset", "p2" if eco else "p4", "-b:v", br, "-pix_fmt", "yuv420p"]
    if eco:
        return ["-threads", "1", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23", "-tune", "fastdecode", "-pix_fmt", "yuv420p"]
    return ["-threads", get_ffmpeg_threads(), "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p"]


def dir_size_mb(path: str) -> float:
    """Computes total directory size in MB (safe on missing/symlink files)."""
    total = 0
    if not os.path.exists(path):
        return 0.0
    if os.path.isfile(path):
        return os.path.getsize(path) / (1024 * 1024)
    for r, _, files in os.walk(path):
        for fn in files:
            fp = os.path.join(r, fn)
            try:
                if not os.path.islink(fp):
                    total += os.path.getsize(fp)
            except OSError:
                pass
    return total / (1024 * 1024)


def get_aspect_ratio(explicit: str = None) -> str:
    """Resolves aspect ratio: explicit > env > 9:16 on mobile > 9:16 default for 3D shorts."""
    if explicit:
        return explicit
    if os.environ.get("STUDIO3D_ASPECT"):
        return os.environ["STUDIO3D_ASPECT"]
    if os.environ.get("VOX_ASPECT"):
        return os.environ["VOX_ASPECT"]
    if is_mobile() or os.environ.get("VOX_VERTICAL") == "1":
        return "9:16"
    return "9:16"


def get_dimensions(aspect: str = None, preset: str = "fast") -> Tuple[int, int]:
    """Returns even (width, height) scaled cleanly for preset (eco=480p, draft/turbo=540p, fast=720p, 1080p=1080p)."""
    asp = get_aspect_ratio(aspect)
    p = (preset or "fast").lower()
    if p in ("eco", "battery", "lowram"):
        short = 480
    elif p in ("draft", "turbo", "preview"):
        short = 540
    elif p in ("1080p", "full", "hd1080", "master"):
        short = 1080
    else:
        short = 720
    if asp == "16:9":
        return _even(short * 16 / 9), _even(short)
    if asp == "1:1":
        return _even(short), _even(short)
    if asp == "4:5":
        return _even(short), _even(short * 5 / 4)
    return _even(short), _even(short * 16 / 9)


class MobileSafeZone:
    """Ensures 3D overlay captions, signs, and stamps clear Shorts/Reels UI rails."""

    def __init__(self, width: int = 720, height: int = 1280, aspect: str = "9:16"):
        self.w = width
        self.h = height
        self.aspect = aspect
        self.is_vertical = height > width
        scale = min(width, height) / 1080.0
        if self.is_vertical:
            self.top = int(160 * scale)
            self.bottom = int(300 * scale)
            self.right = int(130 * scale)
            self.left = int(40 * scale)
        else:
            self.top = int(60 * scale)
            self.bottom = int(100 * scale)
            self.right = int(60 * scale)
            self.left = int(60 * scale)
        self.safe_w = self.w - self.left - self.right
        self.safe_h = self.h - self.top - self.bottom
        self.center_x = self.left + self.safe_w // 2
        self.center_y = self.top + self.safe_h // 2

    def clamp_x(self, x: float, half_w: float = 0.0) -> float:
        return max(self.left + half_w, min((self.w - self.right) - half_w, x))

    def clamp_y(self, y: float, half_h: float = 0.0) -> float:
        return max(self.top + half_h, min((self.h - self.bottom) - half_h, y))


def get_safe_workers(requested: int = None) -> int:
    """Clamps parallel WebGL/renderer workers on mobile to prevent Android LMK OOM kills."""
    if requested is not None and requested > 0:
        return min(requested, 1 if is_mobile() else 4)
    cpus = os.cpu_count() or 2
    if is_mobile():
        return 1
    return 1 if cpus <= 2 else min(3, max(1, cpus // 2))


def get_ffmpeg_threads() -> str:
    """Optimal FFmpeg encode thread count for Android vs Desktop."""
    cpus = os.cpu_count() or 2
    if is_mobile():
        return "2" if cpus >= 4 else "1"
    return "2" if cpus <= 4 else "4"


def resolve_font_path(font_name: str = "bold") -> str:
    """Searches studio fonts/, Android /system/fonts/, Termux, Linux, and macOS font dirs."""
    candidates = []
    root = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
    for d in (os.path.join(root, "fonts"), os.path.join(root, "engine", "fonts")):
        if os.path.isdir(d):
            for r, _, files in os.walk(d):
                for f in files:
                    if f.lower().endswith((".ttf", ".otf")):
                        candidates.append(os.path.join(r, f))
    sys_fonts = [
        "/system/fonts/Roboto-Bold.ttf",
        "/system/fonts/NotoSans-Bold.ttf",
        "/system/fonts/NotoSansDevanagari-Bold.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/Library/Fonts/Arial Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
    ]
    candidates.extend(p for p in sys_fonts if os.path.exists(p))
    termux_fonts = os.path.join(os.environ.get("PREFIX", "/data/data/com.termux/files/usr"), "share/fonts")
    if os.path.isdir(termux_fonts):
        for r, _, files in os.walk(termux_fonts):
            for f in files:
                if f.lower().endswith((".ttf", ".otf")):
                    candidates.append(os.path.join(r, f))
    target = font_name.lower()
    for c in candidates:
        if target in os.path.basename(c).lower():
            return c
    return candidates[0] if candidates else ""


def find_chrome() -> str:
    """Finds Chromium/Chrome binary across Termux Android, macOS, Linux, and Windows."""
    env = os.environ.get("CHROME_PATH") or os.environ.get("CHROME")
    if env and os.path.exists(env):
        return env
    for n in ("chromium-browser", "chromium", "google-chrome", "google-chrome-stable", "chrome", "headless_shell"):
        p = shutil.which(n)
        if p:
            return p
    known = [
        "/data/user/0/com.termux/files/usr/bin/chromium-browser",
        "/data/data/com.termux/files/usr/bin/chromium-browser",
        "/data/user/0/com.termux/files/usr/bin/chromium",
        "/data/data/com.termux/files/usr/bin/chromium",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser",
        "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
        "/usr/bin/google-chrome",
        "C:/Program Files/Google/Chrome/Application/chrome.exe",
        "C:/Program Files (x86)/Google/Chrome/Application/chrome.exe",
        os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"),
        "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
        "C:/Program Files/Microsoft/Edge/Application/msedge.exe",
    ]
    for p in known:
        if os.path.exists(p):
            return p
    return ""
