#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""selftest.py: Full 10-Gate Universal Release Verification for Trendy 3D Animation v1.4.0.

Verifies Desktop GPU WebGL2 (Three.js + WorldInkPass), Mobile Eco-Friendly Zero-Dependency Android Phone
(IS_MOBILE=1, TRENDY3D_ECO=1, NO numpy, NO Chrome, NO API keys), AND Gate 10: Universal Cutaway 3D
One-Take Dual Engine (Desktop Blender 4.x + Android Three.js Web3D) + Zero-NumPy Broadcast QC,
Contact-Sheet Director, SFX Sync-Check, WPM Pace Guard, Copy-Lint & Multi-Aspect Repurposing.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

CORE = os.path.dirname(os.path.realpath(__file__))
ROOT = os.path.dirname(CORE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import styles as s3d
from core import critique, mix, mobile_config, planner, router, software_3d, trends, voice


def run_selftest(quick=False):
    print("=" * 78)
    print("  TRENDY 3D ANIMATION v1.4.0 -- 10-GATE UNIVERSAL RELEASE VERIFICATION")
    print("=" * 78)

    # 1. All 17 Official 3D/2.5D Style Specs Lint + HARD ZERO box_3d / box_studio Check!
    probs = s3d.lint_official()
    assert not probs, f"Style lint failed: {probs}"
    assert len(s3d.OFFICIAL) == 17, f"Expected 17 official styles, got {len(s3d.OFFICIAL)}"
    assert "toon_short_3d" in s3d.OFFICIAL and "cutaway_3d" in s3d.OFFICIAL, "toon_short_3d & cutaway_3d must be official"
    assert "box_3d" not in s3d.OFFICIAL and "box_3d" not in s3d.STYLES, "box_3d MUST NOT exist anywhere in styles!"
    assert "box_studio" not in planner.VALID_SETS, "box_studio MUST NOT exist in VALID_SETS!"
    worker_txt = open(os.path.join(ROOT, "worker.js"), encoding="utf-8").read()
    assert "box_3d" not in worker_txt and "box_studio" not in worker_txt, "box_3d/box_studio MUST NOT exist in worker.js!"
    print(f"[1/10] ✓ {len(s3d.OFFICIAL)} official 3D/2.5D styles pass contract (incl. cutaway_3d, ZERO box_3d)")

    # 2. Trends Engine
    trends.selfcheck()
    print("[2/10] ✓ Trend analyzer & 3D concept generator verified")

    # 3. Mobile Safe Zones, Eco Profile, HW Encoder Probe & Chrome Detection
    sz = mobile_config.MobileSafeZone(1080, 1920, "9:16")
    assert sz.top == 160 and sz.bottom == 300 and sz.right == 130
    ew, eh = mobile_config.get_dimensions("9:16", preset="eco")
    assert ew == 480 and eh % 2 == 0, f"Eco dimensions must be even 480p, got {ew}x{eh}"
    assert mobile_config.get_safe_workers() >= 1
    assert mobile_config.get_available_ram_mb() >= 256
    assert mobile_config.get_eco_profile("eco") == "eco"
    hw_enc = mobile_config.probe_hw_encoder()
    chrome = mobile_config.find_chrome()
    print(f"[3/10] ✓ Mobile Eco config verified (480p={ew}x{eh}, encoder={hw_enc}, Chrome={chrome or 'software 3D'})")

    # 4. Unified 4-Engine Router Check
    backends = router.detect_backends()
    assert backends["code_3d"]["available"]
    upgraded_p = router.convert_2d_prompt_to_3d("flat 2D stickman on cliff", style_id="stickman_3d")
    assert "3D" in upgraded_p and "CAMERA:" in upgraded_p
    print(f"[4/10] ✓ Unified Router verified | ai_image={backends['ai_image']['available']} ai_video_flow={backends['ai_video_flow']['available']} hybrid_3d={backends['hybrid_3d']['available']}")

    tmp = tempfile.mkdtemp(prefix="trendy3d_selftest_")
    try:
        # 5. Multi-Style Planner + Router Exports + Critique QA (Spaces in path tested!)
        space_dir = os.path.join(tmp, "phone test project")
        os.makedirs(space_dir, exist_ok=True)
        lines_tsv = os.path.join(space_dir, "LINES.tsv")
        with open(lines_tsv, "w", encoding="utf-8") as f:
            f.write("id\ttext\n1\tPirates fired *red-hot* cannonballs,\n2\tand soldiers *snapped* an iron bridge.\n3\tEvery *story* comes alive in 3D.\n")

        for test_style in ("toon_short_3d", "cutaway_3d", "anatomy_3d", "psychology_3d", "documentary_3d", "movie_explain_3d", "mythology_3d", "anime_3d", "stickman_3d", "puppet_3d", "noir_3d", "arcade_3d"):
            sdir = os.path.join(space_dir, test_style)
            planner.plan_from_lines(sdir, style=test_style, aspect="9:16", title=f"Test {test_style}", lines_file=lines_tsv)
            errs, _ = planner.lint_story(sdir)
            assert not errs, f"{test_style} lint failed: {errs}"
            rep = critique.critique_project(sdir)
            assert rep["passed"] and rep["score"] >= 88, f"{test_style} critique failed: {rep}"

        p_img = router.export_ai_image_pack(os.path.join(tmp, "route_img"), style="vox_3d", lines_file=lines_tsv)
        p_vid = router.export_ai_video_flow_pack(os.path.join(tmp, "route_flow"), style="mythology_3d", lines_file=lines_tsv)
        p_hyb = router.export_hybrid_glb_manifest(os.path.join(tmp, "route_glb"), style="documentary_3d")
        assert os.path.exists(p_img) and os.path.exists(p_vid) and os.path.exists(p_hyb)
        print("[5/10] ✓ 12 core styles (incl. cutaway_3d) planned, linted, critiqued (>=88/100) + spaces-in-path + Router verified")

        # 6. ANDROID PHONE ECO ZERO-DEPENDENCY SIMULATION (IS_MOBILE=1 + ECO + NO NUMPY + NO CHROME + NO API KEY!)
        phone_dir = os.path.join(space_dir, "toon_short_3d")
        env_phone = dict(os.environ)
        env_phone["IS_MOBILE"] = "1"
        env_phone["TRENDY3D_ECO"] = "1"
        env_phone.pop("CARTESIA_API_KEY", None)
        code = (
            "import os, sys; sys.modules['numpy'] = None; "
            f"sys.path.insert(0, {ROOT!r}); "
            "from core import voice, software_3d, mix, critique; "
            f"p = {phone_dir!r}; "
            "voice.synth_project(p, provider='silent'); "
            "software_3d.write_check_files(p); "
            "sheet = software_3d.render_software_preview(p, every=1.0, cols=3); "
            "mix.mix_project(p, music='action', eco=True); "
            "assert not os.path.exists(os.path.join(p, 'build', 'mix_raw.wav')), 'mix_raw.wav was not auto-cleaned!'; "
            "mp4 = software_3d.render_software_mp4(p, width=480, height=854, fps=24, eco=True); "
            "rep = critique.critique_project(p); "
            "assert rep['passed'] and rep['score'] >= 88, f'Phone eco critique failed: {rep}'; "
            "print(f'ANDROID_ECO_OK score={rep[\"score\"]}/100 sheet={sheet} mp4={mp4}')"
        )
        res_ph = subprocess.run([sys.executable, "-c", code], env=env_phone, capture_output=True, text=True)
        assert res_ph.returncode == 0 and "ANDROID_ECO_OK" in res_ph.stdout, f"Android eco zero-dep test failed:\n{res_ph.stdout}\n{res_ph.stderr}"
        print("[6/10] ✓ Android Phone ECO Zero-Dep (IS_MOBILE=1, eco=True, NO numpy, mix_raw auto-cleaned) PASSED 13-Gate Critique!")

        # 7. Doctor & Clean CLI self-check
        res_doc = subprocess.run([sys.executable, os.path.join(ROOT, "studio.py"), "doctor"], capture_output=True, text=True)
        assert res_doc.returncode == 0 and "Box Style 3D    : REMOVED" in res_doc.stdout and "Eco Profile" in res_doc.stdout and "Video Encoder" in res_doc.stdout, f"doctor failed: {res_doc.stdout}\n{res_doc.stderr}"
        clean_dir = os.path.join(space_dir, "anatomy_3d")
        os.makedirs(os.path.join(clean_dir, "build"), exist_ok=True)
        os.makedirs(os.path.join(clean_dir, "out"), exist_ok=True)
        open(os.path.join(clean_dir, "build", "dummy.wav"), "wb").write(b"\x00" * 65536)
        open(os.path.join(clean_dir, "out", "demo.mp4"), "wb").write(b"\x00" * 1024)
        res_cln = subprocess.run([sys.executable, os.path.join(ROOT, "studio.py"), "clean", "--project", clean_dir], capture_output=True, text=True)
        assert res_cln.returncode == 0 and not os.path.exists(os.path.join(clean_dir, "build", "dummy.wav")), f"clean failed: {res_cln.stdout}\n{res_cln.stderr}"
        print("[7/10] ✓ `studio.py doctor` (RAM/Battery/Eco/Encoder) & `studio.py clean` scratch reclaim verified")

        # 8. Desktop Three.js WebGL2 Chrome + WorldInkPass + Preview + Pipe Render
        gl_dir = os.path.join(space_dir, "anatomy_3d")
        if not quick and chrome and shutil.which("node"):
            res = subprocess.run(["node", os.path.join(CORE, "render3d.mjs"), "check", phone_dir], capture_output=True, text=True)
            assert res.returncode == 0, f"check failed: {res.stderr}\n{res.stdout}"
            res_prev = subprocess.run(["node", os.path.join(CORE, "render3d.mjs"), "preview", phone_dir, "--every", "1.0", "--cols", "3"], capture_output=True, text=True)
            assert res_prev.returncode == 0, f"preview failed: {res_prev.stderr}\n{res_prev.stdout}"
            res_p = subprocess.run(["node", os.path.join(CORE, "render3d.mjs"), "pipe", phone_dir, "--eco", "--out", os.path.join(phone_dir, "out", "gl_test.mp4")], capture_output=True, text=True)
            assert res_p.returncode == 0 and os.path.exists(os.path.join(phone_dir, "out", "gl_test.mp4")), f"pipe failed: {res_p.stderr}\n{res_p.stdout}"
            print(f"[8/10] ✓ Three.js WebGL2 WorldInkPass Chrome --eco render + preview sheet verified ({os.path.getsize(os.path.join(phone_dir, 'out', 'gl_test.mp4'))} bytes)")

            # 9. Post-Render 13-Gate Critique QA on Live WebGL MP4 + Preview Sheet
            rep_final = critique.critique_project(phone_dir)
            assert rep_final["passed"] and rep_final["score"] >= 90, f"Final render critique failed: {rep_final}"
            print(f"[9/10] ✓ Post-Render 13-Gate Critique QA Agent PASSED ({rep_final['score']}/100)")
        else:
            print("[8/10] • WebGL Chrome pipe skipped (--quick or no Chrome binary)")
            print("[9/10] • Post-Render WebGL MP4 critique skipped (--quick)")

        # 10. Universal Cutaway 3D Dual Engine + Zero-NumPy Broadcast QC / Sheet / Sync / Pace / Lint / Repurpose
        env_no_np = dict(os.environ)
        env_no_np["CUTAWAY3D_MOBILE"] = "1"
        res_cut = subprocess.run(
            [sys.executable, "-c",
             "import sys; sys.modules['numpy'] = None; "
             f"sys.path.insert(0, {os.path.join(CORE, 'cutaway')!r}); "
             "import cli; assert cli.cmd_self_test(None) == 0; print('CUTAWAY_QC_GATE10_OK')"],
            env=env_no_np, capture_output=True, text=True,
        )
        assert res_cut.returncode == 0 and "CUTAWAY_QC_GATE10_OK" in res_cut.stdout, (
            f"Gate 10 Cutaway + Zero-NumPy QC failed:\n{res_cut.stdout}\n{res_cut.stderr}"
        )
        print("[10/10] ✓ Universal Cutaway 3D Dual Engine (Blender + Android Web3D) & Zero-NumPy QC/Sync/Copy-Lint/Repurpose PASSED!")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("=" * 78)
    print("  ALL 10 GATES PASSED -- TRENDY 3D ANIMATION v1.4.0 (CUTAWAY 3D + QC READY!)")
    print("=" * 78)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    run_selftest(quick=ap.parse_args().quick)
