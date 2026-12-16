"""
DeepDoc v3.0.0 Automated Pre-Release & Phone-Parity Regression Test Suite (`engine.py self-test`).

Catches EVERY common "dummy error" BEFORE anything reaches Android Phone or Desktop users:
  1. Doctor & 14 bundled flat static-bold fonts (Desktop + DEEPDOC_MOBILE=1 Android simulation)
  2. Strict DeepX MCP schema validator (zero illegal keys, zero retired models, integer duration,
     Wave-2 signature-grouped <= 5 micro-batches in Agent Mode, no references+start_frame collision)
  3. Google AI Studio / Gemini TTS sanity check (zero [square brackets], zero UI banner spoken aloud)
  4. Pure-PIL `palette-extract` & no-numpy `consistency_audit` fallback (minimal Android Termux safety)
  5. Live End-to-End Scenario A: Android Phone (`DEEPDOC_MOBILE=1`) + path WITH SPACES + 9:16 +
     Hindi Devanagari + `sunlit_2d_illustrated` + `cinema_story` + `vo_beat_sync` + `--no-bgm --no-sfx` +
     `--cta` -> 18/18 QA -> REAL FFmpeg render -> Lock-5 `verify-output` PASS
  6. Live End-to-End Scenario B: CPU `libx264` (`DEEPDOC_FORCE_CPU=1`) + path WITH SPACES + 16:9 +
     English/Hinglish + `cinematic_2d` + `editorial_25d` + bundled BGM & SFX -> 18/18 QA ->
     REAL FFmpeg render -> Lock-5 `verify-output` PASS
  7. Live Scenario C: `image_plus_video` + `photoreal_cinematic` + `anidoc_cinema` -> 18/18 QA +
     both Agent & Standard DeepX schema verification.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List

from PIL import Image, ImageDraw  # type: ignore

from core import consistency_audit as ca_mod
from core.credentials import (
    clear_saved_credentials,
    get_api_key,
    get_credentials_path,
    get_credentials_status,
    get_saved_default_voice,
    save_api_key,
)
from core.deepx_bridge import build_deepx_batch_plan, build_deepx_setup_checklist, classify_deepx_error, verify_downloaded_media
from core.motion_graphics import build_smooth_vzoom_filter
from core.niches import list_niches, list_visual_styles
from core.platform_env import (
    extract_reference_palette,
    get_mobile_render_profile,
    run_environment_doctor,
)
from core.prompt_architect import build_prompt_pack, sanitize_prompt_anti_dummy_error
from core.render_pipeline import (
    _escape_ffmpeg_filter_path,
    _prepare_cached_still_for_ffmpeg,
    build_master_timeline,
    execute_render,
    run_12_gate_qa,
    verify_rendered_output,
)
from core.script_agent import audit_story_script, run_script_agent
from core.voice_director import (
    _align_clauses_to_spans,
    _align_tokens_dp_detailed,
    _clean_asr_hallucinations,
    _parse_cartesia_sse_stream,
    _parse_vtt_word_tuples,
    _remap_time_after_cuts,
    _resolve_cartesia_voice_id,
    _tighten_internal_pauses_inplace,
    format_google_ai_studio_script,
)

BANNED_DEEPX_KEYS = {
    "strict_reference_lock",
    "auto_fallback_model",
    "start_frame",
    "mode",
    "fallback_prompt_no_real_names",
}
RETIRED_MODELS = ("Veo 3.1 - Fast", "Veo 3.1 - Quality", "Omni 1.1 Flash")


def _make_test_image(path: Path, size: tuple[int, int], rgb_top: tuple[int, int, int], rgb_bot: tuple[int, int, int], seed: int) -> None:
    w, h = size
    im = Image.new("RGB", (w, h), rgb_top)
    dr = ImageDraw.Draw(im)
    dr.rectangle([0, h // 2, w, h], fill=rgb_bot)
    # Distinct geometric marker per scene so MD5 hashes are unique (zero false duplicate flag)
    cx = int(w * (0.25 + ((seed * 17) % 50) / 100.0))
    cy = int(h * (0.30 + ((seed * 13) % 40) / 100.0))
    r = max(24, min(w, h) // 10)
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(240, 227, 168), outline=(62, 84, 46), width=5)
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, format="JPEG", quality=88)


def _make_test_voiceover(path: Path, dur_sec: float) -> None:
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise RuntimeError("ffmpeg binary missing for self-test")
    path.parent.mkdir(parents=True, exist_ok=True)
    # Audible soft sine-modulated speech-band tone so ebur128 loudness & audio duration checks are realistic
    subprocess.run(
        [
            ffmpeg_bin, "-y", "-v", "error",
            "-f", "lavfi", "-i", f"sine=frequency=220:sample_rate=48000:duration={dur_sec:.2f}",
            "-af", "volume=-16dB",
            "-c:a", "libmp3lame", "-b:a", "160k",
            str(path),
        ],
        check=True,
    )


def _validate_deepx_plan_schema(plan: Dict[str, Any], expect_agent: bool, expect_strict_micro: bool = False) -> List[str]:
    errs: List[str] = []
    raw_txt = json.dumps(plan)
    for bad_m in RETIRED_MODELS:
        if bad_m in raw_txt:
            errs.append(f"Retired model found in plan: {bad_m}")

    passes = plan.get("passes") or {}
    img_jobs = passes.get("pass_2_images_and_keyframes") or []
    vid_jobs = passes.get("pass_3_hero_videos") or []

    if expect_agent:
        if expect_strict_micro:
            if not plan.get("signature_grouped_micro_batches"):
                errs.append("Strict Agent plan missing signature_grouped_micro_batches=True")
        else:
            if not plan.get("fast_single_session_wave2"):
                errs.append("Fast Agent plan missing fast_single_session_wave2=True")
        for j in img_jobs:
            if j.get("tool") == "deepx_generate":
                args = j.get("args") or {}
                bad_keys = set(args.keys()) & BANNED_DEEPX_KEYS
                if bad_keys:
                    errs.append(f"Illegal deepx_generate keys: {sorted(bad_keys)}")
                if int(args.get("wait_seconds", 0)) > 45:
                    errs.append(f"wait_seconds > 45: {args.get('wait_seconds')}")
                if expect_strict_micro:
                    if j.get("wave") == 2 and int(j.get("count", 0)) > 6:
                        errs.append(f"Strict Agent Wave-2 micro-batch exceeded cap: {j.get('count')}")
                else:
                    if j.get("wave") == 2:
                        if int(j.get("count", 0)) > 24:
                            errs.append(f"Fast Agent Wave-2 batch exceeded 24: {j.get('count')}")
                        if args.get("character_names") != []:
                            errs.append(f"Fast Agent Wave-2 must set character_names=[] to avoid modal hang, got {args.get('character_names')}")
                        if args.get("download") is not False:
                            errs.append(f"Fast Agent Wave-2 should set download=False for 1-shot =s0 harvest")
        for vj in vid_jobs:
            args = vj.get("args") or {}
            bad_keys = set(args.keys()) & BANNED_DEEPX_KEYS
            if bad_keys:
                errs.append(f"Illegal deepx_generate video keys: {sorted(bad_keys)}")
            if not isinstance(args.get("duration"), int):
                errs.append(f"deepx_generate video duration must be int, got {type(args.get('duration'))}")
    else:
        for vj in vid_jobs:
            for item in (vj.get("args") or {}).get("items") or []:
                if item.get("start_frame") and item.get("references"):
                    errs.append("Standard flow_generate_video combined start_frame with references!")
    return errs


def run_release_self_test(manifest: Dict[str, Any], assets_root: Path | None = None) -> Dict[str, Any]:
    """Execute full pre-release regression suite across Phone & Desktop modes."""
    checks: List[Dict[str, Any]] = []
    old_mobile = os.environ.get("DEEPDOC_MOBILE")
    old_cpu = os.environ.get("DEEPDOC_FORCE_CPU")

    def _restore_env() -> None:
        if old_mobile is None:
            os.environ.pop("DEEPDOC_MOBILE", None)
        else:
            os.environ["DEEPDOC_MOBILE"] = old_mobile
        if old_cpu is None:
            os.environ.pop("DEEPDOC_FORCE_CPU", None)
        else:
            os.environ["DEEPDOC_FORCE_CPU"] = old_cpu

    try:
        # 1. Doctor & Mobile Shield Check (incl. Desktop vs Mobile Whisper & vzoom yuv444p/yuv420p filters)
        os.environ.pop("DEEPDOC_MOBILE", None)
        doc_desk = run_environment_doctor(assets_root=assets_root)
        desk_prof = get_mobile_render_profile("1080p")
        vf_desk = build_smooth_vzoom_filter("push_in", 1080, 1920, 30, 2.5, oversample=1.6)
        os.environ["DEEPDOC_MOBILE"] = "1"
        doc_mob = run_environment_doctor(assets_root=assets_root)
        mob_prof = get_mobile_render_profile("1080p")
        vf_mob = build_smooth_vzoom_filter("push_in", 1080, 1920, 30, 2.5, oversample=1.35)
        c1_ok = (
            bool(doc_desk.get("ready"))
            and bool(doc_mob.get("android_mobile_mode"))
            and doc_mob.get("bundled_fonts_ok") == "14/14"
            and doc_mob.get("resolved_devanagari_caption_font") == "Noto Sans Devanagari"
            and doc_mob.get("resolved_latin_caption_font") == "Manrope"
            and int(mob_prof["workers"]) <= 2
            and float(mob_prof["oversample"]) <= 1.35
            and int(mob_prof["xfade_chunk_max"]) <= 5
            and tuple(mob_prof["whisper_models"]) == ("base", "tiny")
            and tuple(desk_prof["whisper_models"]) == ("base", "small", "tiny")
            and "yuv444p" in vf_desk
            and "yuv444p" not in vf_mob
            and "fast_bilinear" in vf_mob
            and "bicubic" in vf_mob
        )
        checks.append({
            "id": "T1_DOCTOR_AND_MOBILE_SHIELD",
            "passed": c1_ok,
            "detail": f"fonts={doc_mob.get('bundled_fonts_ok')}, dev_font={doc_mob.get('resolved_devanagari_caption_font')}, mob_workers={mob_prof['workers']}, oversample={mob_prof['oversample']}, whisper_mob={mob_prof['whisper_models']}",
        })

        # 2. Google AI Studio / Gemini TTS Format Guard + Cartesia v2025 Cloned-Voice Lookup Guard
        fmt = format_google_ai_studio_script("सिर्फ़ तीस सेकंड में सब कुछ बदल गया। कभी हार मत मानना।", language="hindi")
        vd_src = (Path(__file__).resolve().parent.parent / "core" / "voice_director.py").read_text(encoding="utf-8")
        import urllib.request as _ur
        orig_urlopen = _ur.urlopen
        try:
            class _FakeResp:
                def __enter__(self):
                    return self
                def __exit__(self, *a):
                    return False
                def read(self):
                    return json.dumps({
                        "data": [
                            {"id": "11111111-2222-3333-4444-555555555555", "name": "Public Narrator Clone", "is_owner": False},
                            {"id": "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee", "name": "MyNarratorClone", "is_owner": True},
                        ]
                    }).encode("utf-8")
            _ur.urlopen = lambda req, timeout=8: _FakeResp()  # type: ignore[assignment]
            resolved_cloned = _resolve_cartesia_voice_id("mynarratorclone", "sk_test_dummy")
        finally:
            _ur.urlopen = orig_urlopen  # type: ignore[assignment]
        # Verify Urdu/Arabic->Devanagari cross-script DP alignment, repetition stripper, and banded DP (>4200 cells)
        urdu_asr = [
            ("ارغف", 0.0, 0.25), ("نے", 0.25, 0.36), ("college", 0.36, 0.66), ("canteen", 0.66, 1.14),
            ("میں", 1.14, 1.34), ("سب", 1.34, 1.64), ("کے", 1.64, 1.78), ("سامنے", 1.78, 2.18),
            ("بھا", 2.20, 2.22), ("بھا", 2.22, 2.24), ("بھا", 2.24, 2.26), ("بھا", 2.26, 2.28), ("بھا", 2.28, 2.30),
        ]
        cleaned_asr = _clean_asr_hallucinations(urdu_asr)
        hi_toks = ["आरव", "ने", "कॉलेज", "कैंटीन", "में", "सब", "के", "सामने"]
        _, urdu_ratio, urdu_q = _align_tokens_dp_detailed(hi_toks, cleaned_asr, 2.30)
        # Long unanchored gap (>80 words -> >6400 cells, previously bailed out at 4200!)
        long_ref = [f"kahaani{k}" for k in range(85)]
        long_asr = [(f"khani{k}", k * 0.25, (k + 1) * 0.25) for k in range(85)]
        _, long_ratio, long_q = _align_tokens_dp_detailed(long_ref, long_asr, 21.5)
        whisper_sync_ok = (
            len(cleaned_asr) == 9
            and urdu_ratio >= 0.85
            and long_ratio >= 0.90
            and min(long_q) >= 0.85
        )
        # Verify Cartesia SSE native word_timestamps parser (zero-Whisper phone sync!)
        import base64 as _b64
        mock_pcm = b"\x01\x02" * 64
        mock_sse = (
            f'data: {{"type":"chunk","data":"{_b64.b64encode(mock_pcm).decode("ascii")}"}}\n\n'
            'data: {"type":"timestamps","word_timestamps":{"words":["Aarav","bhaaga","station"],"start":[0.05,0.38,0.82],"end":[0.34,0.78,1.25]}}\n\n'
            'data: [DONE]\n'
        )
        sse_pcm, sse_words = _parse_cartesia_sse_stream(mock_sse)
        sse_ok = (
            sse_pcm == mock_pcm
            and len(sse_words) == 3
            and sse_words[1]["word"] == "bhaaga"
            and sse_words[1]["start"] == 0.38
        )
        # Verify Acoustic Pause-Energy DP handles mismatched clause/span counts monotonically (4GB phones without Whisper!)
        toks_4c = [
            "Ek", "din", "sab", "badla.",
            "Usne", "gate", "khola.",
            "Andar", "andhera", "tha.",
            "Tabhi", "roshni", "hui.",
        ]
        spans_7 = [(0.0, 0.9), (1.1, 1.8), (2.3, 3.2), (3.4, 4.1), (4.6, 5.5), (5.7, 6.4), (6.9, 7.9)]
        dp_4v7 = _align_clauses_to_spans(toks_4c, spans_7)
        spans_2 = [(0.0, 3.6), (4.1, 7.8)]
        dp_4v2 = _align_clauses_to_spans(toks_4c, spans_2)
        remap_t = _remap_time_after_cuts(2.50, 0.15, [(1.00, 1.80)], 5.0)
        clause_dp_ok = (
            len(dp_4v7) == len(toks_4c)
            and all(dp_4v7[i]["start"] >= dp_4v7[i - 1]["start"] for i in range(1, len(dp_4v7)))
            and dp_4v7[4]["start"] >= 2.25
            and len(dp_4v2) == len(toks_4c)
            and all(dp_4v2[i]["start"] >= dp_4v2[i - 1]["start"] for i in range(1, len(dp_4v2)))
            and abs(remap_t - 1.55) <= 0.002
        )
        # Verify Private Save-Once Local API Key Vault (~/.deepdoc/credentials.json, 0600, masked status, zero leaks!)
        old_cfg_dir = os.environ.get("DEEPDOC_CONFIG_DIR")
        old_cart_env = os.environ.get("CARTESIA_API_KEY")
        vault_ok = False
        try:
            with tempfile.TemporaryDirectory(prefix="deepdoc_vault_test_") as vtmp:
                os.environ["DEEPDOC_CONFIG_DIR"] = vtmp
                os.environ.pop("CARTESIA_API_KEY", None)
                fake_secret = "sk_fake_vault_test_9876543210"
                sv = save_api_key("cartesia", fake_secret, default_voice="my_narrator")
                got_k, got_src = get_api_key("cartesia")
                got_v = get_saved_default_voice("cartesia")
                st_info = get_credentials_status()
                v_path = get_credentials_path()
                perm_ok = True if os.name == "nt" else ((v_path.stat().st_mode & 0o777) == 0o600)
                st_json = json.dumps(st_info)
                cl = clear_saved_credentials("cartesia")
                after_k, after_src = get_api_key("cartesia")
                vault_ok = (
                    bool(sv.get("saved"))
                    and fake_secret not in json.dumps(sv)
                    and fake_secret not in st_json
                    and got_k == fake_secret
                    and got_src == "saved_vault"
                    and got_v == "my_narrator"
                    and perm_ok
                    and bool(cl.get("cleared"))
                    and after_k == ""
                    and after_src == "none"
                )
        finally:
            if old_cfg_dir is None:
                os.environ.pop("DEEPDOC_CONFIG_DIR", None)
            else:
                os.environ["DEEPDOC_CONFIG_DIR"] = old_cfg_dir
            if old_cart_env is None:
                os.environ.pop("CARTESIA_API_KEY", None)
            else:
                os.environ["CARTESIA_API_KEY"] = old_cart_env

        c2_ok = (
            "[" not in fmt["script_box_text"]
            and "====" not in fmt["script_box_text"]
            and bool(fmt["style_instructions"])
            and '["formatted_script"]' not in vd_src
            and resolved_cloned == "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
            and whisper_sync_ok
            and sse_ok
            and clause_dp_ok
            and vault_ok
        )
        checks.append({
            "id": "T2_GEMINI_AISTUDIO_CARTESIA_AND_WHISPER_SYNC_GUARD",
            "passed": c2_ok,
            "detail": f"no_square_brackets={'[' not in fmt['script_box_text']}, cartesia_v2025_ok={resolved_cloned == 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'}, vault_ok={vault_ok}, sse_ok={sse_ok}, clause_dp_ok={clause_dp_ok}, urdu_dp={urdu_ratio:.2f}, banded_85w={long_ratio:.2f}",
        })

        with tempfile.TemporaryDirectory(prefix="deepdoc_selftest_") as tmp_root:
            root_p = Path(tmp_root)

            # 3. Pure-PIL palette-extract + no-numpy consistency_audit + G18 Palette Preservation + 2K Pillow Pre-Scale Cache
            ref_a = root_p / "ref_a.jpg"
            ref_b = root_p / "ref_b.jpg"
            big_2k = root_p / "big_2k_still.jpg"
            _make_test_image(ref_a, (360, 640), (146, 206, 232), (194, 229, 178), 1)
            _make_test_image(ref_b, (360, 640), (240, 227, 168), (174, 166, 106), 2)
            _make_test_image(big_2k, (1530, 2720), (146, 206, 232), (194, 229, 178), 3)
            pal = extract_reference_palette([ref_a, ref_b], palette_id="PALETTE_SELFTEST")
            orig_np = ca_mod.HAS_NP
            try:
                ca_mod.HAS_NP = False
                with Image.open(ref_a) as im_a, Image.open(ref_b) as im_b:
                    sig_a = ca_mod._compute_image_signature(im_a)
                    sig_b = ca_mod._compute_image_signature(im_b)
                sc_pil, _ = ca_mod._score_against_baseline(sig_a, sig_b["hist"], sig_b["warmth"], sig_b["mean_luma"], sig_b["mean_sat"])
            finally:
                ca_mod.HAS_NP = orig_np

            # Verify G18 palette preservation even on >2500-char 2-character prompts (both Unified Palette & Palette forms)
            filler = " Detailed warm sunlit village courtyard architecture and hand-painted wooden doorway textures." * 28
            long_p1 = f"#001_scene_001 @CHAR_01 and @CHAR_02 speak warmly.{filler} Unified Palette [PALETTE_SELFTEST]: shadow #1A2B3C, accent #E5A93B. Match @STYLE_REF_01. — STRICTLY NO text"
            long_p2 = f"#002_scene_002 @CHAR_01 walks past lanterns.{filler} Palette [PALETTE_SELFTEST]: shadow #1A2B3C, accent #E5A93B. Match @STYLE_REF_01. — STRICTLY NO text"
            san1, _ = sanitize_prompt_anti_dummy_error(long_p1, lip_sync=False, has_character=True)
            san2, _ = sanitize_prompt_anti_dummy_error(long_p2, lip_sync=False, has_character=True)
            g18_preserved = (
                "PALETTE_SELFTEST" in san1
                and "@STYLE_REF_01" in san1
                and "PALETTE_SELFTEST" in san2
                and "@STYLE_REF_01" in san2
            )

            # Verify motivated night/rain flashback threshold (54.0 vs 62.0) prevents false regeneration flags
            proj_dark = root_p / "dark_flashback_audit"
            _make_test_image(proj_dark / "media" / "masters" / "STYLE_REF_01.jpg", (360, 640), (200, 215, 225), (185, 210, 165), 1)
            _make_test_image(proj_dark / "media" / "clips" / "001_scene_001.jpg", (360, 640), (195, 212, 222), (180, 206, 162), 2)
            _make_test_image(proj_dark / "media" / "clips" / "002_scene_002.jpg", (360, 640), (198, 214, 220), (182, 208, 164), 3)
            _make_test_image(proj_dark / "media" / "clips" / "003_scene_003.jpg", (360, 640), (75, 92, 118), (62, 78, 95), 4)
            dark_pkg = {
                "topic": "Night Rain Audit",
                "visual_style": "sunlit_2d_illustrated",
                "generation_pipeline": "image_only",
                "aspect_ratio": "9:16",
                "character_bible": [],
                "environment_library": [],
                "beats": [
                    {"beat_index": 1, "expected_filename": "001_scene_001.jpg", "media_role": "vzoom_image", "lighting_mood": "sunlit morning"},
                    {"beat_index": 2, "expected_filename": "002_scene_002.jpg", "media_role": "vzoom_image", "lighting_mood": "sunlit morning"},
                    {"beat_index": 3, "expected_filename": "003_scene_003.jpg", "media_role": "vzoom_image", "lighting_mood": "midnight monsoon rain flashback"},
                ],
            }
            orig_score_fn = ca_mod._score_against_baseline
            try:
                def _stub_score(sig, bh, bw, bl, bs):
                    if sig is not None and sig.get("mean_luma", 1.0) < 0.45:
                        return 57.5, ["exposure_jump", "color_temperature_drift"]
                    return 92.0, []
                ca_mod._score_against_baseline = _stub_score  # type: ignore[assignment]
                dark_cs = ca_mod.generate_consistency_contact_sheet(proj_dark, dark_pkg)
            finally:
                ca_mod._score_against_baseline = orig_score_fn  # type: ignore[assignment]
            dark_rep = json.loads((proj_dark / "plans" / "consistency_report.json").read_text(encoding="utf-8"))
            b3_row = [r for r in dark_rep["beats"] if r["beat_index"] == 3][0]
            night_ok = (not b3_row["needs_regeneration"]) and ("motivated_night_or_rain_shift_ok" in b3_row["flags"])

            # Verify Pillow 2K pre-scale cache downsizes 1530x2720 cleanly to target mobile canvas
            prescaled = _prepare_cached_still_for_ffmpeg(big_2k, root_p / "cache_work", 1080, 1920, 1.28)
            with Image.open(prescaled) as im_ps:
                ps_ok = prescaled != big_2k and im_ps.width <= 1400 and im_ps.height <= 2500

            # Verify edge-tts WebVTT word parser + live internal dead-air pause tightening via FFmpeg
            vtt_sample = root_p / "edge_sample.vtt"
            vtt_sample.write_text(
                "WEBVTT\n\n00:00:00.120 --> 00:00:00.520\nAarav\n\n00:00:00.540 --> 00:00:01.140\nstation par pahuncha\n",
                encoding="utf-8",
            )
            vtt_tuples = _parse_vtt_word_tuples(vtt_sample)
            vtt_ok = len(vtt_tuples) == 4 and vtt_tuples[0][0] == "Aarav" and abs(vtt_tuples[0][1] - 0.12) <= 0.01

            gapped_mp3 = root_p / "gapped_vo.mp3"
            ffmpeg_bin = shutil.which("ffmpeg") or "ffmpeg"
            subprocess.run(
                [
                    ffmpeg_bin, "-y", "-v", "error",
                    "-f", "lavfi", "-i", "sine=frequency=240:sample_rate=44100:duration=1.2",
                    "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono:d=1.0",
                    "-f", "lavfi", "-i", "sine=frequency=260:sample_rate=44100:duration=1.2",
                    "-filter_complex", "[0:a]volume=-14dB[a0];[1:a]acopy[a1];[2:a]volume=-14dB[a2];[a0][a1][a2]concat=n=3:v=0:a=1[out]",
                    "-map", "[out]", "-c:a", "libmp3lame", "-b:a", "160k", str(gapped_mp3),
                ],
                check=True,
            )
            new_gap_dur, removed_ivs = _tighten_internal_pauses_inplace(gapped_mp3, max_pause_sec=0.32, keep_pause_sec=0.16)
            tighten_ok = len(removed_ivs) == 1 and 2.35 <= new_gap_dur <= 2.80

            c3_ok = (
                bool(pal.get("custom_palette_cli"))
                and pal.get("shadow_hex", "").startswith("#")
                and bool(pal.get("preserve_palette_recommended"))
                and sig_a is not None
                and isinstance(sc_pil, float)
                and g18_preserved
                and ps_ok
                and night_ok
                and vtt_ok
                and tighten_ok
            )
            checks.append({
                "id": "T3_PURE_PIL_PALETTE_G18_PRESCALE_AND_AUDIT",
                "passed": c3_ok,
                "detail": f"palette={pal.get('shadow_hex')}/{pal.get('key_highlight_hex')}, pure_pil_score={sc_pil}, g18_preserved={g18_preserved}, prescale_2k_ok={ps_ok}, night_flashback_ok={night_ok}, vtt_ok={vtt_ok}, pause_tighten={new_gap_dur:.2f}s(cuts={len(removed_ivs)})",
            })

            # 4. Scenario A: Android Mobile + Spaces in Path + 9:16 Hindi + sunlit_2d_illustrated + cinema_story + pure-VO + CTA + Real Render + Verify-Output
            os.environ["DEEPDOC_MOBILE"] = "1"
            os.environ.pop("DEEPDOC_FORCE_CPU", None)
            proj_a = root_p / "phone test project"
            build_deepx_setup_checklist(proj_a, "phone_test", "9:16")
            script_a = (
                "सिर्फ़ तीस सेकंड और आरव की ज़िंदगी का सबसे बड़ा मौका बदल गया। "
                "सुबह आठ बजे वो स्टेशन की सीढ़ियों पर भागा। "
                "तभी एक बुज़ुर्ग की दवाइयाँ गिर गईं और उसने मदद की। "
                "मेट्रो छूट गई पर बाद में पता चला वही देरी उसकी जान बचा गई।"
            )
            vo_a = proj_a / "media" / "audio" / "voiceover.mp3"
            _make_test_voiceover(vo_a, 8.0)
            beat_sync_a = {
                "beats": [
                    {"beat": 1, "start_sec": 0.0, "end_sec": 2.0, "camera_move": "push_in", "transition_in": "clean_cut"},
                    {"beat": 2, "start_sec": 2.0, "end_sec": 4.0, "camera_move": "pan_lr", "transition_in": "fade", "overlap_frames": 8},
                    {"beat": 3, "start_sec": 4.0, "end_sec": 6.0, "camera_move": "push_in_low", "transition_in": "fade", "overlap_frames": 8},
                    {"beat": 4, "start_sec": 6.0, "end_sec": 8.0, "camera_move": "pull_out", "transition_in": "fade", "overlap_frames": 8},
                ]
            }
            pkg_a = run_script_agent(
                script_text=script_a,
                topic="Sunlit Moral Story Test",
                niche="moral_story",
                mode="4s",
                language="hindi",
                aspect_ratio="9:16",
                video_ratio=0.0,
                visual_style="sunlit_2d_illustrated",
                editorial_mode="auto",
                generation_pipeline="image_only",
                custom_palette=pal["custom_palette_cli"],
                vo_duration_sec=8.0,
                beat_sync=beat_sync_a,
            )
            pack_a = build_prompt_pack(pkg_a)
            plan_a = build_deepx_batch_plan(
                pack_a, pkg_a["character_bible"], "phone_test",
                generation_mode="agent", aspect_ratio="9:16", clip_mode="4s",
                environment_library=pkg_a["environment_library"], style_anchor=pkg_a["style_anchor"],
                agent_batch_size=20,
            )
            plan_a_strict = build_deepx_batch_plan(
                pack_a, pkg_a["character_bible"], "phone_test",
                generation_mode="agent", aspect_ratio="9:16", clip_mode="4s",
                environment_library=pkg_a["environment_library"], style_anchor=pkg_a["style_anchor"],
                agent_batch_size=5,
            )
            plan_a_errs = _validate_deepx_plan_schema(plan_a, expect_agent=True, expect_strict_micro=False) + _validate_deepx_plan_schema(plan_a_strict, expect_agent=True, expect_strict_micro=True)
            # Place scenes in media/scenes/ (testing Train-style folder layout!) + masters in media/masters/
            # Use a 2K image on beat 1 to live-exercise Pillow pre-scale cache in Android mobile render!
            _make_test_image(proj_a / "media" / "masters" / "STYLE_REF_01.jpg", (540, 960), (146, 206, 232), (194, 229, 178), 10)
            for bi in range(1, pkg_a["total_beats"] + 1):
                sz = (1530, 2720) if bi == 1 else (540, 960)
                _make_test_image(proj_a / "media" / "scenes" / f"{bi:03d}_scene_{bi:03d}.jpg", sz, (146, 206, 232), (194, 229, 178), bi + 20)
            vm_a = verify_downloaded_media(pkg_a, proj_a / "media" / "clips")
            cs_a = ca_mod.generate_consistency_contact_sheet(proj_a, pkg_a)
            tl_a = build_master_timeline(
                pkg_a, pack_a, manifest, proj_a, "phone_test",
                preset="turbo", vo_audio_path=str(vo_a), assets_root=assets_root,
                caption_style="cinema_clean", use_bgm=False, use_sfx=False, cta_text="Subscribe @deepdoc",
            )
            qa_a = run_12_gate_qa(pkg_a, pack_a, tl_a, manifest)
            out_a = proj_a / "output" / "final_master.mp4"
            ren_a = execute_render(tl_a, out_a, backend="ffmpeg", assets_root=assets_root, resume=False)
            ver_a = verify_rendered_output(proj_a, out_a, num_frames=4)
            c4_ok = (
                not plan_a_errs
                and pkg_a.get("editorial_mode") == "cinema_story"
                and bool(pkg_a.get("preserve_palette"))
                and bool(vm_a.get("ready_for_render"))
                and bool(cs_a.get("created"))
                and bool(qa_a.get("all_passed"))
                and int(qa_a.get("total_gates", 0)) == 19
                and bool(ren_a.get("captions_burned"))
                and bool(ver_a.get("passed"))
                and float((ver_a.get("checks") or {}).get("av_delta_sec", 9.9)) <= 0.08
                and bool((ver_a.get("checks") or {}).get("qa_strip_created"))
            )
            checks.append({
                "id": "T4_MOBILE_9x16_HINDI_CINEMA_STORY_PURE_VO_RENDER",
                "passed": c4_ok,
                "detail": f"qa={qa_a['passed_gates']}/{qa_a['total_gates']}, plan_errs={len(plan_a_errs)}, verify_passed={ver_a.get('passed')}, av_delta={ver_a.get('checks', {}).get('av_delta_sec')}s",
            })

            # 5. Scenario B: CPU libx264 + 16:9 English/Hinglish + editorial_25d + Bundled BGM & SFX + Real Render
            os.environ.pop("DEEPDOC_MOBILE", None)
            os.environ["DEEPDOC_FORCE_CPU"] = "1"
            proj_b = root_p / "desktop 16x9 test"
            build_deepx_setup_checklist(proj_b, "desktop_test", "16:9")
            script_b = (
                "On April 23, 1992, five hundred crore rupees vanished from Dalal Street in ninety minutes. "
                "Every single bank receipt looked completely legal on paper across Mumbai offices. "
                "Then one quiet journalist compared two ledgers side by side at midnight. "
                "Within forty eight hours, the entire illusion collapsed across the stock exchange."
            )
            vo_b = proj_b / "media" / "audio" / "voiceover.mp3"
            _make_test_voiceover(vo_b, 8.0)
            pkg_b = run_script_agent(
                script_text=script_b,
                topic="Dalal Street Ledger Mystery",
                niche="finance",
                mode="4s",
                language="english",
                aspect_ratio="16:9",
                video_ratio=0.0,
                visual_style="cinematic_2d",
                editorial_mode="editorial_25d",
                generation_pipeline="image_only",
                scene_gap=2.0,
                vo_duration_sec=8.0,
            )
            pack_b = build_prompt_pack(pkg_b)
            for bi in range(1, pkg_b["total_beats"] + 1):
                _make_test_image(proj_b / "media" / "clips" / f"{bi:03d}_scene_{bi:03d}.png", (960, 540), (24, 38, 56), (42, 60, 82), bi + 50)
            # Also verify user-supplied custom background music (`--bgm-audio`) passes Gate G10 & sidechain render!
            custom_bgm_b = proj_b / "media" / "audio" / "user_custom_bgm.mp3"
            _make_test_voiceover(custom_bgm_b, 4.0)
            tl_b = build_master_timeline(
                pkg_b, pack_b, manifest, proj_b, "desktop_test",
                preset="turbo", vo_audio_path=str(vo_b), assets_root=assets_root,
                caption_style="vox_highlight", use_bgm=True, use_sfx=True, custom_bgm_path=str(custom_bgm_b),
            )
            qa_b = run_12_gate_qa(pkg_b, pack_b, tl_b, manifest)
            out_b = proj_b / "output" / "final_master.mp4"
            ren_b = execute_render(tl_b, out_b, backend="ffmpeg", assets_root=assets_root, resume=False)
            ver_b = verify_rendered_output(proj_b, out_b, num_frames=4)
            c5_ok = (
                bool(qa_b.get("all_passed"))
                and int(qa_b.get("total_gates", 0)) == 19
                and ren_b.get("video_encoder") == "libx264"
                and len(tl_b["audio_plan"]["bgm_track"]) >= 1
                and bool(tl_b["audio_plan"]["bgm_track"][0].get("is_custom"))
                and bool(ver_b.get("passed"))
                and float((ver_b.get("checks") or {}).get("av_delta_sec", 9.9)) <= 0.08
            )
            checks.append({
                "id": "T5_CPU_16x9_EDITORIAL_BGM_SFX_RENDER",
                "passed": c5_ok,
                "detail": f"qa={qa_b['passed_gates']}/{qa_b['total_gates']}, enc={ren_b.get('video_encoder')}, bgm={len(tl_b['audio_plan']['bgm_track'])}, verify_passed={ver_b.get('passed')}",
            })

            # 6. Scenario C: image_plus_video + photoreal_cinematic + anidoc_cinema + Both Agent & Standard Plans
            os.environ.pop("DEEPDOC_FORCE_CPU", None)
            proj_c = root_p / "photoreal_video_test"
            build_deepx_setup_checklist(proj_c, "photoreal_test", "9:16")
            pkg_c = run_script_agent(
                script_text=script_b,
                topic="Photoreal Commercial Film",
                niche="biography",
                mode="4s",
                language="english",
                aspect_ratio="9:16",
                video_ratio=0.75,
                visual_style="photoreal_cinematic",
                editorial_mode="anidoc_cinema",
                generation_pipeline="image_plus_video",
            )
            pack_c = build_prompt_pack(pkg_c)
            plan_c_agent = build_deepx_batch_plan(
                pack_c, pkg_c["character_bible"], "photoreal_test",
                generation_mode="agent", aspect_ratio="9:16", clip_mode="4s",
                environment_library=pkg_c["environment_library"], style_anchor=pkg_c["style_anchor"],
            )
            plan_c_std = build_deepx_batch_plan(
                pack_c, pkg_c["character_bible"], "photoreal_test",
                generation_mode="standard", aspect_ratio="9:16", clip_mode="4s",
                environment_library=pkg_c["environment_library"], style_anchor=pkg_c["style_anchor"],
            )
            errs_c = _validate_deepx_plan_schema(plan_c_agent, True) + _validate_deepx_plan_schema(plan_c_std, False)
            tl_c = build_master_timeline(
                pkg_c, pack_c, manifest, proj_c, "photoreal_test",
                preset="turbo", vo_audio_path=str(vo_b), assets_root=assets_root,
                caption_style="apple_blur_focus",
            )
            qa_c = run_12_gate_qa(pkg_c, pack_c, tl_c, manifest)
            c6_ok = (not errs_c) and bool(qa_c.get("all_passed")) and int(qa_c.get("total_gates", 0)) == 19
            checks.append({
                "id": "T6_PHOTOREAL_VIDEO_AGENT_AND_STANDARD_QA",
                "passed": c6_ok,
                "detail": f"qa={qa_c['passed_gates']}/{qa_c['total_gates']}, schema_errs={len(errs_c)}",
            })

            # 7. Viral Hook Script-Audit + 14 Universal Genres + Beat-Mapped Cinema SFX Render Verification
            os.environ.pop("DEEPDOC_MOBILE", None)
            os.environ["DEEPDOC_FORCE_CPU"] = "1"
            proj_d = root_p / "drama sfx cinema test"
            build_deepx_setup_checklist(proj_d, "drama_sfx_test", "9:16")
            weak_script = "Hello friends, today we will talk about a nice family story. They lived happily."
            strong_script = (
                "गुस्से में छोटे बेटे ने सिरेमिक प्लेट ज़मीन पर पटक दी — और एक ही सेकंड में वह चकनाचूर हो गई! "
                "लेकिन बुज़ुर्ग पिता चिल्लाए नहीं... वे चुपचाप उठे और कमरे से एक पुराना लकड़ी का बक्सा ले आए। "
                "जैसे ही बक्सा खुला, तीनों भाइयों के चेहरे सन्न रह गए — अंदर दर्जनों गोंद से जुड़ी पुरानी प्लेटें रखी थीं। "
                "पिता की आँखों में आँसू थे, उन्होंने कहा — माफ़ी से रिश्ते जुड़ तो जाते हैं, पर दरारें हमेशा रह जाती हैं। "
                "बहस जीतने से ज़्यादा ज़रूरी है अपनों को बचाना।"
            )
            audit_weak = audit_story_script(weak_script, language="english", target_sec=30.0)
            audit_strong = audit_story_script(strong_script, language="hindi", target_sec=30.0)
            vo_d = proj_d / "media" / "audio" / "voiceover.mp3"
            _make_test_voiceover(vo_d, 16.0)
            pkg_d = run_script_agent(
                script_text=strong_script,
                topic="The Broken Plate — Family Drama",
                niche="auto",
                mode="4s",
                language="hindi",
                aspect_ratio="9:16",
                video_ratio=0.0,
                visual_style="sunlit_2d_illustrated",
                editorial_mode="auto",
                generation_pipeline="image_only",
                scene_gap=2.2,
                vo_duration_sec=16.0,
            )
            pack_d = build_prompt_pack(pkg_d)
            for bi in range(1, pkg_d["total_beats"] + 1):
                _make_test_image(proj_d / "media" / "clips" / f"{bi:03d}_scene_{bi:03d}.jpg", (540, 960), (244, 186, 88), (224, 90, 43), bi + 90)
            tl_d = build_master_timeline(
                pkg_d, pack_d, manifest, proj_d, "drama_sfx_test",
                preset="turbo", vo_audio_path=str(vo_d), assets_root=assets_root,
                caption_style="cinema_clean", use_bgm=True, use_sfx=True, sfx_intensity="cinema",
            )
            qa_d = run_12_gate_qa(pkg_d, pack_d, tl_d, manifest)
            out_d = proj_d / "output" / "final_master.mp4"
            ren_d = execute_render(tl_d, out_d, backend="ffmpeg", assets_root=assets_root, resume=False)
            ver_d = verify_rendered_output(proj_d, out_d, num_frames=4)
            sfx_evts = tl_d["audio_plan"]["sfx_track"]
            sfx_cues_used = sorted({e["cue"] for e in sfx_evts})
            # Verify 1:1 storyboard beat narration locking (prevents 1-2 beat VO-to-asset offset shift!)
            sb_lock_test = {
                "beats": [
                    {"beat_index": 1, "narration": "गुस्से में छोटे बेटे ने सिरेमिक प्लेट ज़मीन पर पटक दी — और एक ही सेकंड में वह चकनाचूर हो गई!"},
                    {"beat_index": 2, "narration": "लेकिन बुज़ुर्ग पिता चिल्लाए नहीं... वे चुपचाप उठे और कमरे से एक पुराना लकड़ी का बक्सा ले आए।"},
                    {"beat_index": 3, "narration": "जैसे ही बक्सा खुला, तीनों भाइयों के चेहरे सन्न रह गए — अंदर दर्जनों गोंद से जुड़ी पुरानी प्लेटें रखी थीं।"},
                    {"beat_index": 4, "narration": "पिता की आँखों में आँसू थे, उन्होंने कहा — माफ़ी से रिश्ते जुड़ तो जाते हैं, पर दरारें हमेशा रह जाती हैं।"},
                    {"beat_index": 5, "narration": "बहस जीतने से ज़्यादा ज़रूरी है अपनों को बचाना।"},
                ]
            }
            pkg_sb_locked = run_script_agent(
                script_text=strong_script,
                topic="The Broken Plate — Family Drama",
                niche="auto",
                mode="4s",
                language="hindi",
                aspect_ratio="9:16",
                video_ratio=0.0,
                visual_style="sunlit_2d_illustrated",
                visual_storyboard=sb_lock_test,
                generation_pipeline="image_only",
                scene_gap=2.2,
                vo_duration_sec=16.0,
            )
            sb_locked_ok = (
                pkg_sb_locked["total_beats"] == 5
                and pkg_sb_locked["beats"][0]["narration"].startswith("गुस्से में")
                and pkg_sb_locked["beats"][4]["narration"] == "बहस जीतने से ज़्यादा ज़रूरी है अपनों को बचाना।"
            )

            c7_ok = (
                (not audit_weak["passed"])
                and bool(audit_strong["passed"])
                and len(list_niches()) >= 14
                and len(list_visual_styles()) >= 10
                and pkg_d["niche"] == "drama_emotional"
                and len(sfx_evts) >= 4
                and len(sfx_cues_used) >= 2
                and bool(qa_d.get("all_passed"))
                and int(qa_d.get("total_gates", 0)) == 19
                and bool(ver_d.get("passed"))
                and float((ver_d.get("checks") or {}).get("av_delta_sec", 9.9)) <= 0.08
                and all(bool(c.get("character_dna_fingerprint")) for c in pkg_d.get("character_bible", []))
                and sb_locked_ok
            )
            checks.append({
                "id": "T7_VIRAL_SCRIPT_AUDIT_14_GENRES_AND_CINEMA_SFX_RENDER",
                "passed": c7_ok,
                "detail": f"weak_pass={audit_weak['passed']}({audit_weak['score']}), strong_pass={audit_strong['passed']}({audit_strong['score']}), sb_1to1_lock={sb_locked_ok}, sfx={len(sfx_evts)}({','.join(sfx_cues_used[:4])}), qa={qa_d['passed_gates']}/{qa_d['total_gates']}, verify={ver_d.get('passed')}",
            })

            # 8. Windows Filter Path Escaping + Chrome Bridge Recovery + 1-Command `engine.py finalize` End-to-End Test
            err_stuck = classify_deepx_error('Failed to submit prompt to Google Flow: "..." - generation did not start.')
            err_box = classify_deepx_error("Flow Agent prompt was typed into the box but did not submit (still in prompt box).")
            err_off = classify_deepx_error("DeepX Extension is manually turned OFF. Click Turn ON to resume.")
            esc_test = _escape_ffmpeg_filter_path(proj_d / "output" / "captions.ass")
            has_ref_fb = bool(plan_a.get("reference_locked_fallback_protocol", {}).get("pass_1_masters"))

            # End-to-end smoke test of `engine.py finalize --downloads-dir ...`
            proj_fin = root_p / "finalize_smoke"
            dl_dir = root_p / "mock_downloads"
            dl_dir.mkdir(parents=True, exist_ok=True)
            build_deepx_setup_checklist(proj_fin, "finalize_smoke", "9:16")
            (proj_fin / "plans" / "script_package.json").write_text(json.dumps(pkg_a, ensure_ascii=False), encoding="utf-8")
            (proj_fin / "plans" / "prompt_pack.json").write_text(json.dumps(pack_a, ensure_ascii=False), encoding="utf-8")
            shutil.copy2(vo_a, proj_fin / "media" / "audio" / "voiceover.mp3")
            for bi in range(1, pkg_a["total_beats"] + 1):
                _make_test_image(dl_dir / f"{bi:03d}_scene_{bi:03d}.jpg", (540, 960), (146, 206, 232), (194, 229, 178), bi + 120)
            (dl_dir / "999_scene_999.jpg.crdownload").write_text("partial", encoding="utf-8")
            engine_py = Path(__file__).resolve().parent.parent / "engine.py"
            fin_cmd = [
                shutil.which("python3") or "python3",
                str(engine_py),
                "finalize",
                "--project", str(proj_fin),
                "--downloads-dir", str(dl_dir),
                "--preset", "turbo",
                "--caption-style", "cinema_clean",
                "--no-bgm",
                "--no-sfx",
                "--preserve-palette",
                "--frames", "4",
            ]
            fin_res = subprocess.run(fin_cmd, capture_output=True, text=True, timeout=120)
            fin_ok = (
                fin_res.returncode == 0
                and (proj_fin / "output" / "final_master.mp4").exists()
                and (proj_fin / "output" / "qa_frames_strip.jpg").exists()
                and not (proj_fin / "media" / "clips" / "999_scene_999.jpg.crdownload").exists()
            )
            # Privacy & Zero-Leak Guard: verify ZERO real API keys or personal /Users/<name> paths exist anywhere in plugin!
            import re as _re
            plugin_root = Path(__file__).resolve().parent.parent.parent.parent
            leak_re = _re.compile(
                r"(?:sk_car_[A-Za-z0-9_-]{12,}|AIza[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{20,}|/Users/[A-Za-z0-9._-]+/)"
            )
            leak_hits: List[str] = []
            for fp in plugin_root.rglob("*"):
                if not fp.is_file() or fp.name in (".antigem-source.json", "release_gate.py") or fp.suffix in (".ttf", ".mp3", ".wav", ".png", ".jpg", ".svg", ".pyc") or "__pycache__" in fp.parts:
                    continue
                txt = fp.read_text(encoding="utf-8", errors="ignore")
                if leak_re.search(txt):
                    leak_hits.append(str(fp.relative_to(plugin_root)))
            privacy_clean = len(leak_hits) == 0

            c8_ok = (
                err_stuck["category"] == "flow_ui_submit_stuck"
                and bool(err_stuck.get("never_ask_manual_paste"))
                and err_box["category"] == "flow_ui_submit_stuck"
                and err_off["category"] == "extension_standby"
                and "\\" not in esc_test.replace("\\:", "").replace("\\'", "").replace("\\,", "").replace("\\[", "").replace("\\]", "")
                and has_ref_fb
                and fin_ok
                and privacy_clean
            )
            checks.append({
                "id": "T8_DEEPX_BRIDGE_RECOVERY_WINDOWS_AND_FINALIZE",
                "passed": c8_ok,
                "detail": f"stuck={err_stuck['category']}, off={err_off['category']}, ref_fallback={has_ref_fb}, finalize_ok={fin_ok}, privacy_zero_leaks={privacy_clean}({len(leak_hits)}), bundled_audio={doc_desk.get('bundled_audio_tracks')}",
            })
    finally:
        _restore_env()

    passed_cnt = sum(1 for c in checks if c["passed"])
    return {
        "schema": "deepdoc-release-selftest/v3.1",
        "all_passed": passed_cnt == len(checks),
        "passed": passed_cnt,
        "total": len(checks),
        "checks": checks,
    }
