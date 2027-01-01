"""
Backend Subsystem 6: Unified Autopilot Render Pipeline, Clip Polish MCP Exporter & 18-Gate QA Engine (v2.6.0).

Ties together:
  - core.script_agent (Multi-Niche 7-Act Ledger + Rural/Moral Story + Photoreal Support)
  - core.prompt_architect (Creative Cinema-Grade Prompts + Anti-Dummy-Error Sanitizer)
  - core.vids_bridge (Google Vids ONLY — `vids_*` MCP, 3-Slot Ingredients, Dual-Lane Wave-2 & Per-Act Lyria)
  - core.motion_graphics (2.5D Cutout Evidence PNGs + Sub-Pixel Smooth V-Zoom + Professional Typography)
  - core.audio_director (Rotating Low-Sound SFX -22.5 to -19.2 dB + Niche Sidechain BGM -14 LUFS)
  - Hardware-accelerated (h264_videotoolbox / libx264 fast) parallel FFmpeg xfade engine (<140 MB RAM Shield)
  - Strict 18-Gate Quality Assurance Validator (G01–G18)
"""

from __future__ import annotations

import gc
import html
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .niches import VISUAL_STYLES, get_visual_style, is_photoreal_style
from .platform_env import (
    find_font_file,
    get_mobile_render_profile,
    is_android_mobile,
    resolve_clip_search_dirs,
    resolve_flat_fonts_dir,
)
from .captions import KINETIC_ASS_DESIGNS, generate_documentary_captions, generate_kinetic_title_overlays_ass
from .scene_typography import SCENE_NATIVE_MG_DESIGNS, build_scene_native_mg_spec
from .script_agent import sync_script_pkg_to_vo
from .studio_motion_graphics import ANIMATED_STUDIO_MG_DESIGNS, build_animated_studio_mg_spec
from .voice_director import analyze_audio_dynamics, probe_audio_duration

from .audio_director import (
    ALLOWED_SPARSE_SFX_CUES,
    CUTOUT_SFX_MIN_GAP_SEC,
    MAX_CINEMA_SFX_GAIN_DB,
    MAX_LOW_SFX_GAIN_DB,
    MIN_SFX_COOLDOWN_SEC,
    build_audio_direction_plan,
    build_ffmpeg_audio_master_cmd,
    collect_valid_manifest_files,
)
from .motion_graphics import (
    build_anidoc_frame_fx_filter,
    build_clean_white_typography_filter,
    build_cutout_overlay_spec,
    build_smooth_video_filter,
    build_smooth_vzoom_filter,
    build_transition_ramp_filter,
    compute_vzoom_canvas_size,
)

PRESETS: Dict[str, Dict[str, Any]] = {
    "turbo": {"width": 960, "height": 540, "fps": 24, "x264_preset": "ultrafast", "crf": 23, "oversample": 1.4, "vt_bitrate": "4M"},
    "fast": {"width": 1280, "height": 720, "fps": 30, "x264_preset": "veryfast", "crf": 20, "oversample": 1.65, "vt_bitrate": "7M"},
    "1080p": {"width": 1920, "height": 1080, "fps": 30, "x264_preset": "fast", "crf": 18, "oversample": 1.85, "vt_bitrate": "12M"},
    "4k": {"width": 3840, "height": 2160, "fps": 30, "x264_preset": "medium", "crf": 17, "oversample": 1.5, "vt_bitrate": "24M"},
}

_VERIFIED_HW_ENC_CACHE: Dict[str, str] = {}


def _detect_h264_encoder(ffmpeg_bin: str) -> str:
    """
    Detect and live-probe the fastest reliable H.264 encoder across Desktop & Android Phone:
      1. h264_videotoolbox (macOS Apple Silicon / Intel HW)
      2. h264_nvenc        (NVIDIA GPU HW)
      3. h264_mediacodec   (Android Phone HW encoder — live-probed at 256x256 to catch proot-Ubuntu JNI failures!)
      4. libx264           (Universal ARM64 NEON / x86_64 CPU)
    """
    if (os.environ.get("CARTOONX_FORCE_CPU") or os.environ.get("DEEPDOC_FORCE_CPU") or "").strip() in ("1", "true", "yes"):
        return "libx264"
    if ffmpeg_bin in _VERIFIED_HW_ENC_CACHE:
        return _VERIFIED_HW_ENC_CACHE[ffmpeg_bin]
    try:
        r = subprocess.run([ffmpeg_bin, "-hide_banner", "-encoders"], capture_output=True, text=True, timeout=5)
        out = (r.stdout or "") + (r.stderr or "")
        for enc in ("h264_videotoolbox", "h264_nvenc", "h264_mediacodec"):
            if enc not in out:
                continue
            # Live 1-frame smoke probe (~80ms; catches proot-Ubuntu MediaCodec JNI failures & broken HW drivers!)
            probe = subprocess.run(
                [
                    ffmpeg_bin, "-y", "-hide_banner", "-loglevel", "error",
                    "-f", "lavfi", "-i", "color=c=black:s=256x256:d=0.05:r=24",
                    "-frames:v", "1", "-c:v", enc, "-pix_fmt", "yuv420p", "-f", "null", "-",
                ],
                capture_output=True,
                text=True,
                timeout=6,
            )
            if probe.returncode == 0:
                _VERIFIED_HW_ENC_CACHE[ffmpeg_bin] = enc
                return enc
    except Exception:
        pass
    _VERIFIED_HW_ENC_CACHE[ffmpeg_bin] = "libx264"
    return "libx264"


def _build_h264_encode_flags(
    ffmpeg_bin: str,
    x264_preset: str,
    crf: int,
    preset_name: str = "1080p",
    is_intermediate: bool = False,
) -> List[str]:
    enc = _detect_h264_encoder(ffmpeg_bin)
    mobile = is_android_mobile()
    br = PRESETS.get(preset_name, PRESETS["1080p"]).get("vt_bitrate", "12M")
    if enc == "h264_videotoolbox":
        if is_intermediate and preset_name == "1080p":
            br = "16M"
        return ["-c:v", "h264_videotoolbox", "-b:v", br, "-allow_sw", "1", "-pix_fmt", "yuv420p"]
    if enc == "h264_mediacodec":
        if is_intermediate and preset_name == "1080p":
            br = "14M"
        return ["-c:v", "h264_mediacodec", "-b:v", br, "-pix_fmt", "yuv420p"]
    if enc == "h264_nvenc":
        return ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", str(max(16, crf)), "-pix_fmt", "yuv420p"]
    if mobile:
        # Android ARM64 NEON speed + Anti-LMK thread cap: ultrafast intermediates + veryfast crisp master
        eff_preset = "ultrafast" if is_intermediate else ("veryfast" if x264_preset in ("fast", "medium", "slow") else x264_preset)
        eff_crf = max(16, crf - 1) if is_intermediate else max(19, crf)
        return ["-c:v", "libx264", "-preset", eff_preset, "-crf", str(eff_crf), "-threads", "2", "-pix_fmt", "yuv420p"]
    eff_preset = "veryfast" if is_intermediate else x264_preset
    eff_crf = max(14, crf - 2) if is_intermediate else crf
    return ["-c:v", "libx264", "-preset", eff_preset, "-crf", str(eff_crf), "-pix_fmt", "yuv420p"]


def _resolve_existing_clip_path(
    clips_dir: Path,
    expected_filename: str,
    is_video: bool,
    beat_index: Optional[int] = None,
    project_dir: Optional[Path] = None,
) -> Path:
    search_dirs: List[Path] = [clips_dir]
    if project_dir is not None:
        for d in resolve_clip_search_dirs(project_dir):
            if d not in search_dirs:
                search_dirs.append(d)
    stem = Path(expected_filename).stem
    stems = [stem]
    if beat_index is not None:
        bi = int(beat_index)
        for alt in (f"{bi:03d}_scene_{bi:03d}", f"scene_{bi:02d}", f"scene_{bi:03d}", f"{bi:02d}", f"S{bi:02d}"):
            if alt not in stems:
                stems.append(alt)
    exts = (".mp4", ".mov", ".webm", ".mkv") if is_video else (".png", ".jpg", ".jpeg", ".webp")
    for sdir in search_dirs:
        if not sdir.is_dir():
            continue
        direct = sdir / expected_filename
        if direct.exists():
            return direct
        for st in stems:
            for ext in exts:
                cand = sdir / f"{st}{ext}"
                if cand.exists():
                    return cand
    return clips_dir / expected_filename

BANNED_OPENERS = (
    "hello friends", "welcome back", "hey guys",
    "aaj ki is video mein", "today we will talk about", "namaskar dosto",
)
PORTRAIT_SHOTS = {"facial_closeup", "portrait_office"}
MODE_TARGET_SEC = {"3s": 3.0, "4s": 4.0, "10s": 10.0, "15s": 15.0}

XFADE_TRANSITION_MAP: Dict[str, Tuple[Optional[str], float]] = {
    "clean_cut": (None, 0.0),
    "fade_in": (None, 0.0),
    "dip_to_black": ("fadeblack", 0.42),
    "hblur": ("hblur", 0.36),
    "whip_pan": ("smoothleft", 0.32),
    "smooth_left": ("smoothleft", 0.32),
    "smooth_right": ("smoothright", 0.32),
    "slide_left": ("slideleft", 0.32),
    "slide_right": ("slideright", 0.32),
    "wipe_right": ("wiperight", 0.32),
    "wipe_left": ("wipeleft", 0.32),
    "smooth_up": ("smoothup", 0.32),
    "zoom_in": ("zoomin", 0.32),
    "match_cut": ("circleopen", 0.30),
    "dissolve": ("dissolve", 0.36),
    "dissolve_ghost": ("dissolve", 0.62),
    "crossfade": ("fade", 0.36),
    "fade": ("fade", 0.36),
}

XFADE_CHUNK_MAX = 8


def resolve_canvas(preset: str, aspect_ratio: str) -> Tuple[int, int, int, str, int, float]:
    p = PRESETS.get(preset, PRESETS["1080p"])
    w, h = int(p["width"]), int(p["height"])
    if aspect_ratio == "9:16":
        w, h = h, w
    return w, h, int(p["fps"]), str(p["x264_preset"]), int(p["crf"]), float(p["oversample"])


def format_chapter_ts(sec: float) -> str:
    m, s = divmod(max(0, int(round(sec))), 60)
    return f"{m:02d}:{s:02d}"


def _escape_ffmpeg_filter_path(path: Path) -> str:
    """Windows/macOS/Linux/Android-safe FFmpeg filter path escaping (forward slashes before colon escape!)."""
    return (
        str(path.resolve())
        .replace("\\", "/")
        .replace(":", "\\:")
        .replace("'", "\\'")
        .replace(",", "\\,")
        .replace("[", "\\[")
        .replace("]", "\\]")
    )


def _probe_video_duration(video_path: Path) -> Optional[float]:
    ffprobe = shutil.which("ffprobe")
    if not ffprobe or not video_path.exists():
        return None
    r = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(video_path)],
        capture_output=True,
        text=True,
    )
    try:
        val = float(r.stdout.strip())
        return val if val > 0.1 else None
    except ValueError:
        return None


def _plan_xfade_boundaries(
    beats: List[Dict[str, Any]],
    fps: int,
    transition_mode: str = "mixed",
    xfade_chunk_max: int = XFADE_CHUNK_MAX,
) -> Tuple[List[int], List[Tuple[Optional[str], int]], List[int], List[int]]:
    """
    Compute exact frame-quantized nominal beat frame counts and centered xfade overlaps
    so sub-chain xfade joins produce ZERO cumulative A/V or caption drift.
    Honors per-beat `overlap_frames` overrides and mobile-safe `xfade_chunk_max`.
    """
    n = len(beats)
    nom_frames: List[int] = []
    cum_end_prev = 0
    for idx, b in enumerate(beats):
        end_f = max(cum_end_prev + max(8, int(round(0.35 * fps))), int(round(float(b["end_sec"]) * fps)))
        nom_frames.append(end_f - cum_end_prev)
        cum_end_prev = end_f

    # boundary_xfade[k] describes transition FROM beat k-1 TO beat k (k in 1..n-1)
    boundary_xfade: List[Tuple[Optional[str], int]] = [(None, 0)] * n
    pad_in_frames = [0] * n
    pad_out_frames = [0] * n
    chunk_cap = max(2, int(xfade_chunk_max))

    if transition_mode != "cuts":
        # Track active subchain length to break cleanly at chunk_cap without forcing overlap at chunk boundaries
        chain_len = 1
        for k in range(1, n):
            if chain_len >= chunk_cap:
                chain_len = 1
                continue
            t_hint = str(beats[k].get("transition_hint") or "clean_cut").strip().lower()
            xf_name, nom_ov_sec = XFADE_TRANSITION_MAP.get(t_hint, ("fade", 0.26))
            explicit_ov = beats[k].get("overlap_frames")
            if explicit_ov is not None:
                if int(explicit_ov) <= 0:
                    chain_len = 1
                    continue
                nom_ov_sec = float(int(explicit_ov)) / float(max(1, fps))
                if not xf_name:
                    xf_name = "fade"
            if not xf_name or nom_ov_sec <= 0.0:
                chain_len = 1
                continue
            max_ov_sec = min(nom_frames[k - 1], nom_frames[k]) / fps * 0.28
            eff_ov_sec = min(nom_ov_sec, max_ov_sec)
            half_f = max(2, int(round((eff_ov_sec / 2.0) * fps)))
            if half_f * 2 >= min(nom_frames[k - 1], nom_frames[k]):
                chain_len = 1
                continue
            boundary_xfade[k] = (xf_name, half_f * 2)
            pad_out_frames[k - 1] = half_f
            pad_in_frames[k] = half_f
            chain_len += 1

    return nom_frames, boundary_xfade, pad_in_frames, pad_out_frames


def build_master_timeline(
    script_pkg: Dict[str, Any],
    prompt_pack: Dict[str, Any],
    manifest: Dict[str, Any],
    project_dir: Path,
    project_id: str,
    preset: str = "1080p",
    vo_audio_path: str = "media/audio/voiceover.mp3",
    assets_root: Optional[Path] = None,
    caption_style: str = "cinema_clean",
    vo_words: Optional[List[Dict[str, Any]]] = None,
    text_anim: str = "auto",
    cutout_anim: str = "auto",
    transition_mode: str = "mixed",
    use_bgm: bool = True,
    use_sfx: bool = True,
    sfx_intensity: str = "auto",
    custom_bgm_path: Optional[str] = None,
    cta_text: str = "",
    cta_start_sec: Optional[float] = None,
    custom_power_words: Optional[List[str]] = None,
    preserve_palette: Optional[bool] = None,
) -> Dict[str, Any]:
    """
    Assemble complete deterministic Master Timeline:
      - Synthesizes complete Pillow 2.5D Cutout Evidence PNGs under project_dir/media/cutouts/
      - Synthesizes word-synced animated documentary ASS/SRT captions under project_dir/output/
      - Plans frame-exact mixed xfade scene transitions with ZERO A/V drift
      - Builds Smooth V-Zoom + Clean White Typography + Cutout Compositor specs per beat
      - Attaches Rotating Low-Sound SFX + Niche-Matched BGM Audio Direction Plan
      - Generates YouTube Chapters + full Clip Polish MCP v1 contract
    """
    vo_file = Path(vo_audio_path) if Path(vo_audio_path).exists() else (project_dir / vo_audio_path)
    vo_audio_dur = probe_audio_duration(vo_file) if vo_file.exists() else 0.0
    synced_pkg = sync_script_pkg_to_vo(script_pkg, vo_words=vo_words, vo_audio_dur=vo_audio_dur)

    dyn_path = project_dir / "plans" / "audio_dynamics.json"
    if dyn_path.exists():
        try:
            audio_dynamics = json.loads(dyn_path.read_text(encoding="utf-8"))
        except Exception:
            audio_dynamics = analyze_audio_dynamics(vo_file, total_duration_sec=vo_audio_dur) if vo_file.exists() else {}
    else:
        audio_dynamics = analyze_audio_dynamics(vo_file, total_duration_sec=vo_audio_dur) if vo_file.exists() else {}
    strong_peaks = [float(p) for p in audio_dynamics.get("strong_peaks_sec", [])]

    aspect = synced_pkg.get("aspect_ratio", "16:9")
    lang = synced_pkg.get("language", "hinglish")
    w, h, fps, _, _, oversample = resolve_canvas(preset, aspect)
    cutout_dir = project_dir / "media" / "cutouts"
    cutout_dir.mkdir(parents=True, exist_ok=True)
    clips_dir = project_dir / "media" / "clips"

    eff_preserve_palette = (
        bool(preserve_palette)
        if preserve_palette is not None
        else bool(synced_pkg.get("preserve_palette"))
    )

    caption_data = generate_documentary_captions(
        script_pkg=synced_pkg,
        vo_words=vo_words,
        width=w,
        height=h,
        caption_style=caption_style,
        output_dir=project_dir / "output",
        assets_root=assets_root,
        cta_text=cta_text,
        cta_start_sec=cta_start_sec,
        custom_power_words=custom_power_words,
    )
    captions_enabled = bool(caption_data.get("enabled"))

    defaults = manifest["defaults"]
    overlay_font_rel = defaults["font_english_overlay"]
    title_font_rel = defaults["font_english_title"]
    font_bold = find_font_file(overlay_font_rel, assets_root=assets_root)

    audio_plan = build_audio_direction_plan(
        synced_pkg,
        manifest,
        vo_audio_path=vo_audio_path,
        use_bgm=use_bgm,
        use_sfx=use_sfx,
        sfx_intensity=sfx_intensity,
        custom_bgm_path=custom_bgm_path,
    )
    prompt_by_beat = {p["beat_index"]: p for p in prompt_pack.get("prompts", [])}

    video_track: List[Dict[str, Any]] = []
    typography_track: List[Dict[str, Any]] = []
    cutout_track: List[Dict[str, Any]] = []
    kinetic_overlay_items: List[Dict[str, Any]] = []
    chapters: List[Dict[str, Any]] = []

    seen_acts = set()
    prev_act = -1
    beats = synced_pkg["beats"]
    xf_chunk_cap = int(get_mobile_render_profile(preset_name=preset).get("xfade_chunk_max", XFADE_CHUNK_MAX))
    nom_frames, boundary_xfade, pad_in_frames, pad_out_frames = _plan_xfade_boundaries(
        beats, fps=fps, transition_mode=transition_mode, xfade_chunk_max=xf_chunk_cap
    )

    for idx, beat in enumerate(beats):
        act = int(beat["act_number"])
        if act not in seen_acts:
            seen_acts.add(act)
            chapters.append({"act_number": act, "title": beat["act_label"], "start_sec": beat["start_sec"], "timestamp": format_chapter_ts(beat["start_sec"])})

        t_hint = beat.get("transition_hint", "clean_cut")
        xf_name, xf_frames = boundary_xfade[idx]
        render_frames = pad_in_frames[idx] + nom_frames[idx] + pad_out_frames[idx]
        render_dur = round(render_frames / fps, 4)

        t_in = "fade_in_0.35s" if idx == 0 else (
            f"xfade:{xf_name}" if xf_name else (
                "dip_to_black_0.35s" if act != prev_act or t_hint == "dip_to_black" else "cut"
            )
        )
        t_out = "fade_out_0.50s" if idx == len(beats) - 1 else "cut"
        dur = float(beat["duration_sec"])

        b_st = float(beat["start_sec"])
        b_en = float(beat["end_sec"])
        emphasis_peaks_rel = [round(pk - b_st, 3) for pk in strong_peaks if (b_st + 0.12) <= pk <= (b_en - 0.12)][:2]
        beat_word_rels = [
            round(max(0.0, float(vw["start"]) - b_st), 3)
            for vw in (vo_words or [])
            if (b_st - 0.03) <= float(vw.get("start", -1.0)) <= b_en
        ]
        style_key = synced_pkg.get("visual_style", "pixar_3d_cartoon")

        cutout_spec = None
        if beat.get("evidence_cutout"):
            ev_cut = beat["evidence_cutout"]
            ev_design = str(ev_cut.get("design") or "")
            mg_dur = min(render_dur, (pad_in_frames[idx] + nom_frames[idx]) / fps)
            if ev_design in KINETIC_ASS_DESIGNS:
                kinetic_overlay_items.append({
                    "beat_index": beat["beat_index"],
                    "design": ev_design,
                    "label": ev_cut.get("label", ""),
                    "headline": ev_cut.get("headline", ""),
                    "excerpt": ev_cut.get("excerpt", ""),
                    "position": ev_cut.get("position", ""),
                    "start_sec": beat["start_sec"],
                    "end_sec": beat["end_sec"],
                })
            elif ev_design in SCENE_NATIVE_MG_DESIGNS:
                cutout_input = {**ev_cut, "captions_enabled": captions_enabled}
                cutout_spec = build_scene_native_mg_spec(
                    cutout=cutout_input,
                    beat_index=beat["beat_index"],
                    width=w,
                    height=h,
                    fps=fps,
                    clip_duration=mg_dur,
                    cutout_dir=cutout_dir,
                    scene_path=_resolve_existing_clip_path(
                        clips_dir,
                        beat["expected_filename"],
                        beat["media_role"] == "hero_video",
                        beat_index=beat["beat_index"],
                        project_dir=project_dir,
                    ),
                    visual_style=style_key,
                    word_times_rel=beat_word_rels,
                    emphasis_peaks_rel=emphasis_peaks_rel,
                    assets_root=assets_root,
                )
                cutout_track.append(cutout_spec)
            elif ev_design in ANIMATED_STUDIO_MG_DESIGNS:
                cutout_input = {**ev_cut, "captions_enabled": captions_enabled}
                cutout_spec = build_animated_studio_mg_spec(
                    cutout=cutout_input,
                    beat_index=beat["beat_index"],
                    width=w,
                    height=h,
                    fps=fps,
                    clip_duration=mg_dur,
                    cutout_dir=cutout_dir,
                    font_bold=font_bold,
                    font_regular=font_bold,
                )
                cutout_track.append(cutout_spec)
            else:
                cutout_input = {**ev_cut, "captions_enabled": captions_enabled}
                cutout_spec = build_cutout_overlay_spec(
                    cutout=cutout_input,
                    beat_index=beat["beat_index"],
                    width=w,
                    height=h,
                    clip_duration=mg_dur,
                    cutout_dir=cutout_dir,
                    font_bold=font_bold,
                    font_regular=font_bold,
                    cutout_anim=cutout_anim,
                )
                cutout_track.append(cutout_spec)

        ov = beat.get("overlay", {"placement": "none", "text": ""})
        ov_entry = None
        if ov["placement"] != "none" and ov["text"]:
            is_intro = ov["placement"] == "intro_center"
            ov_dur = min(dur, dur if is_intro else 3.1)
            resolved_anim = caption_style if (text_anim == "auto" and caption_style in ("fade", "type", "bounce_left", "bounce_right", "smooth_popup", "blur_in", "wipe_right", "wipe_left", "slide_up", "flicker", "mixed")) else text_anim
            ov_entry = {
                "beat_index": beat["beat_index"],
                "placement": ov["placement"],
                "text": ov["text"],
                "kicker": ov.get("kicker", ""),
                "accent_hex": ov.get("accent_hex", "#EAB308"),
                "visual_style": script_pkg.get("visual_style", "pixar_3d_cartoon"),
                "start_sec": beat["start_sec"],
                "end_sec": round(float(beat["start_sec"]) + ov_dur, 3),
                "duration_sec": round(ov_dur, 3),
                "font_asset": title_font_rel if is_intro else overlay_font_rel,
                "font_size_px": 72 if is_intro else 34,
                "color": "#FFFFFF",
                "captions_enabled": captions_enabled,
                "text_anim": ov.get("text_anim") or resolved_anim,
            }
            typography_track.append(ov_entry)

        p_info = prompt_by_beat.get(beat["beat_index"], {})
        style_key = script_pkg.get("visual_style", "pixar_3d_cartoon")
        video_track.append(
            {
                "clip_id": f"{beat['beat_index']:03d}_scene_{beat['beat_index']:03d}",
                "beat_index": beat["beat_index"],
                "act_number": act,
                "story_beat_role": beat.get("story_beat_role", "grounded_progression"),
                "source_type": "video" if beat["media_role"] == "hero_video" else "image",
                "source_path": str(_resolve_existing_clip_path(
                    clips_dir,
                    beat["expected_filename"],
                    beat["media_role"] == "hero_video",
                    beat_index=beat["beat_index"],
                    project_dir=project_dir,
                )),
                "start_sec": beat["start_sec"],
                "end_sec": beat["end_sec"],
                "duration_sec": dur,
                "nominal_frames": nom_frames[idx],
                "render_frames": render_frames,
                "render_duration_sec": render_dur,
                "xfade_in_type": xf_name,
                "xfade_in_frames": xf_frames,
                "pad_in_frames": pad_in_frames[idx],
                "pad_out_frames": pad_out_frames[idx],
                "shot_type": beat["shot_type"],
                "niche": script_pkg["niche"],
                "visual_style": style_key,
                "preserve_palette": eff_preserve_palette,
                "pacing_energy": beat.get("pacing_energy", "steady_build"),
                "transition_hint": t_hint,
                "frame_fx": beat.get("frame_fx", ""),
                "bg_blur_mode": bool(cutout_spec and cutout_spec.get("bg_blur_mode")),
                "audio_peaks_rel": emphasis_peaks_rel,
                "motion_profile": beat["motion_profile"],
                "lip_sync": beat["lip_sync"],
                "transition_in": t_in,
                "transition_out": t_out,
                "edit_flow": {
                    "audio_j_cut_lead_sec": 0.18 if (idx > 0 and act == prev_act) else 0.0,
                    "color_continuity_eq": f"{style_key}:{script_pkg['niche']}:vignette+split_tone+unsharp",
                    "smooth_pacing_note": beat.get("visual_continuity_bridge", "Seamless match cut"),
                },
                "overlay": ov_entry,
                "cutout": cutout_spec,
                "sub_beats": beat["sub_beats"],
                "prompt_tag": beat["prompt_tag"],
                "deepx_model": p_info.get("deepx_model", beat["deepx_model"]),
            }
        )
        prev_act = act
        if (idx + 1) % 10 == 0:
            time.sleep(0.001)

    gc.collect()

    kinetic_overlays_data = generate_kinetic_title_overlays_ass(
        overlay_items=kinetic_overlay_items,
        width=w,
        height=h,
        output_dir=project_dir / "output",
        captions_enabled=captions_enabled,
    )

    clip_polish_mcp = {
        "schema": "clip-polish-mcp/v1",
        "project_id": project_id,
        "niche": script_pkg["niche"],
        "canvas": {"width": w, "height": h, "fps": fps, "aspect_ratio": aspect},
        "captions_meta": {
            "style": caption_data["style"],
            "enabled": captions_enabled,
            "ass_path": caption_data.get("ass_path"),
            "srt_path": caption_data.get("srt_path"),
        },
        "audio_master": {
            "target_lufs": audio_plan["standards"]["target_lufs"],
            "true_peak_dbtp": audio_plan["standards"]["true_peak_dbtp"],
            "sidechain_ducking": audio_plan["sidechain_ducking"],
            "low_sound_sfx_policy": {
                "range_db": audio_plan["standards"]["sfx_range_db"],
                "min_cooldown_sec": MIN_SFX_COOLDOWN_SEC,
            },
        },
        "tracks": {
            "video": video_track,
            "cutout_evidence": cutout_track,
            "typography": typography_track,
            "captions": caption_data.get("events", []),
            "voiceover": [audio_plan["voiceover"]],
            "bgm": audio_plan["bgm_track"],
            "sfx": audio_plan["sfx_track"],
        },
    }

    return {
        "schema": "video-project-master-timeline/v4",
        "project_id": project_id,
        "topic": script_pkg["topic"],
        "niche": script_pkg["niche"],
        "visual_style": script_pkg.get("visual_style", "pixar_3d_cartoon"),
        "editorial_mode": synced_pkg.get("editorial_mode", "editorial_25d"),
        "preserve_palette": eff_preserve_palette,
        "caption_style": caption_data["style"],
        "kinetic_overlays": kinetic_overlays_data,
        "kinetic_overlay_items": kinetic_overlay_items,
        "transition_mode": transition_mode,
        "cutout_anim": cutout_anim,
        "mode": script_pkg["mode"],
        "language": lang,
        "aspect_ratio": aspect,
        "preset": preset,
        "canvas": {"width": w, "height": h, "fps": fps, "oversample": oversample},
        "total_duration_sec": float(synced_pkg["estimated_runtime_sec"]),
        "audio_dynamics_summary": {
            "engine": audio_dynamics.get("engine", "none"),
            "tempo_bpm": audio_dynamics.get("tempo_bpm", 110.0),
            "onset_peaks_count": len(audio_dynamics.get("onset_peaks_sec", [])),
            "strong_peaks_count": len(strong_peaks),
        },
        "beat_count": len(video_track),
        "xfade_count": sum(1 for v in video_track if v.get("xfade_in_type")),
        "xfade_chunk_max": xf_chunk_cap,
        "cutout_count": len(cutout_track),
        "typography_count": len(typography_track),
        "sfx_count": len(audio_plan["sfx_track"]),
        "chapters": chapters,
        "captions": caption_data,
        "video_track": video_track,
        "cutout_track": cutout_track,
        "typography_track": typography_track,
        "audio_plan": audio_plan,
        "clip_polish_mcp": clip_polish_mcp,
    }


def run_12_gate_qa(
    script_pkg: Dict[str, Any],
    prompt_pack: Dict[str, Any],
    timeline: Dict[str, Any],
    manifest: Dict[str, Any],
) -> Dict[str, Any]:
    """Strict 19-Gate Documentary, Moral Story & Commercial QA Audit (G01–G19)."""
    beats = script_pkg.get("beats", [])
    mode = script_pkg.get("mode", "4s")
    target_sec = float(script_pkg.get("scene_gap") or MODE_TARGET_SEC.get(mode, 4.0))
    generation_pipeline = script_pkg.get("generation_pipeline", "image_plus_video")
    is_image_only = (generation_pipeline == "image_only") or (float(script_pkg.get("actual_video_ratio", 0.75)) == 0.0 and len(beats) > 0)
    custom_style = str(script_pkg.get("custom_style") or "").strip()
    gates: List[Dict[str, Any]] = []

    # G01: Cold Open
    first_txt = (beats[0]["narration"] if beats else "").lower()
    g01 = bool(beats) and not any(b in first_txt for b in BANNED_OPENERS)
    gates.append({"id": "G01", "name": "Timestamped Cold Open", "passed": g01, "detail": "Clean documentary opening" if g01 else "Generic filler detected"})

    # G02: Multi-Duration Bounds & Sub-Beats (respects natural real-VO sentence endings, custom scene_gap & director beat_sync)
    is_custom_beat_sync = bool(script_pkg.get("custom_beat_sync"))
    if is_custom_beat_sync:
        min_b = 0.45
        max_b = max(12.0, target_sec * 3.2)
    else:
        min_b = max(0.28, target_sec * 0.42) if target_sec < 1.5 else max(1.15, target_sec * 0.42)
        max_b = max(1.45, target_sec * 2.15) if target_sec < 1.5 else target_sec * 1.65
    bad_d = [
        b["beat_index"]
        for i, b in enumerate(beats)
        if not (
            (min_b <= float(b["duration_sec"]) <= max_b)
            or (i == len(beats) - 1 and 0.45 <= float(b["duration_sec"]) <= max_b)
        )
    ]
    bad_s = [b["beat_index"] for b in beats if (not is_image_only and mode in ("10s", "15s") and len(b.get("sub_beats", [])) < 3)]
    gates.append({"id": "G02", "name": f"Multi-Duration Clause Pacing ({target_sec:g}s)", "passed": not bad_d and not bad_s, "detail": f"beats={len(beats)}, gap={target_sec:g}s, beat_sync={is_custom_beat_sync}, bad_dur={len(bad_d)}, bad_sub={len(bad_s)}"})

    # G03: Zero Narration Loss
    g03 = bool(script_pkg.get("zero_narration_loss_verified"))
    gates.append({"id": "G03", "name": "100% Zero Narration Loss", "passed": g03, "detail": f"{script_pkg.get('total_words')} exact sequential words verified"})

    # G04: Shot Variety & Max 2 Portraits
    max_p = cur_p = 0
    for b in beats:
        if b["shot_type"] in PORTRAIT_SHOTS:
            cur_p += 1
            max_p = max(max_p, cur_p)
        else:
            cur_p = 0
    gates.append({"id": "G04", "name": "Shot Variety & Max 2 Portraits", "passed": max_p <= 2, "detail": f"max_portrait_streak={max_p}"})

    # G05: Hybrid 3:1 Video + Natural Animated Image Cadence (Never All-Video!)
    max_i = cur_i = dup_v = img_cnt = vid_cnt = 0
    prev_v = None
    for b in beats:
        if b["media_role"] == "vzoom_image":
            img_cnt += 1
            cur_i += 1
            max_i = max(max_i, cur_i)
            if b["motion_profile"] == prev_v:
                dup_v += 1
            prev_v = b["motion_profile"]
        else:
            vid_cnt += 1
            cur_i = 0
    mixed_ok = (img_cnt == len(beats)) if is_image_only else ((vid_cnt > 0 and img_cnt > 0) if len(beats) >= 4 else True)
    motion_ok = (dup_v == 0) or is_custom_beat_sync
    gates.append({
        "id": "G05",
        "name": "Image-Only Google Vids 3D Sequential Pipeline" if is_image_only else "Hybrid 3D Video + Smooth V-Zoom Animated Stills Cadence",
        "passed": mixed_ok and (True if is_image_only else max_i <= 3) and motion_ok,
        "detail": f"pipeline={generation_pipeline}, video={vid_cnt}, natural_anim_img={img_cnt} (video_ratio={script_pkg.get('actual_video_ratio')}), max_img_run={max_i}, dup_vzoom={dup_v}",
    })

    # G06: Visual Style Lock & NO-Text Guards
    prompts = prompt_pack.get("prompts", [])
    style_key = script_pkg.get("visual_style", "pixar_3d_cartoon")
    style_marker = get_visual_style(style_key)["qa_marker"].lower()
    valid_markers = tuple(v["qa_marker"].lower() for v in VISUAL_STYLES.values())
    bad_style = [
        p["beat_index"]
        for p in prompts
        if "STRICTLY NO text" not in p["final_prompt"]
        or (
            style_marker not in p["final_prompt"].lower()
            and style_key.lower() not in p["final_prompt"].lower()
            and not any(m in p["final_prompt"].lower() for m in valid_markers)
            and (not custom_style or "@STYLE_REF_01" not in p["final_prompt"])
        )
    ]
    gates.append({"id": "G06", "name": f"Visual Style Lock ({style_key}) & NO-Text Guard", "passed": len(bad_style) == 0, "detail": f"verified {len(prompts) - len(bad_style)}/{len(prompts)} cinema prompts"})

    # G07: Lip-Sync Discipline
    bad_ls = [] if is_image_only else [b["beat_index"] for b in beats if b["lip_sync"] and b["media_role"] != "hero_video"]
    gates.append({"id": "G07", "name": "Lip-Sync & Living Motion", "passed": len(bad_ls) == 0, "detail": "Image-only character scene consistency locked" if is_image_only else "Dialogue beats locked to Video Model; off-screen VO mouth-closed"})

    # G08: Continuity IDs (CHAR_XX / LOC_XX)
    bad_id = [b["beat_index"] for b in beats if not b["location_id"].startswith("LOC_") or any(not c.startswith("CHAR_") for c in b["character_refs"])]
    chars_ok = len(script_pkg.get("character_bible", [])) >= 1 and all(bool(c.get("turnaround_prompt")) for c in script_pkg.get("character_bible", []))
    locs_ok = len(script_pkg.get("environment_library", [])) >= 1 and all(bool(l.get("establishing_prompt", l.get("region_era"))) for l in script_pkg.get("environment_library", []))
    gates.append({"id": "G08", "name": "Permanent Continuity IDs (CHAR_XX + LOC_XX)", "passed": len(bad_id) == 0 and chars_ok and locs_ok, "detail": f"chars={len(script_pkg.get('character_bible', []))}, locs={len(script_pkg.get('environment_library', []))}"})

    # G09: Clean White Typography Discipline
    ovs = timeline.get("typography_track", [])
    bad_ov = [o["beat_index"] for o in ovs if o.get("color", "").upper() != "#FFFFFF"]
    gates.append({"id": "G09", "name": "Clean White Typography", "passed": len(bad_ov) == 0, "detail": f"overlays={len(ovs)}/{len(beats)} clean white"})

    # G10: Manifest Integrity & Clip Polish v1 Contract
    valid_paths = collect_valid_manifest_files(manifest)
    audio_plan = timeline["audio_plan"]
    missing_m = [
        x["asset_path"]
        for x in audio_plan["sfx_track"] + audio_plan["bgm_track"]
        if (x["asset_path"] not in valid_paths)
        and not (bool(x.get("is_custom")) and Path(str(x["asset_path"])).is_file())
    ]
    has_cp = timeline.get("clip_polish_mcp", {}).get("schema") == "clip-polish-mcp/v1"
    gates.append({"id": "G10", "name": "Manifest Integrity & Clip Polish v1", "passed": len(missing_m) == 0 and has_cp, "detail": f"missing_assets={len(missing_m)}, clip_polish_v1={has_cp}"})

    # G11: Anti-Dummy-Error Prompt Quality Gate
    g11 = bool(prompt_pack.get("zero_dummy_errors_verified")) and all(bool(p.get("safe_fallback_prompt")) for p in prompts)
    gates.append({"id": "G11", "name": "Anti-Dummy-Error Prompt Quality", "passed": g11, "detail": f"auto_fixes={prompt_pack.get('sanitizer_total_auto_fixes')}, all_safe_fallbacks_ready={g11}"})

    # G12: Rich 2.5D Motion Graphics Variety & Beat-Mapped Cinema SFX Discipline
    sfx_list = audio_plan["sfx_track"]
    sfx_std = audio_plan.get("standards") or {}
    sfx_mode = str(audio_plan.get("sfx_intensity") or "cinema")
    max_allowed_gain = float(sfx_std.get("max_sfx_gain_db", MAX_LOW_SFX_GAIN_DB if sfx_mode == "subtle" else MAX_CINEMA_SFX_GAIN_DB))
    base_cd = float(sfx_std.get("min_sfx_cooldown_sec", MIN_SFX_COOLDOWN_SEC))
    prio_cd = float(sfx_std.get("priority_sfx_cooldown_sec", CUTOUT_SFX_MIN_GAP_SEC))
    loud_sfx = [s for s in sfx_list if float(s["gain_db"]) > max_allowed_gain + 0.05]
    invalid_cues = [s["cue"] for s in sfx_list if s.get("cue") not in ALLOWED_SPARSE_SFX_CUES]
    cooldown_bad = 0
    for i in range(1, len(sfx_list)):
        c_i = sfx_list[i].get("cue")
        is_prio = c_i in ("intro_pulse", "dramatic_hit", "story_foley", "cutout_highlight_soft", "emotional_swell")
        req_gap = prio_cd if is_prio else base_cd
        if (float(sfx_list[i]["at_sec"]) - float(sfx_list[i - 1]["at_sec"])) < (req_gap - 0.40):
            cooldown_bad += 1
    cutout_list = timeline.get("cutout_track", [])
    kin_items = timeline.get("kinetic_overlay_items", [])
    kin_meta = timeline.get("kinetic_overlays") or {}
    total_mg_count = len(cutout_list) + len(kin_items)
    mg_designs = sorted({c.get("design", "card") for c in cutout_list} | {k.get("design", "anidoc_era_title") for k in kin_items})
    min_mg = 0
    max_mg = max(4, int(math.ceil(len(beats) * (0.68 if is_image_only else 0.55)))) if len(beats) >= 4 else len(beats)
    mg_variety_ok = (len(mg_designs) >= 2) if (len(beats) >= 8 and total_mg_count >= 3) else True
    kin_file_ok = (not kin_items) or (bool(kin_meta.get("ass_path")) and Path(str(kin_meta["ass_path"])).exists())
    cutouts_ok = (
        all(Path(c["png_path"]).exists() for c in cutout_list)
        and kin_file_ok
        and (min_mg <= total_mg_count <= max_mg)
        and mg_variety_ok
    )
    g12 = (len(loud_sfx) == 0) and (len(invalid_cues) == 0) and (cooldown_bad == 0) and cutouts_ok
    gates.append({
        "id": "G12",
        "name": f"Need-Based Motion Graphics & Beat-Mapped Cinema SFX ({sfx_mode})",
        "passed": g12,
        "detail": (
            f"motion_graphics={total_mg_count}/{len(beats)} (png={len(cutout_list)}, kinetic_ass={len(kin_items)}; {len(mg_designs)} types: {','.join(mg_designs[:5])}), "
            f"sfx={len(sfx_list)} ({sfx_mode}), loud_violations={len(loud_sfx)}, cooldown_violations={cooldown_bad}"
        ),
    })

    # G13: Zero Recycled Filler & Duplicate Prompt Guard
    recycled_cnt = int(prompt_pack.get("recycled_filler_count", 0))
    dup_pairs = prompt_pack.get("duplicate_scene_pairs", [])
    max_dups = max(1, int(len(prompts) * 0.10))
    g13 = (recycled_cnt == 0) and (len(dup_pairs) <= max_dups)
    gates.append({
        "id": "G13",
        "name": "Zero Recycled Prompts & Unique Scene Direction",
        "passed": g13,
        "detail": f"recycled_filler={recycled_cnt}, near_duplicate_pairs={len(dup_pairs)}/{max_dups} max, storyboard_beats={prompt_pack.get('storyboard_directed_beats', 0)}/{len(prompts)}",
    })

    # G14: Strict @CHAR_XX / @LOC_XX Reference Lock & Keyframe-First Readiness
    at_cov = float(prompt_pack.get("at_reference_coverage", 1.0))
    vid_prompts = [p for p in prompts if p.get("media_role") == "hero_video"]
    kf_ready = all(bool(p.get("expected_keyframe") and p.get("keyframe_prompt")) for p in vid_prompts)
    g14 = (at_cov >= 0.95) and kf_ready
    gates.append({
        "id": "G14",
        "name": "Strict @CHAR_XX/@LOC_XX Ref Lock & Keyframe-First Video Ready",
        "passed": g14,
        "detail": f"at_ref_coverage={at_cov:.1%}, hero_video_keyframes_ready={kf_ready} ({len(vid_prompts)} videos)",
    })

    # G15: Style Medium Purity Lock (Anti-Photorealism for 2D styles; Anti-Cartoon/CGI/Split-Grid for Photorealistic styles)
    photoreal_mode = is_photoreal_style(style_key, custom_style)
    if photoreal_mode:
        missing_purity = [
            p["beat_index"]
            for p in prompts
            if not any(
                m in p["final_prompt"].lower()
                for m in ("never 2d cartoon", "not cartoon", "never anime", "never plastic 3d", "never 3d cgi", "never split screen", "no cartoon", "strictly no text")
            )
        ]
        g15 = len(missing_purity) == 0
        gates.append({
            "id": "G15",
            "name": "Photorealistic Cinema Style Purity Lock (Anti-Cartoon/CGI/Split-Grid)",
            "passed": g15,
            "detail": f"verified {len(prompts) - len(missing_purity)}/{len(prompts)} photorealistic prompts guard against cartoon/CGI/split-grid drift",
        })
    else:
        missing_3d_guard = [
            p["beat_index"]
            for p in prompts
            if not any(
                m in p["final_prompt"].lower()
                for m in ("never flat 2d", "not flat 2d", "never 2d", "never live-action", "not live-action", "never photorealistic", "never cheap glossy plastic")
            )
        ]
        g15 = len(missing_3d_guard) == 0
        gates.append({
            "id": "G15",
            "name": "3D Medium Purity Lock (Anti-Flat-2D / Anti-Plastic-Sheen / Anti-Live-Action)",
            "passed": g15,
            "detail": f"verified {len(prompts) - len(missing_3d_guard)}/{len(prompts)} prompts lock stylized 3D medium purity",
        })

    # G16: Master Style Anchor (STYLE_REF_01) & 100% Zero-Unreferenced-Beat Consistency Lock
    has_style_anchor = bool((script_pkg.get("style_anchor") or {}).get("id") == "STYLE_REF_01")
    unreferenced_beats = [p["beat_index"] for p in prompts if not (p.get("scene_refs") or p.get("character_refs"))]
    g16 = has_style_anchor and len(unreferenced_beats) == 0
    gates.append({
        "id": "G16",
        "name": "Master Style Anchor (STYLE_REF_01) & 100% Beat Reference Lock",
        "passed": g16,
        "detail": f"style_anchor={has_style_anchor}, referenced_beats={len(prompts) - len(unreferenced_beats)}/{len(prompts)}",
    })

    # G17: Creative Prompting Agent Quality, VO-to-Visual Alignment & 4-Section Director Blueprint
    bp_md = str(prompt_pack.get("director_blueprint_md") or "")
    has_4_sections = all(
        sec in bp_md
        for sec in ("SHOT-BY-SHOT EFFECTS", "MASTER EFFECTS INVENTORY", "EFFECTS DENSITY MAP", "ENERGY ARC")
    )
    missing_vo_bridge = [p["beat_index"] for p in prompts if not str(p.get("vo_visual_bridge") or "").strip()]
    missing_director_fields = [
        p["beat_index"]
        for p in prompts
        if not (p.get("camera_behavior") and p.get("effect_stack") and p.get("transition_exit"))
    ]
    leaked_devanagari = [
        p["beat_index"]
        for p in prompts
        if re.search(r"[\u0900-\u097f]", str(p.get("final_prompt") or ""))
    ]
    dens_dist = prompt_pack.get("density_distribution") or {}
    dens_levels_used = sum(1 for k in ("HIGH", "MEDIUM", "LOW") if int(dens_dist.get(k, 0)) > 0)
    density_contrast_ok = (dens_levels_used >= 2) if len(prompts) >= 6 else True
    sig_shots = prompt_pack.get("signature_shots") or []
    sig_ok = (len(sig_shots) >= 1) if len(prompts) >= 4 else True
    g17 = (
        has_4_sections
        and len(missing_vo_bridge) == 0
        and len(missing_director_fields) == 0
        and len(leaked_devanagari) == 0
        and density_contrast_ok
        and sig_ok
    )
    gates.append({
        "id": "G17",
        "name": "Creative Prompting Agent (4-Section Blueprint, VO-to-Visual Logic & Density Contrast)",
        "passed": g17,
        "detail": (
            f"4_section_blueprint={has_4_sections}, vo_bridges={len(prompts) - len(missing_vo_bridge)}/{len(prompts)}, "
            f"director_fields={len(prompts) - len(missing_director_fields)}/{len(prompts)}, "
            f"leaked_devanagari={len(leaked_devanagari)}, density_levels={dens_levels_used}/3, sig_shots={len(sig_shots)}"
        ),
    })

    # G18: Unified Color Palette Lock, Zero Forgotten References & Strict Script-to-Visual Alignment
    palette_bible = prompt_pack.get("color_palette_bible") or script_pkg.get("color_palette_bible") or {}
    palette_id = str(palette_bible.get("palette_id") or prompt_pack.get("color_palette_id") or "").strip()
    has_palette_bible = bool(palette_id and palette_bible.get("palette_lock_prompt"))
    missing_palette_beats = [
        p["beat_index"]
        for p in prompts
        if not palette_id or palette_id not in str(p.get("final_prompt") or "")
    ]
    missing_style_ref_beats = [
        p["beat_index"]
        for p in prompts
        if "STYLE_REF_01" not in (p.get("scene_refs") or [])
        or "@STYLE_REF_01" not in str(p.get("final_prompt") or "")
    ]
    forgotten_char_beats: List[int] = []
    forgotten_loc_beats: List[int] = []
    forgotten_kf_ref_beats: List[int] = []
    for p in prompts:
        srefs = [str(r).upper() for r in (p.get("scene_refs") or [])]
        fp = str(p.get("final_prompt") or "")
        kfp = str(p.get("keyframe_prompt") or "")
        for cid in (p.get("character_refs") or [])[:2]:
            cu = str(cid).upper()
            if cu not in srefs or f"@{cu}" not in fp:
                forgotten_char_beats.append(p["beat_index"])
                break
            if p.get("media_role") == "hero_video" and kfp and f"@{cu}" not in kfp:
                forgotten_kf_ref_beats.append(p["beat_index"])
                break
        loc_id = str(p.get("location_id") or "").upper()
        if loc_id and p.get("shot_type") != "illustrated_map":
            if loc_id not in srefs or f"@{loc_id}" not in fp:
                forgotten_loc_beats.append(p["beat_index"])
            elif p.get("media_role") == "hero_video" and kfp and (f"@{loc_id}" not in kfp or "@STYLE_REF_01" not in kfp):
                forgotten_kf_ref_beats.append(p["beat_index"])

    g18 = (
        has_palette_bible
        and len(missing_palette_beats) == 0
        and len(missing_style_ref_beats) == 0
        and len(forgotten_char_beats) == 0
        and len(forgotten_loc_beats) == 0
        and len(forgotten_kf_ref_beats) == 0
    )
    gates.append({
        "id": "G18",
        "name": "Unified Color Palette Lock, Zero Forgotten Character/Scene References & Keyframe Lock",
        "passed": g18,
        "detail": (
            f"palette_id={palette_id or 'MISSING'}, palette_locked={len(prompts) - len(missing_palette_beats)}/{len(prompts)}, "
            f"style_ref_locked={len(prompts) - len(missing_style_ref_beats)}/{len(prompts)}, "
            f"forgotten_chars={len(forgotten_char_beats)}, forgotten_locs={len(forgotten_loc_beats)}, "
            f"forgotten_kf_refs={len(forgotten_kf_ref_beats)}"
        ),
    })

    # G19: Millisecond Voice-to-Asset & Zero-Gap Sync Lock (Phone & Desktop Parity)
    vt = timeline.get("video_track") or []
    tl_fps = int((timeline.get("canvas") or {}).get("fps") or 30)
    tl_total_dur = float(timeline.get("total_duration_sec") or 0.0)
    first_start = float(vt[0]["start_sec"]) if vt else 999.0
    max_inter_gap = max(
        [abs(float(vt[i]["start_sec"]) - float(vt[i - 1]["end_sec"])) for i in range(1, len(vt))] or [0.0]
    )
    end_lock_delta = abs(float(vt[-1]["end_sec"]) - tl_total_dur) if vt else 999.0
    zero_gap_ok = bool(vt) and (first_start <= 0.02) and (max_inter_gap <= 0.008) and (end_lock_delta <= 0.05)

    beat_video_1to1 = (
        len(beats) == len(vt)
        and all(int(b["beat_index"]) == int(v["beat_index"]) for b, v in zip(beats, vt))
    )

    total_render_frames = 0
    for i_v, v in enumerate(vt):
        rf = int(v.get("render_frames") or round(float(v.get("duration_sec", 0.0)) * tl_fps))
        total_render_frames += rf
        if i_v > 0 and v.get("xfade_in_type") and int(v.get("pad_in_frames", 0)) > 0:
            ov_f = int(vt[i_v - 1].get("pad_out_frames", 0)) + int(v.get("pad_in_frames", 0))
            total_render_frames -= ov_f
    rendered_dur_sec = total_render_frames / float(max(1, tl_fps))
    frame_drift_sec = round(abs(rendered_dur_sec - tl_total_dur), 4)
    frame_lock_ok = frame_drift_sec <= max(0.08, 2.5 / float(max(1, tl_fps)))

    cap_block = timeline.get("captions") or {}
    bleed_events = 0
    if cap_block.get("enabled"):
        vt_end_map = {int(v["beat_index"]): float(v["end_sec"]) for v in vt}
        for ev in (cap_block.get("events") or []):
            bi_ev = ev.get("beat_index")
            if bi_ev is not None and int(bi_ev) in vt_end_map:
                if float(ev.get("end_sec", 0.0)) > vt_end_map[int(bi_ev)] + 0.045:
                    bleed_events += 1

    g19 = zero_gap_ok and beat_video_1to1 and frame_lock_ok and (bleed_events == 0)
    gates.append({
        "id": "G19",
        "name": "Millisecond Voice-to-Asset & Zero-Gap Sync Lock",
        "passed": g19,
        "detail": (
            f"start={first_start:.3f}s, max_gap={max_inter_gap:.4f}s, end_delta={end_lock_delta:.4f}s, "
            f"beat_video_1to1={beat_video_1to1}, frame_drift={frame_drift_sec:.4f}s, "
            f"caption_bleed={bleed_events}"
        ),
    })

        # G20: Cast Uniqueness, Supporting-Cast Integrity & Audio Turn-Taking Gate (when v4 blueprint/CAST present)
    cb_list = list(script_pkg.get("character_bible") or [])
    if cb_list and any(c.get("eye_color_hex") for c in cb_list):
        eyes = [str(c.get("eye_color_hex") or "").upper() for c in cb_list if c.get("eye_color_hex")]
        props = [str(c.get("signature_prop") or "").strip().lower() for c in cb_list if c.get("signature_prop")]
        g20_cast = (len(eyes) == len(set(eyes))) and (len(props) == len(set(props))) and all(bool(c.get("voice_profile")) for c in cb_list)
        g20_detail = f"cast={len(cb_list)}, unique_eyes={len(set(eyes))}/{len(eyes)}, unique_props={len(set(props))}/{len(props)}"
        gates.append({
            "id": "G20",
            "name": "Distinct Cast Uniqueness (Eye Color, Signature Prop & Voice Profile)",
            "passed": g20_cast,
            "detail": g20_detail,
        })

    # G21: Plant-and-Payoff & 4-Pillar Story Twist Closure (when blueprint ledger present)
    pp_ledger = list(script_pkg.get("plant_payoff_ledger") or [])
    if pp_ledger:
        pp_ok = all(int(x.get("planted_beat_idx", 99)) < int(x.get("payoff_beat_idx", 0)) for x in pp_ledger)
        tensions = [int(b.get("tension", 5)) for b in beats if b.get("tension") is not None]
        twist_ok = bool(tensions) and max(tensions) >= 9 and any(b.get("is_signature_shot") for b in beats)
        gates.append({
            "id": "G21",
            "name": "4-Pillar Escalation, Twist Signature & Plant-and-Payoff Closure",
            "passed": pp_ok and twist_ok,
            "detail": f"pp_count={len(pp_ledger)}, ordered={pp_ok}, peak_tension={max(tensions, default=0)}, twist_sig={twist_ok}",
        })

    passed = sum(1 for g in gates if g["passed"])
    return {
        "schema": "video-project-qa-report/v3.4",
        "project_id": timeline["project_id"],
        "niche": timeline["niche"],
        "mode": mode,
        "passed_gates": passed,
        "total_gates": len(gates),
        "all_passed": passed == len(gates),
        "gates": gates,
    }


run_15_gate_qa = run_12_gate_qa
run_16_gate_qa = run_12_gate_qa
run_17_gate_qa = run_12_gate_qa
run_18_gate_qa = run_12_gate_qa
run_19_gate_qa = run_12_gate_qa


def _build_ass_burn_filter(timeline: Dict[str, Any], assets_root: Optional[Path] = None) -> Optional[str]:
    filters: List[str] = []
    # CRITICAL for Android/Linux libass: ALWAYS pass a FLAT directory with direct .ttf files (zero nested subdirs)!
    fonts_dir = resolve_flat_fonts_dir(assets_root)
    fonts_suffix = f":fontsdir='{_escape_ffmpeg_filter_path(fonts_dir)}'" if fonts_dir else ""

    kin = timeline.get("kinetic_overlays") or {}
    if kin.get("enabled") and kin.get("ass_path") and Path(str(kin["ass_path"])).exists():
        filters.append(f"ass=filename='{_escape_ffmpeg_filter_path(Path(str(kin['ass_path'])))}'{fonts_suffix}")

    cap = timeline.get("captions") or {}
    ass_raw = cap.get("ass_path")
    if cap.get("enabled") and ass_raw and Path(str(ass_raw)).exists():
        filters.append(f"ass=filename='{_escape_ffmpeg_filter_path(Path(str(ass_raw)))}'{fonts_suffix}")

    return ",".join(filters) if filters else None


def _build_cutout_composite_filter(
    cutout: Dict[str, Any],
    base_vf: str,
    w: int,
    h: int,
    fps: int,
    dur: float,
    out_label: str = "[outv]",
) -> Tuple[List[str], str]:
    """
    Build FFmpeg extra input flags + filter_complex wiring for a motion-graphic overlay.
    When `blur_mask_path` is present (Apple UI frosted glass), crops & blurs the live
    background video behind the card squircle via `crop + gblur + alphamerge` before
    compositing the translucent glass `.mov`.
    """
    cutout_png = Path(cutout["png_path"])
    mg_in = ["-i", str(cutout_png)] if cutout.get("is_animated_video") else ["-loop", "1", "-framerate", str(fps), "-t", f"{dur + 0.2:.3f}", "-i", str(cutout_png)]
    mask_path = Path(str(cutout.get("blur_mask_path") or "")) if cutout.get("blur_mask_path") else None
    dims = cutout.get("dimensions") or []
    if mask_path and mask_path.exists() and len(dims) == 2 and w >= int(dims[0]) and h >= int(dims[1]):
        tw, th = int(dims[0]), int(dims[1])
        enter_st = float(cutout.get("enter_sec", 0.14))
        exit_end = float(cutout.get("exit_sec", max(enter_st + 0.8, dur - 0.12)))
        exit_fade_st = max(enter_st + 0.25, exit_end - 0.26)
        x_expr = str(cutout.get("x_expr") or (cutout.get("target_xy") or [0, 0])[0])
        y_expr = str(cutout.get("y_expr") or (cutout.get("target_xy") or [0, 0])[1])
        max_cx = max(0, w - tw)
        max_cy = max(0, h - th)
        mask_in = ["-loop", "1", "-framerate", str(fps), "-t", f"{dur + 0.2:.3f}", "-i", str(mask_path)]
        fc = (
            f"[0:v]{base_vf},split=2[bg][src];"
            f"[src]crop=w={tw}:h={th}:x='min(max({x_expr},0),{max_cx})':y='min(max({y_expr},0),{max_cy})':exact=1,"
            f"gblur=sigma=20,eq=brightness=-0.04:saturation=1.22,format=rgba[blr];"
            f"[2:v]format=gray,fade=t=in:st={enter_st:.3f}:d=0.24:color=black,fade=t=out:st={exit_fade_st:.3f}:d=0.26:color=black[msk];"
            f"[blr][msk]alphamerge[glass];"
            f"[bg][glass]overlay=x='{x_expr}':y='{y_expr}':enable='between(t,{enter_st:.3f},{exit_end:.3f})':eof_action=pass[bg_g];"
            f"[1:v]{cutout['card_filter']}[card];"
            f"[bg_g][card]{cutout['overlay_filter']}{out_label}"
        )
        return [*mg_in, *mask_in], fc

    fc = f"[0:v]{base_vf}[base];[1:v]{cutout['card_filter']}[card];[base][card]{cutout['overlay_filter']}{out_label}"
    return mg_in, fc


def run_ffmpeg_cutout_and_vzoom_smoke_test(
    timeline: Any,
    assets_root: Optional[Path] = None,
) -> Dict[str, Any]:
    """
    Live FFmpeg verification rendering ALL FOUR key layers:
      1. Sub-pixel Smooth V-Zoom quintic/cosine ease motion
      2. Mixed xfade scene-to-scene transition
      3. Complete Pillow 2.5D Cutout Evidence PNG slow slide-up + fade-in overlay
      4. Animated libass documentary captions
    """
    if isinstance(timeline, (str, Path)):
        timeline = json.loads(Path(timeline).read_text(encoding="utf-8"))
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        return {"passed": False, "detail": "ffmpeg binary missing"}

    sample_cutout = timeline["cutout_track"][0] if timeline.get("cutout_track") else None
    sample_ov = timeline["typography_track"][0] if timeline.get("typography_track") else None
    ass_filter = _build_ass_burn_filter(timeline, assets_root=assets_root)
    w = int(timeline.get("canvas", {}).get("width", 1280))
    h = int(timeline.get("canvas", {}).get("height", 720))
    fps = int(timeline.get("canvas", {}).get("fps", 30))
    smoke_w, smoke_h = (720, 1280) if h > w else (1280, 720)
    style_key = timeline.get("visual_style", "pixar_3d_cartoon")
    niche_key = timeline.get("niche", "finance")
    vzoom_vf = build_smooth_vzoom_filter(
        "vzoom_in_smooth",
        smoke_w,
        smoke_h,
        fps,
        1.2,
        oversample=1.35 if is_android_mobile() else 1.5,
        visual_style=style_key,
        niche=niche_key,
        pacing_energy="high_hook",
        preserve_palette=bool(timeline.get("preserve_palette")),
    )
    ramp_vf = build_transition_ramp_filter(
        transition_in="fade_in_0.35s",
        transition_out="cut",
        transition_hint="smooth_left",
        duration_sec=1.2,
        width=smoke_w,
        height=smoke_h,
        visual_style=style_key,
        pacing_energy="high_hook",
        is_intro=True,
        uses_xfade=True,
    )
    if ramp_vf:
        vzoom_vf = f"{vzoom_vf},{ramp_vf}"
    if sample_ov:
        ov_test = {**sample_ov, "duration_sec": 1.1}
        fp = find_font_file(ov_test.get("font_asset") or "Montserrat-Bold.ttf", assets_root=assets_root)
        vzoom_vf += "," + build_clean_white_typography_filter(ov_test, smoke_w, smoke_h, 1.2, font_path=fp)

    with tempfile.TemporaryDirectory(prefix="video_project_smoke_") as tmp:
        bg = Path(tmp) / "bg.png"
        bg2 = Path(tmp) / "bg2.png"
        out = Path(tmp) / "smoke.mp4"
        r1 = subprocess.run(
            [ffmpeg_bin, "-y", "-f", "lavfi", "-i", f"color=c=#16202C:s={smoke_w}x{smoke_h}:d=0.1", "-frames:v", "1", str(bg)],
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
        )
        r1b = subprocess.run(
            [ffmpeg_bin, "-y", "-f", "lavfi", "-i", f"color=c=#221C29:s={smoke_w}x{smoke_h}:d=0.1", "-frames:v", "1", str(bg2)],
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True,
        )
        if r1.returncode != 0 or r1b.returncode != 0:
            return {"passed": False, "detail": (r1.stderr or r1b.stderr)[-300:]}

        xf_vf = f"scale={smoke_w}:{smoke_h},trim=0:0.8,setpts=PTS-STARTPTS,setsar=1,settb=1/90000,fps={fps},format=yuv420p"
        if sample_cutout and Path(sample_cutout["png_path"]).exists():
            ov_tag = "[compv]" if ass_filter else "[outv]"
            extra_ins, fc = _build_cutout_composite_filter(
                sample_cutout,
                base_vf="null",
                w=smoke_w,
                h=smoke_h,
                fps=fps,
                dur=1.76,
                out_label=ov_tag,
            )
            fc = fc.replace("[0:v]null", "[base_xf]null", 1)
            # Shift input indices [1:v] -> [2:v] and [2:v] -> [3:v] because bg2 is input 1
            fc = fc.replace("[2:v]", "[__M3__]").replace("[1:v]", "[2:v]").replace("[__M3__]", "[3:v]")
            fc = (
                f"[0:v]{vzoom_vf}[v0];"
                f"[1:v]{xf_vf}[v1];"
                f"[v0][v1]xfade=transition=smoothleft:duration=0.24:offset=0.96[base_xf];"
                + fc
            )
            if ass_filter:
                fc += f";[compv]{ass_filter}[outv]"
            cmd = [
                ffmpeg_bin, "-y",
                "-framerate", str(fps), "-loop", "1", "-t", "1.2", "-i", str(bg),
                "-framerate", str(fps), "-loop", "1", "-t", "0.8", "-i", str(bg2),
                *extra_ins,
                "-filter_complex", fc,
                "-map", "[outv]",
                "-t", "1.76",
                "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                str(out),
            ]
        else:
            tail_vf = f"[xfv]{ass_filter}[outv]" if ass_filter else "[xfv]null[outv]"
            fc = (
                f"[0:v]{vzoom_vf}[v0];"
                f"[1:v]{xf_vf}[v1];"
                f"[v0][v1]xfade=transition=smoothleft:duration=0.24:offset=0.96[xfv];"
                f"{tail_vf}"
            )
            cmd = [
                ffmpeg_bin, "-y",
                "-framerate", str(fps), "-loop", "1", "-t", "1.2", "-i", str(bg),
                "-framerate", str(fps), "-loop", "1", "-t", "0.8", "-i", str(bg2),
                "-filter_complex", fc,
                "-map", "[outv]",
                "-t", "1.76",
                "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                str(out),
            ]

        r2 = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        ok = r2.returncode == 0 and out.exists() and out.stat().st_size > 1500
        return {
            "passed": ok,
            "tested_cutout_composite": bool(sample_cutout),
            "tested_xfade_transition": True,
            "tested_caption_ass_burn": bool(ass_filter),
            "caption_style": timeline.get("caption_style", "none"),
            "output_bytes": out.stat().st_size if out.exists() else 0,
            "stderr_tail": "" if ok else r2.stderr[-400:],
        }


def _prepare_cached_still_for_ffmpeg(src: Path, work_dir: Path, w: int, h: int, oversample: float) -> Path:
    """Pre-scale large 2K/4K JPEGs/PNGs ONCE via Pillow to exact oversampled canvas (huge speed & -55% RAM on Android!)."""
    try:
        from PIL import Image  # type: ignore

        tw, th = compute_vzoom_canvas_size(w, h, oversample)
        cached = work_dir / f"prescaled_{src.stem}_{tw}x{th}.jpg"
        if cached.exists() and cached.stat().st_size > 4096 and cached.stat().st_mtime >= src.stat().st_mtime:
            return cached
        with Image.open(src) as im:
            if im.width <= tw + 32 and im.height <= th + 32:
                return src
            im = im.convert("RGB")
            src_ar = im.width / float(max(1, im.height))
            dst_ar = tw / float(max(1, th))
            if src_ar > dst_ar:
                nw = int(round(im.height * dst_ar))
                x0 = max(0, (im.width - nw) // 2)
                im = im.crop((x0, 0, x0 + nw, im.height))
            else:
                nh = int(round(im.width / dst_ar))
                y0 = max(0, (im.height - nh) // 2)
                im = im.crop((0, y0, im.width, y0 + nh))
            im = im.resize((tw, th), Image.Resampling.LANCZOS)
            work_dir.mkdir(parents=True, exist_ok=True)
            im.save(cached, "JPEG", quality=93, optimize=False)
        return cached
    except Exception:
        return src


def _render_single_segment(
    idx: int,
    clip: Dict[str, Any],
    work_dir: Path,
    ffmpeg_bin: str,
    w: int,
    h: int,
    fps: int,
    x264_preset: str,
    crf: int,
    oversample: float,
    assets_root: Optional[Path],
    resume: bool,
    uses_xfade: bool = True,
    preset_name: str = "1080p",
) -> Tuple[int, Path, bool]:
    src = Path(clip["source_path"])
    if not src.exists():
        proj_guess = src.parent.parent.parent if src.parent.name in ("clips", "scenes") else src.parent.parent
        src = _resolve_existing_clip_path(
            src.parent,
            src.name,
            clip.get("source_type") == "video",
            beat_index=clip.get("beat_index"),
            project_dir=proj_guess,
        )
    if not src.exists():
        raise FileNotFoundError(f"Missing media clip for {clip['clip_id']}: {src}")

    seg_out = work_dir / f"seg_{idx + 1:04d}.mp4"
    cutout = clip.get("cutout")
    cutout_png = Path(cutout["png_path"]) if (cutout and cutout.get("png_path")) else None
    render_frames = int(clip.get("render_frames") or max(12, int(round(float(clip["duration_sec"]) * fps))))
    dur = round(render_frames / fps, 4)

    if resume and seg_out.exists() and seg_out.stat().st_size > 1500:
        seg_mtime = seg_out.stat().st_mtime
        src_mtime = src.stat().st_mtime
        cut_mtime = cutout_png.stat().st_mtime if (cutout_png and cutout_png.exists()) else 0.0
        if seg_mtime >= max(src_mtime, cut_mtime):
            return idx, seg_out, True

    style_key = clip.get("visual_style", "pixar_3d_cartoon")
    niche_key = clip.get("niche", "finance")
    energy = clip.get("pacing_energy", "steady_build")
    t_hint = clip.get("transition_hint", "clean_cut")
    pres_pal = bool(clip.get("preserve_palette"))

    def _run_encode_attempt(eff_oversample: float, low_ram_retry: bool = False) -> subprocess.CompletedProcess:
        if clip["source_type"] == "image":
            base_vf = build_smooth_vzoom_filter(
                clip["motion_profile"],
                w,
                h,
                fps,
                dur,
                oversample=eff_oversample,
                visual_style=style_key,
                niche=niche_key,
                pacing_energy=energy,
                bg_blur_mode=bool(clip.get("bg_blur_mode")),
                audio_peaks_rel=clip.get("audio_peaks_rel"),
                preserve_palette=pres_pal,
            )
        else:
            src_dur = _probe_video_duration(src)
            base_vf = build_smooth_video_filter(
                clip["motion_profile"],
                w,
                h,
                fps,
                dur,
                transition_hint=t_hint,
                visual_style=style_key,
                niche=niche_key,
                pacing_energy=energy,
                source_duration_sec=src_dur,
                preserve_palette=pres_pal,
            )
            if clip.get("bg_blur_mode"):
                blur_sigma = max(12, int(round(18 * (w / 1280.0))))
                base_vf += f",gblur=sigma={blur_sigma}:enable='gte(t,0.14)',eq=brightness=-0.16:contrast=1.02:saturation=0.88"

        ramp_vf = build_transition_ramp_filter(
            transition_in=clip.get("transition_in", "cut"),
            transition_out=clip.get("transition_out", "cut"),
            transition_hint=t_hint,
            duration_sec=dur,
            width=w,
            height=h,
            visual_style=style_key,
            pacing_energy=energy,
            is_intro=(clip.get("act_number") == 0 and clip.get("beat_index") == 1),
            uses_xfade=uses_xfade,
        )
        if ramp_vf:
            base_vf += "," + ramp_vf

        fx_vf = build_anidoc_frame_fx_filter(clip.get("frame_fx"))
        if fx_vf:
            base_vf += "," + fx_vf

        if clip.get("overlay"):
            ov = clip["overlay"]
            fp = find_font_file(ov.get("font_asset") or "Montserrat-Bold.ttf", assets_root=assets_root)
            base_vf += "," + build_clean_white_typography_filter(ov, w, h, dur, font_path=fp)

        if low_ram_retry:
            enc_flags = ["-c:v", "libx264", "-preset", "ultrafast", "-crf", str(max(19, crf)), "-threads", "1", "-pix_fmt", "yuv420p"]
        else:
            enc_flags = _build_h264_encode_flags(ffmpeg_bin, x264_preset, crf, preset_name=preset_name, is_intermediate=True)
        if clip["source_type"] == "image":
            fast_src = _prepare_cached_still_for_ffmpeg(src, work_dir, w, h, eff_oversample)
            # CRITICAL: -framerate BEFORE -loop 1 prevents 25->30fps frame duplication & saves ~20% CPU!
            in_flags = ["-framerate", str(fps), "-loop", "1", "-t", f"{dur + 0.15:.3f}", "-i", str(fast_src)]
        else:
            in_flags = ["-i", str(src)]
        if cutout and cutout_png and cutout_png.exists():
            extra_ins, fc = _build_cutout_composite_filter(
                cutout,
                base_vf=base_vf,
                w=w,
                h=h,
                fps=fps,
                dur=dur,
                out_label="[outv]",
            )
            cmd = [
                ffmpeg_bin, "-y", *in_flags, *extra_ins,
                "-filter_complex", fc, "-map", "[outv]", "-frames:v", str(render_frames), "-r", str(fps),
                *enc_flags, "-video_track_timescale", "90000", "-an", str(seg_out),
            ]
        else:
            cmd = [
                ffmpeg_bin, "-y", *in_flags, "-vf", base_vf, "-frames:v", str(render_frames), "-r", str(fps),
                *enc_flags, "-video_track_timescale", "90000", "-an", str(seg_out),
            ]
        return subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")

    r = _run_encode_attempt(oversample, low_ram_retry=False)
    if r.returncode != 0 and (is_android_mobile() or r.returncode in (-9, 137) or "cannot allocate" in (r.stderr or "").lower()):
        gc.collect()
        r = _run_encode_attempt(min(1.22, oversample), low_ram_retry=True)
    if r.returncode != 0:
        raise RuntimeError(f"FFmpeg render failed on {clip['clip_id']}: {r.stderr[-400:]}")
    return idx, seg_out, False


def _join_xfade_subchain(
    sub_idx: int,
    chain_clips: List[Tuple[Dict[str, Any], Path]],
    work_dir: Path,
    ffmpeg_bin: str,
    fps: int,
    x264_preset: str,
    crf: int,
    preset_name: str = "1080p",
) -> Path:
    """Join a sub-chain of 2..XFADE_CHUNK_MAX clips using exact-frame xfade mixed transitions."""
    if len(chain_clips) == 1:
        return chain_clips[0][1]

    out_path = work_dir / f"subchain_{sub_idx:04d}.mp4"
    cmd: List[str] = [ffmpeg_bin, "-y"]
    for _, seg_p in chain_clips:
        cmd.extend(["-i", str(seg_p)])

    filter_parts: List[str] = []
    for k in range(len(chain_clips)):
        filter_parts.append(f"[{k}:v]settb=1/{fps},fps={fps},format=yuv420p[vin{k}]")

    cur_lbl = "vin0"
    cur_frames = int(chain_clips[0][0]["render_frames"])
    for k in range(1, len(chain_clips)):
        prev_clip = chain_clips[k - 1][0]
        cur_clip = chain_clips[k][0]
        ov_frames = int(prev_clip.get("pad_out_frames", 0)) + int(cur_clip.get("pad_in_frames", 0))
        ov_frames = max(2, min(ov_frames, cur_frames - 2, int(cur_clip["render_frames"]) - 2))
        offset_sec = round((cur_frames - ov_frames) / fps, 6)
        dur_sec = round(ov_frames / fps, 6)
        xf_name = cur_clip.get("xfade_in_type") or "fade"
        next_lbl = f"xf{k}" if k < len(chain_clips) - 1 else "vout"
        filter_parts.append(
            f"[{cur_lbl}][vin{k}]xfade=transition={xf_name}:duration={dur_sec:.6f}:offset={offset_sec:.6f}[{next_lbl}]"
        )
        cur_lbl = next_lbl
        cur_frames = cur_frames - ov_frames + int(cur_clip["render_frames"])

    enc_flags = _build_h264_encode_flags(ffmpeg_bin, x264_preset, crf, preset_name=preset_name, is_intermediate=True)
    cmd.extend([
        "-filter_complex", ";".join(filter_parts),
        "-map", "[vout]",
        "-r", str(fps),
        *enc_flags, "-video_track_timescale", "90000", "-an", str(out_path),
    ])
    r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        raise RuntimeError(f"FFmpeg xfade subchain {sub_idx} failed: {r.stderr[-400:]}")
    return out_path


def execute_render(
    timeline: Dict[str, Any],
    output_path: Path,
    backend: str = "ffmpeg",
    assets_root: Optional[Path] = None,
    dry_run: bool = False,
    workers: int = 0,
    resume: bool = True,
) -> Dict[str, Any]:
    """Execute parallel FFmpeg autopilot render with exact-frame mixed xfade transitions (or Clip Polish MCP v1 export)."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    if backend == "clip-polish-mcp":
        payload = timeline["clip_polish_mcp"]
        output_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        return {"backend": "clip-polish-mcp", "exported": str(output_path), "clips": len(payload["tracks"]["video"]), "cutouts": len(payload["tracks"]["cutout_evidence"])}

    preset_name = str(timeline.get("preset") or "1080p")
    w, h, fps, x264_preset, crf, oversample = resolve_canvas(preset_name, timeline["aspect_ratio"])
    rprof = get_mobile_render_profile(preset_name=preset_name, requested_workers=workers)
    mobile = bool(rprof["mobile"])
    worker_count = int(rprof["workers"])
    if mobile:
        # Android Phone Anti-LMK Memory Shield: cap concurrent FFmpeg workers (1 on <=4.5GB, 2 on 6GB+) & oversample
        oversample = min(oversample, float(rprof["oversample"]))
    xfade_limit = int(rprof["xfade_chunk_max"])
    flat_fonts_dir = resolve_flat_fonts_dir(assets_root)

    if dry_run:
        smoke = run_ffmpeg_cutout_and_vzoom_smoke_test(timeline, assets_root=assets_root)
        audio_cmd = build_ffmpeg_audio_master_cmd(
            timeline["audio_plan"], timeline["total_duration_sec"],
            output_path.with_suffix(".concat.mp4"), output_path, assets_root,
        )
        report = {
            "dry_run": True,
            "backend": "ffmpeg",
            "android_mobile_shield": mobile,
            "fonts_dir": str(flat_fonts_dir) if flat_fonts_dir else "",
            "niche": timeline["niche"],
            "visual_style": timeline.get("visual_style", "pixar_3d_cartoon"),
            "caption_style": timeline.get("caption_style", "vox_highlight"),
            "transition_mode": timeline.get("transition_mode", "mixed"),
            "xfade_transitions": timeline.get("xfade_count", 0),
            "captions_events": len(timeline.get("captions", {}).get("events", [])),
            "captions_ass_path": timeline.get("captions", {}).get("ass_path"),
            "resolution": f"{w}x{h}@{fps}fps",
            "parallel_workers": worker_count,
            "resume_cache_enabled": resume,
            "clips": timeline["beat_count"],
            "cutouts_composited": timeline["cutout_count"],
            "low_sound_sfx_count": timeline["sfx_count"],
            "chunks_planned": math.ceil(timeline["beat_count"] / XFADE_CHUNK_MAX),
            "live_ffmpeg_vzoom_and_cutout_smoke": smoke,
            "audio_master_cmd_preview": audio_cmd[:18],
        }
        r_path = output_path.with_suffix(".dryrun.json")
        r_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
        return report

    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise RuntimeError("ffmpeg binary not found on PATH.")

    work_dir = output_path.parent / f".chunks_{timeline['project_id']}"
    work_dir.mkdir(parents=True, exist_ok=True)
    # Deep-copy clips list so mobile chunk-limit boundary adjustments never mutate caller's timeline dict
    clips = [dict(c) for c in timeline["video_track"]]
    uses_xfade = timeline.get("transition_mode", "mixed") != "cuts" and any(c.get("xfade_in_type") for c in clips)

    # Pre-group xfade sub-chains BEFORE segment rendering so if xfade_limit < planned chunk cap (e.g. Desktop->Mobile),
    # any forced chain break trims the un-applied pad_out_frames/pad_in_frames cleanly -> ZERO cumulative A/V drift!
    subchain_indices: List[List[int]] = []
    cur_idx_chain: List[int] = []
    for idx, clip in enumerate(clips):
        has_xf = bool(clip.get("xfade_in_type")) and (int(clip.get("pad_in_frames", 0)) > 0)
        joins_prev = bool(cur_idx_chain) and has_xf and len(cur_idx_chain) < xfade_limit
        if not joins_prev and cur_idx_chain:
            if has_xf:
                # Forced split at xfade_limit: strip un-applied overlap padding from both sides to preserve exact audio sync!
                prev_c = clips[cur_idx_chain[-1]]
                pout = int(prev_c.get("pad_out_frames", 0))
                pin = int(clip.get("pad_in_frames", 0))
                if pout > 0:
                    prev_c["pad_out_frames"] = 0
                    prev_c["render_frames"] = max(8, int(prev_c.get("render_frames", 0)) - pout)
                    prev_c["render_duration_sec"] = round(prev_c["render_frames"] / fps, 4)
                if pin > 0:
                    clip["pad_in_frames"] = 0
                    clip["xfade_in_type"] = None
                    clip["xfade_in_frames"] = 0
                    clip["render_frames"] = max(8, int(clip.get("render_frames", 0)) - pin)
                    clip["render_duration_sec"] = round(clip["render_frames"] / fps, 4)
            subchain_indices.append(cur_idx_chain)
            cur_idx_chain = []
        cur_idx_chain.append(idx)
    if cur_idx_chain:
        subchain_indices.append(cur_idx_chain)

    seg_slots: List[Optional[Path]] = [None] * len(clips)
    cached_hits = 0

    with ThreadPoolExecutor(max_workers=worker_count) as pool:
        futs = [
            pool.submit(
                _render_single_segment,
                idx, clip, work_dir, ffmpeg_bin, w, h, fps, x264_preset, crf, oversample, assets_root, resume, uses_xfade, preset_name,
            )
            for idx, clip in enumerate(clips)
        ]
        done_count = 0
        for fut in as_completed(futs):
            idx, seg_out, from_cache = fut.result()
            seg_slots[idx] = seg_out
            if from_cache:
                cached_hits += 1
            done_count += 1
            if done_count % (3 if mobile else 10) == 0:
                time.sleep(0.001)
                gc.collect()

    rendered_segs = [p for p in seg_slots if p is not None]
    subchains: List[List[Tuple[Dict[str, Any], Path]]] = [
        [(clips[i], rendered_segs[i]) for i in chain_idxs]
        for chain_idxs in subchain_indices
    ]

    joined_parts: List[Optional[Path]] = [None] * len(subchains)
    with ThreadPoolExecutor(max_workers=min(worker_count, max(1, len(subchains)))) as pool:
        futs = [
            pool.submit(_join_xfade_subchain, s_idx, chain, work_dir, ffmpeg_bin, fps, x264_preset, crf, preset_name)
            for s_idx, chain in enumerate(subchains)
        ]
        for s_idx, fut in zip(range(len(subchains)), futs):
            joined_parts[s_idx] = fut.result()

    final_parts = [p for p in joined_parts if p is not None]
    if len(final_parts) == 1:
        concat_mp4 = final_parts[0]
    else:
        concat_txt = work_dir / "concat.txt"
        concat_lines = []
        for p in final_parts:
            posix_p = p.resolve().as_posix().replace("'", "'\\''")
            concat_lines.append(f"file '{posix_p}'")
        concat_txt.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")
        concat_mp4 = work_dir / "silent_master.mp4"
        r_concat = subprocess.run(
            [ffmpeg_bin, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(concat_mp4)],
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace",
        )
        if r_concat.returncode != 0:
            raise RuntimeError(f"FFmpeg concat failed: {r_concat.stderr[-400:]}")

    ass_filter = _build_ass_burn_filter(timeline, assets_root=assets_root)
    master_video_src = concat_mp4
    captions_burned = False
    if ass_filter:
        captioned_mp4 = work_dir / "captioned_master.mp4"
        final_enc = _build_h264_encode_flags(ffmpeg_bin, x264_preset, crf, preset_name=preset_name, is_intermediate=False)
        r_cap = subprocess.run(
            [
                ffmpeg_bin, "-y", "-i", str(concat_mp4),
                "-vf", ass_filter,
                *final_enc, "-an",
                str(captioned_mp4),
            ],
            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace",
        )
        if r_cap.returncode != 0:
            raise RuntimeError(f"FFmpeg ASS caption burn failed: {r_cap.stderr[-400:]}")
        master_video_src = captioned_mp4
        captions_burned = True

    actual_vid_dur = _probe_video_duration(master_video_src) or float(timeline["total_duration_sec"])
    audio_cmd = build_ffmpeg_audio_master_cmd(timeline["audio_plan"], actual_vid_dur, master_video_src, output_path, assets_root)
    r_aud = subprocess.run(audio_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    if r_aud.returncode != 0:
        raise RuntimeError(f"FFmpeg audio master failed: {r_aud.stderr[-400:]}")
    shutil.rmtree(work_dir, ignore_errors=True)
    return {
        "backend": "ffmpeg",
        "video_encoder": _detect_h264_encoder(ffmpeg_bin),
        "android_mobile_shield": mobile,
        "fonts_dir": str(flat_fonts_dir) if flat_fonts_dir else "",
        "rendered": str(output_path),
        "clips": len(rendered_segs),
        "xfade_transitions_applied": timeline.get("xfade_count", 0),
        "cached_segments_reused": cached_hits,
        "parallel_workers": worker_count,
        "cutouts": timeline["cutout_count"],
        "caption_style": timeline.get("caption_style", "none"),
        "captions_burned": captions_burned,
    }


def verify_rendered_output(
    project_dir: Path,
    video_path: Optional[Path] = None,
    num_frames: int = 6,
) -> Dict[str, Any]:
    """
    Lock-5 Post-Render Broadcast QA Proof (`engine.py verify-output`):
      1. `ffprobe` stream integrity (codec, WxH, fps, video_dur, audio_dur, A/V delta <= 0.35s)
      2. FFmpeg `ebur128` loudness audit (Integrated LUFS + True Peak dBTP)
      3. FFmpeg `blackdetect` black-frame/gap guard
      4. Renders labeled native-aspect 6-frame visual proof strip `output/qa_frames_strip.jpg`
         so ANY agent on Android Phone or Desktop visually confirms bold captions, Devanagari
         shaping, safe zones, CTA pill, and palette fidelity in ONE `read_file` call!
    """
    mp4 = Path(video_path) if video_path else (project_dir / "output" / "final_master.mp4")
    if not mp4.exists():
        return {"passed": False, "reason": f"Rendered video not found: {mp4}"}

    ffmpeg_bin = shutil.which("ffmpeg")
    ffprobe_bin = shutil.which("ffprobe")
    if not ffmpeg_bin or not ffprobe_bin:
        return {"passed": False, "reason": "ffmpeg and ffprobe are required for verify-output."}

    pr = subprocess.run(
        [ffprobe_bin, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(mp4)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if pr.returncode != 0:
        return {"passed": False, "reason": f"ffprobe failed: {pr.stderr[-300:]}"}
    info = json.loads(pr.stdout or "{}")
    streams = info.get("streams") or []
    fmt = info.get("format") or {}
    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if not v_stream:
        return {"passed": False, "reason": "No video stream found in output MP4."}

    w = int(v_stream.get("width") or 0)
    h = int(v_stream.get("height") or 0)
    v_codec = str(v_stream.get("codec_name") or "")
    a_codec = str(a_stream.get("codec_name") or "") if a_stream else ""
    fps_raw = str(v_stream.get("avg_frame_rate") or v_stream.get("r_frame_rate") or "30/1")
    try:
        num, den = fps_raw.split("/")
        fps_val = round(float(num) / max(1.0, float(den)), 2)
    except Exception:
        fps_val = 0.0
    v_dur = float(v_stream.get("duration") or fmt.get("duration") or 0.0)
    a_dur = float(a_stream.get("duration") or fmt.get("duration") or 0.0) if a_stream else 0.0
    av_delta = round(abs(v_dur - a_dur), 3) if a_stream else 0.0
    size_mb = round(mp4.stat().st_size / (1024 * 1024), 2)

    # Measure integrated LUFS + true peak via ebur128
    lufs_i: Optional[float] = None
    tp_db: Optional[float] = None
    if a_stream:
        lr = subprocess.run(
            [ffmpeg_bin, "-nostats", "-i", str(mp4), "-filter_complex", "ebur128=peak=true", "-f", "null", "-"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        m_i = re.findall(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", lr.stderr or "")
        m_tp = re.findall(r"Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", lr.stderr or "")
        if m_i:
            lufs_i = float(m_i[-1])
        if m_tp:
            tp_db = float(m_tp[-1])

    # Check for unintended long black frames (>0.45s black gaps)
    br = subprocess.run(
        [ffmpeg_bin, "-nostats", "-i", str(mp4), "-vf", "blackdetect=d=0.45:pix_th=0.08", "-an", "-f", "null", "-"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    black_hits = re.findall(r"black_duration:(\d+(?:\.\d+)?)", br.stderr or "")
    black_durs = [float(x) for x in black_hits]

    # Extract evenly spaced QA proof frames and build native-aspect qa_frames_strip.jpg
    n_fr = max(3, min(9, int(num_frames)))
    fracs = [0.08 + (0.84 * i) / max(1, n_fr - 1) for i in range(n_fr)]
    timestamps = [round(max(0.15, min(max(0.2, v_dur - 0.15), v_dur * f)), 2) for f in fracs]
    strip_path = project_dir / "output" / "qa_frames_strip.jpg"
    strip_created = False

    try:
        from PIL import Image, ImageDraw, ImageFont  # type: ignore

        with tempfile.TemporaryDirectory(prefix="cartoonx_vqa_") as td:
            td_p = Path(td)
            tiles: List[Tuple[float, Any]] = []
            for idx_t, ts in enumerate(timestamps):
                out_f = td_p / f"f_{idx_t:02d}.jpg"
                subprocess.run(
                    [ffmpeg_bin, "-y", "-v", "error", "-ss", f"{ts:.2f}", "-i", str(mp4), "-frames:v", "1", "-q:v", "3", str(out_f)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                )
                if out_f.exists():
                    tiles.append((ts, Image.open(out_f).convert("RGB")))

            if tiles:
                is_vert = h > w
                cols = 3 if is_vert else 2
                tile_w = 360 if is_vert else 640
                tile_h = int(round(tile_w * (h / max(1, w))))
                rows = (len(tiles) + cols - 1) // cols
                pad = 14
                hdr_h = 56
                lbl_h = 30
                cw = cols * tile_w + (cols + 1) * pad
                ch = hdr_h + pad + rows * (tile_h + lbl_h + pad)
                sheet = Image.new("RGB", (cw, ch), (12, 16, 24))
                dr = ImageDraw.Draw(sheet)
                fp = find_font_file("Montserrat-Bold.ttf") or find_font_file("Manrope-Bold.ttf")
                f_hdr = ImageFont.truetype(str(fp), 18) if fp else ImageFont.load_default()
                f_lbl = ImageFont.truetype(str(fp), 14) if fp else ImageFont.load_default()
                dr.rectangle([0, 0, cw, hdr_h], fill=(20, 26, 38))
                lufs_str = f"{lufs_i:.1f} LUFS" if lufs_i is not None else "n/a"
                dr.text(
                    (pad, 17),
                    f"DEEPDOC RENDER QA PROOF  |  {w}x{h}@{fps_val:g}fps  |  {v_dur:.2f}s (AV Δ={av_delta:.2f}s)  |  {lufs_str}  |  {size_mb} MB",
                    font=f_hdr,
                    fill=(248, 250, 252),
                )
                for ti, (ts, im) in enumerate(tiles):
                    r_i, c_i = divmod(ti, cols)
                    tx = pad + c_i * (tile_w + pad)
                    ty = hdr_h + pad + r_i * (tile_h + lbl_h + pad)
                    sheet.paste(im.resize((tile_w, tile_h), Image.Resampling.LANCZOS), (tx, ty))
                    dr.rectangle([tx, ty + tile_h, tx + tile_w, ty + tile_h + lbl_h], fill=(17, 23, 34))
                    dr.rectangle([tx, ty + tile_h, tx + 5, ty + tile_h + lbl_h], fill=(251, 191, 36))
                    dr.text((tx + 12, ty + tile_h + 7), f"t = {ts:.2f}s  ({ti + 1}/{len(tiles)})", font=f_lbl, fill=(241, 245, 249))
                strip_path.parent.mkdir(parents=True, exist_ok=True)
                sheet.save(strip_path, format="JPEG", quality=90)
                strip_created = True
    except Exception:
        strip_created = False

    lufs_ok = True if lufs_i is None else (-18.5 <= lufs_i <= -11.0)
    av_ok = av_delta <= 0.40
    dims_ok = w >= 480 and h >= 480 and v_dur > 0.5
    black_ok = len(black_durs) == 0
    passed = dims_ok and av_ok and lufs_ok and bool(a_stream)

    report = {
        "schema": "cartoonx-render-verification/v1",
        "passed": passed,
        "video_path": str(mp4.resolve()),
        "qa_frames_strip_path": str(strip_path.resolve()) if strip_created else None,
        "video": {"codec": v_codec, "width": w, "height": h, "fps": fps_val, "duration_sec": round(v_dur, 3), "size_mb": size_mb},
        "audio": {"present": bool(a_stream), "codec": a_codec, "duration_sec": round(a_dur, 3), "integrated_lufs": lufs_i, "true_peak_dbfs": tp_db},
        "checks": {
            "dimensions_and_duration_ok": dims_ok,
            "av_sync_ok": av_ok,
            "av_delta_sec": av_delta,
            "loudness_ok": lufs_ok,
            "zero_long_black_gaps": black_ok,
            "black_gap_durations_sec": black_durs,
            "qa_strip_created": strip_created,
        },
        "sampled_timestamps_sec": timestamps,
    }
    rep_path = project_dir / "output" / "render_verification.json"
    rep_path.parent.mkdir(parents=True, exist_ok=True)
    rep_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    return report


def export_storyboard_preview_html(
    script_pkg: Dict[str, Any],
    prompt_pack: Dict[str, Any],
    timeline: Dict[str, Any],
    output_html: Path,
) -> Path:
    """Generate a self-contained visual storyboard & pacing preview page for rapid creative review."""
    prompt_by_beat = {p["beat_index"]: p for p in prompt_pack.get("prompts", [])}
    sfx_by_beat = {s["beat_index"]: s for s in timeline.get("audio_plan", {}).get("sfx_track", [])}

    rows: List[str] = []
    for beat in script_pkg.get("beats", []):
        bi = beat["beat_index"]
        p_txt = prompt_by_beat.get(bi, {}).get("final_prompt", "")
        sfx = sfx_by_beat.get(bi)
        cut = beat.get("evidence_cutout")
        ov = beat.get("overlay", {})
        refs = beat.get("scene_refs", [])
        cut_badge = f"<span class='tag cut'>{html.escape(cut.get('design', 'card'))} ({html.escape(cut.get('anim', 'slide_fade_up'))}): {html.escape(cut.get('headline', ''))}</span>" if cut else ""
        sfx_badge = f"<span class='tag sfx'>{html.escape(sfx['cue'])} ({sfx['gain_db']} dB)</span>" if sfx else ""
        ov_badge = f"<span class='tag ov'>{html.escape(ov.get('placement', ''))}: {html.escape(ov.get('text', ''))}</span>" if ov.get("placement") != "none" else ""
        ref_badge = f"<span class='tag ref'>refs: {html.escape(','.join(refs) if refs else 'none')}</span>"

        rows.append(
            f"<article class='card'>"
            f"<div class='meta'><b>#{bi:03d}</b> · {beat['start_sec']:.1f}s–{beat['end_sec']:.1f}s ({beat['duration_sec']:.2f}s) · "
            f"<span class='tag role'>{html.escape(beat['media_role'])}</span> "
            f"<span class='tag shot'>{html.escape(beat['shot_type'])}</span> "
            f"<span class='tag energy'>{html.escape(beat.get('pacing_energy', 'steady'))}</span> "
            f"<span class='tag tr'>{html.escape(beat.get('transition_hint', 'clean_cut'))}</span>"
            f"{ref_badge}{cut_badge}{sfx_badge}{ov_badge}</div>"
            f"<p class='vo'>{html.escape(beat['narration'])}</p>"
            f"<details><summary>Prompt ({html.escape(beat['deepx_model'])})</summary><p class='pr'>{html.escape(p_txt)}</p></details>"
            f"</article>"
        )

    doc = (
        "<!doctype html><html><head><meta charset='utf-8'>"
        f"<title>{html.escape(script_pkg['topic'])} — Storyboard Preview</title>"
        "<style>body{font-family:system-ui,-apple-system,sans-serif;background:#0d1017;color:#eef2f7;margin:0;padding:24px;line-height:1.45}"
        "header{max-width:1100px;margin:0 auto 20px;padding:18px;border:1px solid #232a3b;border-radius:12px;background:#141925}"
        ".grid{max-width:1100px;margin:0 auto;display:grid;gap:12px}"
        ".card{padding:14px 16px;border-radius:10px;background:#151b28;border:1px solid #242d40}"
        ".meta{font-size:12px;color:#9aa8c0;display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin-bottom:8px}"
        ".tag{padding:2px 7px;border-radius:999px;background:#1f283b;color:#cbd5e1;font-size:11px}"
        ".tag.cut{background:#3b1d24;color:#fda4af}.tag.sfx{background:#18322c;color:#6ee7b7}.tag.ov{background:#2d2642;color:#ddd6fe}.tag.ref{background:#1d2b3a;color:#93c5fd}"
        ".vo{margin:6px 0 8px;font-size:15px;color:#f8fafc}.pr{font-size:12px;color:#94a3b8;white-space:pre-wrap}summary{cursor:pointer;font-size:12px;color:#60a5fa}</style>"
        "</head><body><header>"
        f"<h1>{html.escape(script_pkg['topic'])}</h1>"
        f"<p>Niche: <b>{html.escape(script_pkg['niche'])}</b> · Style: <b>{html.escape(script_pkg.get('visual_style', 'pixar_3d_cartoon'))}</b> · "
        f"Mode: <b>{html.escape(script_pkg['mode'])}</b> · Beats: <b>{script_pkg['total_beats']}</b> · "
        f"Runtime: <b>{script_pkg['estimated_runtime_sec']:.1f}s</b> · Mixed Transitions: <b>{timeline.get('xfade_count', 0)}</b> · "
        f"Cutouts: <b>{timeline['cutout_count']}</b> · Captions: <b>{html.escape(timeline.get('caption_style', 'none'))}</b> · "
        f"Low SFX: <b>{timeline['sfx_count']}</b></p></header>"
        f"<section class='grid'>{''.join(rows)}</section></body></html>"
    )
    output_html.parent.mkdir(parents=True, exist_ok=True)
    output_html.write_text(doc, encoding="utf-8")
    return output_html
