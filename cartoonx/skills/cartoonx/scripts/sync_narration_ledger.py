#!/usr/bin/env python3
"""
DeepDoc — Word-Level Sync & Multi-Duration Beat Slicer.

Splits any raw documentary script (or Whisper/Cartesia word-timestamp JSON) into
exact 3s, 4s, 10s, or 15s visual beats with:
  - 100% verbatim sequential narration preservation (zero dropped words)
  - Clause-boundary snapping for natural breath cuts
  - Anti-fatigue Hybrid Video Model + Smooth V-Zoom Image interleaving
  - Max 2 consecutive character portraits & max 3 consecutive image beats
  - Automatic 3.0-3.75s internal sub-beats for 10s and 15s modes
  - Lip-sync tagging for on-screen dialogue vs. off-screen VO
  - Zero-padded DeepX Google Flow prompt tags (#001_scene_001)
"""

from __future__ import annotations

import argparse
import gc
import json
import math
import re
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

MODE_SPECS: Dict[str, Dict[str, Any]] = {
    "3s": {"sec": 3.0, "sub_beats": 1, "video_model": "Omni Flash 1.2", "flow_duration": "3s"},
    "4s": {"sec": 4.0, "sub_beats": 1, "video_model": "Omni Flash 1.2", "flow_duration": "4s"},
    "10s": {"sec": 10.0, "sub_beats": 3, "video_model": "Omni Flash 1.2", "flow_duration": "10s"},
    "15s": {"sec": 15.0, "sub_beats": 4, "video_model": "Omni Flash 1.2", "flow_duration": "15s"},
}

WPM_BY_LANG: Dict[str, float] = {
    "hindi": 195.0,
    "hinglish": 195.0,
    "nepali": 185.0,
    "english": 160.0,
}

MASTER_STYLE_ANCHOR = (
    "Pixar-style theatrical 3D animated feature cinema, tactile subsurface skin and matte fabric shaders "
    "with painterly tonal depth, realistic human proportions and authentic regional facial anatomy, "
    "rich 3-layer foreground midground background composition, subtle 2.5D depth and perspective, "
    "dramatic directional cinematic lighting and shadows, atmospheric documentary color grade — "
    "NO baked-in text, NO watermarks, NEVER flat 2D illustration, NEVER cheap glossy plastic toy sheen, "
    "NOT photorealistic live-action, NOT split panels"
)

SHOT_CYCLE = [
    "aerial_establishing",
    "medium_action",
    "object_insert",
    "ots_interaction",
    "illustrated_map",
    "facial_closeup",
    "wide_environment",
    "top_down_desk",
    "layered_crowd",
    "portrait_office",
]

PORTRAIT_SHOTS = {"facial_closeup", "portrait_office"}

VZOOM_PROFILES = [
    "vzoom_in_smooth",
    "parallax_pan_lr",
    "vzoom_out_reveal",
    "tilt_down_desk",
    "parallax_pan_rl",
    "tilt_up_monument",
    "micro_breathe_hold",
]

DATE_LOC_REGEX = re.compile(
    r"\b(?:\d{1,2}\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|"
    r"Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{4}|"
    r"(?:18|19|20)\d{2})\b",
    re.IGNORECASE,
)

ACT_NAMES = [
    (0.00, 0.08, 0, "Act 0: Cold Open & Intro Sting"),
    (0.08, 0.20, 1, "Act 1: Ordinary Origin"),
    (0.20, 0.40, 2, "Act 2: Mechanism & Rise"),
    (0.40, 0.58, 3, "Act 3: Catalyst & Micro-Dialogues"),
    (0.58, 0.78, 4, "Act 4: Twist & Countdown"),
    (0.78, 0.92, 5, "Act 5: Climax"),
    (0.92, 1.01, 6, "Act 6: Circular Aftermath"),
]


def normalize_tokens(text: str) -> List[str]:
    """Tokenize script preserving exact original word sequence without dropping words."""
    return [tok for tok in re.split(r"\s+", text.strip()) if tok]


def detect_act(progress: float) -> Tuple[int, str]:
    for low, high, act_num, act_label in ACT_NAMES:
        if low <= progress < high:
            return act_num, act_label
    return 6, "Act 6: Circular Aftermath"


def is_dialogue_slice(text: str) -> bool:
    stripped = text.strip()
    if "[DIALOGUE" in stripped.upper():
        return True
    if '"' in stripped or "“" in stripped or "”" in stripped:
        return True
    return False


def choose_shot_type(text: str, beat_idx: int, prev_portrait_streak: int) -> str:
    lower = text.lower()
    candidate = SHOT_CYCLE[beat_idx % len(SHOT_CYCLE)]

    if beat_idx == 0:
        candidate = "aerial_establishing"
    elif any(k in lower for k in ("map", "border", "glacier", "route", "city", "mumbai", "silicon", "delhi", "street")):
        candidate = "illustrated_map" if beat_idx % 2 == 1 else "aerial_establishing"
    elif any(k in lower for k in ("cheque", "receipt", "ledger", "document", "file", "report", "phone", "screen", "bank", "crore", "billion", "dollar")):
        candidate = "object_insert" if beat_idx % 2 == 0 else "top_down_desk"
    elif any(k in lower for k in ("crowd", "market", "floor", "protest", "panic", "traders", "army", "soldiers")):
        candidate = "layered_crowd"
    elif any(k in lower for k in ("office", "desk", "meeting", "director", "governor", "ceo", "broker")):
        candidate = "portrait_office"
    elif is_dialogue_slice(text):
        candidate = "ots_interaction"

    # Hard Anti-Fatigue Guard: never allow >2 consecutive character portraits
    if candidate in PORTRAIT_SHOTS and prev_portrait_streak >= 2:
        candidate = "object_insert" if beat_idx % 2 == 0 else "wide_environment"
    return candidate


def choose_motion_profile(
    media_role: str,
    shot_type: str,
    mode: str,
    prev_motion: Optional[str],
    beat_idx: int,
) -> str:
    if media_role == "hero_video":
        return "natural_video_micro_push" if beat_idx % 3 == 0 else "natural_video_native"

    if mode in ("10s", "15s"):
        candidate = "subbeat_punch_zoom" if prev_motion != "subbeat_punch_zoom" else "parallax_pan_lr"
    elif shot_type in ("object_insert", "top_down_desk"):
        candidate = "tilt_down_desk"
    elif shot_type in ("aerial_establishing", "wide_environment", "layered_crowd"):
        candidate = "parallax_pan_lr" if beat_idx % 2 == 0 else "parallax_pan_rl"
    elif shot_type in ("facial_closeup", "portrait_office"):
        candidate = "vzoom_in_smooth" if beat_idx % 2 == 0 else "vzoom_out_reveal"
    else:
        candidate = VZOOM_PROFILES[beat_idx % len(VZOOM_PROFILES)]

    if candidate == prev_motion:
        idx = VZOOM_PROFILES.index(candidate) if candidate in VZOOM_PROFILES else 0
        candidate = VZOOM_PROFILES[(idx + 1) % len(VZOOM_PROFILES)]
    return candidate


def slice_words_clause_aware(
    words: List[str],
    target_words: int,
) -> List[List[str]]:
    """Slice word list sequentially with zero word loss, preferring punctuation boundaries."""
    chunks: List[List[str]] = []
    n = len(words)
    i = 0
    min_w = max(2, int(round(target_words * 0.78)))
    max_w = max(min_w + 1, int(round(target_words * 1.22)))

    while i < n:
        remaining = n - i
        if remaining <= max_w:
            chunks.append(words[i:])
            break

        best_end = min(n, i + target_words)
        # Search forward/backward near target_words for clause boundary
        punct_candidates: List[Tuple[int, int]] = []
        for end in range(i + min_w, min(n, i + max_w) + 1):
            w = words[end - 1]
            if w.endswith((".", "!", "?", "।", ";", "—")):
                punct_candidates.append((0, abs(end - (i + target_words)), end))
            elif w.endswith((",", ":")):
                punct_candidates.append((1, abs(end - (i + target_words)), end))

        if punct_candidates:
            punct_candidates.sort(key=lambda t: (t[0], t[1]))
            best_end = punct_candidates[0][2]

        chunks.append(words[i:best_end])
        i = best_end

        if len(chunks) % 10 == 0:
            time.sleep(0.001)  # Anti-Offline Server Shield GIL yield

    return chunks


def build_sub_beats(duration_sec: float, sub_count: int, shot_type: str) -> List[Dict[str, Any]]:
    if sub_count <= 1:
        return [
            {
                "sub_index": 1,
                "offset_start_sec": 0.0,
                "offset_end_sec": round(duration_sec, 3),
                "direction": f"Single clean cinematic move on {shot_type}",
            }
        ]
    labels = [
        "Establish subject & 3-layer foreground/midground depth",
        "Smooth V-Zoom / camera push-in toward primary focal cue",
        "Reaction shift / secondary evidence pan (3.5s visual reset)",
        "Tension hold & smooth audio J-cut lead into next beat",
    ]
    step = duration_sec / sub_count
    subs: List[Dict[str, Any]] = []
    for k in range(sub_count):
        subs.append(
            {
                "sub_index": k + 1,
                "offset_start_sec": round(k * step, 3),
                "offset_end_sec": round((k + 1) * step, 3),
                "direction": labels[k % len(labels)],
            }
        )
    return subs


def detect_overlay(text: str, beat_idx: int, act_num: int, total_beats: int) -> Dict[str, str]:
    """Enforce DeepDoc Clean White Typography: intro_center (Act 0), bottom_left (date jump), else none."""
    date_match = DATE_LOC_REGEX.search(text)
    if beat_idx == 0 and act_num == 0:
        label = date_match.group(0).upper() if date_match else "INTRO"
        return {"placement": "intro_center", "text": label}
    if date_match and beat_idx > 0 and beat_idx < total_beats - 1:
        # Only trigger bottom_left on distinct chronological anchors after intro
        return {"placement": "bottom_left", "text": date_match.group(0).upper()}
    return {"placement": "none", "text": ""}


def build_ledger(
    script_text: str,
    mode: str,
    language: str,
    video_ratio: float,
    aspect_ratio: str,
    vo_words: Optional[List[Dict[str, Any]]] = None,
    character_ids: Optional[List[str]] = None,
    location_ids: Optional[List[str]] = None,
) -> Dict[str, Any]:
    if mode not in MODE_SPECS:
        raise ValueError(f"Unsupported mode '{mode}'. Choose from: {list(MODE_SPECS.keys())}")
    if language not in WPM_BY_LANG:
        raise ValueError(f"Unsupported language '{language}'. Choose from: {list(WPM_BY_LANG.keys())}")

    spec = MODE_SPECS[mode]
    clip_sec = float(spec["sec"])
    wpm = WPM_BY_LANG[language]
    target_words = max(4, int(round((wpm / 60.0) * clip_sec)))

    cleaned_script = re.sub(r"^\s*Audio Style Direction:.*$", "", script_text, flags=re.IGNORECASE | re.MULTILINE)
    cleaned_script = re.sub(r"\[[^\]]+\]", " ", cleaned_script)
    raw_words = normalize_tokens(cleaned_script)
    if not raw_words:
        raise ValueError("Input script is empty.")

    chars = character_ids or ["CHAR_01", "CHAR_02"]
    locs = location_ids or ["LOC_01", "LOC_02", "LOC_03"]

    word_slices = slice_words_clause_aware(raw_words, target_words)
    total_beats = len(word_slices)

    # Precompute strictly contiguous pause-absorbing windows when vo_words is supplied
    contiguous_windows: List[Tuple[float, float, float]] = []
    if vo_words and len(vo_words) > 0:
        cur_w = 0
        sp_bounds: List[Tuple[float, float]] = []
        vo_n = len(vo_words)
        for ws in word_slices:
            i0 = min(cur_w, vo_n - 1)
            i1 = min(vo_n - 1, cur_w + max(1, len(ws)) - 1)
            sp_st = float(vo_words[i0].get("start", 0.0))
            sp_en = max(sp_st + 0.05, float(vo_words[i1].get("end", sp_st + 0.25)))
            sp_bounds.append((sp_st, sp_en))
            cur_w += len(ws)
        prev_cut = 0.0
        for wi, (sp_st, sp_en) in enumerate(sp_bounds):
            if wi == len(sp_bounds) - 1:
                end_t = round(max(prev_cut + 0.35, sp_en), 3)
            else:
                nxt_st = sp_bounds[wi + 1][0]
                gap = nxt_st - sp_en
                if gap >= 0.02:
                    cut_t = nxt_st - min(0.08, gap * 0.35)
                else:
                    cut_t = (sp_en + nxt_st) * 0.5
                end_t = round(max(prev_cut + 0.35, cut_t), 3)
            contiguous_windows.append((round(prev_cut, 3), end_t, round(end_t - prev_cut, 3)))
            prev_cut = end_t

    beats: List[Dict[str, Any]] = []
    cursor_sec = 0.0
    word_cursor = 0
    portrait_streak = 0
    image_streak = 0
    prev_motion: Optional[str] = None
    video_count = 0

    for idx, w_slice in enumerate(word_slices):
        beat_num = idx + 1
        tag = f"#{beat_num:03d}_scene_{beat_num:03d}"
        narration = " ".join(w_slice)
        progress = idx / max(1, total_beats)
        act_num, act_label = detect_act(progress)
        dialogue = is_dialogue_slice(narration)
        shot_type = choose_shot_type(narration, idx, portrait_streak)

        if shot_type in PORTRAIT_SHOTS:
            portrait_streak += 1
        else:
            portrait_streak = 0

        # Exact contiguous pause-absorbing alignment from vo_words if supplied, else WPM-calibrated duration
        if contiguous_windows and idx < len(contiguous_windows):
            start_sec, end_sec, duration_sec = contiguous_windows[idx]
        else:
            start_sec = round(cursor_sec, 3)
            # Keep clip duration tightly anchored to selected mode (+/-15% natural word variance)
            ratio = len(w_slice) / max(1, target_words)
            clamped_ratio = max(0.85, min(1.15, ratio))
            duration_sec = round(clip_sec * clamped_ratio, 3)
            end_sec = round(start_sec + duration_sec, 3)

        # Hybrid Video Model vs Smooth V-Zoom Image allocation
        wants_video = (
            dialogue
            or act_num == 0
            or (act_num == 5 and idx % 3 != 2)
            or shot_type in ("aerial_establishing", "medium_action", "layered_crowd", "ots_interaction")
            or image_streak >= 3
            or (video_count / max(1, beat_num)) < video_ratio
        )
        # Keep analytical inserts/maps/portraits nicely interleaved with Smooth V-Zoom images
        if (
            not dialogue
            and act_num not in (0,)
            and shot_type in ("object_insert", "top_down_desk", "illustrated_map", "portrait_office")
            and image_streak < 3
            and (video_count / max(1, beat_num)) >= (video_ratio - 0.12)
        ):
            wants_video = False

        media_role = "hero_video" if wants_video else "vzoom_image"
        if media_role == "hero_video":
            video_count += 1
            image_streak = 0
            deepx_model = spec["video_model"]
            media_ext = "mp4"
        else:
            image_streak += 1
            deepx_model = "Nano Banana 3"
            media_ext = "png"

        motion_profile = choose_motion_profile(media_role, shot_type, mode, prev_motion, idx)
        prev_motion = motion_profile

        loc_id = locs[act_num % len(locs)]
        ref_chars = [chars[0]] if shot_type not in ("illustrated_map", "object_insert", "aerial_establishing") else []
        if dialogue and len(chars) > 1 and idx % 2 == 1:
            ref_chars = [chars[1]]

        lip_sync_clause = (
            "natural synchronized lip-sync speaking dialogue"
            if dialogue
            else "natural blinking, subtle breathing and purposeful physical action, mouth closed, NO lip movement"
        )
        overlay = detect_overlay(narration, idx, act_num, total_beats)
        sub_beats = build_sub_beats(duration_sec, int(spec["sub_beats"]), shot_type)

        deepx_prompt = (
            f"{tag} [{media_role.upper()}|{mode}|{shot_type}|{loc_id}] "
            f"Scene illustrating: '{narration[:140]}'. "
            f"Shot: {shot_type.replace('_', ' ')}. Motion: {motion_profile.replace('_', ' ')}. "
            f"Character direction: {lip_sync_clause}. "
            f"Style: {MASTER_STYLE_ANCHOR}"
        )

        beats.append(
            {
                "beat_index": beat_num,
                "prompt_tag": tag,
                "expected_filename": f"{beat_num:03d}_scene_{beat_num:03d}.{media_ext}",
                "act_number": act_num,
                "act_label": act_label,
                "start_sec": start_sec,
                "end_sec": end_sec,
                "duration_sec": duration_sec,
                "word_count": len(w_slice),
                "narration": narration,
                "media_role": media_role,
                "deepx_media_type": "video" if media_role == "hero_video" else "image",
                "deepx_model": deepx_model,
                "deepx_duration_flag": spec["flow_duration"] if media_role == "hero_video" else None,
                "shot_type": shot_type,
                "motion_profile": motion_profile,
                "lip_sync": dialogue,
                "character_refs": ref_chars,
                "no_references": len(ref_chars) == 0,
                "location_id": loc_id,
                "overlay": overlay,
                "sub_beats": sub_beats,
                "deepx_prompt": deepx_prompt,
            }
        )

        cursor_sec = end_sec
        word_cursor += len(w_slice)
        if beat_num % 10 == 0:
            time.sleep(0.001)

    gc.collect()

    # Exact Zero-Narration-Loss self-audit
    reconstructed = normalize_tokens(" ".join(b["narration"] for b in beats))
    zero_loss = reconstructed == raw_words

    agent_parts = math.ceil(total_beats / 24)
    return {
        "schema": "cartoonx-beat-ledger/v1",
        "mode": mode,
        "language": language,
        "wpm_calibrated": wpm,
        "aspect_ratio": aspect_ratio,
        "total_words": len(raw_words),
        "total_beats": total_beats,
        "estimated_runtime_sec": round(cursor_sec, 3),
        "estimated_runtime_min": round(cursor_sec / 60.0, 2),
        "video_beats": video_count,
        "vzoom_image_beats": total_beats - video_count,
        "actual_video_ratio": round(video_count / max(1, total_beats), 3),
        "deepx_agent_parts_needed": agent_parts,
        "zero_narration_loss_verified": zero_loss,
        "original_script_tokens": raw_words,
        "beats": beats,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="DeepDoc word-level narration ledger & multi-duration slicer")
    parser.add_argument("--script", required=True, help="Path to raw script .txt or .md file")
    parser.add_argument("--mode", default="4s", choices=list(MODE_SPECS.keys()), help="Clip duration mode")
    parser.add_argument("--language", default="hindi", choices=list(WPM_BY_LANG.keys()), help="Script language")
    parser.add_argument("--aspect", default="16:9", choices=["16:9", "9:16"], help="Video aspect ratio")
    parser.add_argument("--video-ratio", type=float, default=0.55, help="Target ratio of Video Model vs Smooth V-Zoom Image (0.35-0.75)")
    parser.add_argument("--vo-words", default=None, help="Optional JSON file of word-level timestamps [{word,start,end}]")
    parser.add_argument("--output", required=True, help="Output beat_ledger.json path")
    args = parser.parse_args()

    script_path = Path(args.script)
    if not script_path.exists():
        print(f"ERROR: Script file not found: {script_path}", file=sys.stderr)
        return 1

    script_text = script_path.read_text(encoding="utf-8")
    vo_words = None
    if args.vo_words:
        vo_words = json.loads(Path(args.vo_words).read_text(encoding="utf-8"))

    ledger = build_ledger(
        script_text=script_text,
        mode=args.mode,
        language=args.language,
        video_ratio=max(0.35, min(0.75, args.video_ratio)),
        aspect_ratio=args.aspect,
        vo_words=vo_words,
    )

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(ledger, indent=2, ensure_ascii=False), encoding="utf-8")

    print(
        f"[sync_narration_ledger] OK: mode={ledger['mode']} beats={ledger['total_beats']} "
        f"words={ledger['total_words']} runtime={ledger['estimated_runtime_sec']}s "
        f"video={ledger['video_beats']} vzoom_img={ledger['vzoom_image_beats']} "
        f"zero_loss={ledger['zero_narration_loss_verified']}"
    )
    return 0 if ledger["zero_narration_loss_verified"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
