# -*- coding: utf-8 -*-
"""mobile_config.py: Mobile-Responsive Architecture & Low-RAM Android Engine for 3D Studio.

Provides unified screen geometry (9:16 / 16:9 / 1:1 / 4:5), safe-zone bounding checks
(TikTok/Reels/Shorts UI), Termux & Chrome discovery helpers, portable font discovery,
and Anti-LMK worker/thread clamps for Android devices.
"""
import os
import shutil
from typing import Tuple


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
    """Returns (width, height) scaled cleanly for preset (draft/turbo=540p, fast=720p, 1080p=1080p)."""
    asp = get_aspect_ratio(aspect)
    p = (preset or "fast").lower()
    if p in ("draft", "turbo", "preview"):
        short = 540
    elif p in ("1080p", "full", "hd1080", "master"):
        short = 1080
    else:
        short = 720
    if asp == "16:9":
        return round(short * 16 / 9), short
    if asp == "1:1":
        return short, short
    if asp == "4:5":
        return short, round(short * 5 / 4)
    return short, round(short * 16 / 9)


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
