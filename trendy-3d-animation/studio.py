#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""studio.py -- 3D Video Editing Studio: Master CLI for Desktop & Android Termux.

Run from anywhere with `--project <dir>` or directly inside a project folder:
  python3 studio.py new ~/videos/my_3d_short [--style toon_short_3d] [--aspect 9:16]
  python3 studio.py doctor
  python3 studio.py trends [--sources reddit,youtube] [--limit 5]
  python3 studio.py plan [--style blocky_story] [--aspect 9:16] [--lines LINES.tsv]
  python3 studio.py lint
  python3 studio.py voice [--provider auto|edge|cartesia] [--lang en] [--voice max]
  python3 studio.py align [--audio audio/vo.mp3] [--srt subs.srt]
  python3 studio.py sync [--project <dir>] [--fix] [--lock-cues] [--strict]
  python3 studio.py check [--renderer auto|chrome|software]
  python3 studio.py preview [--every 0.6] [--cols 6]
  python3 studio.py mix [--music viral|tech|suspense|documentary|action] [--eco]
  python3 studio.py render [--eco|--draft|--turbo|--fast|--1080p] [--renderer auto|chrome|software] [--mode pipe|shots]
  python3 studio.py clean [--project <dir>] [--force]
  python3 studio.py critique [--project <dir>] [--fix] [--strict]
  python3 studio.py route <backends|export|convert-prompt> [...]
  python3 studio.py watch <video_or_url> [--out ref_study] [--threshold 0.28] [--max-dur 60]
  python3 studio.py cutaway <validate|preview|render|doctor|self-test> [args...]
  python3 studio.py qc <video.mp4> [--fix] [--max-still 3.2]
  python3 studio.py sheet <video.mp4> -o <sheet.png> [--count 10 --cols 5]
  python3 studio.py sync-check --video <mp4> --sfx <wav> --at <sec> [--kind peak|impact|onset]
  python3 studio.py pace <audio> --text-file <script.txt> [--clamp --max-wpm 155]
  python3 studio.py copy-lint <file_or_json> [--brand <brand.json>]
  python3 studio.py repurpose <film.json> --video <mp4> --out <dir> [--aspects 16:9,1:1]
  python3 studio.py autopilot [--style S] [--engine code_3d|ai_image|ai_video_flow|hybrid_3d] [--aspect 9:16] [--provider edge|cartesia] [--eco|--draft|--turbo|--fast|--1080p] [--clean]
  python3 studio.py styles [--doc|--lint]
  python3 studio.py recipes <style> [recipe]
  python3 studio.py selftest [--quick]
"""
import argparse
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.realpath(__file__))
CORE = os.path.join(ROOT, "core")
PY = sys.executable
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def resolve_project(raw=None):
    return os.path.abspath(os.path.expanduser(raw or os.getcwd()))


def ensure_node_and_chrome():
    return bool(shutil.which("node")) and bool(__import__("core.mobile_config", fromlist=["find_chrome"]).find_chrome())


def cmd_doctor():
    import platform
    from core import mobile_config
    ram_mb = mobile_config.get_available_ram_mb()
    bat = mobile_config.get_battery_percent()
    eco_prof = mobile_config.get_eco_profile()
    hw_enc = mobile_config.probe_hw_encoder()
    plugin_mb = mobile_config.dir_size_mb(ROOT)
    print("=" * 74)
    print("  TRENDY 3D ANIMATION v1.4.0 — MOBILE ECO, CUTAWAY 3D & ZERO-NUMPY QC DOCTOR")
    print("=" * 74)
    print(f"  OS / Arch       : {platform.system()} {platform.release()} ({platform.machine()})")
    print(f"  Android / Mobile: {mobile_config.is_mobile()} (workers={mobile_config.get_safe_workers()}, ffmpeg_threads={mobile_config.get_ffmpeg_threads()})")
    bat_s = f"{bat}%" if bat is not None else "n/a (desktop/AC)"
    print(f"  RAM / Battery   : {ram_mb} MB available | Battery: {bat_s}")
    print(f"  Eco Profile     : {eco_prof.upper()} (use --eco for <55 MB RAM, 480p 24fps, cool SoC)")
    print(f"  Video Encoder   : {hw_enc} (auto-probed live)")
    print(f"  Plugin Storage  : {plugin_mb:.1f} MB total (compressed audio loops + zero bloat)")
    print(f"  Python          : {sys.version.split()[0]} (zero numpy/scipy required)")
    ff = shutil.which("ffmpeg")
    print(f"  FFmpeg          : {ff or 'MISSING (install via `pkg install ffmpeg` on Termux or brew/winget)'}")
    try:
        import PIL
        pil_ok = f"installed ({getattr(PIL, '__version__', 'ok')})"
    except Exception:
        pil_ok = "not installed (install via `pkg install python-pillow` or `pip install pillow`)"
    print(f"  Pillow (PIL)    : {pil_ok}")
    chrome = mobile_config.find_chrome()
    node = shutil.which("node")
    if chrome and node:
        print(f"  3D Renderer     : Tier 1 GPU/WebGL2 Three.js + WorldInkPass (Chrome={chrome})")
    else:
        print(f"  3D Renderer     : Tier 2 Phone-First Pure-Python 2.5D/3D Cinema Engine (<55 MB RAM, ZERO Chrome!)")
    # Voice tier detection
    tts_tiers = []
    if os.environ.get("CARTESIA_API_KEY"):
        tts_tiers.append("Cartesia Sonic")
    try:
        import edge_tts  # noqa: F401
        tts_tiers.append("Edge-TTS (free neural)")
    except Exception:
        if shutil.which("edge-tts"):
            tts_tiers.append("edge-tts CLI")
    for b in ("espeak-ng", "espeak", "say"):
        if shutil.which(b):
            tts_tiers.append(f"offline:{b}")
    tts_tiers.append("offline:beat-timed-silent (always available)")
    print(f"  Voiceover Tiers : {', '.join(tts_tiers)}")
    print(f"  Font            : {mobile_config.resolve_font_path('InterDisplay') or 'built-in default'}")
    print("  Box Style 3D    : REMOVED (17 pure volumetric 3D/2.5D styles active, incl. cutaway_3d)")
    print("  Voice-Asset Sync: Sample-Locked Per-Shot TTS + Monotonic DP + `cue:` Word Lock + 15-Gate QA")
    print("=" * 74)


def cmd_clean(args):
    """Frees phone storage by removing build/ scratch files after final out/*.mp4 exists."""
    from core import mobile_config
    ap = argparse.ArgumentParser(prog="studio.py clean")
    ap.add_argument("--project", "-p", default=None)
    ap.add_argument("--force", action="store_true", help="Clean build/ even if out/*.mp4 is not yet rendered")
    a, rem = ap.parse_known_args(args)
    proj = resolve_project(a.project or (rem[0] if rem and not rem[0].startswith("-") else None))
    bdir = os.path.join(proj, "build")
    odir = os.path.join(proj, "out")
    has_mp4 = os.path.isdir(odir) and any(f.lower().endswith(".mp4") for f in os.listdir(odir))
    if not os.path.isdir(bdir):
        print(f"✓ Nothing to clean in {proj} (0.0 MB)")
        return
    if not has_mp4 and not a.force:
        print("ℹ No rendered out/*.mp4 found yet — pass --force to wipe build/ anyway.")
        return
    freed = mobile_config.dir_size_mb(bdir)
    # Keep build/preview/sheet.jpg tiny visual reference if it exists; wipe heavy WAV/shot caches
    for entry in os.listdir(bdir):
        ep = os.path.join(bdir, entry)
        if entry == "preview" and not a.force:
            continue
        if os.path.isdir(ep):
            shutil.rmtree(ep, ignore_errors=True)
        else:
            try:
                os.remove(ep)
            except OSError:
                pass
    remaining = mobile_config.dir_size_mb(bdir)
    print(f"✓ Cleaned scratch files in {proj}: freed {max(0.0, freed - remaining):.2f} MB (kept out/*.mp4)")


def cmd_new(args):
    ap = argparse.ArgumentParser(prog="studio.py new")
    ap.add_argument("path")
    ap.add_argument("--style", default="toon_short_3d")
    ap.add_argument("--aspect", default="9:16")
    a = ap.parse_args(args)
    p = resolve_project(a.path)
    os.makedirs(os.path.join(p, "audio"), exist_ok=True)
    os.makedirs(os.path.join(p, "sfx"), exist_ok=True)
    os.makedirs(os.path.join(p, "build"), exist_ok=True)
    os.makedirs(os.path.join(p, "out"), exist_ok=True)
    tpl = os.path.join(ROOT, "templates", "starter_3d")
    if os.path.isdir(tpl):
        for fn in os.listdir(tpl):
            dst = os.path.join(p, fn)
            if not os.path.exists(dst):
                shutil.copy2(os.path.join(tpl, fn), dst)
    print(f"✓ 3D project ready: {p}\n  edit story.json or LINES.tsv, then run `python3 {os.path.join(ROOT, 'studio.py')} autopilot --project {p}`")


def cmd_styles(args):
    import styles as s3d
    if "--lint" in args:
        probs = s3d.lint_official()
        for st, m in probs:
            print(f"✗ {st}: {m}")
        if probs:
            sys.exit(len(probs))
        print(f"✓ {len(s3d.OFFICIAL)} official 3D styles pass the spec lint: {', '.join(s3d.OFFICIAL)}")
        return
    if "--doc" in args:
        _write_styles_doc()
        return
    print("Official 3D Styles:\n")
    for name, aliases in s3d.list_styles():
        spec = s3d.SPECS[name]
        al = f" (aliases: {', '.join(aliases)})" if aliases else ""
        print(f"  * {name:<16} {spec['LABEL']}{al}")


def _write_styles_doc():
    import styles as s3d
    path = os.path.join(ROOT, "STYLES.md")
    L = [
        f"# 3D Video Editing Studio v2.0: The {len(s3d.OFFICIAL)} Official 3D Styles",
        "",
        "> GENERATED by `python3 studio.py styles --doc` from `styles/<name>.py`. Run `python3 studio.py styles --lint` to validate.",
        "",
        "| # | Style | Use in `story.json` / CLI | Aliases |",
        "|---|---|---|---|",
    ]
    for i, name in enumerate(s3d.OFFICIAL, 1):
        aliases = dict(s3d.list_styles()).get(name, [])
        L.append(f"| {i} | **{s3d.SPECS[name]['LABEL']}** | `\"studio_style\": \"{name}\"` | {', '.join(f'`{a}`' for a in aliases)} |")
    for name in s3d.OFFICIAL:
        spec, st = s3d.SPECS[name], s3d.STYLES[name]
        L += ["", "---", "", f"## {spec['LABEL']} (`{name}`)", "", "```text", s3d.DESIGN.get(name, "").strip(), "```", "", "### Palette", "", "| Role | Hex | Use |", "|---|---|---|"]
        for role, v in spec["PALETTE"].items():
            if isinstance(v, dict):
                L.append(f"| {role} | `{v['hex']}` | {v.get('use', '')} |")
        if spec["PALETTE"].get("rule"):
            L += ["", f"**Colour rule:** {spec['PALETTE']['rule']}"]
        T, M = spec.get("TYPE", {}), spec.get("MOTION", {})
        L += [
            "", "### Motion & Camera", "",
            f"- Entrances: {', '.join(M.get('entrances', []))}",
            f"- Camera recipes: {', '.join(M.get('camera', []))}",
            f"- Transitions: {', '.join(M.get('transitions', []))}",
            f"- Never: {', '.join(M.get('never', []))}",
            "", "### Recipes", "", "| Recipe | Use for | Layout |", "|---|---|---|",
        ]
        for rn, r in s3d.RECIPES.get(name, {}).items():
            L.append(f"| `{rn}` | {', '.join(r.get('use_for', []))} | `{r['layout']}` |")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print(f"✓ wrote {path}")

    cards = {name: f"{name}_card.md" for name in s3d.OFFICIAL}
    detail_dir = os.path.join(ROOT, "skills", "trendy-3d-animation")
    cards_dir = os.path.join(detail_dir, "cards")
    os.makedirs(cards_dir, exist_ok=True)
    shutil.copy2(path, os.path.join(detail_dir, "STYLES.md"))
    for name, fn in cards.items():
        spec, st = s3d.SPECS[name], s3d.STYLES[name]
        pal = ", ".join(f"{r} `{v['hex']}`" for r, v in spec["PALETTE"].items() if isinstance(v, dict))
        recs = ", ".join(f"`{k}`" for k in s3d.RECIPES.get(name, {}))
        body = [
            "---",
            f"name: {spec['LABEL']}",
            f"description: 3D style card for {spec['LABEL']} ({name}).",
            "version: 1.4.0",
            "---",
            "",
            f"# {spec['LABEL']} (`{name}`)",
            "",
            f"- **Palette:** {pal}. Rule: {spec['PALETTE'].get('rule', '')}",
            f"- **3D Visual lock:** {st['prompt']['lock']}",
            f"- **Boom Camera moves:** {', '.join(spec['MOTION'].get('camera', []))}",
            f"- **Recipes:** {recs}",
            f"- **Avoid:** {', '.join(spec['MOTION'].get('never', []))}",
        ]
        with open(os.path.join(cards_dir, fn), "w", encoding="utf-8") as f:
            f.write("\n".join(body) + "\n")
    print(f"✓ regenerated {len(cards)} style cards in skills/trendy-3d-animation/cards/")


def cmd_recipes(args):
    import json
    import styles as s3d
    if not args:
        cmd_styles([])
        return
    style = s3d.canonical(args[0])
    recs = s3d.RECIPES.get(style)
    if not recs:
        sys.exit(f"unknown style {args[0]!r}")
    if len(args) > 1:
        rname = args[1]
        if rname not in recs:
            sys.exit(f"recipe {rname!r} not in {style!r}")
        print(json.dumps(recs[rname], indent=2))
        return
    print(json.dumps(recs, indent=2))


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return
    cmd, rest = sys.argv[1], sys.argv[2:]
    if cmd == "new":
        cmd_new(rest)
    elif cmd == "doctor":
        cmd_doctor()
    elif cmd == "clean":
        cmd_clean(rest)
    elif cmd == "styles":
        cmd_styles(rest)
    elif cmd == "recipes":
        cmd_recipes(rest)
    elif cmd == "trends":
        subprocess.run([PY, os.path.join(CORE, "trends.py"), *rest], check=True)
    elif cmd == "selftest":
        subprocess.run([PY, os.path.join(CORE, "selftest.py"), *rest], check=True)
    elif cmd == "route":
        subprocess.run([PY, os.path.join(CORE, "router.py"), *rest], check=True)
    elif cmd == "watch":
        subprocess.run([PY, os.path.join(CORE, "watch_ref.py"), *rest], check=True)
    elif cmd == "critique":
        ap = argparse.ArgumentParser(add_help=False)
        ap.add_argument("--project", "-p", default=None)
        a, rem = ap.parse_known_args(rest)
        proj = resolve_project(a.project or (rem[0] if rem and not rem[0].startswith("-") else None))
        rem_flags = [x for x in rem if x != proj]
        subprocess.run([PY, os.path.join(CORE, "critique.py"), proj, *rem_flags], check=True)
    elif cmd in ("plan", "lint"):
        ap = argparse.ArgumentParser(add_help=False)
        ap.add_argument("--project", "-p", default=None)
        a, rem = ap.parse_known_args(rest)
        proj = resolve_project(a.project or (rem[0] if rem and not rem[0].startswith("-") else None))
        rem_flags = [x for x in rem if x != proj]
        subprocess.run([PY, os.path.join(CORE, "planner.py"), cmd, proj, *rem_flags], check=True)
    elif cmd == "voice":
        ap = argparse.ArgumentParser(add_help=False)
        ap.add_argument("--project", "-p", default=None)
        a, rem = ap.parse_known_args(rest)
        proj = resolve_project(a.project or (rem[0] if rem and not rem[0].startswith("-") else None))
        rem_flags = [x for x in rem if x != proj]
        subprocess.run([PY, os.path.join(CORE, "voice.py"), proj, *rem_flags], check=True)
    elif cmd == "align":
        from core import align
        ap = argparse.ArgumentParser()
        ap.add_argument("--project", "-p", default=None)
        ap.add_argument("--audio", default=None)
        ap.add_argument("--alignment", default=None)
        ap.add_argument("--srt", default=None)
        a, rem = ap.parse_known_args(rest)
        proj = resolve_project(a.project or (rem[0] if rem else None))
        align.align_project(proj, audio=a.audio, alignment=a.alignment, srt=a.srt)
    elif cmd == "sync":
        ap = argparse.ArgumentParser(add_help=False)
        ap.add_argument("--project", "-p", default=None)
        a, rem = ap.parse_known_args(rest)
        proj = resolve_project(a.project or (rem[0] if rem and not rem[0].startswith("-") else None))
        rem_flags = [x for x in rem if x != proj]
        subprocess.run([PY, os.path.join(CORE, "sync_engine.py"), proj, *rem_flags], check=True)
    elif cmd == "mix":
        ap = argparse.ArgumentParser(add_help=False)
        ap.add_argument("--project", "-p", default=None)
        a, rem = ap.parse_known_args(rest)
        proj = resolve_project(a.project or (rem[0] if rem and not rem[0].startswith("-") else None))
        rem_flags = [x for x in rem if x != proj]
        subprocess.run([PY, os.path.join(CORE, "mix.py"), proj, *rem_flags], check=True)
    elif cmd in ("check", "preview", "render", "still"):
        from core import mobile_config
        ap = argparse.ArgumentParser(add_help=False)
        ap.add_argument("--project", "-p", default=None)
        ap.add_argument("--renderer", default="auto", choices=["auto", "chrome", "software"])
        ap.add_argument("--mode", default="pipe", choices=["pipe", "shots"])
        ap.add_argument("--eco", action="store_true")
        ap.add_argument("--draft", action="store_true")
        ap.add_argument("--turbo", action="store_true")
        ap.add_argument("--fast", action="store_true")
        ap.add_argument("--1080p", dest="hd1080", action="store_true")
        a, rem = ap.parse_known_args(rest)
        proj = resolve_project(a.project or (rem[0] if rem and not rem[0].startswith("-") else None))
        rem_flags = [x for x in rem if x != proj]
        no_explicit_q = not (a.eco or a.draft or a.turbo or a.fast or a.hd1080)
        auto_eco = no_explicit_q and mobile_config.get_eco_profile() == "eco"
        is_eco = a.eco or auto_eco
        use_chrome = (a.renderer == "chrome") or (a.renderer == "auto" and ensure_node_and_chrome() and not a.draft and not (is_eco and mobile_config.is_mobile()))
        if cmd == "check":
            if use_chrome:
                try:
                    subprocess.run(["node", os.path.join(CORE, "render3d.mjs"), "check", proj, *rem_flags], check=True)
                except subprocess.CalledProcessError:
                    if a.renderer == "chrome":
                        raise
                    print("⚠ Chrome WebGL unavailable on this device — switching automatically to Phone-First Software 3D Cinema Engine...")
                    subprocess.run([PY, os.path.join(CORE, "software_3d.py"), "check", proj], check=True)
            else:
                subprocess.run([PY, os.path.join(CORE, "software_3d.py"), "check", proj], check=True)
        elif cmd == "preview":
            if use_chrome:
                try:
                    subprocess.run(["node", os.path.join(CORE, "render3d.mjs"), "preview", proj, *rem_flags], check=True)
                except subprocess.CalledProcessError:
                    if a.renderer == "chrome":
                        raise
                    print("⚠ Chrome preview unavailable — generating Phone-First Software 3D preview sheet...")
                    from core import software_3d
                    software_3d.render_software_preview(proj)
            else:
                from core import software_3d
                software_3d.render_software_preview(proj)
        elif cmd == "still":
            subprocess.run(["node", os.path.join(CORE, "render3d.mjs"), "still", proj, *rem_flags], check=True)
        else:
            preset_flag = "--1080p" if a.hd1080 else ("--turbo" if a.turbo else ("--draft" if a.draft else ("--eco" if is_eco else "--fast")))
            sw_fallback = not use_chrome
            if use_chrome:
                try:
                    if a.mode == "shots":
                        subprocess.run(["node", os.path.join(CORE, "render3d.mjs"), "shots", proj, preset_flag, *rem_flags], check=True)
                        subprocess.run(["node", os.path.join(CORE, "render3d.mjs"), "join", proj], check=True)
                    else:
                        subprocess.run(["node", os.path.join(CORE, "render3d.mjs"), "pipe", proj, preset_flag, *rem_flags], check=True)
                except subprocess.CalledProcessError:
                    if a.renderer == "chrome":
                        raise
                    print("⚠ Chrome WebGL render unavailable — falling back seamlessly to Phone-First Software 3D Cinema Engine...")
                    sw_fallback = True
            if sw_fallback:
                from core import software_3d
                import json
                st = json.load(open(os.path.join(proj, "story.json"), encoding="utf-8"))
                asp = "16:9" if st.get("width", 720) > st.get("height", 1280) else "9:16"
                sw_preset = "eco" if is_eco else ("draft" if a.draft else ("turbo" if a.turbo else ("1080p" if a.hd1080 else "fast")))
                w, h = mobile_config.get_dimensions(asp, preset=sw_preset)
                software_3d.render_software_mp4(proj, width=w, height=h, fps=24 if (is_eco or a.draft) else 30, eco=is_eco)
    elif cmd == "autopilot":
        from core import mobile_config
        ap = argparse.ArgumentParser()
        ap.add_argument("--project", "-p", default=None)
        ap.add_argument("--style", default="toon_short_3d")
        ap.add_argument("--engine", default="code_3d", choices=["code_3d", "ai_image", "ai_video_flow", "hybrid_3d"])
        ap.add_argument("--aspect", default="9:16")
        ap.add_argument("--provider", default="auto")
        ap.add_argument("--lang", default="en")
        ap.add_argument("--voice", default=None)
        ap.add_argument("--music", default=None)
        ap.add_argument("--renderer", default="auto", choices=["auto", "chrome", "software"])
        ap.add_argument("--mode", default="pipe", choices=["pipe", "shots"])
        ap.add_argument("--eco", action="store_true")
        ap.add_argument("--draft", action="store_true")
        ap.add_argument("--turbo", action="store_true")
        ap.add_argument("--fast", action="store_true")
        ap.add_argument("--1080p", dest="hd1080", action="store_true")
        ap.add_argument("--clean", action="store_true", help="Auto-clean build/ scratch files after rendering to save phone storage")
        a, _ = ap.parse_known_args(rest)
        proj = resolve_project(a.project)
        no_explicit_q = not (a.eco or a.draft or a.turbo or a.fast or a.hd1080)
        is_eco = a.eco or (no_explicit_q and mobile_config.get_eco_profile() == "eco")
        if a.engine in ("ai_image", "ai_video_flow"):
            print(f"▶ Routing project to {a.engine} engine (3D-converted style={a.style})...")
            subprocess.run([PY, os.path.join(CORE, "router.py"), "export", proj, "--engine", a.engine, "--style", a.style, "--aspect", a.aspect], check=True)
            return
        if a.engine == "hybrid_3d":
            subprocess.run([PY, os.path.join(CORE, "router.py"), "export", proj, "--engine", "hybrid_3d", "--style", a.style], check=True)
        print("▶ [1/6] Checking/building 3D BOOM story.json...")
        if not os.path.exists(os.path.join(proj, "story.json")):
            from core import planner
            planner.plan_from_lines(proj, style=a.style, aspect=a.aspect)
        print("▶ [2/6] Sample-locked voiceover, freshness check & voice-to-asset cue sync...")
        from core import align, sync_engine
        has_vo = bool(align.find_vo_audio(proj))
        if not has_vo:
            from core import voice
            voice.synth_project(proj, provider=a.provider, lang=a.lang, voice=a.voice)
        else:
            fresh, why = align.is_timing_fresh(proj)
            if not fresh:
                print(f"ℹ Re-aligning voiceover ({why})...")
                align.align_project(proj)
        srep = sync_engine.audit_voice_asset_sync(proj, auto_fix=True, lock_cues=True)
        print(f"  ✓ Voice-to-Asset Sync: {srep['sync_score']}/100 (cues={srep['cues_in_window']}, semantic={srep['semantic_match_pct']}%)")
        print("▶ [3/6] Validating 3D scene & boom sound events...")
        preset = "--1080p" if a.hd1080 else ("--turbo" if a.turbo else ("--draft" if a.draft else ("--eco" if is_eco else "--fast")))
        subprocess.run([PY, __file__, "check", "--project", proj, "--renderer", a.renderer], check=True)
        print("▶ [4/6] Mixing VO + 3D BOOM SFX + sidechain music (-14 LUFS)...")
        margs = ["--project", proj] + (["--music", a.music] if a.music else []) + (["--eco"] if is_eco else [])
        subprocess.run([PY, __file__, "mix", *margs], check=True)
        print("▶ [5/6] Rendering final 3D MP4...")
        subprocess.run([PY, __file__, "render", "--project", proj, "--renderer", a.renderer, "--mode", a.mode, preset], check=True)
        print("▶ [6/6] Running 15-Gate 3D Critique & Voice-Asset Sync QA Agent...")
        subprocess.run([PY, os.path.join(CORE, "critique.py"), proj], check=True)
        if a.clean or is_eco:
            cmd_clean(["--project", proj])
    elif cmd == "cutaway":
        cut_cli = os.path.join(CORE, "cutaway", "cli.py")
        if not rest:
            subprocess.run([PY, cut_cli, "--help"], check=False)
            return
        subprocess.run([PY, cut_cli, *rest], check=True)
    elif cmd in ("qc", "sync-check", "pace", "repurpose"):
        cut_cli = os.path.join(CORE, "cutaway", "cli.py")
        subprocess.run([PY, cut_cli, cmd, *rest], check=True)
    elif cmd == "sheet":
        cut_cli = os.path.join(CORE, "cutaway", "cli.py")
        subprocess.run([PY, cut_cli, "contact-sheet", *rest], check=True)
    elif cmd == "copy-lint":
        cut_cli = os.path.join(CORE, "cutaway", "cli.py")
        subprocess.run([PY, cut_cli, "lint", *rest], check=True)
    else:
        sys.exit(f"Unknown command {cmd!r}. Run `python3 studio.py` for help.")


if __name__ == "__main__":
    main()
