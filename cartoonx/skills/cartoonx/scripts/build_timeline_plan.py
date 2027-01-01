#!/usr/bin/env python3
"""
Video Project — Deterministic Timeline & Clip Polish MCP Plan Builder.

Converts beat_ledger.json + assets_manifest.json into a deterministic timeline_plan.json:
  - Smooth V-Zoom / 2.5D Ken Burns parametric motion curves
  - Verified SFX selection from cartoonx bundled audio/fonts (223 SFX)
  - Intro BGM (Act 0) + Main BGM (Acts 1-6) with automated sidechain ducking
  - Clean white typography overlays (intro_center / bottom_left / none)
  - Auto-generated YouTube chapters
  - Forward-compatible Clip Polish MCP v1 payload
"""

from __future__ import annotations

import argparse
import gc
import json
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional

CANVAS_BY_ASPECT = {
    "16:9": {"width": 1920, "height": 1080, "fps": 24},
    "9:16": {"width": 1080, "height": 1920, "fps": 24},
}

MOTION_PARAMS: Dict[str, Dict[str, Any]] = {
    "vzoom_in_smooth": {"easing": "cosine-in-out", "start_scale": 1.00, "end_scale": 1.12, "pan_x": [0.5, 0.5], "pan_y": [0.5, 0.5]},
    "vzoom_out_reveal": {"easing": "cosine-in-out", "start_scale": 1.14, "end_scale": 1.00, "pan_x": [0.5, 0.5], "pan_y": [0.5, 0.5]},
    "parallax_pan_lr": {"easing": "cosine-in-out", "start_scale": 1.10, "end_scale": 1.10, "pan_x": [0.12, 0.88], "pan_y": [0.5, 0.5]},
    "parallax_pan_rl": {"easing": "cosine-in-out", "start_scale": 1.10, "end_scale": 1.10, "pan_x": [0.88, 0.12], "pan_y": [0.5, 0.5]},
    "tilt_up_monument": {"easing": "cosine-in-out", "start_scale": 1.08, "end_scale": 1.12, "pan_x": [0.5, 0.5], "pan_y": [0.80, 0.25]},
    "tilt_down_desk": {"easing": "cosine-in-out", "start_scale": 1.06, "end_scale": 1.14, "pan_x": [0.5, 0.5], "pan_y": [0.18, 0.78]},
    "subbeat_punch_zoom": {"easing": "two-stage-cosine", "start_scale": 1.00, "end_scale": 1.15, "pan_x": [0.46, 0.54], "pan_y": [0.48, 0.52]},
    "micro_breathe_hold": {"easing": "sine-breathe", "start_scale": 1.03, "end_scale": 1.045, "pan_x": [0.5, 0.5], "pan_y": [0.5, 0.5]},
    "natural_video_micro_push": {"easing": "cosine-in-out", "start_scale": 1.00, "end_scale": 1.03, "pan_x": [0.5, 0.5], "pan_y": [0.5, 0.5]},
    "natural_video_native": {"easing": "none", "start_scale": 1.00, "end_scale": 1.00, "pan_x": [0.5, 0.5], "pan_y": [0.5, 0.5]},
}


SPARSE_SFX_PROFILE: Dict[str, Dict[str, Any]] = {
    "cutout_highlight_soft": {"manifest_cue": "paper_flip", "gain_db": -22.5, "lowpass_hz": 3800},
    "zoom_air_soft": {"manifest_cue": "transition", "gain_db": -23.0, "lowpass_hz": 3200},
    "scene_change_soft": {"manifest_cue": "transition", "gain_db": -21.0, "lowpass_hz": 3600},
    "intro_pulse": {"manifest_cue": "impact", "gain_db": -19.5, "lowpass_hz": 3600},
}
MIN_SFX_COOLDOWN_SEC = 10.0
CUTOUT_SFX_MIN_GAP_SEC = 6.5


def pick_sfx_for_beat(
    beat: Dict[str, Any],
    prev_act: int,
    last_sfx_sec: float,
    manifest: Dict[str, Any],
) -> Optional[Dict[str, Any]]:
    """Sparse Low-Sound SFX rule: NEVER scatter SFX on regular cuts, date cards, or generic inserts."""
    cue_map = manifest.get("sfx_cue_map", {})
    act = int(beat["act_number"])
    start_s = float(beat["start_sec"])

    cue: Optional[str] = None
    if beat.get("evidence_cutout"):
        cue = "cutout_highlight_soft"
    elif beat.get("overlay", {}).get("placement") == "intro_center":
        cue = "intro_pulse"
    elif act != prev_act and act in (2, 4, 5):
        cue = "scene_change_soft"
    elif (
        beat.get("media_role") == "vzoom_image"
        and beat.get("motion_profile") in ("vzoom_in_smooth", "subbeat_punch_zoom")
        and (start_s - last_sfx_sec) >= (MIN_SFX_COOLDOWN_SEC * 1.4)
    ):
        cue = "zoom_air_soft"

    if not cue:
        return None
    req_gap = CUTOUT_SFX_MIN_GAP_SEC if cue == "cutout_highlight_soft" else MIN_SFX_COOLDOWN_SEC
    if (start_s - last_sfx_sec) < req_gap:
        return None

    prof = SPARSE_SFX_PROFILE[cue]
    info = cue_map.get(prof["manifest_cue"])
    if not info:
        return None

    return {
        "cue": cue,
        "manifest_cue": prof["manifest_cue"],
        "category": info["category"],
        "asset_path": info["preferred"],
        "at_sec": round(max(0.0, start_s + (0.22 if cue == "cutout_highlight_soft" else 0.0)), 3),
        "gain_db": float(prof["gain_db"]),
        "lowpass_hz": int(prof["lowpass_hz"]),
        "beat_index": beat["beat_index"],
    }


def format_chapter_ts(sec: float) -> str:
    total = max(0, int(round(sec)))
    mins, rem = divmod(total, 60)
    return f"{mins:02d}:{rem:02d}"


def build_timeline(
    ledger: Dict[str, Any],
    manifest: Dict[str, Any],
    media_dir: str,
    vo_audio: str,
    aspect_ratio: str,
    language: str,
    project_id: str,
) -> Dict[str, Any]:
    canvas = CANVAS_BY_ASPECT.get(aspect_ratio, CANVAS_BY_ASPECT["16:9"])
    defaults = manifest["defaults"]
    audio_std = manifest["audio_standards"]

    title_font = defaults["font_hindi_title"] if language in ("hindi", "hinglish") else defaults["font_english_title"]
    overlay_font = defaults["font_english_overlay"]  # Bottom-left dates follow crisp English documentary standard

    beats = ledger["beats"]
    total_dur = float(ledger["estimated_runtime_sec"])

    video_track: List[Dict[str, Any]] = []
    sfx_track: List[Dict[str, Any]] = []
    typography_track: List[Dict[str, Any]] = []
    chapters: List[Dict[str, Any]] = []

    seen_acts = set()
    prev_act = -1
    last_sfx_sec = -MIN_SFX_COOLDOWN_SEC
    intro_end_sec = 0.0

    for idx, beat in enumerate(beats):
        act_num = int(beat["act_number"])
        if act_num not in seen_acts:
            seen_acts.add(act_num)
            chapters.append(
                {
                    "act_number": act_num,
                    "title": beat["act_label"],
                    "start_sec": beat["start_sec"],
                    "timestamp": format_chapter_ts(beat["start_sec"]),
                }
            )
        if act_num == 0:
            intro_end_sec = float(beat["end_sec"])

        transition_in = "fade_in_0.35s" if idx == 0 else ("dip_to_black_0.35s" if act_num != prev_act else "cut")
        transition_out = "fade_out_0.50s" if idx == len(beats) - 1 else "cut"

        motion_id = beat["motion_profile"]
        motion_cfg = dict(MOTION_PARAMS.get(motion_id, MOTION_PARAMS["vzoom_in_smooth"]))
        motion_cfg["profile"] = motion_id

        source_path = str(Path(media_dir) / beat["expected_filename"])
        video_track.append(
            {
                "clip_id": f"{beat['beat_index']:03d}_scene_{beat['beat_index']:03d}",
                "beat_index": beat["beat_index"],
                "act_number": act_num,
                "source_type": "video" if beat["media_role"] == "hero_video" else "image",
                "source_path": source_path,
                "start_sec": beat["start_sec"],
                "end_sec": beat["end_sec"],
                "duration_sec": beat["duration_sec"],
                "shot_type": beat["shot_type"],
                "lip_sync": beat["lip_sync"],
                "transition_in": transition_in,
                "transition_out": transition_out,
                "motion": motion_cfg,
                "sub_beats": beat["sub_beats"],
            }
        )

        # Sparse Low-Sound SFX (ONLY cutout evidence highlights, major scene shifts, selective zoom reveals, Act 0 title)
        sfx_hit = pick_sfx_for_beat(beat, prev_act, last_sfx_sec, manifest)
        if sfx_hit:
            sfx_track.append(sfx_hit)
            last_sfx_sec = float(sfx_hit["at_sec"])

        # Clean White Typography Overlays
        ov = beat["overlay"]
        if ov["placement"] != "none" and ov["text"]:
            is_intro = ov["placement"] == "intro_center"
            ov_dur = min(float(beat["duration_sec"]), 3.1 if not is_intro else float(beat["duration_sec"]))
            typography_track.append(
                {
                    "beat_index": beat["beat_index"],
                    "placement": ov["placement"],
                    "text": ov["text"],
                    "start_sec": beat["start_sec"],
                    "end_sec": round(float(beat["start_sec"]) + ov_dur, 3),
                    "font_asset": title_font if is_intro else overlay_font,
                    "font_size_px": 76 if is_intro else 34,
                    "color": "#FFFFFF",
                    "shadow": "black@0.75:2:3",
                    "fade_sec": 0.35 if is_intro else 0.30,
                }
            )

        prev_act = act_num
        if (idx + 1) % 10 == 0:
            time.sleep(0.001)

    gc.collect()

    # Intro BGM (Act 0) + Main BGM (Acts 1-6) with smooth crossfade & sidechain ducking
    if intro_end_sec <= 0.0:
        intro_end_sec = min(10.0, total_dur)

    bgm_track: List[Dict[str, Any]] = [
        {
            "role": "intro_bgm",
            "asset_path": defaults["intro_bgm"],
            "start_sec": 0.0,
            "end_sec": round(min(total_dur, intro_end_sec + 1.5), 3),
            "duck_under_vo_db": -22.0,
            "pause_swell_db": -10.0,
            "fade_out_sec": 1.5,
            "loop": True,
        }
    ]
    if total_dur > intro_end_sec:
        bgm_track.append(
            {
                "role": "main_bgm",
                "asset_path": defaults["main_bgm"],
                "fallback_asset_path": defaults["fallback_main_bgm"],
                "start_sec": round(max(0.0, intro_end_sec - 1.0), 3),
                "end_sec": round(total_dur, 3),
                "duck_under_vo_db": float(audio_std["bgm_ducked_db"]),
                "pause_swell_db": float(audio_std["bgm_pause_swell_db"]),
                "fade_in_sec": 1.5,
                "fade_out_sec": 2.0,
                "loop": True,
            }
        )

    clip_polish_payload = {
        "schema": "clip-polish-mcp/v1",
        "project_id": project_id,
        "canvas": {**canvas, "aspect_ratio": aspect_ratio},
        "audio_master": {
            "target_lufs": float(audio_std["target_lufs"]),
            "true_peak_dbtp": float(audio_std["true_peak_dbtp"]),
            "sidechain_ducking": {
                "enabled": True,
                "key_track": "voiceover",
                "duck_db": float(audio_std["bgm_ducked_db"]),
                "pause_swell_db": float(audio_std["bgm_pause_swell_db"]),
                "attack_ms": 25,
                "release_ms": 320,
            },
        },
        "tracks": {
            "video": video_track,
            "voiceover": [{"source_path": vo_audio, "start_sec": 0.0, "end_sec": total_dur, "gain_db": 0.0}],
            "bgm": bgm_track,
            "sfx": sfx_track,
            "typography": typography_track,
        },
    }

    return {
        "schema": "cartoonx-timeline-plan/v1",
        "project_id": project_id,
        "mode": ledger["mode"],
        "language": language,
        "aspect_ratio": aspect_ratio,
        "canvas": canvas,
        "total_duration_sec": total_dur,
        "beat_count": len(video_track),
        "sfx_count": len(sfx_track),
        "typography_count": len(typography_track),
        "audio_standards": audio_std,
        "chapters": chapters,
        "voiceover": {"source_path": vo_audio, "gain_db": 0.0},
        "video_track": video_track,
        "bgm_track": bgm_track,
        "sfx_track": sfx_track,
        "typography_track": typography_track,
        "clip_polish_mcp": clip_polish_payload,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Build deterministic DeepDoc timeline_plan.json + Clip Polish MCP payload")
    parser.add_argument("--ledger", required=True, help="Path to beat_ledger.json")
    parser.add_argument("--manifest", required=True, help="Path to assets_manifest.json")
    parser.add_argument("--media-dir", default="media/clips", help="Directory holding downloaded DeepX clips/images")
    parser.add_argument("--vo-audio", default="media/voiceover.mp3", help="Voiceover audio file path")
    parser.add_argument("--aspect", default=None, choices=["16:9", "9:16"], help="Override aspect ratio")
    parser.add_argument("--language", default=None, choices=["hindi", "hinglish", "english"], help="Override language")
    parser.add_argument("--project-id", default="cartoonx", help="Project slug")
    parser.add_argument("--output", required=True, help="Output timeline_plan.json path")
    args = parser.parse_args()

    ledger = json.loads(Path(args.ledger).read_text(encoding="utf-8"))
    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))

    timeline = build_timeline(
        ledger=ledger,
        manifest=manifest,
        media_dir=args.media_dir,
        vo_audio=args.vo_audio,
        aspect_ratio=args.aspect or ledger.get("aspect_ratio", "16:9"),
        language=args.language or ledger.get("language", "hindi"),
        project_id=args.project_id,
    )

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(timeline, indent=2, ensure_ascii=False), encoding="utf-8")

    print(
        f"[build_timeline_plan] OK: project={timeline['project_id']} beats={timeline['beat_count']} "
        f"sfx={timeline['sfx_count']} overlays={timeline['typography_count']} "
        f"chapters={len(timeline['chapters'])} duration={timeline['total_duration_sec']}s"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
