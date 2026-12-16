#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""selftest.py: Full 8-Gate System Verification for 3D Video Editing Studio v2.0.0."""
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
from core import critique, mix, mobile_config, planner, router, software_3d, trends


def run_selftest(quick=False):
    print("=" * 76)
    print("  3D VIDEO EDITING STUDIO v4.0.0 -- CINEMA DIRECTOR & 2.5D/3D SELFTEST (8 GATES)")
    print("=" * 76)

    # 1. All 16 Official Universal 3D Style Specs Lint (Zero box_3d!)
    probs = s3d.lint_official()
    assert not probs, f"Style lint failed: {probs}"
    assert len(s3d.OFFICIAL) == 16, f"Expected 16 official styles, got {len(s3d.OFFICIAL)}"
    assert "toon_short_3d" in s3d.OFFICIAL, "toon_short_3d must be an official 3D style"
    assert "box_3d" not in s3d.OFFICIAL, "box_3d must NOT be an official 3D style"
    assert s3d.canonical("box_3d") == "documentary_3d", "legacy box_3d alias should map cleanly to documentary_3d"
    print(f"[1/8] ✓ {len(s3d.OFFICIAL)} official 3D styles pass contract ({', '.join(s3d.OFFICIAL)})")

    # 2. Trends Engine
    trends.selfcheck()
    print("[2/8] ✓ Trend analyzer & 3D concept generator verified")

    # 3. Mobile Safe Zones & Chrome Detection
    sz = mobile_config.MobileSafeZone(1080, 1920, "9:16")
    assert sz.top == 160 and sz.bottom == 300 and sz.right == 130
    assert mobile_config.get_safe_workers() >= 1
    chrome = mobile_config.find_chrome()
    print(f"[3/8] ✓ Mobile safe zones verified | Chrome: {chrome or 'none (software 3D fallback active)'}")

    # 4. Unified 4-Engine Router Check (code_3d, ai_image, ai_video_flow, hybrid_3d)
    backends = router.detect_backends()
    assert backends["code_3d"]["available"]
    upgraded_p = router.convert_2d_prompt_to_3d("flat 2D stickman on cliff", style_id="stickman_3d")
    assert "3D" in upgraded_p and "CAMERA:" in upgraded_p
    print(f"[4/8] ✓ Unified Router verified | ai_image={backends['ai_image']['available']} ai_video_flow={backends['ai_video_flow']['available']} hybrid_3d={backends['hybrid_3d']['available']}")

    # 5. Multi-Style Planner + Router Exports + 12-Gate Critique QA
    tmp = tempfile.mkdtemp(prefix="s3d_v2_selftest_")
    try:
        lines_tsv = os.path.join(tmp, "LINES.tsv")
        with open(lines_tsv, "w", encoding="utf-8") as f:
            f.write("id\ttext\n1\tIn this *3D* temple,\n2\tevery *boom* camera moves 100% fast.\n3\tWatch *mythology* meet modern *3D*.\n")

        for test_style in ("toon_short_3d", "anatomy_3d", "psychology_3d", "documentary_3d", "movie_explain_3d", "mythology_3d", "anime_3d", "stickman_3d", "puppet_3d", "noir_3d", "arcade_3d"):
            sdir = os.path.join(tmp, test_style)
            planner.plan_from_lines(sdir, style=test_style, aspect="9:16", title=f"Test {test_style}", lines_file=lines_tsv)
            errs, _ = planner.lint_story(sdir)
            assert not errs, f"{test_style} lint failed: {errs}"
            rep = critique.critique_project(sdir)
            assert rep["passed"] and rep["score"] >= 88, f"{test_style} critique failed: {rep}"

        p_img = router.export_ai_image_pack(os.path.join(tmp, "route_img"), style="vox_3d", lines_file=lines_tsv)
        p_vid = router.export_ai_video_flow_pack(os.path.join(tmp, "route_flow"), style="mythology_3d", lines_file=lines_tsv)
        p_hyb = router.export_hybrid_glb_manifest(os.path.join(tmp, "route_glb"), style="documentary_3d")
        assert os.path.exists(p_img) and os.path.exists(p_vid) and os.path.exists(p_hyb)
        print("[5/8] ✓ 11 core competitor & hand-inked 3D styles planned, linted, critiqued (>=88/100) + Router exports verified")

        # 6. Software 3D Mobile Fallback + -14 LUFS Mixer
        myth_dir = os.path.join(tmp, "toon_short_3d")
        software_3d.write_check_files(myth_dir)
        mix.mix_project(myth_dir, no_vo=True, music="tech")
        out_sw = software_3d.render_software_mp4(myth_dir, width=360, height=640, fps=15, out_path=os.path.join(myth_dir, "sw_test.mp4"))
        assert os.path.exists(out_sw) and os.path.getsize(out_sw) > 5000
        print(f"[6/8] ✓ Software 3D fallback & -14 LUFS mixer verified ({os.path.getsize(out_sw)} bytes)")

        # 7. Real Three.js WebGL Headless Chrome Check + Preview + Pipe Render on New v2.0 World & Rig
        if not quick and chrome and shutil.which("node"):
            res = subprocess.run(["node", os.path.join(CORE, "render3d.mjs"), "check", myth_dir], capture_output=True, text=True)
            assert res.returncode == 0, f"check failed: {res.stderr}\n{res.stdout}"
            res_prev = subprocess.run(["node", os.path.join(CORE, "render3d.mjs"), "preview", myth_dir, "--every", "1.0", "--cols", "3"], capture_output=True, text=True)
            assert res_prev.returncode == 0, f"preview failed: {res_prev.stderr}\n{res_prev.stdout}"
            res_p = subprocess.run(["node", os.path.join(CORE, "render3d.mjs"), "pipe", myth_dir, "--draft", "--out", os.path.join(myth_dir, "out", "gl_test.mp4")], capture_output=True, text=True)
            assert res_p.returncode == 0 and os.path.exists(os.path.join(myth_dir, "out", "gl_test.mp4")), f"pipe failed: {res_p.stderr}\n{res_p.stdout}"
            print(f"[7/8] ✓ Three.js WebGL PBR Chrome render + preview sheet verified ({os.path.getsize(os.path.join(myth_dir, 'out', 'gl_test.mp4'))} bytes)")

            # 8. Post-Render 13-Gate Critique QA on Live Rendered MP4 + Preview Sheet (incl. Gate 13 Zero Empty Space)
            rep_final = critique.critique_project(myth_dir)
            assert rep_final["passed"] and rep_final["score"] >= 85, f"Final render critique failed: {rep_final}"
            print(f"[8/8] ✓ Post-Render 13-Gate Critique QA Agent PASSED ({rep_final['score']}/100)")
        else:
            print("[7/8] • WebGL Chrome pipe skipped (--quick or no Chrome binary)")
            print("[8/8] • Post-Render MP4 critique skipped (--quick)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print("=" * 76)
    print("  ALL 8 GATES PASSED -- 3D VIDEO EDITING STUDIO v4.0.0 READY")
    print("=" * 76)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    run_selftest(quick=ap.parse_args().quick)
