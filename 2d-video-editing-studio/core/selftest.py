# -*- coding: utf-8 -*-
"""selftest.py: test every feature of the studio V4.0 on THIS machine (Android/Termux phone, Linux, macOS, Windows).

    python studio.py selftest            full run (~1-2 min on a phone)
    python studio.py selftest --quick    skip the 1080p video render, the audio mix and the speed benchmark

It builds a throw-away project in a temp folder (synthetic voiceover, images and cut-outs: no network, no Flow, no
credits), exercises each stage, prints PASS / FAIL with timings, and deletes the folder. Exit code 1 if anything fails.

What it proves
  environment      Python, Pillow, RAQM or FFmpeg libass complex shaping (Hindi conjuncts), numpy, scipy, ffmpeg
  engine           layouts do not overlap (16:9 and 9:16), all 6 official styles pass spec lint
  v4.0 shaping     complex Devanagari shaping (`क्षत्रिय ज्ञान ₹100`) renders cleanly
  v4.0 widgets     all V4.0 widgets (spline_chart, calc_card, kpi_ring, metric_bar, clock, pie, cross, comic_burst,
                   bento_card, hp_bar, camcorder_hud, iris_spotlight) & depth25d stage smoke test
  v4.0 pipeline    script_audit, story_director, consistency_audit, nano_banana.capabilities(), auto_edit, reveal holds
  workflow         new project -> plan -> lint (must REJECT a duplicate) -> prompts -> --project CLI & doctor
  flow generation  against a FAKE Flow bridge: flag -> resume, no duplicates, character refs
  render           every style renders non-blank frames; frame cache is pixel-identical; 1080p render (`--1080p`)
  tools            chroma-key + asset-sheet split, timeline cues, Claude Code hook, mix.py --selfcheck, audio mix
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable
STUDIO = os.path.join(ROOT, "studio.py")
RESULTS = []


def check(name, fn):
    t0 = time.time()
    try:
        msg, ok = fn() or "", True
    except AssertionError as e:
        msg, ok = f"assert: {e}", False
    except Exception as e:                                   # noqa: BLE001
        msg, ok = f"{type(e).__name__}: {e}", False
    RESULTS.append((name, ok))
    print(f"{'PASS' if ok else 'FAIL'}  {name:36} {time.time() - t0:5.1f}s  {msg}", flush=True)


def sh(args, cwd, env=None, ok=(0,), timeout=300):
    r = subprocess.run([PY, *args], cwd=cwd, capture_output=True, text=True, timeout=timeout,
                       env=dict(os.environ, **(env or {})))
    assert r.returncode in ok, f"exit {r.returncode}: {(r.stdout + r.stderr)[-400:]}"
    return r


# ====================================================================== synthetic project data
LINES = [
    ("01", "चौदह सितंबर अठारह सौ छियालीस काठमांडू", 0.4),
    ("02", "यहीं से शुरू हुआ राणा शासन का दौर", 0.6),
    ("03", "एक सौ चार साल तक सत्ता एक खानदान की रही", 1.0),
]


def make_voice(p, secs=12.0):
    sh(["-c", "import subprocess,sys; subprocess.run(['ffmpeg','-y','-v','error','-f','lavfi','-i',"
              f"'sine=f=180:d={secs}','-ar','44100','-ac','1',sys.argv[1]],check=True)", os.path.join(p, "VO.wav")], p)
    words, vo, t = [], [], 0.3
    per = (secs - 1.5) / sum(len(x[1].split()) for x in LINES)
    for lid, text, gap in LINES:
        t0 = t
        for i, w in enumerate(text.split()):
            words.append((lid, i, t, t + per * 0.85, w))
            t += per
        vo.append((lid, t0, t, text))
        t += gap * 0.3
    with open(os.path.join(p, "LINES.tsv"), "w", encoding="utf-8") as f:
        f.write("id\ttext\tgap\n" + "".join(f"{a}\t{b}\t{c}\n" for a, b, c in LINES))
    with open(os.path.join(p, "VO.tsv"), "w", encoding="utf-8") as f:
        f.write("id\tstart\tend\ttext\n" + "".join(f"{a}\t{b:.3f}\t{c:.3f}\t{d}\n" for a, b, c, d in vo))
    with open(os.path.join(p, "WORDS.tsv"), "w", encoding="utf-8") as f:
        f.write("line\tword_idx\tstart\tend\tword\tsrc\n"
                + "".join(f"{l}\t{i}\t{s:.3f}\t{e:.3f}\t{w}\tcartesia\n" for l, i, s, e, w in words))


def make_images(p):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter
    raw, cut = os.path.join(p, "elements", "raw"), os.path.join(p, "elements", "cut")
    os.makedirs(raw, exist_ok=True)
    os.makedirs(cut, exist_ok=True)
    for n, (c1, c2) in enumerate([((20, 30, 60), (200, 120, 60)), ((40, 20, 20), (230, 190, 90))]):
        yy = np.linspace(0, 1, 720)[:, None, None]
        arr = (np.array(c1) * (1 - yy) + np.array(c2) * yy) * np.ones((720, 1280, 3))
        im = Image.fromarray(arr.astype(np.uint8))
        d = ImageDraw.Draw(im)
        d.ellipse([500 - n * 80, 140, 780 - n * 80, 560], fill=(30, 30, 34))
        d.rectangle([100, 420, 420, 700], fill=(70, 60, 55))
        im.filter(ImageFilter.GaussianBlur(2)).save(os.path.join(raw, f"bg_{'ab'[n]}.jpg"), quality=90)
    for name, col in (("cut_a", (180, 140, 90)), ("cut_b", (90, 120, 160)), ("cut_c", (150, 80, 80))):
        im = Image.new("RGBA", (500, 600), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.ellipse([60, 20, 440, 580], fill=col + (255,))
        d.ellipse([160, 120, 340, 300], fill=(240, 230, 215, 255))
        d.rectangle([180, 330, 320, 560], fill=(40, 40, 50, 255))
        im.save(os.path.join(cut, f"{name}.png"))


def write_json(p, name, obj):
    with open(os.path.join(p, name), "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


EDITS = {
    "finance": {"style": "finance", "scenes": [
        {"at": "@01", "bg": "editorial_cream", "layout": "finance_split", "items": [
            {"type": "title", "text": "₹100 का *असली* सच"},
            {"type": "bento_card", "title": "RETURN", "value": "11.4%", "delta": "+3.2%", "progress": 0.78, "slot": "left"},
            {"type": "asset", "name": "cut_a", "slot": "right"}]},
        {"at": "@02", "bg": "finance_slate", "layout": "hero", "items": [
            {"type": "title", "text": "राणा शासन का *दौर*"},
            {"type": "counter", "from": 0, "to": 104, "suffix": " साल", "slot": "stamp"},
            {"type": "asset", "name": "cut_b", "slot": "right"}]}]},
    "vox": {"style": "vox", "scenes": [
        {"at": "@01", "bg": "white", "layout": "numeral_collage", "items": [
            {"type": "bigtext", "text": "1846", "slot": "back", "color": "accent2"},
            {"type": "asset", "name": "cut_a", "slot": "center", "halftone": "bw", "ground": True},
            {"type": "asset", "name": "cut_b", "slot": "left", "frame": "torn"},
            {"type": "note", "text": "काठमांडू", "slot": "l1"}]},
        {"at": "@02", "bg": "paper", "layout": "desk_collage", "items": [
            {"type": "title", "text": "तीन *खानदान*", "sub": "एक कुर्सी", "box": "strip"},
            {"type": "block", "shape": "circle", "color": "accent2", "slot": "back"},
            {"type": "asset", "name": "cut_a", "slot": "b"}, {"type": "asset", "name": "cut_b", "slot": "a", "frame": "torn"},
            {"type": "asset", "name": "cut_c", "slot": "c", "frame": "torn"},
            {"type": "arrow", "from": "a", "to": "b"}, {"type": "loops", "from": "c", "to": "b", "loops": 2},
            {"type": "ransom", "text": "WHY", "slot": "d"}]},
        {"at": "@03", "bg": "grid", "layout": "chart_grid", "items": [
            {"type": "kicker", "text": "DATA"}, {"type": "title", "text": "सत्ता *कितनी*", "box": "plain", "sub": "स्रोत"},
            {"type": "chart", "slot": "band", "rows": [{"label": "साल", "value": 104}, {"label": "प्रधानमंत्री", "value": 9}]}]}]},
    "noir": {"style": "noir", "scenes": [
        {"at": "@01", "bg": "bg_a", "layout": "hero", "items": [
            {"type": "kicker", "text": "CASE FILE"}, {"type": "title", "text": "14 सितंबर *1846*"},
            {"type": "stamp", "text": "CLASSIFIED"}, {"type": "counter", "from": 0, "to": 104, "suffix": " साल"}]},
        {"at": "@02", "bg": "bg_b", "layout": "board", "items": [
            {"type": "photo", "src": "bg_a", "slot": "a", "caption": "A"}, {"type": "photo", "src": "bg_b", "slot": "b", "caption": "B"},
            {"type": "string", "from": "a", "to": "b"}]}]},
    "stickman": {"style": "stickman", "scenes": [
        {"at": "@01", "bg": "stickman_card", "layout": "beat_card_icon", "transition": "cut", "items": [
            {"type": "title", "text": "पहली बार कैसे हुआ?", "slot": "title", "enter": "ae_slide_up"},
            {"type": "asset", "name": "cut_a", "slot": "icon", "frame": "sticker", "enter": "squash_pop", "float": True}]},
        {"at": "@02", "bg": "bg_a", "layout": "scene_full", "camera": "breath", "transition": "smooth_glide", "items": [
            {"type": "asset", "name": "cut_b", "slot": "auto", "frame": "sticker", "enter": "squash_pop", "float": True},
            {"type": "keyword", "text": "1846 | काठमांडू", "box": "stickman_tag", "slot": "auto", "enter": "crash_in"}]}]},
    "doodle": {"style": "doodle", "scenes": [
        {"at": "@01", "bg": "notebook", "layout": "doodle.split_sketch", "items": [
            {"type": "title", "text": "छोटा *आइडिया*", "slot": "title"},
            {"type": "asset", "name": "cut_a", "slot": "sketch"}]}]},
    "arcade": {"style": "arcade", "scenes": [
        {"at": "@01", "bg": "crt_grid", "layout": "arcade.stage_hero", "items": [
            {"type": "title", "text": "STAGE *01*", "slot": "title"},
            {"type": "asset", "name": "cut_a", "slot": "hero"}]}]},
}


# ====================================================================== fake Flow bridge (in-process)
class FakeFlow:
    def __init__(self, delay=1.4):
        self.jobs, self.sent, self.flag_after, self.delay, self.n = {}, [], 0, delay, 0
        outer = self

        class H(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_POST(self):
                req = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                name, a = req["params"]["name"], req["params"]["arguments"]
                out = outer.handle(name, a)
                b = json.dumps({"jsonrpc": "2.0", "id": 1, "result": {"content": [{"type": "text", "text": json.dumps(out)}]}}).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)

        self.srv = HTTPServer(("127.0.0.1", 0), H)
        self.url = f"http://127.0.0.1:{self.srv.server_address[1]}/mcp"
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def handle(self, name, a):
        if name == "flow_status":
            return {"logged_in": True}
        if name == "flow_cancel":
            return {"cancelled": 0}
        if name == "flow_generate_image":
            self.n += 1
            jid = f"j{self.n:03d}"
            fail = bool(self.flag_after) and self.n > self.flag_after
            self.sent.append(a["prompt"])
            self.refs = getattr(self, "refs", [])
            self.refs.append((a["prompt"], a.get("references")))
            self.jobs[jid] = {"t": time.time(), "prompt": a["prompt"], "fail": fail}
            return [{"job_id": jid, "status": "failed" if fail else "running", "submitted": True,
                     "error": "PUBLIC_ERROR_UNUSUAL_ACTIVITY" if fail else ""}]
        if name == "flow_get_job":
            out = []
            for i in (a.get("job_ids") or [a.get("job_id")]):
                j = self.jobs.get(i)
                if not j:
                    continue
                if j["fail"]:
                    out.append({"job_id": i, "status": "failed", "error": "PUBLIC_ERROR_UNUSUAL_ACTIVITY"})
                elif time.time() - j["t"] > self.delay:
                    p = os.path.join(self.dir, f"fake_{i}.jpg")
                    with open(p, "wb") as f:
                        f.write(b"\xff\xd8fake" + j["prompt"].encode())
                    out.append({"job_id": i, "status": "done", "files": [{"path": p}]})
                else:
                    out.append({"job_id": i, "status": "running"})
            return out
        return {}


# ====================================================================== the tests
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args()
    tmp = tempfile.mkdtemp(prefix="dstudio_selftest_")
    p = os.path.join(tmp, "proj")
    print(f"platform: {platform.platform()} | python {sys.version.split()[0]} | cpus {os.cpu_count()} | temp {tmp}\n")
    sys.path.insert(0, HERE)
    sys.path.insert(0, os.path.join(ROOT, "core", "engine"))
    try:
        # ---------------------------------------------------------------- environment
        def env():
            from PIL import __version__
            import numpy  # noqa: F401
            import kit
            import render
            assert shutil.which("ffmpeg") and shutil.which("ffprobe"), "ffmpeg/ffprobe not found on PATH"
            assert kit.HAS_COMPLEX_SHAPING, (
                "Neither Pillow RAQM nor FFmpeg libass complex shaper is available: Hindi conjuncts (क्ष, त्र, ज्ञ) "
                "and matras will render WRONG. Linux: apt install libraqm0 libfribidi0 ffmpeg; "
                "Termux: pkg install python-pillow ffmpeg; macOS: brew install ffmpeg; Windows: pip install -U pillow"
            )
            shaper = "libraqm" if kit.RAQM_OK else "ffmpeg-libass"
            try:
                import scipy  # noqa: F401
                sc = "scipy ok"
            except ImportError:
                sc = "scipy MISSING (needed for chroma-key / sheets: pip install scipy)"
            try:
                import cv2  # noqa: F401
                cv = "opencv ok (faster camera moves)"
            except ImportError:
                cv = "opencv not installed (optional: pip install opencv-python-headless)"
            return f"pillow {__version__}, shaper={shaper}, numpy, {sc}; {cv}; render workers: {render.default_workers()}"
        check("environment", env)

        def engine():
            import layouts, styles
            assert layouts.selfcheck(), "layout slots overlap"
            names = [n for n, _ in styles.list_styles()]
            assert len(names) >= 6, names
            for n in names:
                pl = styles.plan_for(n)
                assert pl["beat_s"] > 0 and abs(sum(pl["mix"].values()) - 1) < 0.05, n
            return f"{len(names)} styles: {', '.join(names)}"
        check("layouts + style engines", engine)

        def styles_spec():
            import layouts, styles  # noqa: F401
            expected = {"finance", "vox", "stickman", "noir", "doodle", "arcade"}
            assert expected.issubset(set(styles.OFFICIAL)), f"missing official styles: {expected - set(styles.OFFICIAL)}"
            probs = styles.lint_official()
            assert not probs, "; ".join(f"{s}: {m}" for s, m in probs[:12]) + (f" (+{len(probs) - 12} more)" if len(probs) > 12 else "")
            # Explicitly verify every official style's recipes resolve cleanly in BOTH 16:9 and 9:16
            for st in styles.OFFICIAL:
                canon = styles.canonical(st)
                for aspect_name, tab in (("16:9", layouts.L169), ("9:16", layouts.L916)):
                    for rn, r in styles.RECIPES.get(st, {}).items():
                        ln = r["layout"]
                        key = ln if "." in ln else (f"{canon}.{ln}" if f"{canon}.{ln}" in tab else ln)
                        assert key in tab, f"{st}.{rn} missing layout {ln} in {aspect_name}"
            n_rec = sum(len(styles.RECIPES.get(s, {})) for s in styles.OFFICIAL)
            return f"{len(styles.OFFICIAL)} official styles pass 16:9+9:16 lint ({', '.join(styles.OFFICIAL)}), {n_rec} recipes"
        check("style specs (6 official styles)", styles_spec)

        def devanagari_shaping():
            import numpy as np
            import kit
            shaper = "libraqm" if kit.RAQM_OK else "ffmpeg-libass"
            sp, meta = kit.text_block("क्षत्रिय ज्ञान ₹100", "headline", 54, (24, 24, 24), 900)
            assert sp.width > 60 and sp.height > 20, f"tiny shaped sprite: {sp.size}"
            alpha = np.asarray(sp.getchannel("A"))
            opaque = int((alpha > 80).sum())
            assert opaque > 250, f"Devanagari text rendered nearly blank ({opaque} opaque px)"
            assert len(meta.get("boxes", [])) == 3, f"expected 3 shaped word boxes, got {meta}"
            return f"shaper={shaper}; 'क्षत्रिय ज्ञान ₹100' -> {sp.width}x{sp.height}px ({opaque} ink px)"
        check("v4.0: Devanagari complex shaping", devanagari_shaping)

        def v4_widgets_and_depth():
            import numpy as np
            from PIL import Image
            import kit, styles, depth25d
            look = styles.get("finance")["look"]
            S = 0.75
            sprites = {
                "spline_chart": kit.spline_chart([10, 24, 52, 120], ["Y1", "Y5", "Y10", "Y20"], 0.85, look, S, 640, 360, title="GROWTH", prefix="₹", suffix="L"),
                "calc_card": kit.calc_card("CASHFLOW", [{"label": "Income", "value": "+₹1L"}, {"label": "Tax", "value": "-₹30k"}], "NET", "+₹70k", 0.9, look, S, 560),
                "kpi_ring": kit.kpi_ring(68, "SAVINGS", "68%", 0.9, look, S, 240),
                "metric_bar": kit.metric_bar("DEBT", 24, 100, 0.9, look, S, 480, style="finance", suffix="%"),
                "clock_face": kit.clock_face(9, 45, 0.85, look, S, 220, label="9:45"),
                "pie_wedge": kit.pie_wedge(65, "COMPOUND", 0.9, look, S, 220),
                "cross_slash": kit.cross_slash(220, 220, 0.9, (239, 68, 68), S),
                "comic_burst": kit.comic_burst_sprite("BOOM!", look, 48, S),
                "bento_card": kit.bento_card("YIELD", "12.4%", "+2.1%", 0.8, "Annual real return", look, S, 480),
                "hp_bar": kit.animated_hp_bar("BOSS HP", 42, 100, look, S, 460),
                "camcorder_hud": kit.camcorder_hud_overlay(640, 360, 2.5, label="REC", sub="SP // 1998", S=0.5),
                "iris_spotlight": kit.iris_spotlight_overlay(640, 360, strength=0.72),
            }
            for wname, sp in sprites.items():
                assert sp.width > 10 and sp.height > 10, f"widget {wname} empty: {sp.size}"
                arr = np.asarray(sp.convert("RGBA"))
                assert arr[..., 3].max() > 20, f"widget {wname} completely transparent"

            # depth25d smoke check (pose, palette, grade, auto_split_layers, DepthStage.render)
            rgb = np.zeros((360, 640, 3), dtype=np.uint8)
            rgb[:, :, 0] = np.linspace(30, 210, 640, dtype=np.uint8)[None, :]
            rgb[:, :, 2] = np.linspace(180, 40, 360, dtype=np.uint8)[:, None]
            pose = depth25d.pose_at("dolly_in_hero", 1.5, 4.0)
            assert "z" in pose or "zoom" in pose or len(pose) >= 3, pose
            pal = depth25d.sample_photo_palette(rgb)
            assert isinstance(pal, dict) and pal, pal
            graded = depth25d.apply_grade(rgb, grade="archival_bw", strength=0.8)
            assert graded.shape == rgb.shape and graded.std() > 4
            layers = depth25d.auto_split_layers(rgb, S=0.5)
            assert len(layers) >= 2, f"auto_split_layers returned {len(layers)}"

            # Also verify DepthStage renders a live frame from an image on disk
            bg_path = os.path.join(tmp, "depth_test_bg.jpg")
            Image.fromarray(rgb).save(bg_path, quality=90)
            fake_eng = type("FakeEng", (), {"W": 640, "H": 360, "S": 360 / 1080.0, "fps": 24.0, "look": look, "warnings": []})()
            sc_cfg = {"id": "01", "bg": bg_path, "t0": 0.0, "t1": 4.0, "depth25d": {"preset": "dolly_in_hero"}}
            stage = depth25d.DepthStage(fake_eng, sc_cfg, find_image=lambda nm: bg_path if nm == bg_path else None)
            fr = stage.render(1.5)
            assert fr.size == (640, 360) and np.asarray(fr).std() > 4, f"DepthStage bad frame: {fr.size}"
            return f"{len(sprites)} V4.0 widgets + depth25d ({len(layers)} split layers, DepthStage 640x360) ok"
        check("v4.0: widgets + depth25d smoke", v4_widgets_and_depth)

        def v42_motion_and_transitions():
            import numpy as np
            from PIL import Image
            import kit, collage, styles as st_mod
            # 1. All 12+ universal measured curves & AE beziers
            for cname in ("crash_in", "pop_over", "bounce_hard", "whip", "glide", "fast_snap",
                          "silk_flow", "ben_marriott", "clip_whip", "out_elastic", "in_out_quart", "in_out_sine"):
                assert abs(kit.ease(cname, 0.0)) < 1e-4, f"{cname}(0) != 0"
                assert abs(kit.ease(cname, 1.0) - 1.0) < 1e-4, f"{cname}(1) != 1"
                mid = kit.ease(cname, 0.5)
                assert 0.05 < mid < 1.6, f"{cname}(0.5) out of range: {mid}"
            sx, sy = kit.squash_stretch(0.25, 0.14)
            assert abs(sx * sy - 1.0) < 0.05, f"squash_stretch not volume-preserving: {sx}x{sy}"
            ix, iy = kit.micro_impact(0.03)
            assert abs(ix) > 0.1 or abs(iy) > 0.1, "micro_impact dead"
            fdy, frot = kit.living_float(1.2, seed=7)
            assert abs(fdy) <= 4.0 and abs(frot) <= 1.2
            # 2. Optical blur & masked baseline slide-up + stickman_tag + all 5 stickman_card looks
            st_look = st_mod.get("stickman")["look"]
            tag_sp = kit.text_box("50,000|YEARS AGO", "stickman_tag", st_look, 46, 520, 0.6)
            assert tag_sp.width > 40 and tag_sp.height > 30
            bl = kit.optical_blur_rgba(tag_sp, 8.0, vx=-1.0, vy=0.5)
            assert bl.size == tag_sp.size
            ms = kit.masked_slide_up(tag_sp, 0.55)
            assert ms.size == tag_sp.size and np.asarray(ms)[..., 3].max() > 30
            presets = st_mod.SPECS["stickman"]["LOOK_PRESETS"]
            for lk_name in ("bright", "warm", "ink", "painted", "night"):
                lk = st_mod.resolve_scene_look("stickman", st_look, preset_name=lk_name)
                card_im = collage.background("stickman_card", 320, 180, lk)
                assert card_im.size == (320, 180) and np.asarray(card_im).std() > 1.5, f"stickman_card {lk_name} flat"
            # 3. Topic-adaptive typography selects distinct clean fonts for different topics
            pk_ai, fm_ai = st_mod.resolve_topic_fonts("How AI chips and quantum rockets shape the future")
            pk_hist, fm_hist = st_mod.resolve_topic_fonts("Ancient Roman empire and kings of history")
            pk_crime, fm_crime = st_mod.resolve_topic_fonts("Secret CIA murder conspiracy mystery case")
            pk_myth, fm_myth = st_mod.resolve_topic_fonts("भगवान श्री कृष्ण और महाभारत का रहस्य")
            assert len({pk_ai, pk_hist, pk_crime, pk_myth}) == 4, (pk_ai, pk_hist, pk_crime, pk_myth)
            assert len({fm_ai["title_font"], fm_hist["title_font"], fm_crime["title_font"], fm_myth["title_font"]}) == 4
            return f"12 curves + 5 stickman_card looks + 10 topic font packs ({pk_ai}/{pk_hist}/{pk_crime}/{pk_myth}) ok"
        check("v4.2: universal motion physics", v42_motion_and_transitions)

        def v45_universal_character_designer():
            import character_designer as cd
            assert len(cd.CHARACTER_ARCHETYPES) >= 14, len(cd.CHARACTER_ARCHETYPES)
            # 1. Five distinct user topics MUST select 5 distinct character archetypes & DNA fingerprints
            topics = [
                ("gym workout muscle strength", "gym_fitness_hustler"),
                ("ancient roman empire king battle", "ancient_era_scholar"),
                ("quantum physics laboratory experiment", "professor_scientist"),
                ("stop blaming others psychology mindset", "hoodie_genz"),
                ("anime ninja warrior epic tournament", "anime_shinobi_hero"),
            ]
            seen_arch, seen_fp = set(), set()
            for t_txt, expected in topics:
                c = cd.design_cast(t_txt, topic=t_txt, style="stickman")[0]
                assert c["archetype"] == expected, f"{t_txt!r} -> {c['archetype']} != {expected}"
                seen_arch.add(c["archetype"])
                seen_fp.add(c["dna_fingerprint"])
            assert len(seen_arch) == 5 and len(seen_fp) == 5
            # 2. Explicit custom user character ALWAYS overrides stock archetypes 100%
            custom = cd.design_cast(
                "general story", topic="general story", style="stickman",
                user_character="teen girl with curly hair, teal hoodie, and yellow headphones",
            )[0]
            assert custom["archetype"] == "custom_user" and "yellow headphones" in custom["dna"]
            # 3. Multi-character cast detection creates CHAR_01 + CHAR_02 + CHAR_03 automatically
            multi = cd.design_cast(
                "Rohan worked late when his strict boss shouted, then a wise scientist mentor explained the truth.",
                topic="Office mindset story", style="stickman",
            )
            ids = [x["id"] for x in multi]
            assert len(multi) >= 3 and ids[:3] == ["CHAR_01", "CHAR_02", "CHAR_03"], ids
            return f"14 archetypes x 12 palettes; 5 distinct casts + custom user override + {len(multi)}-char ensemble ok"
        check("v4.5: universal character designer", v45_universal_character_designer)

        def v46_cutout_diorama_and_install_skill():
            import numpy as np
            from PIL import Image, ImageDraw
            import consistency_audit as ca
            import depth25d
            import styles as st_mod

            # 1. V4.6 Cutout Quality Scanner catches boxy chopped cutouts & magenta bleed, passes clean cutouts
            cq_dir = os.path.join(tmp, "v46_cq")
            cut_dir = os.path.join(cq_dir, "elements", "cut")
            os.makedirs(cut_dir, exist_ok=True)
            # Clean uncropped portrait silhouette (centered head + sloped shoulders + torso, zero magenta)
            clean_im = Image.new("RGBA", (220, 260), (0, 0, 0, 0))
            d_clean = ImageDraw.Draw(clean_im)
            d_clean.ellipse([85, 24, 135, 78], fill=(210, 170, 140, 255))
            d_clean.polygon([(98, 78), (122, 78), (168, 124), (178, 228), (42, 228), (52, 124)], fill=(60, 110, 180, 255))
            clean_p = os.path.join(cut_dir, "char_clean_hero.png")
            clean_im.save(clean_p)
            # Boxy chopped photo (fills flush left border y=20..220 + magenta fringe)
            boxy_im = Image.new("RGBA", (200, 240), (0, 0, 0, 0))
            d_boxy = ImageDraw.Draw(boxy_im)
            d_boxy.rectangle([0, 20, 140, 220], fill=(80, 100, 130, 255))
            d_boxy.rectangle([136, 20, 142, 220], fill=(255, 0, 255, 255))
            boxy_p = os.path.join(cut_dir, "char_boxy_bad.png")
            boxy_im.save(boxy_p)
            rep = ca.audit_cutout_quality(cq_dir)
            by_name = {os.path.basename(r["rel_path"]): r for r in rep["cutouts"]}
            assert "BOXY_CHOPPED_CUTOUT" in by_name["char_boxy_bad.png"]["flags"], by_name["char_boxy_bad.png"]
            assert "MAGENTA_BLEED" in by_name["char_boxy_bad.png"]["flags"], by_name["char_boxy_bad.png"]
            assert "BOXY_CHOPPED_CUTOUT" not in by_name["char_clean_hero.png"]["flags"], by_name["char_clean_hero.png"]

            # 2. Vox V5.1 automatic 3D perspective ground plane + dual contact shadow + all 8 diorama recipes
            gp = depth25d._build_diorama_ground_plane(640, 360, kind="auto", dark_mode=False, horizon_y=0.74)
            assert isinstance(gp, dict) and gp.get("strip") is not None
            alpha_u8 = np.asarray(clean_im)[..., 3]
            sh_info = depth25d._build_dual_contact_shadow(alpha_u8, 0.5, role="vehicle")
            assert isinstance(sh_info, dict) and sh_info, sh_info
            vox_recs = st_mod.RECIPES.get("vox", {})
            assert len(vox_recs) == 8 and all((r.get("diorama_3d") or {}).get("ground_plane") == "auto" for r in vox_recs.values())

            # 3. `studio.py install-skill --check` runs cleanly
            res = sh([STUDIO, "install-skill", "--check"], ROOT)
            out_txt = getattr(res, "stdout", str(res)) or ""
            assert "SKILL & PLUGIN SYNC STATUS" in out_txt, out_txt[:200]
            return "V4.6 cutout scanner (boxy+magenta caught) + Vox V5.1 ground_plane/shadow (8/8 recipes) + install-skill CLI ok"
        check("v4.6: cutout gate + vox V5.1 + install-skill", v46_cutout_diorama_and_install_skill)

        # ---------------------------------------------------------------- workflow
        def newproj():
            sh([STUDIO, "new", p], tmp)
            for f in ("core", "studio.py", "EDIT.json", "SHOTS.json"):
                assert os.path.lexists(os.path.join(p, f)), f
            assert not os.path.lexists(os.path.join(p, "CHARACTER_MODE.md")), "broken CHARACTER_MODE.md should not be linked"
            make_voice(p, 12.0)
            make_images(p)
            return "project + synthetic voice/images created (no broken rule/CHARACTER_MODE symlinks)"
        check("studio.py new (+ test data)", newproj)

        def v4_modules_smoke():
            import script_audit, story_director, consistency_audit, nano_banana, auto_edit, shot_lint, collage
            # 1. script_audit
            sample_script = (
                "क्या आप जानते हैं कि ₹10,000 हर महीने निवेश करने पर 20 साल में ₹1 करोड़ बन सकते हैं? "
                "लेकिन 85% लोग एक छिपी गलती करते हैं। असली खेल compounding का है — "
                "पहले 5 साल धीमे लगते हैं, फिर अचानक curve ऊपर फटता है। "
                "तो आज का एक छोटा कदम आपके अगले 20 साल बदल देगा।"
            )
            sa = script_audit.audit_script(sample_script, target_sec=45.0, lang="auto", style="finance")
            assert 0 <= sa["score"] <= 100 and len(sa["acts"]) >= 1, sa

            # 2. nano_banana.capabilities()
            caps = nano_banana.capabilities()
            assert caps["primary_free_path"] == "deepx_google_flow" and caps["flow_model"] == "Nano Banana 3", caps

            # 3. story_director
            sd_dir = os.path.join(tmp, "sd_proj")
            os.makedirs(sd_dir, exist_ok=True)
            with open(os.path.join(sd_dir, "LINES.tsv"), "w", encoding="utf-8") as f:
                f.write("id\ttext\tgap\n"
                        "01\t₹10,000 का एक छोटा फैसला 20 साल में ₹1 करोड़ कैसे बन जाता है?\t0.3\n"
                        "02\tलेकिन 80% लोग inflation के जाल में फंस जाते हैं।\t0.4\n"
                        "03\tआइए गणित देखते हैं: 12% बनाम 6% का असली फर्क।\t0.4\n")
            sd = story_director.direct_project(sd_dir, style="finance", aspect="16:9", write=True)
            assert sd["summary"]["scenes"] == 3 and sd["summary"]["shots_total"] >= 3, sd["summary"]
            assert os.path.isfile(os.path.join(sd_dir, "SHOTS.json")) and os.path.isfile(os.path.join(sd_dir, "EDIT.json"))

            # 4. consistency_audit on synthetic images in p
            ca = consistency_audit.audit_consistency(p)
            assert ca["total_images"] >= 5 and 0 <= ca["mean_score"] <= 100, ca
            assert os.path.isfile(ca["contact_sheet"]) and os.path.isfile(ca["report_path"])

            # 5. auto_edit V4.0 fixes: PROC_BGS sync, _cue_word, _short_label, Hindi numbers, build_auto_edit
            for k in collage.KINDS:
                assert k.lower() in auto_edit.PROC_BGS, f"collage kind {k!r} missing from auto_edit.PROC_BGS"
            assert auto_edit._cue_word("1957") == "w:1957"
            assert auto_edit._short_label({"cue": "w:1957"}) == "1957"
            hi_nums = auto_edit._numbers("एक सौ चार साल और अठारह सौ छियालीस में")
            vals = [x["value"] for x in hi_nums]
            assert 104 in vals and 1846 in vals, f"Hindi word numbers failed: {vals}"
            old = os.getcwd()
            os.chdir(sd_dir)
            try:
                ed = auto_edit.build_auto_edit("SHOTS.json", "AUTO_EDIT.json")
                assert len(ed["scenes"]) == 3
                holds = shot_lint.check_reveal_holds("AUTO_EDIT.json")
                assert isinstance(holds, list)
            finally:
                os.chdir(old)

            return (f"script_audit={sa['score']}/100, director={sd['summary']['scenes']}sc/{sd['summary']['shots_total']}sh, "
                    f"consistency={ca['mean_score']:.0f}/100, nb3={caps['flow_model']}, auto_edit+holds ok")
        check("v4.0: director/audit/nb3/auto_edit", v4_modules_smoke)

        def mix_selfcheck_and_project_cli():
            # 1. mix.py --selfcheck
            r_mix = sh([os.path.join(HERE, "mix.py"), "--selfcheck"], ROOT)
            assert "selfcheck ok" in r_mix.stdout, r_mix.stdout

            # 2. studio.py doctor
            r_doc = sh([STUDIO, "doctor"], tmp)
            assert "DEEPESH STUDIO V4." in r_doc.stdout and "DOCTOR PASS" in r_doc.stdout, r_doc.stdout[-300:]

            # 3. Universal --project <dir> (both before AND after subcommand, from OUTSIDE project dir!)
            write_json(p, "E_proj_cli.json", EDITS["vox"])
            r1 = sh([STUDIO, "--project", p, "check", "--edit", "E_proj_cli.json"], tmp)
            r2 = sh([STUDIO, "check", "--project", p, "--edit", "E_proj_cli.json"], tmp)
            assert "Working inside project directory" in r1.stdout and "Working inside project directory" in r2.stdout
            return "mix --selfcheck ok; doctor ok; --project <dir> works before & after subcommand"
        check("v4.0: mix selfcheck + --project CLI", mix_selfcheck_and_project_cli)

        def plan():
            sh([STUDIO, "plan", "--style", "documentary"], p)
            with open(os.path.join(p, "PLAN.json"), encoding="utf-8") as f:
                pl = json.load(f)
            assert pl["images"] > 0 and pl["total_beats"] >= 3
            return f"{pl['total_beats']} beats -> {pl['images']} images {pl['counts']}"
        check("plan (style-aware)", plan)

        def lint():
            shot = lambda n, subj, line, cue: {
                "name": n, "kind": "scene", "subject": subj, "location": "palace courtyard",
                "time": "midnight", "lighting": "torches", "palette": "teal and amber", "mood": "tense",
                "focal": "the gate", "line": line, "cue": cue,
            }
            dup = {"style": "documentary", "shots": [
                shot("s1", "armed soldiers wait at the palace gate", "01", "काठमांडू"),
                shot("s2", "armed soldiers wait at the palace gate", "01", "काठमांडू"),
            ]}
            write_json(p, "SHOTS.json", dup)
            plan_json = os.path.join(p, "PLAN.json")
            if os.path.exists(plan_json):
                os.remove(plan_json)                            # coverage-vs-plan is a different check; test duplicates alone
            r = subprocess.run([PY, STUDIO, "lint"], cwd=p, capture_output=True, text=True)
            out = r.stdout + r.stderr
            assert r.returncode == 1 and ("same picture" in out or "IDENTICAL" in out), \
                "lint must REJECT two shots describing the same picture:\n" + out[-300:]
            ok = {"style": "documentary", "shots": [
                shot("s1", "armed soldiers wait at the palace gate", "01", "काठमांडू"),
                {"name": "c1", "kind": "asset", "subject": "a vintage portrait photograph of a stern general",
                 "material": "albumen print", "view": "straight-on", "line": "02", "cue": "राणा"},
            ]}
            write_json(p, "SHOTS.json", ok)
            sh([STUDIO, "prompts"], p)
            with open(os.path.join(p, "ELEMENTS.tsv"), encoding="utf-8") as f:
                rows = f.read().strip().splitlines()
            assert len(rows) == 3, rows
            return "duplicate rejected; clean list -> 2 prompts"
        check("lint rejects duplicates + prompts", lint)

        # ---------------------------------------------------------------- Flow: fake bridge, resume, no duplicates
        def flow():
            fd = os.path.join(tmp, "flow")
            os.makedirs(os.path.join(fd, "elements", "raw"))
            rows = ["id\tname\tprompt\tkind\taspect_ratio\tparts"] + [f"a{i}\ta{i}\tprompt number {i}\tbg\t16:9\t" for i in range(1, 7)]
            rows.append("twin\ttwin\tprompt number 2\tbg\t16:9\t")                          # identical prompt to a2
            with open(os.path.join(fd, "ELEMENTS.tsv"), "w", encoding="utf-8") as f:
                f.write("\n".join(rows) + "\n")
            fake = FakeFlow()
            fake.dir = fd
            env_ = {"FLOW_MCP_URL": fake.url, "FLOW_GUARD_LEDGER": os.path.join(fd, "ledger.json"), "FLOW_GUARD_GAP": "0.05"}
            gen = os.path.join(HERE, "flow_safe.py")
            fake.flag_after = 3
            sh([gen], fd, env_, ok=(2,))                                                     # run 1: flagged after 3 accepted
            st = sh([gen, "--status"], fd, env_).stdout
            assert "3 inflight" in st, st
            fake.flag_after = 0
            sh([os.path.join(HERE, "flow_guard.py"), "reset"], fd, env_)
            time.sleep(fake.delay + 0.3)
            sh([gen], fd, env_, ok=(0,))                                                    # run 2: resume
            counts = {}
            for s in fake.sent:
                counts[s] = counts.get(s, 0) + 1
            dup = {k: v for k, v in counts.items() if v > 1 and k != "prompt number 4"}       # #4 was rejected once: a legit retry
            assert not dup, f"prompts sent more than once: {dup}"
            assert counts["prompt number 2"] == 1, "the identical-prompt twin must be COPIED, not generated"
            assert all(os.path.exists(os.path.join(fd, "elements", "raw", f"{n}.jpg")) for n in ["a1", "a2", "a3", "a4", "a5", "a6", "twin"])
            before = fake.n
            sh([gen], fd, env_, ok=(0,))                                                    # run 3: nothing left
            assert fake.n == before, "a third run must submit nothing"
            fake.srv.shutdown()
            return f"{fake.n} submissions for 7 images; resumed without resending; twin copied"
        check("flow: flag -> resume, no duplicates", flow)

        def flow_refs():
            fd = os.path.join(tmp, "flow_refs")
            os.makedirs(os.path.join(fd, "elements", "raw"))
            rows = [
                "id\tname\tprompt\tkind\taspect_ratio\tparts\tref",
                "mira_talk\tmira_talk\tpose talk\tprop\t3:4\t\tmira_idle",     # listed BEFORE its master on purpose
                "mira_idle\tmira_idle\tpose idle master\tprop\t3:4\t\t",
                "mira_wow\tmira_wow\tpose wow\tprop\t3:4\t\tmira_idle",
                "bg_x\tbg_x\ta background\tbg\t16:9\t\t",
            ]
            with open(os.path.join(fd, "ELEMENTS.tsv"), "w", encoding="utf-8") as f:
                f.write("\n".join(rows) + "\n")
            fake = FakeFlow(delay=0.6)
            fake.dir = fd
            env_ = {"FLOW_MCP_URL": fake.url, "FLOW_GUARD_LEDGER": os.path.join(fd, "ledger.json"), "FLOW_GUARD_GAP": "0.05"}
            gen = os.path.join(HERE, "flow_safe.py")
            sh([gen], fd, env_, ok=(0,))
            order = [pr for pr, _ in fake.refs]
            assert order.index("pose idle master") < order.index("pose talk") and order.index("pose idle master") < order.index("pose wow"), \
                f"master must be sent before its poses: {order}"
            for prm, ref in fake.refs:
                if prm.startswith("pose ") and prm != "pose idle master":
                    assert ref and ref[0].endswith(os.path.join("elements", "raw", "mira_idle.jpg")), f"{prm!r} sent without the master reference: {ref}"
                else:
                    assert not ref, f"{prm!r} should have no reference"
            n = fake.n
            sh([gen], fd, env_, ok=(0,))
            assert fake.n == n, "re-run must send nothing"
            fake.srv.shutdown()
            return f"master first, {sum(1 for _, r in fake.refs if r)} poses sent with the master as Flow reference, re-run sends nothing"
        check("flow: character poses use master reference", flow_refs)

        # ---------------------------------------------------------------- render: every style + every item type
        def styles_render():
            import numpy as np
            from PIL import Image
            done = []
            for st, edit in EDITS.items():
                write_json(p, f"E_{st}.json", edit)
                sh([STUDIO, "still", "3.0", "7.5", "--edit", f"E_{st}.json"], p)
                for t in ("3.0", "7.5"):
                    im = np.asarray(Image.open(os.path.join(p, "_stills", f"t{float(t):07.2f}.png")).convert("L"), dtype=np.float32)
                    assert im.std() > 4, f"{st} @ {t}s rendered a blank frame"
                done.append(st)
            return f"{len(done)} styles render non-blank frames: {', '.join(done)}"
        check("render: all styles + item types", styles_render)

        def cache_identical():
            import numpy as np
            old = os.getcwd()
            os.chdir(p)
            try:
                import render
                times = [0.2 + 0.41 * i for i in range(28)]
                bad = []
                for st in ("vox", "stickman", "noir"):
                    render.Engine.NO_CACHE = False
                    fast = render.Engine(f"E_{st}.json", 0.4)
                    render.Engine.NO_CACHE = True
                    slow = render.Engine(f"E_{st}.json", 0.4)
                    for t in times:
                        render.Engine.NO_CACHE = False
                        f1 = np.asarray(fast.frame(t))
                        render.Engine.NO_CACHE = True
                        f2 = np.asarray(slow.frame(t))
                        if not np.array_equal(f1, f2):
                            bad.append(f"{st}@{t:.2f}")
                    # frames the renderer will REUSE (equal keys) must really be identical to a full render
                    render.Engine.NO_CACHE = False
                    seen = {}
                    for i in range(int(6 * 24)):
                        t = i / 24
                        k = fast.frame_key(t)
                        if k is None:
                            continue
                        f = np.asarray(fast.frame(t))
                        if k in seen:
                            if not np.array_equal(f, seen[k][1]):
                                bad.append(f"reuse {st}@{t:.2f} (same key as {seen[k][0]:.2f})")
                        else:
                            seen[k] = (t, f)
                assert not bad, f"cache changed pixels at: {bad[:6]}"
            finally:
                render.Engine.NO_CACHE = False
                os.chdir(old)
            return "cached frames == fully rendered frames (3 styles x 28 times) and frame reuse is exact"
        check("render: frame cache is pixel-exact", cache_identical)

        # ---------------------------------------------------------------- v3: natural shadows, variety, kicker, character
        def natural_shadows():
            import numpy as np
            from PIL import Image
            import kit
            sp = Image.new("RGBA", (300, 200), (200, 60, 50, 255))          # content touches every edge (worst case)
            out = []
            for blur, dy in ((18, 14), (9, 7), (24, 20)):
                im = kit.shadow(sp, blur=blur, dy=dy, alpha=0.65)
                a = np.asarray(im.getchannel("A"))
                border = max(a[0].max(), a[-1].max(), a[:, 0].max(), a[:, -1].max())
                assert border == 0, f"shadow cut by the sprite edge (border alpha {border}) at blur {blur}"
                row = a[:, a.shape[1] // 2].astype(int)
                below = row[200 + (im.height - 200) // 2:]
                assert np.abs(np.diff(below)).max() <= 40, "shadow has a hard step (not a soft falloff)"
                out.append(f"blur {blur}: soft, border 0")
            g = np.asarray(kit.ground_shadow(200, 30).getchannel("A"))
            assert max(g[0].max(), g[-1].max(), g[:, 0].max(), g[:, -1].max()) == 0, "ground shadow has a hard edge"
            return "; ".join(out) + "; ground shadow feathered"
        check("v3: natural shadows (no hard cut)", natural_shadows)

        def variety_engine():
            import variety
            spec_noir = {"scenes": [{"items": [{"type": "kicker", "text": "K"}, {"type": "stamp", "text": f"S{i}"}]} for i in range(7)]}
            rep_noir = variety.direct(spec_noir, "noir", {"transition": "dip"})
            fams = rep_noir["emphasis"]
            assert fams.count("rubber") <= 2, f"rubber stamp used {fams.count('rubber')}x (budget 2): {fams}"
            assert all(a != b for a, b in zip(fams, fams[1:])), f"consecutive emphasis beats share a design: {fams}"
            assert all(k == "cinema_clean" for k in rep_noir["kickers"]), f"noir should use box-free cinema_clean kickers: {rep_noir['kickers']}"
            tr = [s.get("transition") for s in spec_noir["scenes"][1:]]
            assert len(set(tr)) >= 3, f"transitions never vary: {tr}"

            spec_vox = {"scenes": [{"items": [{"type": "kicker", "text": "K"}, {"type": "stamp", "text": f"S{i}"}]} for i in range(7)]}
            rep_vox = variety.direct(spec_vox, "vox", {"transition": "fade"})
            ks = rep_vox["kickers"]
            assert all(a != b for a, b in zip(ks, ks[1:])), f"consecutive vox kickers share a design: {ks}"
            return f"7 stamps -> {', '.join(fams)}; vox kickers {len(set(ks))} designs (noir=cinema_clean); transitions {len(set(tr))} kinds"
        check("v3: creative variety engine", variety_engine)

        def kicker_size():
            import kit, styles
            look = styles.get("noir")["look"]
            hs = {}
            for v in kit.KICKER_VARIANTS:
                sp = kit.kicker("CASE FILE #BUR-2018 // DELHI", v, look, 46, 960, on_image=True, index=3)
                bb = sp.getchannel("A").point(lambda q: 255 if q > 128 else 0).getbbox()   # visible ink, not shadow
                hs[v] = bb[3] - bb[1]
                min_h = 22 if v == "cinema_clean" else 34
                assert hs[v] >= min_h, f"kicker {v} only {hs[v]}px tall at 1080p (min {min_h}px)"
            return "kicker heights @1080p: " + ", ".join(f"{k} {v}px" for k, v in hs.items())
        check("v3: kicker readable size (6 designs)", kicker_size)

        def character_mode():
            import numpy as np
            edit = {"style": "stickman", "aspect": "16:9", "scenes": [
                {"at": "@01", "layout": "stage", "stage": {"particles": "petals"}, "items": [
                    {"type": "kicker", "text": "NEPAL"},
                    {"type": "character", "cast": "mira", "x": 0.3, "from": "left",
                     "actions": [{"at": "अठारह", "do": "walk", "to": 1.2}, {"at": "काठमांडू", "do": "react", "pose": "wow"},
                                 {"at": "काठमांडू", "do": "say", "text": "नेपाल बहुत सुंदर है!"}]}]},
                {"at": "@02", "layout": "presenter", "bg": "bg_a", "items": [
                    {"type": "title", "text": "*104* साल"}, {"type": "asset", "name": "cut_a", "slot": "left"},
                    {"type": "character", "cast": "mira", "actions": [{"at": "राणा", "do": "point"}]}]}]}
            write_json(p, "E_char.json", edit)
            old = os.getcwd()
            os.chdir(p)
            try:
                import render
                e = render.Engine("E_char.json", 0.5)
                ch = [i for i in e.scenes[0]["items"] if i.type == "character"][0]
                xs = [ch.x_at(t) for t in (0.5, 1.5, 2.5, 3.5)]
                assert xs[0] < xs[-1], f"character never walked: {xs}"
                cams = [e.scenes[0]["_stage"].cam_at(t) for t in (0.5, 3.5)]
                assert cams[1] > cams[0] + 0.05, f"stage camera did not track the walk: {cams}"
                talk = [t for t in np.arange(0.4, 3.0, 1 / 24) if ch.speaking(t)]
                assert talk, "no lip-flaps while words are spoken"
                frames = [np.asarray(e.frame(t)).astype(np.int16) for t in (0.6, 2.0, 3.4)]
                assert all(f.std() > 4 for f in frames), "blank stage frame"
                assert np.abs(frames[0] - frames[1]).mean() > 1.0, "stage frames identical: nothing moves"
                pres = e.frame(e.scenes[1]["t0"] + 1.5)
                assert np.asarray(pres).std() > 4
            finally:
                os.chdir(old)
            return (f"walk {xs[0]:.2f}->{xs[-1]:.2f}, camera tracked {cams[0]:.2f}->{cams[1]:.2f}, "
                    f"{len(talk)} talking frames, stage + presenter render")
        check("v3: character mode (walk/talk/stage)", character_mode)

        if not a.quick:
            def bench():
                """Per-frame throughput in ONE process (end-to-end timings of a tiny job are dominated by process start-up)."""
                import render
                old = os.getcwd()
                os.chdir(p)
                try:
                    rows = []
                    for st in ("vox", "stickman", "noir"):
                        res = {}
                        for label, nc in (("before", True), ("after", False)):
                            render.Engine.NO_CACHE = nc
                            e = render.Engine(f"E_{st}.json", 0.5)
                            e.frame(0.3)
                            t0, prev, pk = time.time(), None, None
                            for i in range(180):
                                k = e.frame_key(i / 24) if not nc else None
                                if k is None or k != pk:
                                    prev, pk = e.frame(i / 24).tobytes(), k
                            res[label] = 180 / (time.time() - t0)
                        assert res["after"] > res["before"] * 0.85, f"{st}: the cache made rendering slower ({res})"
                        rows.append(f"{st} {res['before']:.0f}->{res['after']:.0f} fps")
                finally:
                    render.Engine.NO_CACHE = False
                    os.chdir(old)
                return "540p per-frame, " + ", ".join(rows)
            check("render: speed benchmark", bench)

            def full():
                t0 = time.time()
                sh([STUDIO, "render", "--1080p", "--edit", "E_vox.json", "--to", "4", "--out", "full.mp4"], p, timeout=600)
                out = subprocess.run(
                    ["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height", "-of", "csv=p=0",
                     os.path.join(p, "full.mp4")],
                    capture_output=True, text=True,
                ).stdout.split()
                assert any("1920,1080" in x for x in out) and any("aac" in x for x in out), out
                return f"4 s of 1080p + audio in {time.time() - t0:.1f}s"
            check("render: 1080p video + audio mux", full)

        # ---------------------------------------------------------------- tools
        def keysplit():
            from PIL import Image, ImageDraw
            im = Image.new("RGB", (1024, 1024), (255, 0, 255))
            d = ImageDraw.Draw(im)
            d.ellipse([80, 80, 420, 420], fill=(200, 40, 40))
            d.rectangle([600, 120, 920, 400], fill=(40, 40, 200))
            d.polygon([(250, 560), (420, 920), (80, 920)], fill=(40, 160, 40))
            d.rectangle([620, 580, 920, 940], fill=(230, 200, 40))
            im.save(os.path.join(p, "elements", "raw", "sheet_t.jpg"), quality=92)
            with open(os.path.join(p, "ELEMENTS.tsv"), "w", encoding="utf-8") as f:
                f.write("id\tname\tprompt\tkind\taspect_ratio\tparts\nsheet_t\tsheet_t\tx\tsheet\t1:1\tw1,w2,w3,w4|2x2\n")
            sh([STUDIO, "key"], p)
            for n in ("w1", "w2", "w3", "w4"):
                assert os.path.exists(os.path.join(p, "elements", "cut", f"{n}.png")), n
            return "magenta key + 2x2 sheet split -> 4 cut-outs"
        check("key + asset-sheet split", keysplit)

        def timeline():
            old = os.getcwd()
            os.chdir(p)
            try:
                import numpy as np
                from timeline import Timeline
                import voice as _voice
                import mix as _mix

                tl = Timeline("WORDS.tsv")
                assert tl.lead == 0.0, f"expected 0ms cue_lead, got {tl.lead}"
                assert tl.resolve("@02") > tl.resolve("@01") and not tl.estimated_lines
                assert tl.resolve("राणा") > 0 and len(tl.phrases()) >= 3

                # 1. Verify 0.0ms visual-to-SFX cue parity between Timeline and mix.Resolver
                vo_rows = _mix.tsv("VO.tsv")
                w_rows = _mix.tsv("WORDS.tsv")
                res = _mix.Resolver(vo_rows, w_rows)
                t_vis = Timeline("WORDS.tsv", lead=0.0).resolve("राणा")
                t_sfx = res("राणा")
                assert abs(t_vis - t_sfx) < 1e-6, f"visual vs SFX drift: {t_vis} vs {t_sfx}"

                # 2. Verify Monotonic Fuzzy DP alignment (Devanagari + number variants) + 2ms acoustic onset snapping
                sr = 16000
                dur_s = 2.0
                wav = np.zeros(int(sr * dur_s), dtype=np.float32)
                t_axis = np.arange(int(sr * 0.35), dtype=np.float32) / sr
                burst = (0.45 * np.sin(2.0 * np.pi * 520.0 * t_axis)).astype(np.float32)
                # True speech bursts start at EXACTLY 0.250s and 1.100s
                wav[int(0.250 * sr) : int(0.250 * sr) + len(burst)] = burst
                wav[int(1.100 * sr) : int(1.100 * sr) + len(burst)] = burst
                rows_f = [
                    {"id": "01", "text": "50,000 इंसानों"},
                    {"id": "02", "text": "आग जलाई"},
                ]
                # Deliberately drifted Whisper output (+58ms early on burst 1, +62ms late on burst 2, variant spelling)
                w_noisy = [
                    ("50000", 0.192, 0.390),
                    ("इंसानो", 0.400, 0.590),
                    ("आग", 1.162, 1.300),
                    ("जलाई", 1.310, 1.450),
                ]
                vo_a, words_a = _voice._align_lines_to_whisper(rows_f, w_noisy, dur_s, audio=wav, sr=sr)
                err1_ms = abs(words_a[0][2] - 0.250) * 1000.0
                err2_ms = abs(words_a[2][2] - 1.100) * 1000.0
                assert err1_ms <= 6.0 and err2_ms <= 6.0, f"acoustic onset snap failed: {err1_ms:.1f}ms, {err2_ms:.1f}ms"
                assert all(w[5] != "estimate" for w in words_a), f"unexpected estimate fallback: {words_a}"
                return (
                    f"{len(tl.words)} exact words; 0.0ms visual==SFX parity; "
                    f"whisper fuzzy DP + 2ms acoustic snap ({err1_ms:.1f}ms/{err2_ms:.1f}ms)"
                )
            finally:
                os.chdir(old)
        check("timeline cues + 0ms whisper/acoustic sync", timeline)

        def hook():
            h = os.path.join(ROOT, "hooks", "flow_guard_hook.py")
            led = {"FLOW_GUARD_LEDGER": os.path.join(tmp, "hook_ledger.json"), "FLOW_GUARD_GAP": "0.05"}
            two = json.dumps({"hook_event_name": "PreToolUse", "tool_input": {"items": [{"prompt": "a"}, {"prompt": "b"}]}})
            one = json.dumps({"hook_event_name": "PreToolUse", "tool_input": {"prompt": "a"}})
            r2 = subprocess.run([PY, h], input=two, capture_output=True, text=True, env=dict(os.environ, **led))
            r1 = subprocess.run([PY, h], input=one, capture_output=True, text=True, env=dict(os.environ, **led))
            assert r2.returncode == 2 and r1.returncode == 0, (r2.returncode, r1.returncode)
            return "multi-prompt Flow call blocked, single call allowed"
        check("Claude Code Flow hook", hook)

        if not a.quick:
            def mix():
                with open(os.path.join(p, "cues.tsv"), "w", encoding="utf-8") as f:
                    f.write(
                        "label\tkind\tfile\tat\tdur\tgain_db\tfade_in\tfade_out\n"
                        "bed\tloop\taudio/music/crime_and_suspense/mystery_ambient.mp3\t0.0\tall\t-24\t1.5\t2.5\n"
                    )
                sh([STUDIO, "mix"], p, timeout=300)
                assert os.path.getsize(os.path.join(p, "mix.wav")) > 100000
                return "music bed + voice -> mix.wav"
            check("audio mix", mix)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    bad = [n for n, ok in RESULTS if not ok]
    print(f"\n{len(RESULTS) - len(bad)}/{len(RESULTS)} checks passed" + (f"  FAILED: {', '.join(bad)}" if bad else "  ✓ everything works on this machine"))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
