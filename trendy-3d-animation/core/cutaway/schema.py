"""Universal film.json schema validator & calm-pacing enforcer for Cutaway 3D Studio."""

from __future__ import annotations
import json
from typing import Any, Dict, List, Tuple


PACING_DEFAULTS = {
    "calm_cinematic": {
        "min_camera_move_frames": 45,   # >= 1.5s silky smootherstep glides
        "min_drop_frames": 12,          # >= 0.4s smoothstep build drops
        "loop_back_frames": 54,         # >= 1.8s seamless glide back to frame 0
        "allow_camera_shake": False,
    },
    "standard_viral": {
        "min_camera_move_frames": 34,
        "min_drop_frames": 9,
        "loop_back_frames": 45,
        "allow_camera_shake": False,
    },
    "energetic": {
        "min_camera_move_frames": 26,
        "min_drop_frames": 7,
        "loop_back_frames": 36,
        "allow_camera_shake": True,
    },
}


def load_blueprint(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def validate_blueprint(bp: Dict[str, Any]) -> Tuple[bool, List[str], List[str]]:
    """Validate film.json and enforce calm, smooth, seamless one-take rules.
    Returns (is_valid, errors, warnings).
    """
    errors: List[str] = []
    warnings: List[str] = []

    meta = bp.get("meta", {})
    fps = int(meta.get("fps", 30))
    total_frames = int(meta.get("total_frames", 0))
    if fps not in (24, 30, 60):
        warnings.append(f"Non-standard fps={fps}; recommended 30 fps.")
    if total_frames < 90:
        errors.append(f"total_frames={total_frames} is too short (< 3 seconds).")

    pacing_name = meta.get("pacing_profile", "calm_cinematic")
    pacing = PACING_DEFAULTS.get(pacing_name, PACING_DEFAULTS["calm_cinematic"])

    # World check
    world = bp.get("world")
    if not isinstance(world, dict):
        errors.append("Missing required 'world' object.")
    else:
        if "section" not in world:
            errors.append("Missing required 'world.section' cutaway bounds.")

    # Camera check: must have >= 2 stations and smooth non-frantic moves
    cam = bp.get("camera", {})
    stations = cam.get("stations", [])
    if len(stations) < 2:
        errors.append("camera.stations must have at least 2 keyframes.")
    else:
        if int(stations[0].get("frame", 0)) != 1:
            errors.append("First camera station must start at frame 1 (frame 0 is already the film).")
        prev_f = 1
        for idx, st in enumerate(stations[1:], start=1):
            f = int(st.get("frame", 0))
            if f <= prev_f:
                errors.append(f"camera.stations[{idx}].frame ({f}) must strictly increase after {prev_f}.")
            dt = f - prev_f
            ease = st.get("ease", "smootherstep")
            if ease == "smootherstep" and dt < pacing["min_camera_move_frames"]:
                warnings.append(
                    f"Camera move to frame {f} takes {dt}f (< {pacing['min_camera_move_frames']}f "
                    f"for '{pacing_name}'). Consider widening for calmer, silkier motion."
                )
            prev_f = f
        if cam.get("loop_to_frame0", True):
            last_f = int(stations[-1].get("frame", total_frames))
            if last_f > total_frames:
                errors.append(f"Last camera station frame ({last_f}) exceeds total_frames ({total_frames}).")
            elif last_f < total_frames:
                gap = total_frames - last_f
                if gap < pacing["loop_back_frames"] * 0.7:
                    warnings.append(
                        f"Loop-back glide is only {gap}f; recommend >= {pacing['loop_back_frames']}f for velvety return."
                    )

    # Objects check
    for idx, obj in enumerate(bp.get("objects", [])):
        if "type" not in obj:
            errors.append(f"objects[{idx}] missing 'type'.")
        anim = obj.get("anim")
        if isinstance(anim, dict) and anim.get("kind") == "drop":
            dur = int(anim.get("duration", 14))
            if dur < pacing["min_drop_frames"]:
                warnings.append(
                    f"Object '{obj.get('id', idx)}' drop duration {dur}f is faster than "
                    f"calm target ({pacing['min_drop_frames']}f)."
                )

    # Characters check
    for idx, ch in enumerate(bp.get("characters", [])):
        if "actions" not in ch or not ch["actions"]:
            warnings.append(f"Character '{ch.get('id', idx)}' has no actions timeline.")

    return (len(errors) == 0), errors, warnings
