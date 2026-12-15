"""
Backend Subsystem 5: Sparse Low-Sound SFX & Niche-Aware Sidechain BGM Audio Director.

Designed explicitly for comfortable, non-fatiguing documentaries (45s to 30 min):
  - Strict SPARSE Low-Sound SFX discipline (-22.5 dB to -19.2 dB, warm 3.6-4.8 kHz low-pass):
      * NEVER spam identical SFX randomly across ordinary dialogue or cuts
      * Rotates across curated manifest SFX pools matched to the exact visual trigger
        (camera shutter for polaroid cutouts, soft UI pop for metric badges, paper sweep
        for dossiers, soft air whooshes for zoom/scene shifts, deep riser on Act 0 intro)
      * Keeps 75-85%+ of beats pure Voiceover + smoothly ducked BGM
  - Anti-Spam Cooldown Guard: >= 10.0s cooldown (>= 14.0s for zoom air; 6.5s priority for cutouts)
  - Cohesive Short-Form (1-2 beds) vs Evolving Long-Form Multi-Act BGM schedule
  - Unified 48kHz stereo float resampling + smooth sidechaincompress ducking (attack 40ms, release 520ms)
  - Broadcast YouTube -14.0 LUFS / -1.0 dBTP EBU R128 mastering
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

from .niches import get_niche_bible
from .platform_env import resolve_audio_asset_file

LOW_SOUND_SFX_PROFILE: Dict[str, Dict[str, Any]] = {
    "cutout_highlight_soft": {
        "manifest_cue": "paper_flip",
        "gain_db": -20.5,
        "lowpass_hz": 4400,
        "purpose": "Velvety paper/pop/shutter accent ONLY when a 2.5D cutout evidence card enters",
    },
    "zoom_air_soft": {
        "manifest_cue": "transition",
        "gain_db": -22.0,
        "lowpass_hz": 3600,
        "purpose": "Ultra-subtle warm air swell ONLY on selective Smooth V-Zoom focal reveals",
    },
    "scene_change_soft": {
        "manifest_cue": "transition",
        "gain_db": -20.0,
        "lowpass_hz": 4000,
        "purpose": "Soft muffled transition breath ONLY on major Act / chapter scene changes",
    },
    "intro_pulse": {
        "manifest_cue": "impact",
        "gain_db": -19.2,
        "lowpass_hz": 3800,
        "purpose": "Restrained low-end anchor ONCE at Act 0 opening",
    },
}

SFX_ROTATION_POOLS: Dict[str, List[str]] = {
    "cutout_polaroid": [
        "audio/sfx/camera/camera_shutter.wav",
        "audio/sfx/camera/digital_camera_click.wav",
        "audio/sfx/pop/pop_up.wav",
    ],
    "cutout_metric": [
        "audio/sfx/pop/pop_up.wav",
        "audio/sfx/pop/icon_pop_up_ui_sfx_05.mp3",
        "audio/sfx/ui/slide_in_ui_sfx_02.mp3",
    ],
    "cutout_paper": [
        "audio/sfx/whoosh/deep_mini_whoosh_15.wav",
        "audio/sfx/whoosh/short_whoosh_flutter.wav",
        "audio/sfx/whoosh/low_slow_whoosh.wav",
    ],
    "scene_change_soft": [
        "audio/sfx/whoosh/01_simple_whoosh_a.wav",
        "audio/sfx/whoosh/cinematic_whoosh.wav",
        "audio/sfx/whoosh/low_slow_whoosh.wav",
        "audio/sfx/whoosh/transition_by_whoosh.wav",
    ],
    "zoom_air_soft": [
        "audio/sfx/whoosh/low_slow_whoosh.wav",
        "audio/sfx/whoosh/short_whoosh_6.wav",
        "audio/sfx/riser/smooth_riser.mp3",
        "audio/sfx/whoosh/short_whoosh_12.mp3",
    ],
    "intro_pulse": [
        "audio/sfx/riser/bass_riser.wav",
        "audio/sfx/riser/riser_deep.wav",
    ],
}

MIN_SFX_COOLDOWN_SEC = 10.0
CUTOUT_SFX_MIN_GAP_SEC = 5.5
MAX_LOW_SFX_GAIN_DB = -19.0
ALLOWED_SPARSE_SFX_CUES = tuple(LOW_SOUND_SFX_PROFILE.keys())


def collect_valid_manifest_files(manifest: Dict[str, Any]) -> set:
    valid = set()
    for cat in manifest.get("sfx_library", {}).values():
        valid.update(cat.get("files", []))
    for tracks in manifest.get("bgm_library", {}).values():
        if isinstance(tracks, list):
            for item in tracks:
                if isinstance(item, dict) and item.get("file"):
                    valid.add(item["file"])
                elif isinstance(item, str):
                    valid.add(item)
    for fonts in manifest.get("fonts_library", {}).values():
        valid.update(fonts)
    for v in manifest.get("defaults", {}).values():
        if isinstance(v, str):
            valid.add(v)
    return valid


def resolve_bgm_asset(preferred_path: str, manifest: Dict[str, Any], role: str) -> str:
    valid = collect_valid_manifest_files(manifest)
    if preferred_path in valid:
        return preferred_path
    return manifest["defaults"]["intro_bgm"] if role == "intro" else manifest["defaults"]["main_bgm"]


def _pick_sfx_asset(pool_key: str, fallback: str, valid_files: set, step_idx: int) -> str:
    cands = [p for p in SFX_ROTATION_POOLS.get(pool_key, []) if p in valid_files]
    if cands:
        return cands[step_idx % len(cands)]
    return fallback


def build_audio_direction_plan(
    script_pkg: Dict[str, Any],
    manifest: Dict[str, Any],
    vo_audio_path: str = "media/audio/voiceover.mp3",
    use_bgm: bool = True,
    use_sfx: bool = True,
) -> Dict[str, Any]:
    """
    Build deterministic SPARSE Low-Sound SFX cue list + Niche-Matched BGM schedule.
    Rotates curated manifest SFX pools matched to the exact visual action and keeps
    short-form BGM cohesive while long-form BGM evolves across story chapters.
    Supports pure-VO cinema mode (`use_bgm=False`, `use_sfx=False`) cleanly via CLI.
    """
    niche_bible = get_niche_bible(script_pkg["niche"])
    bgm_profile = niche_bible["bgm_profile"]
    cue_map = manifest.get("sfx_cue_map", {})
    valid_files = collect_valid_manifest_files(manifest)
    beats = script_pkg.get("beats", [])
    total_dur = float(script_pkg.get("estimated_runtime_sec", 0.0))

    sfx_events: List[Dict[str, Any]] = []
    last_sfx_sec = -MIN_SFX_COOLDOWN_SEC
    prev_act = -1
    act_spans: Dict[int, List[float]] = {}
    pool_counters: Dict[str, int] = {}

    for beat in beats:
        act = int(beat["act_number"])
        start_s = float(beat["start_sec"])
        end_s = float(beat["end_sec"])
        if act not in act_spans:
            act_spans[act] = [start_s, end_s]
        else:
            act_spans[act][1] = max(act_spans[act][1], end_s)

        chosen_key: Optional[str] = None
        pool_key = "scene_change_soft"
        cut = beat.get("evidence_cutout")
        t_hint = beat.get("transition_hint", "")

        if cut:
            chosen_key = "cutout_highlight_soft"
            design = cut.get("design", "")
            if design == "polaroid_pin":
                pool_key = "cutout_polaroid"
            elif design in ("metric_badge", "stat_callout", "growth_chart", "comparison_card", "timeline_milestone", "evidence_asset"):
                pool_key = "cutout_metric"
            elif design in ("chapter_card", "lower_third_subject"):
                pool_key = "scene_change_soft"
            else:
                pool_key = "cutout_paper"
        elif int(beat.get("beat_index", 0)) == 1 or beat.get("overlay", {}).get("placement") == "intro_center":
            chosen_key = "intro_pulse"
            pool_key = "intro_pulse"
        elif act != prev_act and act in (2, 4, 5):
            chosen_key = "scene_change_soft"
            pool_key = "scene_change_soft"
        elif (
            (
                (
                    beat.get("media_role") == "vzoom_image"
                    and beat.get("motion_profile") in ("vzoom_in_smooth", "subbeat_punch_zoom", "whip_settle_push")
                )
                or t_hint in ("whip_pan", "smooth_left", "smooth_right", "zoom_in")
            )
            and (start_s - last_sfx_sec) >= (MIN_SFX_COOLDOWN_SEC * 1.35)
        ):
            chosen_key = "zoom_air_soft"
            pool_key = "zoom_air_soft"

        required_gap = CUTOUT_SFX_MIN_GAP_SEC if chosen_key == "cutout_highlight_soft" else MIN_SFX_COOLDOWN_SEC
        if use_sfx and chosen_key and (start_s - last_sfx_sec) >= required_gap:
            prof = LOW_SOUND_SFX_PROFILE[chosen_key]
            m_cue = cue_map.get(prof["manifest_cue"])
            if m_cue:
                cnt = pool_counters.get(pool_key, 0)
                pool_counters[pool_key] = cnt + 1
                asset_path = _pick_sfx_asset(pool_key, m_cue["preferred"], valid_files, cnt)
                at_sec = round(start_s + (0.20 if chosen_key == "cutout_highlight_soft" else 0.0), 3)
                sfx_events.append(
                    {
                        "beat_index": beat["beat_index"],
                        "cue": chosen_key,
                        "manifest_cue": prof["manifest_cue"],
                        "asset_path": asset_path,
                        "at_sec": at_sec,
                        "gain_db": min(MAX_LOW_SFX_GAIN_DB, float(prof["gain_db"])),
                        "lowpass_hz": int(prof["lowpass_hz"]),
                        "purpose": prof["purpose"],
                    }
                )
                last_sfx_sec = at_sec
        prev_act = act

    # BGM Schedule: cohesive 1-2 track arc for shorts (<105s) vs multi-act evolving beds for longform
    intro_end = act_spans.get(0, [0.0, min(10.0, total_dur)])[1]
    bgm_beds: List[Dict[str, Any]] = []

    if not use_bgm:
        pass
    elif total_dur < 105.0:
        intro_dur = max(0.0, intro_end)
        if intro_dur >= 4.0:
            bgm_beds.append(
                {
                    "role": "intro_bgm",
                    "act_range": "Act 0",
                    "asset_path": resolve_bgm_asset(bgm_profile["intro"], manifest, "intro"),
                    "start_sec": 0.0,
                    "end_sec": round(min(total_dur, intro_end + 1.4), 3),
                    "duck_under_vo_db": -23.0,
                    "pause_swell_db": -13.0,
                    "fade_in_sec": 0.35,
                    "fade_out_sec": 1.6,
                    "loop": True,
                }
            )
            main_start = max(0.0, intro_end - 0.8)
        else:
            main_start = 0.0
        if total_dur > main_start + 0.5:
            bgm_beds.append(
                {
                    "role": "main_cohesive",
                    "act_range": "Acts 1-6",
                    "asset_path": resolve_bgm_asset(bgm_profile["act_1_2"], manifest, "main"),
                    "start_sec": round(main_start, 3),
                    "end_sec": round(total_dur, 3),
                    "duck_under_vo_db": -25.0,
                    "pause_swell_db": -14.5,
                    "fade_in_sec": 1.2 if main_start > 0 else 0.4,
                    "fade_out_sec": 1.6,
                    "loop": True,
                }
            )
    else:
        bgm_beds.append(
            {
                "role": "intro_bgm",
                "act_range": "Act 0",
                "asset_path": resolve_bgm_asset(bgm_profile["intro"], manifest, "intro"),
                "start_sec": 0.0,
                "end_sec": round(min(total_dur, intro_end + 1.5), 3),
                "duck_under_vo_db": -23.0,
                "pause_swell_db": -12.5,
                "fade_in_sec": 0.4,
                "fade_out_sec": 1.8,
                "loop": True,
            }
        )
        segments = [
            ("act_1_2", "Acts 1-2", bgm_profile["act_1_2"], [1, 2]),
            ("act_3_4", "Acts 3-4", bgm_profile["act_3_4"], [3, 4]),
            ("act_5", "Act 5 Climax", bgm_profile["act_5"], [5]),
            ("act_6", "Act 6 Aftermath", bgm_profile["act_6"], [6]),
        ]
        for role_key, label, track_path, acts_in_seg in segments:
            present = [act_spans[a] for a in acts_in_seg if a in act_spans]
            if not present:
                continue
            seg_start = max(0.0, min(s[0] for s in present) - 1.0)
            seg_end = min(total_dur, max(s[1] for s in present) + 1.0)
            if seg_end <= seg_start + 0.5:
                continue
            bgm_beds.append(
                {
                    "role": role_key,
                    "act_range": label,
                    "asset_path": resolve_bgm_asset(track_path, manifest, "main"),
                    "start_sec": round(seg_start, 3),
                    "end_sec": round(seg_end, 3),
                    "duck_under_vo_db": -25.0,
                    "pause_swell_db": -14.0,
                    "fade_in_sec": 1.6,
                    "fade_out_sec": 1.9,
                    "loop": True,
                }
            )

    return {
        "schema": "video-project-audio-plan/v2",
        "niche": script_pkg["niche"],
        "use_bgm": bool(use_bgm),
        "use_sfx": bool(use_sfx),
        "voiceover": {
            "source_path": vo_audio_path,
            "highpass_hz": 80,
            "compressor": "threshold=-18dB:ratio=3:attack=15:release=180",
            "gain_db": 0.0,
        },
        "standards": {
            "target_lufs": -14.0,
            "true_peak_dbtp": -1.0,
            "bgm_ducked_db": -25.0,
            "bgm_pause_swell_db": -14.0,
            "sfx_range_db": [-23.0, -19.2],
            "min_sfx_cooldown_sec": MIN_SFX_COOLDOWN_SEC,
            "sparse_sfx_rule": "SFX strictly limited to cutout evidence highlights, major chapter scene shifts, selective zoom reveals, and Act 0 title anchor — never spammed on regular beats",
        },
        "sidechain_ducking": {
            "enabled": bool(use_bgm and bgm_beds),
            "key_track": "voiceover",
            "threshold": 0.020,
            "ratio": 6,
            "attack_ms": 40,
            "release_ms": 520,
        },
        "bgm_track": bgm_beds,
        "sfx_track": sfx_events,
    }


def build_ffmpeg_audio_master_cmd(
    audio_plan: Dict[str, Any],
    total_duration_sec: float,
    video_input: Path,
    output_mp4: Path,
    assets_root: Optional[Path],
) -> List[str]:
    """Assemble full FFmpeg audio mix command with unified 48kHz stereo layout, smooth sidechain ducking & -14 LUFS."""
    cmd: List[str] = ["ffmpeg", "-y", "-i", str(video_input)]
    vo_path = Path(audio_plan["voiceover"]["source_path"])
    has_vo = vo_path.exists()
    in_idx = 1
    filters: List[str] = []
    norm_fmt = "aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo"

    resolved_bgms: List[tuple] = []
    for bed in audio_plan.get("bgm_track", []):
        p = resolve_audio_asset_file(bed["asset_path"], assets_root=assets_root, role="bgm")
        if p:
            resolved_bgms.append((bed, p))

    if has_vo:
        cmd.extend(["-i", str(vo_path)])
        vo_tail = ",asplit=2[vo_bus][vo_key]" if resolved_bgms else "[vo_bus]"
        filters.append(
            f"[{in_idx}:a]{norm_fmt},"
            f"highpass=f=85,"
            f"equalizer=f=240:t=q:w=1.2:g=1.6,"
            f"equalizer=f=3400:t=q:w=1.4:g=2.2,"
            f"acompressor=threshold=-18dB:ratio=3:attack=15:release=180"
            f"{vo_tail}"
        )
        in_idx += 1

    bgm_labels: List[str] = []
    for bi, (bed, p) in enumerate(resolved_bgms):
        dur = max(0.6, float(bed["end_sec"]) - float(bed["start_sec"]))
        delay_ms = int(round(float(bed["start_sec"]) * 1000))
        fi = float(bed.get("fade_in_sec", 1.2))
        fo = float(bed.get("fade_out_sec", 1.5))
        fo_st = max(0.0, dur - fo)
        cmd.extend(["-stream_loop", "-1", "-i", str(p)])
        lbl = f"bgm_{bi}"
        filters.append(
            f"[{in_idx}:a]{norm_fmt},atrim=0:{dur:.3f},asetpts=PTS-STARTPTS,"
            f"volume={float(bed['pause_swell_db'])}dB,"
            f"afade=t=in:st=0:d={fi:.2f},afade=t=out:st={fo_st:.3f}:d={fo:.2f},"
            f"adelay={delay_ms}|{delay_ms}[{lbl}]"
        )
        bgm_labels.append(f"[{lbl}]")
        in_idx += 1

    sfx_labels: List[str] = []
    for si, sfx in enumerate(audio_plan.get("sfx_track", [])):
        p = resolve_audio_asset_file(sfx["asset_path"], assets_root=assets_root, role="sfx")
        if not p:
            continue
        delay_ms = int(round(float(sfx["at_sec"]) * 1000))
        lp_hz = int(sfx.get("lowpass_hz", 4200))
        gain_db = min(MAX_LOW_SFX_GAIN_DB, float(sfx["gain_db"]))
        cmd.extend(["-i", str(p)])
        lbl = f"sfx_{si}"
        filters.append(
            f"[{in_idx}:a]{norm_fmt},lowpass=f={lp_hz},afade=t=in:st=0:d=0.02,"
            f"volume={gain_db}dB,adelay={delay_ms}|{delay_ms}[{lbl}]"
        )
        sfx_labels.append(f"[{lbl}]")
        in_idx += 1

    if not has_vo and not bgm_labels and not sfx_labels:
        cmd.extend(["-f", "lavfi", "-i", f"anullsrc=r=48000:cl=stereo:d={total_duration_sec:.3f}"])
        cmd.extend(["-map", "0:v", "-map", f"{in_idx}:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(output_mp4)])
        return cmd

    mix_in: List[str] = []
    if has_vo:
        mix_in.append("[vo_bus]")

    if bgm_labels:
        if len(bgm_labels) > 1:
            filters.append(f"{''.join(bgm_labels)}amix=inputs={len(bgm_labels)}:duration=longest:normalize=0[bgm_sum]")
        else:
            filters.append(f"{bgm_labels[0]}acopy[bgm_sum]")
        if has_vo:
            sc = audio_plan["sidechain_ducking"]
            filters.append(
                f"[bgm_sum][vo_key]sidechaincompress=threshold={sc['threshold']}:ratio={sc['ratio']}:"
                f"attack={sc['attack_ms']}:release={sc['release_ms']}:knee=4[bgm_ducked]"
            )
            mix_in.append("[bgm_ducked]")
        else:
            mix_in.append("[bgm_sum]")

    mix_in.extend(sfx_labels)
    std = audio_plan["standards"]
    tail_trim = f"apad=whole_dur={max(1.0, total_duration_sec):.3f},atrim=0:{max(1.0, total_duration_sec):.3f}"
    if len(mix_in) > 1:
        filters.append(
            f"{''.join(mix_in)}amix=inputs={len(mix_in)}:duration=longest:normalize=0,{tail_trim},"
            f"loudnorm=I={std['target_lufs']}:TP={std['true_peak_dbtp']}:LRA=11[a_master]"
        )
    else:
        filters.append(f"{mix_in[0]}{tail_trim},loudnorm=I={std['target_lufs']}:TP={std['true_peak_dbtp']}:LRA=11[a_master]")

    cmd.extend([
        "-filter_complex", ";".join(filters),
        "-map", "0:v", "-map", "[a_master]",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart", "-shortest", str(output_mp4),
    ])
    return cmd
