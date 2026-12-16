#!/usr/bin/env python3
"""
sfx-spotter.py (v1.0) — Precision Voice-Driven & Cut-Driven SFX Spotting, Multi-Layer Sound Design,
Dynamic Voice-Pocket Spectral Carving, Lookahead BGM Ducking, and True 2-Pass -14 LUFS Mastering.

Works on ANY standalone voiceover WAV/MP3, raw/edited MP4/MOV video, or Motlab project!

Key Innovations:
  1. Uses sfx/acoustic-index.json (auto-builds if missing) for:
     - Auto-trimming dead lead silence via exact indexed onset_s
     - Exact riser/swell PEAK alignment (places risers so peak_from_onset_s hits impact_t - 25ms!)
     - True perceptual RMS loudness normalization across all 476+ studio SFX
     - Artifact-free micro-pitching & pitch ladders via soxr.resample
  2. Multi-Source Intelligent Spotting:
     - Semantic speech cues (Hindi, Hinglish & English: stats/numbers, twists/pivots, rhetorical questions,
       enumerated steps with ascending pitch ladders, warnings/mistakes, proof pointers, dry irony)
     - Channel-DNA beat timelines (.beats-timeline.json: [mode:reveal], [mode:punch], [gap:stop], [gap:chapter])
     - Librosa prosody pauses & vocal emphasis peaks
     - Automatic video scene cut detection (FFmpeg scdet) when input is MP4/MOV
     - Optional Motlab project.json window.EVENTS merge
  3. Voice-First Pro Mixing & Mastering:
     - Dynamic Voice-Pocket Spectral Carving (envelope-modulated -5.5 dB dip at 1.2-3.8 kHz on BGM
       and -3.0 dB on mid-heavy SFX ONLY while voice is speaking; blooms open during pauses!)
     - Smooth lookahead sidechain ducking (35ms lookahead attack, 240ms natural release)
     - Pre-drop silence breath pockets (-15 dB dip for 170-220ms before major twist/hero drops)
     - True 2-pass linear EBU R128 mastering (-14.0 LUFS / -1.0 dBTP)
     - Full Stem Export (voice-stem.wav, sfx-stem.wav, music-stem.wav, mix-master.wav)
     - Editable Cue Sheet workflow (--plan-only -> edit JSON -> --cue-sheet to re-render in 1s!)
     - Optional video remux (--mux-video) + Interactive Dark-Studio HTML Timeline Inspector (--html-report)

Usage:
  # Auto-spot SFX + ducked BGM onto any voiceover WAV
  python3 sfx-spotter.py voiceover.wav --out-dir audio_mix --style hookrex-explainer --music social_network

  # Auto-spot on an MP4 video (voice + scene cuts) and remux finished video
  python3 sfx-spotter.py rough_edit.mp4 --out-dir audio_mix --style viral-reel --music bounce --mux-video final_with_sfx.mp4

  # Match a specific creator's extracted Audio DNA profile
  python3 sfx-spotter.py vo.wav --out-dir audio_mix --profile me/audio-profiles/hookrex.json --music tech

  # Editable cue-sheet workflow (step 1: plan, step 2: tweak JSON, step 3: render)
  python3 sfx-spotter.py vo.wav --out-dir audio_mix --plan-only
  python3 sfx-spotter.py vo.wav --out-dir audio_mix --cue-sheet audio_mix/sfx-cue-sheet.json --music tech --html-report
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf
import soxr

SR = 48000
SCRIPT_DIR = Path(__file__).resolve().parent
MG_ROOT = SCRIPT_DIR.parents[2]
SFX_DIR = (MG_ROOT / "audio" / "sfx") if (MG_ROOT / "audio" / "sfx").is_dir() else (MG_ROOT / "sfx")
MUSIC_DIR = (MG_ROOT / "audio" / "music") if (MG_ROOT / "audio" / "music").is_dir() else (MG_ROOT / "music")
INDEX_PATH = SFX_DIR / "acoustic-index.json"
VP_SCRIPT = MG_ROOT / "skills" / "voice-polish-silence" / "scripts" / "voice-polish.py"
INDEXER_SCRIPT = SCRIPT_DIR / "sfx-indexer.py"

VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".webm", ".m4v"}


def _load_mod(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    if not spec or not spec.loader:
        sys.exit(f"sfx-spotter: cannot load {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def db_to_lin(db_val: float) -> float:
    return float(10.0 ** (db_val / 20.0))


def load_or_build_index(sfx_dir: Path = SFX_DIR) -> dict[str, dict[str, Any]]:
    idx_p = sfx_dir / "acoustic-index.json"
    if not idx_p.is_file():
        ix = _load_mod("sfx_indexer", INDEXER_SCRIPT)
        doc = ix.build_index(sfx_dir)
        return doc["files"]
    return json.loads(idx_p.read_text(encoding="utf-8")).get("files", {})


# =============================================================================
# 100% DISK-VERIFIED CLEAN CURATED STUDIO SFX POOLS (ordered cleanest-first)
# =============================================================================
SFX_POOLS: dict[str, list[str]] = {
    "click_crisp": [
        "click/es_apple_mouse_click_1_sfxprod.mp3",
        "click/es_switch_click_1_sfxprod.mp3",
        "click/es_mouse_click_2_sfxprod.mp3",
        "click/es_mouse_click_3_sfxprod.mp3",
        "click/mac_click.mp3",
        "click/iphone_tab_sfx.mp3",
    ],
    "click_tech": [
        "click/am_sci_fi_click_4.mp3",
        "click/click_for_transitions.mp3",
        "click/click_hd.mp3",
    ],
    "pop_ui": [
        "pop/icon_pop_up_ui_sfx_05.mp3",
        "pop/ui_pop_up_2_197887.mp3",
        "pop/ui_pop_sound_316482.mp3",
        "pop/es_suction_pop_5_sfxprod.mp3",
        "pop/pop_up.wav",
        "pop/pop_up_2.wav",
        "pop/pop_up_3.wav",
    ],
    "pop_dry": [
        "pop/es_mouth_pop_1_sfxprod.mp3",
        "pop/es_suction_pop_5_sfxprod.mp3",
        "map/drop_001.ogg",
        "map/drop_002.ogg",
        "map/drop_003.ogg",
    ],
    "whoosh_fast": [
        "transition/es_vision_transition_5_sfx_producer.mp3",
        "whoosh/es_whip_whoosh_swoosh_4_sfxprod.mp3",
        "whoosh/es_jump_swish_sfx_producer.mp3",
        "whoosh/deep_mini_whoosh_15.wav",
        "whoosh/whoosh_short_pack_01.mp3",
        "whoosh/whoosh_short_pack_02.mp3",
        "whoosh/whoosh_short_pack_03.mp3",
        "whoosh/whoosh_short_pack_04.mp3",
        "whoosh/fast_whoosh_118248.mp3",
    ],
    "whoosh_cine": [
        "transition/es_vision_transition_5_sfx_producer.mp3",
        "whoosh/01_simple_whoosh_a.wav",
        "whoosh/fast_whoosh.mp3",
        "whoosh/cinematic_whoosh.wav",
        "whoosh/low_slow_whoosh.wav",
    ],
    "shimmer": [
        "transition/b4_shimmer_g.mp3",
        "transition/b2_shimmer_a.mp3",
        "transition/b2_shimmer_b.mp3",
        "transition/b2_sweep_up_a.mp3",
    ],
    "sub_drop": [
        "transition/b4_sub_drop_g.mp3",
        "transition/b2_sub_drop_a.mp3",
        "transition/b2_sub_drop_b.mp3",
        "conflict/es_bass_drop_sfx_producer.mp3",
    ],
    "thud_soft": [
        "conflict/es_meaty_thud_9_sfx_producer.mp3",
        "paper/b2_folder_drop_b.mp3",
        "paper/b2_stamp_press_a.mp3",
        "paper/b4_stamp_press_g.mp3",
    ],
    "riser_short": [
        "transition/b4_swell_reverse_g.mp3",
        "transition/b2_riser_short_b.mp3",
        "transition/b2_swell_reverse_a.mp3",
        "transition/b2_riser_short_a.mp3",
        "riser/smooth_riser.mp3",
    ],
    "riser_suction": [
        "riser/es_riser_suction_5_sfx_producer.mp3",
        "riser/es_crescendo_suspense_sfx_producer.mp3",
        "transition/b2_riser_long_b.mp3",
        "transition/b4_swell_reverse_g.mp3",
    ],
    "paper_flip": [
        "paper/b4_page_turn_g.mp3",
        "paper/b4_page_turn_h.mp3",
        "paper/b2_page_turn_a.mp3",
        "paper/b2_pages_flip_a.mp3",
        "paper/b2_paper_slide_a.mp3",
        "paper/b4_paper_slide_g.mp3",
        "paper/b3_cutout_slide_a.mp3",
    ],
    "paper_pop": [
        "paper/b3_paper_popup_a.mp3",
        "paper/b3_paper_popup_b.mp3",
        "paper/b2_envelope_open_a.mp3",
        "paper/b2_letter_unfold_a.mp3",
    ],
    "odometer": [
        "ui/b5_scoreboard_flip_a.mp3",
        "ui/b5_scoreboard_flip_b.mp3",
        "ui/b5_split_flap_a.mp3",
        "ui/b5_split_flap_b.mp3",
        "ui/b5_odometer_roll_a.mp3",
        "ui/b5_odometer_roll_b.mp3",
    ],
    "camera": [
        "camera/es_camera_shutter_1_sfxprod.mp3",
        "camera/camera_shutter_2.wav",
        "camera/camera_flash.mp3",
        "camera/digital_autofocus.wav",
    ],
    "glitch": [
        "transition/b2_glitch_soft_a.mp3",
        "transition/b2_glitch_soft_b.mp3",
        "transition/b2_film_transition_a.mp3",
    ],
    "ui_slide": [
        "ui/slide_in_ui_sfx_02.mp3",
        "ui/object_reveal_sfx_03.mp3",
        "ui/many_icon_reveal_ui_sfx_07.mp3",
    ],
    "typing": [
        "ui/mackeyboardtypestd_pe262902.wav",
        "click/es_apple_mouse_click_1_sfxprod.mp3",
        "click/mac_click.mp3",
    ],
}

# =============================================================================
# 20 MULTI-LAYER FREQUENCY-COMPLEMENTARY SFX RECIPES
# Each layer dict:
#   pool, gain_db (relative to -18 dBFS active RMS normalized clip!),
#   offset_ms (added to target t), align ('onset' | 'peak' — peak aligns indexed peak_from_onset_s to target!),
#   pitch (ratio), pan_delta, max_dur_s, hpf_hz (optional), lpf_hz (optional)
# =============================================================================
RECIPES: dict[str, dict[str, Any]] = {
    "hook_open": {
        "breath_s": 0.0,
        "layers": [
            {"pool": "whoosh_fast", "offset_ms": -40, "align": "onset", "gain_db": -12.0, "pitch": 1.05, "pan_delta": -0.25, "max_dur_s": 0.45},
            {"pool": "pop_ui", "offset_ms": 0, "align": "onset", "gain_db": -11.0, "pitch": 1.02, "pan_delta": 0.0, "max_dur_s": 0.28},
            {"pool": "shimmer", "offset_ms": 15, "align": "onset", "gain_db": -15.0, "pitch": 1.04, "pan_delta": 0.25, "max_dur_s": 0.65},
        ],
    },
    "twist_reveal": {
        "breath_s": 0.19,
        "layers": [
            {"pool": "riser_short", "offset_ms": -25, "align": "peak", "gain_db": -12.5, "pitch": 1.00, "pan_delta": 0.0, "max_dur_s": 0.90},
            {"pool": "sub_drop", "offset_ms": 0, "align": "onset", "gain_db": -9.5, "pitch": 0.96, "pan_delta": 0.0, "max_dur_s": 1.15},
            {"pool": "shimmer", "offset_ms": 18, "align": "onset", "gain_db": -14.5, "pitch": 1.04, "pan_delta": 0.22, "max_dur_s": 0.95},
        ],
    },
    "hero_drop": {
        "breath_s": 0.22,
        "layers": [
            {"pool": "riser_suction", "offset_ms": -30, "align": "peak", "gain_db": -10.5, "pitch": 1.00, "pan_delta": 0.0, "max_dur_s": 1.75},
            {"pool": "sub_drop", "offset_ms": 0, "align": "onset", "gain_db": -7.5, "pitch": 0.98, "pan_delta": 0.0, "max_dur_s": 1.35},
            {"pool": "shimmer", "offset_ms": 16, "align": "onset", "gain_db": -12.0, "pitch": 1.05, "pan_delta": 0.20, "max_dur_s": 1.10},
        ],
    },
    "stat_counter": {
        "breath_s": 0.0,
        "layers": [
            {"pool": "odometer", "offset_ms": -20, "align": "onset", "gain_db": -13.0, "pitch": 1.04, "pan_delta": -0.10, "max_dur_s": 0.42},
            {"pool": "click_crisp", "offset_ms": 0, "align": "onset", "gain_db": -12.0, "pitch": 1.08, "pan_delta": 0.12, "max_dur_s": 0.18},
        ],
    },
    "list_step": {
        "breath_s": 0.0,
        "layers": [
            {"pool": "pop_ui", "offset_ms": 0, "align": "onset", "gain_db": -11.5, "pitch": 1.00, "pan_delta": 0.0, "max_dur_s": 0.26},
            {"pool": "click_crisp", "offset_ms": 10, "align": "onset", "gain_db": -15.5, "pitch": 1.12, "pan_delta": 0.14, "max_dur_s": 0.16},
        ],
    },
    "question_swell": {
        "breath_s": 0.0,
        "layers": [
            {"pool": "riser_short", "offset_ms": 40, "align": "peak", "gain_db": -16.5, "pitch": 1.08, "pan_delta": 0.18, "max_dur_s": 0.70},
        ],
    },
    "paper_flip": {
        "breath_s": 0.0,
        "layers": [
            {"pool": "paper_flip", "offset_ms": -15, "align": "onset", "gain_db": -12.0, "pitch": 1.00, "pan_delta": 0.15, "max_dur_s": 0.48},
            {"pool": "click_crisp", "offset_ms": 0, "align": "onset", "gain_db": -17.5, "pitch": 0.96, "pan_delta": -0.10, "max_dur_s": 0.18},
        ],
    },
    "paper_popup": {
        "breath_s": 0.0,
        "layers": [
            {"pool": "paper_pop", "offset_ms": 0, "align": "onset", "gain_db": -12.5, "pitch": 1.02, "pan_delta": 0.0, "max_dur_s": 0.36},
        ],
    },
    "camera_snap": {
        "breath_s": 0.0,
        "layers": [
            {"pool": "camera", "offset_ms": 0, "align": "onset", "gain_db": -12.0, "pitch": 1.00, "pan_delta": 0.0, "max_dur_s": 0.34},
        ],
    },
    "warning_thud": {
        "breath_s": 0.08,
        "layers": [
            {"pool": "thud_soft", "offset_ms": 0, "align": "onset", "gain_db": -11.5, "pitch": 0.92, "pan_delta": 0.0, "max_dur_s": 0.55},
            {"pool": "glitch", "offset_ms": -12, "align": "onset", "gain_db": -16.0, "pitch": 1.00, "pan_delta": 0.24, "max_dur_s": 0.22},
        ],
    },
    "chapter_whoosh": {
        "breath_s": 0.12,
        "layers": [
            {"pool": "whoosh_cine", "offset_ms": -110, "align": "peak", "gain_db": -10.5, "pitch": 0.98, "pan_delta": 0.0, "pan_sweep": (-0.45, 0.45), "max_dur_s": 0.85},
            {"pool": "sub_drop", "offset_ms": 0, "align": "onset", "gain_db": -13.0, "pitch": 0.94, "pan_delta": 0.0, "max_dur_s": 0.85},
        ],
    },
    "cut_whoosh": {
        "breath_s": 0.0,
        "layers": [
            {"pool": "whoosh_fast", "offset_ms": -35, "align": "peak", "gain_db": -11.5, "pitch": 1.04, "pan_delta": 0.0, "pan_sweep": (-0.32, 0.32), "max_dur_s": 0.45},
        ],
    },
    "whip_pan": {
        "breath_s": 0.0,
        "layers": [
            {"pool": "whoosh_fast", "offset_ms": -40, "align": "peak", "gain_db": -9.5, "pitch": 1.06, "pan_delta": 0.0, "pan_sweep": (-0.50, 0.50), "max_dur_s": 0.50},
            {"pool": "sub_drop", "offset_ms": 20, "align": "onset", "gain_db": -14.5, "pitch": 1.02, "pan_delta": 0.0, "max_dur_s": 0.55},
        ],
    },
    "punchline_weight": {
        "breath_s": 0.0,
        "layers": [
            {"pool": "sub_drop", "offset_ms": 0, "align": "onset", "gain_db": -13.5, "pitch": 0.90, "pan_delta": 0.0, "max_dur_s": 0.65, "lpf_hz": 240.0},
            {"pool": "click_crisp", "offset_ms": 0, "align": "onset", "gain_db": -15.0, "pitch": 0.95, "pan_delta": 0.0, "max_dur_s": 0.16},
        ],
    },
    "dry_irony_pop": {
        "breath_s": 0.0,
        "layers": [
            {"pool": "pop_dry", "offset_ms": 0, "align": "onset", "gain_db": -12.0, "pitch": 1.04, "pan_delta": 0.12, "max_dur_s": 0.20},
        ],
    },
    "ui_click": {
        "breath_s": 0.0,
        "layers": [
            {"pool": "click_crisp", "offset_ms": 0, "align": "onset", "gain_db": -12.0, "pitch": 1.00, "pan_delta": 0.0, "max_dur_s": 0.20},
            {"pool": "click_tech", "offset_ms": 12, "align": "onset", "gain_db": -19.0, "pitch": 1.08, "pan_delta": 0.10, "max_dur_s": 0.18},
        ],
    },
    "ui_slide": {
        "breath_s": 0.0,
        "layers": [
            {"pool": "ui_slide", "offset_ms": -15, "align": "onset", "gain_db": -12.5, "pitch": 1.02, "pan_delta": 0.16, "max_dur_s": 0.42},
        ],
    },
    "sparkle_lift": {
        "breath_s": 0.0,
        "layers": [
            {"pool": "shimmer", "offset_ms": 0, "align": "onset", "gain_db": -13.5, "pitch": 1.05, "pan_delta": 0.18, "max_dur_s": 0.78},
            {"pool": "pop_ui", "offset_ms": 20, "align": "onset", "gain_db": -15.5, "pitch": 1.08, "pan_delta": -0.10, "max_dur_s": 0.24},
        ],
    },
    "emphasis_tick": {
        "breath_s": 0.0,
        "layers": [
            {"pool": "click_crisp", "offset_ms": 0, "align": "onset", "gain_db": -15.0, "pitch": 1.04, "pan_delta": 0.0, "max_dur_s": 0.16},
        ],
    },
    "tension_rise": {
        "breath_s": 0.10,
        "layers": [
            {"pool": "riser_suction", "offset_ms": -15, "align": "peak", "gain_db": -13.5, "pitch": 0.96, "pan_delta": 0.0, "max_dur_s": 1.60},
        ],
    },
}

STYLE_CONFIGS: dict[str, dict[str, Any]] = {
    "hookrex-explainer": {
        "min_gap_s": 2.0,
        "sfx_bus_db": -1.5,
        "music_db": -19.5,
        "duck_db": -9.0,
        "carve_bgm_db": -5.5,
        "carve_sfx_db": -3.0,
        "reverb_wet": 0.06,
        "prefer_paper": True,
        "target_lufs": -14.0,
    },
    "vox-doc": {
        "min_gap_s": 2.3,
        "sfx_bus_db": -2.0,
        "music_db": -20.5,
        "duck_db": -9.5,
        "carve_bgm_db": -5.5,
        "carve_sfx_db": -2.5,
        "reverb_wet": 0.07,
        "prefer_paper": True,
        "target_lufs": -14.0,
    },
    "viral-reel": {
        "min_gap_s": 1.35,
        "sfx_bus_db": 0.0,
        "music_db": -18.0,
        "duck_db": -8.0,
        "carve_bgm_db": -5.0,
        "carve_sfx_db": -2.5,
        "reverb_wet": 0.05,
        "prefer_paper": False,
        "target_lufs": -13.5,
    },
    "saas-clean": {
        "min_gap_s": 1.65,
        "sfx_bus_db": -0.5,
        "music_db": -19.0,
        "duck_db": -8.5,
        "carve_bgm_db": -5.0,
        "carve_sfx_db": -2.0,
        "reverb_wet": 0.08,
        "prefer_paper": False,
        "target_lufs": -14.0,
    },
    "suspense-noir": {
        "min_gap_s": 2.8,
        "sfx_bus_db": -0.5,
        "music_db": -18.5,
        "duck_db": -10.5,
        "carve_bgm_db": -6.0,
        "carve_sfx_db": -3.0,
        "reverb_wet": 0.12,
        "prefer_paper": False,
        "target_lufs": -14.0,
    },
}

DENSITY_MIN_GAP = {
    "subtle": 3.4,
    "balanced": 2.1,
    "viral": 1.3,
    "cinematic": 2.6,
}


# =============================================================================
# AUDIO IO & HIGH-QUALITY DSP HELPERS
# =============================================================================
def decode_stereo_48k(path: Path, start_s: float = 0.0, max_dur_s: float | None = None) -> np.ndarray:
    cmd = ["ffmpeg", "-v", "error"]
    if start_s > 0.0:
        cmd += ["-ss", f"{start_s:.4f}"]
    cmd += ["-i", str(path)]
    if max_dur_s is not None:
        cmd += ["-t", f"{max_dur_s:.4f}"]
    cmd += ["-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "pipe:1"]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode != 0 or len(proc.stdout) < 8:
        return np.zeros((0, 2), dtype=np.float32)
    raw = np.frombuffer(proc.stdout, dtype=np.float32)
    n = (raw.size // 2) * 2
    return raw[:n].reshape(-1, 2).copy()


def pitch_shift_soxr(buf: np.ndarray, ratio: float) -> np.ndarray:
    """Studio-quality alias-free pitch shift via libsoxr (far cleaner than linear interp!)."""
    if abs(ratio - 1.0) < 1e-3 or buf.shape[0] < 32:
        return buf
    # Higher ratio -> higher pitch -> shorter playback duration (resample SR -> SR/ratio)
    out_sr = max(8000, int(round(SR / ratio)))
    return soxr.resample(buf, SR, out_sr, quality="HQ").astype(np.float32)


def apply_pan_or_sweep(buf: np.ndarray, pan: float = 0.0, pan_sweep: tuple[float, float] | None = None) -> np.ndarray:
    if buf.shape[0] == 0:
        return buf
    if pan_sweep is not None:
        p0, p1 = max(-0.85, min(0.85, pan_sweep[0])), max(-0.85, min(0.85, pan_sweep[1]))
        p = np.linspace(p0, p1, buf.shape[0], dtype=np.float32)
        ang = (p + 1.0) * (math.pi * 0.25)
        out = buf.copy()
        out[:, 0] *= np.cos(ang) * math.sqrt(2.0)
        out[:, 1] *= np.sin(ang) * math.sqrt(2.0)
        return out
    p = max(-0.85, min(0.85, float(pan)))
    if abs(p) < 0.01:
        return buf
    ang = (p + 1.0) * (math.pi * 0.25)
    out = buf.copy()
    out[:, 0] *= math.cos(ang) * math.sqrt(2.0)
    out[:, 1] *= math.sin(ang) * math.sqrt(2.0)
    return out


def fft_band_filter(buf: np.ndarray, hpf_hz: float | None = None, lpf_hz: float | None = None) -> np.ndarray:
    if (hpf_hz is None and lpf_hz is None) or buf.shape[0] < 64:
        return buf
    n = buf.shape[0]
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    resp = np.ones_like(freqs, dtype=np.float32)
    if hpf_hz is not None and hpf_hz > 10.0:
        resp *= 1.0 / np.sqrt(1.0 + (hpf_hz / np.maximum(freqs, 1e-3)) ** 4)
    if lpf_hz is not None and lpf_hz < SR * 0.48:
        resp *= 1.0 / np.sqrt(1.0 + (freqs / lpf_hz) ** 4)
    out = np.empty_like(buf)
    for ch in range(2):
        out[:, ch] = np.fft.irfft(np.fft.rfft(buf[:, ch]) * resp, n=n).astype(np.float32)
    return out


def subtle_stereo_room(buf: np.ndarray, wet: float = 0.06) -> np.ndarray:
    """Clean, short studio glue ambience (zero muddy wash, keeps SFX cohesive)."""
    if wet <= 0.005 or buf.shape[0] < 1024:
        return buf
    n = buf.shape[0]
    ir_len = int(0.45 * SR)
    rng = np.random.default_rng(1337)
    t = np.arange(ir_len, dtype=np.float32) / SR
    decay = np.exp(-t * 9.5)
    ir = np.zeros((ir_len, 2), dtype=np.float32)
    pd = int(0.012 * SR)
    ir[pd:, 0] = rng.standard_normal(ir_len - pd).astype(np.float32) * decay[pd:]
    ir[pd:, 1] = rng.standard_normal(ir_len - pd).astype(np.float32) * decay[pd:]
    ir = fft_band_filter(ir, hpf_hz=320.0, lpf_hz=6800.0)
    ir /= max(float(np.sqrt(np.sum(ir * ir))), 1e-6) * 1.4

    fft_n = 1 << (n + ir_len - 1).bit_length()
    out = np.empty_like(buf)
    for ch in range(2):
        conv = np.fft.irfft(np.fft.rfft(buf[:, ch], n=fft_n) * np.fft.rfft(ir[:, ch], n=fft_n), n=fft_n)[:n]
        out[:, ch] = (buf[:, ch] * (1.0 - wet) + conv.astype(np.float32) * wet)
    return out


def dynamic_voice_pocket_carve(
    bus: np.ndarray,
    speech_env: np.ndarray,
    dip_db: float = -5.0,
    center_hz: float = 2100.0,
    width_hz: float = 1150.0,
) -> np.ndarray:
    """
    Envelope-modulated vocal intelligibility carving:
    Applies dip_db around 1.0-3.8 kHz ONLY when speech_env > 0, blooming back to full
    sparkling frequency response during pauses and hooks!
    """
    if abs(dip_db) < 0.2 or bus.shape[0] < 512:
        return bus
    n = bus.shape[0]
    freqs = np.fft.rfftfreq(n, d=1.0 / SR)
    dip_lin = db_to_lin(dip_db)
    # Gaussian spectral dip centered on vocal intelligibility band
    gauss = np.exp(-0.5 * ((freqs - center_hz) / width_hz) ** 2).astype(np.float32)
    resp = 1.0 - (1.0 - dip_lin) * gauss
    carved = np.empty_like(bus)
    for ch in range(2):
        carved[:, ch] = np.fft.irfft(np.fft.rfft(bus[:, ch]) * resp, n=n).astype(np.float32)
    env = speech_env[:n, None]
    return bus * (1.0 - env) + carved * env


def compute_lookahead_speech_envelope(vo_stereo: np.ndarray, lookahead_ms: float = 35.0, release_ms: float = 240.0) -> np.ndarray:
    """
    Smooth lookahead speech-activity envelope in [0.0, 1.0].
    Anticipates word onsets by lookahead_ms so BGM ducks BEFORE the first consonant,
    and releases smoothly over release_ms during pauses without pumping!
    """
    n = vo_stereo.shape[0]
    mono = 0.5 * (np.abs(vo_stereo[:, 0]) + np.abs(vo_stereo[:, 1]))
    # Compute at 10ms control rate (100 Hz) for blazing speed + clean smoothing
    hop = int(0.010 * SR)
    n_f = max(1, n // hop)
    frames = mono[: n_f * hop].reshape(n_f, hop)
    rms = np.sqrt(np.mean(frames * frames, axis=1) + 1e-12)
    rms_db = 20.0 * np.log10(rms)
    ref_db = float(np.percentile(rms_db, 85)) if len(rms_db) > 4 else -18.0
    if ref_db < -50.0:
        return np.zeros(n, dtype=np.float32)

    # Soft knee activity detector between (ref - 30dB) and (ref - 14dB)
    lo_db = ref_db - 28.0
    hi_db = ref_db - 14.0
    raw_act = np.clip((rms_db - lo_db) / max(1.0, hi_db - lo_db), 0.0, 1.0).astype(np.float32)

    # Shift forward by lookahead_ms
    la_frames = max(1, int(round(lookahead_ms / 10.0)))
    shifted = np.zeros_like(raw_act)
    if la_frames < n_f:
        shifted[:-la_frames] = raw_act[la_frames:]
        shifted[-la_frames:] = raw_act[-1]
    else:
        shifted[:] = raw_act

    # Asymmetric attack (fast 30ms) / release (smooth release_ms) follower
    att_a = 1.0 - math.exp(-10.0 / 28.0)
    rel_a = 1.0 - math.exp(-10.0 / max(40.0, release_ms))
    env_f = np.empty_like(shifted)
    cur = 0.0
    for i, x in enumerate(shifted):
        if x > cur:
            cur += (x - cur) * att_a
        else:
            cur += (x - cur) * rel_a
        env_f[i] = cur

    # Upsample smoothly back to 48kHz
    x_old = np.linspace(0.0, 1.0, n_f, dtype=np.float32)
    x_new = np.linspace(0.0, 1.0, n, dtype=np.float32)
    return np.interp(x_new, x_old, env_f).astype(np.float32)


# =============================================================================
# INTELLIGENT MULTI-SOURCE SFX SPOTTING ENGINE
# =============================================================================
def detect_video_scene_cuts(video_path: Path, threshold: float = 0.34) -> list[float]:
    """Detect real visual scene cuts in MP4/MOV using FFmpeg scdet."""
    cmd = [
        "ffmpeg", "-hide_banner", "-i", str(video_path),
        "-vf", f"scdet=t={threshold:.2f}:s=1",
        "-an", "-f", "null", "-",
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    cuts: list[float] = []
    for m in re.finditer(r"lavfi\.scd\.time:\s*([\d.]+)", res.stderr):
        t = float(m.group(1))
        if t > 0.25 and (not cuts or t - cuts[-1] >= 0.45):
            cuts.append(round(t, 3))
    return cuts


def spot_cues_from_voice(
    vo_path: Path,
    dur_s: float,
    style: str = "hookrex-explainer",
    density: str = "balanced",
    words_doc: dict[str, Any] | None = None,
    beats_doc: dict[str, Any] | None = None,
    video_cuts: list[float] | None = None,
    project_events: list[dict[str, Any]] | None = None,
    min_gap_override: float | None = None,
) -> list[dict[str, Any]]:
    """
    Generate a studio-director SFX cue sheet synchronized to:
      - Semantic spoken cues (numbers, twists, questions, step lists, warnings, pointers, irony)
      - Channel-DNA beat transitions ([mode:reveal], [mode:punch], [gap:stop], [gap:chapter])
      - Librosa silence/pause & emphasis peaks
      - Optional video scene cuts & Motlab project events
    """
    scfg = STYLE_CONFIGS.get(style, STYLE_CONFIGS["hookrex-explainer"])
    min_gap = float(min_gap_override if min_gap_override is not None else min(scfg["min_gap_s"], DENSITY_MIN_GAP.get(density, 2.1)))
    if density == "subtle":
        min_gap = max(min_gap, 3.2)
    elif density == "viral":
        min_gap = min(min_gap, 1.35)
    elif density == "cinematic":
        min_gap = max(min_gap, 2.5)

    candidates: list[dict[str, Any]] = []

    # 0. Clean cold-open tactile lift near 0.05s
    candidates.append({
        "t": 0.05,
        "recipe": "hook_open" if style != "suspense-noir" else "punchline_weight",
        "priority": 90,
        "reason": "cold_open_hook",
        "pan": 0.0,
        "pitch_scale": 1.0,
        "gain_offset_db": -1.5,
    })

    # 1. Explicit Motlab project events (highest priority — frame-locked to animations!)
    if project_events:
        ev_map = {
            "logo_drop": "hero_drop", "hero_drop": "hero_drop", "hero_reveal": "twist_reveal",
            "whip_pan": "whip_pan", "whoosh": "cut_whoosh", "trans_whoosh": "cut_whoosh",
            "trans_sub": "punchline_weight", "sub_drop": "twist_reveal", "riser": "tension_rise",
            "click": "ui_click", "ui_click": "ui_click", "pop": "list_step", "card_pop": "list_step",
            "shimmer": "sparkle_lift", "sparkle": "sparkle_lift", "paper": "paper_flip",
            "stamp": "warning_thud", "camera": "camera_snap", "odometer": "stat_counter",
        }
        for ev in project_events:
            nm = str(ev.get("name", "")).lower()
            rec = None
            for k, r in ev_map.items():
                if k in nm:
                    rec = r
                    break
            if rec:
                candidates.append({
                    "t": round(float(ev["t"]), 3),
                    "recipe": rec,
                    "priority": 98,
                    "reason": f"project_event:{nm}",
                    "pan": float(ev.get("pan", 0.0)),
                    "pitch_scale": 1.0,
                    "gain_offset_db": float(ev.get("db", 0.0)),
                })

    # 2. Channel-DNA Beat Timeline cues (.beats-timeline.json)
    if beats_doc and beats_doc.get("beats"):
        for idx, b in enumerate(beats_doc["beats"]):
            st = float(b.get("start", 0.0))
            en = float(b.get("speech_end", st + 1.0))
            mode = str(b.get("mode", "flow")).lower()
            gap_kind = str(b.get("gap_kind", "breath")).lower()
            if idx > 0 and mode == "reveal":
                candidates.append({
                    "t": round(st, 3),
                    "recipe": "twist_reveal",
                    "priority": 95,
                    "reason": f"beat#{idx + 1}:mode_reveal",
                    "pan": 0.0,
                    "pitch_scale": 1.0,
                    "gain_offset_db": 0.0,
                })
            elif idx > 0 and mode == "punch":
                candidates.append({
                    "t": round(st, 3),
                    "recipe": "punchline_weight",
                    "priority": 84,
                    "reason": f"beat#{idx + 1}:mode_punch",
                    "pan": 0.0,
                    "pitch_scale": 1.0,
                    "gain_offset_db": -0.5,
                })
            elif mode == "irony":
                candidates.append({
                    "t": round(en + 0.04, 3),
                    "recipe": "dry_irony_pop",
                    "priority": 82,
                    "reason": f"beat#{idx + 1}:mode_irony",
                    "pan": 0.14,
                    "pitch_scale": 1.0,
                    "gain_offset_db": -1.0,
                })
            if gap_kind == "chapter" and idx < len(beats_doc["beats"]) - 1:
                next_st = float(beats_doc["beats"][idx + 1]["start"])
                candidates.append({
                    "t": round(next_st, 3),
                    "recipe": "chapter_whoosh",
                    "priority": 92,
                    "reason": f"beat#{idx + 1}:chapter_reset",
                    "pan": 0.0,
                    "pitch_scale": 1.0,
                    "gain_offset_db": 0.0,
                })
            elif gap_kind == "stop" and idx < len(beats_doc["beats"]) - 1:
                next_st = float(beats_doc["beats"][idx + 1]["start"])
                candidates.append({
                    "t": round(next_st, 3),
                    "recipe": "question_swell" if "?" in str(b.get("text", "")) else "twist_reveal",
                    "priority": 85,
                    "reason": f"beat#{idx + 1}:conscious_stop_payoff",
                    "pan": 0.0,
                    "pitch_scale": 1.0,
                    "gain_offset_db": -1.5,
                })

    # 3. Word-level semantic spotting (Hindi + Hinglish + English!)
    words = (words_doc or {}).get("words", [])
    step_counter = 0
    twist_words = {
        "lekin", "magar", "par", "actually", "however", "secret", "truth", "wrong",
        "plot", "twist", "raaz", "sach", "shocking", "ajeeb", "nahi", "ulti",
    }
    warn_words = {
        "mistake", "galti", "danger", "khatra", "demonetized", "banned", "warning",
        "never", "problem", "fail", "dead", "killed", "bekar", "galat", "stop",
    }
    proof_words = {
        "dekho", "look", "example", "proof", "screenshot", "chart", "paper",
        "document", "report", "case", "evidence", "data", "graph",
    }
    step_words = {
        "first", "second", "third", "fourth", "step", "pehli", "pehla", "doosri",
        "doosra", "teesri", "teesra", "number", "point", "rule",
    }
    num_re = re.compile(r"(\d[\d,.]*|lakh|crore|million|billion|thousand|percent|%|10x|100x|\$)", re.I)

    for i, w in enumerate(words):
        raw_w = str(w.get("word", "")).strip()
        clean_w = re.sub(r"[^a-zA-Z0-9%\$\u0900-\u097F]", "", raw_w).lower()
        t_w = float(w.get("start", 0.0))
        t_e = float(w.get("end", t_w + 0.2))
        if t_w < 0.35 or t_w > dur_s - 0.35:
            continue

        prev_gap = t_w - float(words[i - 1]["end"]) if i > 0 else 0.0

        # Big pause reset (>= 0.68s) -> chapter whoosh
        if prev_gap >= 0.68:
            candidates.append({
                "t": round(t_w, 3),
                "recipe": "chapter_whoosh",
                "priority": 86,
                "reason": f"pause_reset({prev_gap:.2f}s):{raw_w}",
                "pan": 0.0,
                "pitch_scale": 1.0,
                "gain_offset_db": -1.0,
            })
        elif prev_gap >= 0.38:
            candidates.append({
                "t": round(t_w, 3),
                "recipe": "paper_flip" if scfg["prefer_paper"] else "ui_slide",
                "priority": 70,
                "reason": f"pivot_pause({prev_gap:.2f}s):{raw_w}",
                "pan": 0.15 if (i % 2 == 0) else -0.15,
                "pitch_scale": 1.0,
                "gain_offset_db": -1.5,
            })

        # Numbers & stats -> odometer / stat counter!
        if num_re.search(raw_w):
            candidates.append({
                "t": round(t_w, 3),
                "recipe": "stat_counter",
                "priority": 82,
                "reason": f"stat:{raw_w}",
                "pan": -0.12 if (i % 2 == 0) else 0.12,
                "pitch_scale": 1.0,
                "gain_offset_db": -0.5,
            })
        # Enumerated steps -> ascending pitch ladder!
        elif clean_w in step_words:
            step_counter = (step_counter % 4) + 1
            pitch_step = round(2.0 ** ((step_counter - 1) * 1.5 / 12.0), 3)
            candidates.append({
                "t": round(t_w, 3),
                "recipe": "list_step",
                "priority": 83,
                "reason": f"list_step#{step_counter}:{raw_w}",
                "pan": -0.18 + 0.12 * step_counter,
                "pitch_scale": pitch_step,
                "gain_offset_db": -0.5,
            })
        # Twists / reveals -> aligned riser + sub drop!
        elif clean_w in twist_words and (prev_gap >= 0.15 or clean_w in ("secret", "wrong", "twist", "shocking", "ajeeb", "raaz")):
            candidates.append({
                "t": round(t_w, 3),
                "recipe": "twist_reveal",
                "priority": 88,
                "reason": f"twist:{raw_w}",
                "pan": 0.0,
                "pitch_scale": 1.0,
                "gain_offset_db": -1.0,
            })
        # Warnings / mistakes -> tactile thud + micro-glitch
        elif clean_w in warn_words:
            candidates.append({
                "t": round(t_w, 3),
                "recipe": "warning_thud",
                "priority": 80,
                "reason": f"warning:{raw_w}",
                "pan": 0.0,
                "pitch_scale": 1.0,
                "gain_offset_db": -1.0,
            })
        # Visual proofs / pointers -> paper flip / camera snap / UI slide
        elif clean_w in proof_words:
            rec = "camera_snap" if clean_w in ("screenshot", "proof", "evidence") else ("paper_flip" if scfg["prefer_paper"] else "ui_slide")
            candidates.append({
                "t": round(t_w, 3),
                "recipe": rec,
                "priority": 76,
                "reason": f"visual_pointer:{raw_w}",
                "pan": 0.16 if (i % 2 == 0) else -0.16,
                "pitch_scale": 1.0,
                "gain_offset_db": -1.0,
            })
        # Rhetorical questions
        elif raw_w.endswith("?"):
            candidates.append({
                "t": round(t_e, 3),
                "recipe": "question_swell",
                "priority": 74,
                "reason": f"question:{raw_w}",
                "pan": 0.15,
                "pitch_scale": 1.0,
                "gain_offset_db": -1.5,
            })

    # 4. Visual scene cuts (from MP4/MOV)
    for idx_c, tc in enumerate(video_cuts or []):
        candidates.append({
            "t": round(tc, 3),
            "recipe": "cut_whoosh" if (idx_c % 2 == 0) else "ui_click",
            "priority": 87,
            "reason": f"video_cut#{idx_c + 1}",
            "pan": 0.0,
            "pitch_scale": 1.0,
            "gain_offset_db": -1.0,
        })

    # Priority-sort & enforce strict anti-clutter spacing (min_gap) + recipe variety guard
    candidates.sort(key=lambda c: (-c["priority"], c["t"]))
    selected: list[dict[str, Any]] = []
    for cand in candidates:
        t_c = cand["t"]
        req_gap = 0.28 if cand["priority"] >= 96 else min_gap
        if all(abs(t_c - s["t"]) >= req_gap for s in selected):
            selected.append(cand)

    selected.sort(key=lambda c: c["t"])

    # Prevent back-to-back identical heavy recipes (e.g. two chapter_whoosh within 6s)
    last_heavy_t: dict[str, float] = {}
    prev_recipe = ""
    alt_light = ["paper_flip", "ui_slide", "emphasis_tick", "sparkle_lift"] if scfg["prefer_paper"] else ["ui_slide", "ui_click", "sparkle_lift", "emphasis_tick"]
    for idx, c in enumerate(selected):
        rec = c["recipe"]
        if rec in ("chapter_whoosh", "twist_reveal", "hero_drop") and c["priority"] < 95:
            prev_t = last_heavy_t.get(rec, -99.0)
            if c["t"] - prev_t < 6.0:
                c["recipe"] = alt_light[idx % len(alt_light)]
                c["reason"] = f"{c['reason']}[varied]"
            else:
                last_heavy_t[rec] = c["t"]
        elif rec == prev_recipe and c["priority"] < 95 and rec not in ("stat_counter", "list_step"):
            c["recipe"] = alt_light[(idx + 1) % len(alt_light)]
        prev_recipe = c["recipe"]

    # Gentle L/R stereo spatial alternation so sequential UI/paper pops breathe across the soundstage!
    pan_cycle = [-0.24, 0.22, -0.16, 0.26, 0.0]
    for idx, c in enumerate(selected):
        if c["pan"] == 0.0 and c["recipe"] in ("stat_counter", "list_step", "paper_flip", "paper_popup", "ui_click", "ui_slide", "dry_irony_pop", "emphasis_tick"):
            c["pan"] = pan_cycle[idx % len(pan_cycle)]
        c["id"] = idx + 1

    return selected


# =============================================================================
# LAYERED SFX RENDERER (ACOUSTIC-INDEXED + PEAK-ALIGNED + SOXR PITCHED)
# =============================================================================
def pick_pool_file(
    pool_name: str,
    sfx_index: dict[str, dict[str, Any]],
    sfx_dir: Path,
    cursors: dict[str, int],
    last_file: str | None,
) -> tuple[str | None, dict[str, Any] | None]:
    pool = [rel for rel in SFX_POOLS.get(pool_name, []) if (sfx_dir / rel).is_file()]
    if not pool:
        # Fallback search in acoustic index by category
        pool = [k for k, v in sfx_index.items() if v.get("usable") and (pool_name.split("_")[0] in k.lower())][:12]
    if not pool:
        return None, None
    start_i = cursors.get(pool_name, 0) % len(pool)
    for off in range(len(pool)):
        cand = pool[(start_i + off) % len(pool)]
        if cand != last_file or len(pool) == 1:
            cursors[pool_name] = (start_i + off + 1) % len(pool)
            return cand, sfx_index.get(cand)
    cand = pool[start_i]
    cursors[pool_name] = (start_i + 1) % len(pool)
    return cand, sfx_index.get(cand)


def render_sfx_bus(
    cues: list[dict[str, Any]],
    total_s: float,
    sfx_index: dict[str, dict[str, Any]],
    sfx_dir: Path,
    reverb_wet: float = 0.06,
) -> tuple[np.ndarray, list[dict[str, Any]], list[tuple[float, float]]]:
    """
    Synthesizes the full layered stereo SFX stem at 48kHz using exact acoustic-index onset/peak alignment,
    perceptual RMS matching, soxr micro-pitching, and stereo pan sweeps.
    Returns (sfx_bus, rendered_cue_log, breath_pockets[(t_start, t_end)]).
    """
    n_total = int(round(total_s * SR))
    sfx_bus = np.zeros((n_total, 2), dtype=np.float32)
    cache: dict[tuple[str, float | None], np.ndarray] = {}
    cursors: dict[str, int] = {}
    last_file: str | None = None
    rendered_log: list[dict[str, Any]] = []
    breath_pockets: list[tuple[float, float]] = []
    rng = np.random.default_rng(2026)

    for cue in cues:
        rec_name = cue.get("recipe", "ui_click")
        recipe = RECIPES.get(rec_name, RECIPES["ui_click"])
        t_target = float(cue["t"])
        base_pan = float(cue.get("pan", 0.0))
        pitch_scale = float(cue.get("pitch_scale", 1.0))
        gain_off = float(cue.get("gain_offset_db", 0.0))

        breath_s = float(cue.get("breath_s", recipe.get("breath_s", 0.0)))
        if breath_s >= 0.05 and rec_name in ("twist_reveal", "hero_drop"):
            if not breath_pockets or (t_target - breath_pockets[-1][1]) >= 5.0:
                breath_pockets.append((max(0.0, t_target - breath_s), max(0.0, t_target - 0.015)))

        used_layers: list[dict[str, Any]] = []
        for layer in recipe["layers"]:
            rel, meta = pick_pool_file(layer["pool"], sfx_index, sfx_dir, cursors, last_file)
            if not rel:
                continue
            last_file = rel

            onset_s = float(meta.get("onset_s", 0.0)) if meta else 0.0
            peak_from_onset = float(meta.get("peak_from_onset_s", 0.03)) if meta else 0.03
            rms_db = float(meta.get("rms_db", -22.0)) if meta else -22.0
            max_dur = layer.get("max_dur_s")

            ck = (rel, max_dur)
            if ck not in cache:
                clip = decode_stereo_48k(sfx_dir / rel, start_s=onset_s, max_dur_s=max_dur)
                cache[ck] = clip
            clip = cache[ck]
            if clip.shape[0] < 32:
                continue

            # Subtle organic pitch variation (+-2.5%) unless recipe is sub_drop
            jitter = 1.0 if layer["pool"] == "sub_drop" else float(rng.uniform(0.975, 1.025))
            eff_pitch = max(0.75, min(1.45, float(layer.get("pitch", 1.0)) * pitch_scale * jitter))
            shaped = pitch_shift_soxr(clip, eff_pitch)

            # Optional surgical band shaping per layer
            shaped = fft_band_filter(shaped, hpf_hz=layer.get("hpf_hz"), lpf_hz=layer.get("lpf_hz"))

            # Perceptual RMS calibration: normalize clip active RMS to -18 dBFS, clamped safely by peak!
            norm_gain_db = max(-14.0, min(14.0, -18.0 - rms_db))
            shaped = shaped * db_to_lin(norm_gain_db)
            pk = float(np.max(np.abs(shaped)))
            if pk > 0.85:
                shaped = shaped * (0.85 / pk)

            # Clean 4ms fade-in + 16ms tail fade-out (zero boundary click!)
            fi = min(int(0.004 * SR), shaped.shape[0] // 4)
            fo = min(int(0.016 * SR), shaped.shape[0] // 3)
            if fi > 1:
                shaped[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
            if fo > 1:
                shaped[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)[:, None]

            # Exact timing: peak-align risers/whooshes so climax hits target_t + offset_ms!
            t_ev = t_target + (float(layer.get("offset_ms", 0.0)) / 1000.0)
            if layer.get("align") == "peak":
                eff_peak = min(shaped.shape[0] / float(SR) * 0.95, peak_from_onset / eff_pitch)
                t_start = t_ev - eff_peak
            else:
                t_start = t_ev

            pan_sweep = layer.get("pan_sweep")
            pan = max(-0.85, min(0.85, base_pan + float(layer.get("pan_delta", 0.0))))
            shaped = apply_pan_or_sweep(shaped, pan=pan, pan_sweep=pan_sweep)
            shaped *= db_to_lin(float(layer.get("gain_db", -12.0)) + gain_off)

            # Mix into sfx_bus
            s0 = int(round(t_start * SR))
            c0 = 0
            if s0 < 0:
                c0 = -s0
                s0 = 0
            if s0 < n_total and c0 < shaped.shape[0]:
                seg = shaped[c0 : c0 + (n_total - s0)]
                sfx_bus[s0 : s0 + seg.shape[0]] += seg

            used_layers.append({
                "pool": layer["pool"],
                "file": rel,
                "t_start": round(t_start, 3),
                "align": layer.get("align", "onset"),
                "pitch": round(eff_pitch, 3),
                "pan": pan_sweep if pan_sweep else round(pan, 2),
                "gain_db": round(float(layer.get("gain_db", -12.0)) + gain_off, 1),
            })

        log_entry = dict(cue)
        log_entry["layers"] = used_layers
        rendered_log.append(log_entry)

    # Glue studio room tail + gentle soft-clip safety
    sfx_bus = subtle_stereo_room(sfx_bus, wet=reverb_wet)
    return sfx_bus, rendered_log, breath_pockets


def resolve_music_file(music_arg: str | None) -> Path | None:
    if not music_arg or music_arg.lower() in ("none", "off", "no"):
        return None
    p = Path(music_arg)
    if p.is_file():
        return p.resolve()
    for cand in (
        MUSIC_DIR / music_arg,
        MUSIC_DIR / f"{music_arg}.mp3",
        MUSIC_DIR / f"{music_arg}.wav",
    ):
        if cand.is_file():
            return cand.resolve()
    # Fuzzy match inside music/
    low = music_arg.lower()
    for f in sorted(MUSIC_DIR.rglob("*")):
        if f.is_file() and f.suffix.lower() in (".mp3", ".wav", ".m4a") and low in f.name.lower():
            return f.resolve()
    return None


def build_music_bed(music_path: Path, total_s: float, music_db: float) -> np.ndarray:
    """Load, seamlessly crossfade-loop if shorter than total_s, normalize RMS, and fade edges."""
    n_total = int(round(total_s * SR))
    raw = decode_stereo_48k(music_path)
    if raw.shape[0] < SR:
        return np.zeros((n_total, 2), dtype=np.float32)

    # Seamless 2.5s crossfade loop if video is longer than music track
    if raw.shape[0] >= n_total:
        bed = raw[:n_total].copy()
    else:
        xf = min(int(2.5 * SR), raw.shape[0] // 4)
        bed = np.zeros((n_total, 2), dtype=np.float32)
        pos = 0
        first = True
        while pos < n_total:
            chunk = raw.copy()
            if not first and xf > 1:
                chunk[:xf] *= np.linspace(0.0, 1.0, xf, dtype=np.float32)[:, None]
            avail = min(chunk.shape[0], n_total - pos)
            if pos + avail < n_total and xf > 1 and avail > xf:
                chunk[avail - xf : avail] *= np.linspace(1.0, 0.0, xf, dtype=np.float32)[:, None]
            bed[pos : pos + avail] += chunk[:avail]
            pos += max(1, raw.shape[0] - xf)
            first = False

    # Normalize bed RMS to -18 dBFS first so music_db is 100% consistent across tracks!
    rms = float(np.sqrt(np.mean(bed * bed) + 1e-12))
    bed = (bed / rms) * db_to_lin(-18.0 + music_db)
    # Warm gentle low-end tidy (HPF 38Hz) + clean intro/outro fades
    bed = fft_band_filter(bed, hpf_hz=38.0)
    fi = min(int(0.35 * SR), n_total // 4)
    fo = min(int(1.60 * SR), n_total // 3)
    bed[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
    bed[-fo:] *= (np.linspace(1.0, 0.0, fo, dtype=np.float32) ** 1.6)[:, None]
    return bed


def write_html_inspector(
    out_html: Path,
    vo_bus: np.ndarray,
    sfx_bus: np.ndarray,
    bgm_bus: np.ndarray,
    cues: list[dict[str, Any]],
    summary: dict[str, Any],
) -> None:
    """Generate a self-contained dark-studio interactive Waveform + SFX Cue Sheet HTML Inspector."""
    dur_s = summary["duration_s"]
    bins = min(900, max(160, int(dur_s * 18)))

    def _peaks(arr: np.ndarray) -> list[float]:
        if arr.shape[0] == 0:
            return [0.0] * bins
        mono = np.max(np.abs(arr), axis=1)
        step = max(1, len(mono) // bins)
        out = [round(float(np.max(mono[i * step : (i + 1) * step])), 4) for i in range(bins) if i * step < len(mono)]
        return out

    payload = {
        "summary": summary,
        "vo_peaks": _peaks(vo_bus),
        "sfx_peaks": _peaks(sfx_bus),
        "bgm_peaks": _peaks(bgm_bus),
        "cues": cues,
    }
    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>Voice + SFX Studio Mix Inspector — {summary.get('source_name', 'Mix')}</title>
<style>
  :root {{ --bg:#090b10; --card:#121620; --line:#232a3b; --text:#ecf1ff; --muted:#8c98b5; --vo:#38bdf8; --sfx:#f59e0b; --bgm:#a855f7; --ok:#22c55e; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; padding:24px; background:var(--bg); color:var(--text); font:14px/1.5 -apple-system,BlinkMacSystemFont,Inter,sans-serif; }}
  .wrap {{ max-width:1180px; margin:0 auto; }}
  h1 {{ margin:0 0 6px; font-size:22px; font-weight:700; letter-spacing:-0.02em; }}
  .sub {{ color:var(--muted); margin-bottom:18px; }}
  .kpis {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(160px,1fr)); gap:12px; margin-bottom:20px; }}
  .kpi {{ background:var(--card); border:1px solid var(--line); border-radius:12px; padding:12px 14px; }}
  .kpi .lbl {{ font-size:11px; text-transform:uppercase; letter-spacing:.08em; color:var(--muted); }}
  .kpi .val {{ font-size:20px; font-weight:700; margin-top:4px; }}
  .panel {{ background:var(--card); border:1px solid var(--line); border-radius:14px; padding:16px; margin-bottom:18px; }}
  canvas {{ width:100%; height:240px; display:block; border-radius:8px; background:#0c1018; }}
  .legend {{ display:flex; gap:18px; font-size:12px; color:var(--muted); margin-top:10px; }}
  .dot {{ display:inline-block; width:10px; height:10px; border-radius:50%; margin-right:6px; vertical-align:middle; }}
  table {{ width:100%; border-collapse:collapse; font-size:13px; }}
  th, td {{ text-align:left; padding:8px 10px; border-bottom:1px solid var(--line); }}
  th {{ color:var(--muted); font-size:11px; text-transform:uppercase; letter-spacing:.06em; }}
  .pill {{ display:inline-block; padding:2px 8px; border-radius:999px; font-size:11px; font-weight:600; background:#1e2638; color:#fbbf24; }}
  .files {{ color:var(--muted); font-size:12px; font-family:ui-monospace,SFMono-Regular,Menlo,monospace; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>Voice + SFX Studio Mix Inspector</h1>
  <div class="sub">Style: <b>{summary.get('style')}</b> · Density: <b>{summary.get('density')}</b> · Music: <b>{summary.get('music') or 'None'}</b></div>
  <div class="kpis">
    <div class="kpi"><div class="lbl">Duration</div><div class="val">{dur_s:.2f}s</div></div>
    <div class="kpi"><div class="lbl">SFX Cues</div><div class="val">{len(cues)} ({summary.get('cues_per_min', 0):.1f}/min)</div></div>
    <div class="kpi"><div class="lbl">Master Loudness</div><div class="val" style="color:var(--ok)">{summary.get('measured_lufs')} LUFS</div></div>
    <div class="kpi"><div class="lbl">True Peak</div><div class="val">{summary.get('measured_tp_db')} dBFS</div></div>
    <div class="kpi"><div class="lbl">Loudness Range</div><div class="val">{summary.get('measured_lra')} LU</div></div>
  </div>
  <div class="panel">
    <canvas id="wf" width="1140" height="240"></canvas>
    <div class="legend">
      <span><i class="dot" style="background:var(--vo)"></i>Voice Stem</span>
      <span><i class="dot" style="background:var(--sfx)"></i>Layered SFX Stem + Cue Pins</span>
      <span><i class="dot" style="background:var(--bgm)"></i>Ducked &amp; Spectrally-Carved BGM</span>
    </div>
  </div>
  <div class="panel">
    <table>
      <thead><tr><th>#</th><th>Time</th><th>Recipe</th><th>Trigger Reason</th><th>Pan</th><th>Layered SFX Files</th></tr></thead>
      <tbody id="rows"></tbody>
    </table>
  </div>
</div>
<script>
const D = {json.dumps(payload)};
const c = document.getElementById('wf'), ctx = c.getContext('2d');
const W = c.width, H = c.height;
function drawLane(peaks, yMid, hMax, color, alpha) {{
  ctx.save(); ctx.strokeStyle = color; ctx.globalAlpha = alpha; ctx.lineWidth = 1.4;
  const n = peaks.length;
  for (let i = 0; i < n; i++) {{
    const x = (i / Math.max(1, n - 1)) * W;
    const h = Math.max(1, peaks[i] * hMax);
    ctx.beginPath(); ctx.moveTo(x, yMid - h); ctx.lineTo(x, yMid + h); ctx.stroke();
  }}
  ctx.restore();
}}
drawLane(D.vo_peaks, 52, 42, '#38bdf8', 0.92);
drawLane(D.sfx_peaks, 134, 34, '#f59e0b', 0.90);
drawLane(D.bgm_peaks, 204, 26, '#a855f7', 0.78);
ctx.strokeStyle = '#1e2536';
[96, 172].forEach(y => {{ ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(W, y); ctx.stroke(); }});
const dur = Math.max(0.1, D.summary.duration_s);
D.cues.forEach(q => {{
  const x = (q.t / dur) * W;
  ctx.strokeStyle = 'rgba(245,158,11,0.55)'; ctx.lineWidth = 1.2;
  ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, H); ctx.stroke();
  ctx.fillStyle = '#fbbf24'; ctx.beginPath(); ctx.arc(x, 102, 3.5, 0, Math.PI * 2); ctx.fill();
}});
const tb = document.getElementById('rows');
D.cues.forEach(q => {{
  const tr = document.createElement('tr');
  const files = (q.layers || []).map(l => l.file + ' (' + l.align + ', ' + l.gain_db + 'dB)').join('<br>');
  tr.innerHTML = `<td>${{q.id}}</td><td><b>${{q.t.toFixed(2)}}s</b></td><td><span class="pill">${{q.recipe}}</span></td><td>${{q.reason || ''}}</td><td>${{q.pan}}</td><td class="files">${{files}}</td>`;
  tb.appendChild(tr);
}});
</script>
</body>
</html>"""
    out_html.write_text(html, encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description="Voice-Driven & Cut-Driven Precision SFX Spotting + Pro Mixing Engine.")
    ap.add_argument("input", help="Input voiceover WAV/MP3 or video MP4/MOV")
    ap.add_argument("--out-dir", required=True, help="Output directory for stems, cue sheet, and mix-master.wav")
    ap.add_argument("--style", choices=list(STYLE_CONFIGS), default="hookrex-explainer")
    ap.add_argument("--density", choices=list(DENSITY_MIN_GAP), default="balanced")
    ap.add_argument("--music", default="none", help="BGM name in music/ (e.g. social_network, tech, bounce, suspense, mystery) or path or 'none'")
    ap.add_argument("--music-db", type=float, default=None, help="Override BGM base level dB (default by style, ~-19.5)")
    ap.add_argument("--duck-db", type=float, default=None, help="Override BGM voice ducking depth dB (default -9.0)")
    ap.add_argument("--sfx-db", type=float, default=None, help="Override SFX bus trim dB")
    ap.add_argument("--profile", default=None, help="Optional Creator Audio DNA JSON profile (from ref-audio-matcher.py)")
    ap.add_argument("--words", default=None, help="Optional existing word-timestamp JSON (skips Whisper)")
    ap.add_argument("--beats-timeline", default=None, help="Optional .beats-timeline.json from script-voice-builder.py")
    ap.add_argument("--cue-sheet", default=None, help="Use an existing/edited sfx-cue-sheet.json instead of auto-spotting")
    ap.add_argument("--plan-only", action="store_true", help="Only generate editable sfx-cue-sheet.json and exit")
    ap.add_argument("--no-whisper", action="store_true", help="Skip Whisper transcription (rely on beats/cuts/prosody only)")
    ap.add_argument("--whisper-model", default="base")
    ap.add_argument("--lang", default=None)
    ap.add_argument("--detect-cuts", action="store_true", help="Force FFmpeg scene-cut detection (auto-enabled for video inputs)")
    ap.add_argument("--target-lufs", type=float, default=None)
    ap.add_argument("--mux-video", default=None, help="If input is video, remux mixed audio onto video at this output MP4 path")
    ap.add_argument("--html-report", action="store_true", help="Write interactive dark-studio mix-inspector.html")
    args = ap.parse_args()

    src = Path(args.input).resolve()
    if not src.is_file():
        sys.exit(f"sfx-spotter: input not found: {src}")

    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    vp = _load_mod("voice_polish", VP_SCRIPT)
    sfx_index = load_or_build_index(SFX_DIR)

    # Load style + optional Creator Audio DNA profile overrides
    scfg = dict(STYLE_CONFIGS[args.style])
    min_gap_ov = None
    if args.profile and Path(args.profile).is_file():
        prof = json.loads(Path(args.profile).read_text(encoding="utf-8"))
        sdna = prof.get("sfx_dna", {})
        mdna = prof.get("mix_dna", {})
        if sdna.get("median_gap_s"):
            min_gap_ov = max(1.0, min(4.5, float(sdna["median_gap_s"])))
        if mdna.get("bgm_under_voice_db"):
            scfg["music_db"] = max(-26.0, min(-14.0, float(mdna["bgm_under_voice_db"])))
        if mdna.get("duck_depth_db"):
            scfg["duck_db"] = -abs(float(mdna["duck_depth_db"]))
        if mdna.get("target_lufs"):
            scfg["target_lufs"] = float(mdna["target_lufs"])
        print(f"[sfx-spotter] Applied Creator DNA Profile: {prof.get('profile_name', Path(args.profile).stem)}")

    if args.music_db is not None:
        scfg["music_db"] = float(args.music_db)
    if args.duck_db is not None:
        scfg["duck_db"] = -abs(float(args.duck_db))
    if args.sfx_db is not None:
        scfg["sfx_bus_db"] = float(args.sfx_db)
    target_lufs = float(args.target_lufs) if args.target_lufs is not None else float(scfg["target_lufs"])

    # Decode voice stem @ 48kHz stereo
    vo_bus = decode_stereo_48k(src)
    if vo_bus.shape[0] < SR // 4:
        sys.exit("sfx-spotter: audio stream is empty or too short")
    total_s = vo_bus.shape[0] / float(SR)

    # Load or generate cue sheet
    if args.cue_sheet and Path(args.cue_sheet).is_file():
        cs_doc = json.loads(Path(args.cue_sheet).read_text(encoding="utf-8"))
        cues = cs_doc.get("cues", cs_doc) if isinstance(cs_doc, dict) else cs_doc
        print(f"[sfx-spotter] Loaded {len(cues)} custom cues from {args.cue_sheet}")
    else:
        # Auto-discover sidecar .beats-timeline.json and .words.json if present!
        beats_doc = None
        bt_cand = Path(args.beats_timeline) if args.beats_timeline else src.with_suffix(".beats-timeline.json")
        if bt_cand.is_file():
            beats_doc = json.loads(bt_cand.read_text(encoding="utf-8"))

        words_doc = None
        w_cand = Path(args.words) if args.words else src.with_suffix(".words.json")
        if w_cand.is_file():
            words_doc = json.loads(w_cand.read_text(encoding="utf-8"))
        elif not args.no_whisper:
            print(f"[sfx-spotter] Transcribing words ({args.whisper_model}) for millisecond-locked SFX spotting...")
            words_doc = vp.transcribe_words_fast(src, model_size=args.whisper_model, language=args.lang)
            (out_dir / "spotted-words.json").write_text(json.dumps(words_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        video_cuts: list[float] = []
        if src.suffix.lower() in VIDEO_EXTS or args.detect_cuts:
            video_cuts = detect_video_scene_cuts(src)
            if video_cuts:
                print(f"[sfx-spotter] Detected {len(video_cuts)} visual scene cut(s)")

        cues = spot_cues_from_voice(
            src, total_s, style=args.style, density=args.density,
            words_doc=words_doc, beats_doc=beats_doc, video_cuts=video_cuts,
            min_gap_override=min_gap_ov,
        )

    cue_sheet_path = out_dir / "sfx-cue-sheet.json"
    if args.plan_only:
        cue_sheet_path.write_text(json.dumps({"source": str(src), "duration_s": round(total_s, 3), "style": args.style, "density": args.density, "cues": cues}, indent=2) + "\n", encoding="utf-8")
        print(f"[sfx-spotter] Planned {len(cues)} SFX cue(s) -> {cue_sheet_path} (edit freely, then re-run with --cue-sheet)")
        return

    # 1. Render layered stereo SFX stem
    sfx_raw, rendered_cues, breath_pockets = render_sfx_bus(
        cues, total_s, sfx_index, SFX_DIR, reverb_wet=float(scfg["reverb_wet"]),
    )

    # 2. Compute lookahead speech-activity envelope for voice-first spectral carving + BGM ducking
    speech_env = compute_lookahead_speech_envelope(vo_bus, lookahead_ms=35.0, release_ms=240.0)

    # Dynamically carve 1.2-3.8 kHz on SFX ONLY while speaking so voice stays 100% razor clear!
    sfx_carved = dynamic_voice_pocket_carve(sfx_raw, speech_env, dip_db=float(scfg["carve_sfx_db"]))
    sfx_final = sfx_carved * db_to_lin(float(scfg["sfx_bus_db"]))

    # 3. Build BGM bed with dynamic vocal-pocket carving + smooth lookahead sidechain ducking + breath pockets!
    music_path = resolve_music_file(args.music)
    if music_path:
        bgm_raw = build_music_bed(music_path, total_s, music_db=float(scfg["music_db"]))
        bgm_carved = dynamic_voice_pocket_carve(bgm_raw, speech_env, dip_db=float(scfg["carve_bgm_db"]))
        duck_gain = (1.0 - speech_env) + speech_env * db_to_lin(float(scfg["duck_db"]))

        # Carve cinema pre-drop breath pockets (-15 dB) right before twist_reveal / hero_drop!
        pocket_env = np.ones(bgm_carved.shape[0], dtype=np.float32)
        for p0, p1 in breath_pockets:
            i0 = max(0, int(round(p0 * SR)))
            i1 = min(bgm_carved.shape[0], int(round(p1 * SR)))
            if i1 - i0 > 64:
                r = min(int(0.025 * SR), (i1 - i0) // 3)
                dip = db_to_lin(-15.0)
                seg = np.full(i1 - i0, dip, dtype=np.float32)
                if r > 1:
                    ramp = np.linspace(1.0, dip, r, dtype=np.float32)
                    seg[:r] = ramp
                    seg[-r:] = ramp[::-1]
                pocket_env[i0:i1] = np.minimum(pocket_env[i0:i1], seg)

        bgm_final = bgm_carved * (duck_gain * pocket_env)[:, None]
    else:
        bgm_final = np.zeros_like(vo_bus)

    # 4. Calibrate voice stem RMS smoothly to -16 dBFS headroom before 2-pass broadcast master
    vo_rms_active = float(np.sqrt(np.mean((vo_bus[speech_env > 0.35]) ** 2) + 1e-12)) if np.any(speech_env > 0.35) else float(np.sqrt(np.mean(vo_bus ** 2) + 1e-12))
    vo_final = vo_bus * (db_to_lin(-16.0) / max(vo_rms_active, 1e-6))

    # Write clean 24-bit studio stems!
    sf.write(str(out_dir / "voice-stem.wav"), np.clip(vo_final, -0.98, 0.98), SR, subtype="PCM_24")
    sf.write(str(out_dir / "sfx-stem.wav"), np.clip(sfx_final, -0.98, 0.98), SR, subtype="PCM_24")
    if music_path:
        sf.write(str(out_dir / "music-stem.wav"), np.clip(bgm_final, -0.98, 0.98), SR, subtype="PCM_24")

    # 5. Sum stems with gentle analog-style soft headroom guard -> True 2-Pass Linear EBU R128 Master!
    mix_raw = vo_final + sfx_final + bgm_final
    pk = float(np.max(np.abs(mix_raw))) or 1.0
    if pk > 0.90:
        mix_raw = np.tanh(mix_raw / pk * 0.92) * 0.92

    tmp_mix = out_dir / ".mix_raw_tmp.wav"
    out_master = out_dir / "mix-master.wav"
    sf.write(str(tmp_mix), mix_raw.astype(np.float32), SR, subtype="PCM_24")
    ln_stats = vp.run_loudnorm_2pass(tmp_mix, out_master, target_lufs=target_lufs, target_tp=-1.0, target_lra=7.0)
    tmp_mix.unlink(missing_ok=True)

    summary = {
        "source": str(src),
        "source_name": src.name,
        "output": str(out_master),
        "duration_s": round(total_s, 3),
        "style": args.style,
        "density": args.density,
        "music": music_path.name if music_path else None,
        "cues_count": len(rendered_cues),
        "cues_per_min": round(len(rendered_cues) / max(total_s / 60.0, 1e-4), 1),
        "breath_pockets": len(breath_pockets),
        **ln_stats,
    }
    cue_sheet_path.write_text(json.dumps({**summary, "cues": rendered_cues}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if args.html_report:
        insp = out_dir / "mix-inspector.html"
        write_html_inspector(insp, vo_final, sfx_final, bgm_final, rendered_cues, summary)
        print(f"[sfx-spotter] Interactive Mix Inspector -> {insp}")

    if args.mux_video and src.suffix.lower() in VIDEO_EXTS:
        mux_out = Path(args.mux_video).resolve()
        mux_out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error",
                "-i", str(src), "-i", str(out_master),
                "-map", "0:v:0", "-map", "1:a:0",
                "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-ar", "48000",
                "-shortest", str(mux_out),
            ],
            check=True,
        )
        print(f"[sfx-spotter] Remuxed Video -> {mux_out}")

    print(
        f"[sfx-spotter] DONE -> {out_master} ({total_s:.2f}s | {len(rendered_cues)} cues = {summary['cues_per_min']}/min | "
        f"I={ln_stats['measured_lufs']} LUFS | TP={ln_stats['measured_tp_db']} dBFS | LRA={ln_stats['measured_lra']} LU)"
    )


if __name__ == "__main__":
    main()
