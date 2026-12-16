#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""mobile_run.py -- 1-Command Autonomous Mobile Termux 3D Pipeline.

Runs 3D voice synthesis/alignment, scene check, -14 LUFS ducking mix, and
Anti-LMK low-RAM piped 3D render (WebGL Chrome OR automatic pure-Python
Software 3D fallback) with safe mobile zones enforced.
"""
import argparse
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.realpath(__file__))
PY = sys.executable
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from core.mobile_config import find_chrome, is_mobile


def main():
    ap = argparse.ArgumentParser(description="Deepesh Mobile 3D Studio -- 1-Command Phone Runner")
    ap.add_argument("--project", "-p", default=".")
    ap.add_argument("--style", default="blocky_story")
    ap.add_argument("--aspect", default="9:16")
    ap.add_argument("--provider", default="auto", choices=["auto", "edge", "cartesia"])
    ap.add_argument("--lang", default="en")
    ap.add_argument("--voice", default=None)
    ap.add_argument("--music", default=None)
    ap.add_argument("--renderer", default="auto", choices=["auto", "chrome", "software"])
    ap.add_argument("--fast", action="store_true", help="720p mobile HD (default)")
    ap.add_argument("--turbo", action="store_true", help="540p WebGL fast render")
    ap.add_argument("--draft", action="store_true", help="540p ultra-fast low-RAM draft")
    ap.add_argument("--1080p", dest="hd1080", action="store_true", help="1080p full HD render")
    a = ap.parse_args()

    os.environ["IS_MOBILE"] = "1"
    os.environ["STUDIO3D_ASPECT"] = a.aspect
    proj = os.path.abspath(os.path.expanduser(a.project))
    preset = "--1080p" if a.hd1080 else ("--turbo" if a.turbo else ("--draft" if a.draft else "--fast"))

    print("=" * 64)
    print(f"  MOBILE 3D STUDIO  |  Device: {'Android/Termux' if is_mobile() else 'Mobile Emulation'}")
    print(f"  Aspect: {a.aspect}  |  Chrome: {find_chrome() or 'software 3D fallback'}")
    print("=" * 64)

    cmd = [
        PY, os.path.join(ROOT, "studio.py"), "autopilot",
        "--project", proj, "--style", a.style, "--aspect", a.aspect,
        "--provider", a.provider, "--lang", a.lang, "--renderer", a.renderer,
        "--mode", "pipe", preset,
    ]
    if a.voice:
        cmd += ["--voice", a.voice]
    if a.music:
        cmd += ["--music", a.music]
    subprocess.run(cmd, check=True)


if __name__ == "__main__":
    main()
