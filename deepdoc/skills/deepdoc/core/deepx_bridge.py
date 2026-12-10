"""
Backend Subsystem 1: DeepX Google Flow Extension Setup, Batch Planner & Media Bridge.

Responsibilities:
  - Generates deterministic DeepX Google Flow v1.2.8 setup & execution manifests
    (strictly using extension_deepx-google-flow MCP tools)
  - Builds Character Bible registration payloads (deepx_auto_character_pipeline)
  - Builds Hybrid OR Image-Only Media Batch Plans:
      * Pass 1: Style/Character/Environment anchors (Nano Banana 3 -> 2.1 -> Pro -> 2 Lite)
      * Pass 2: Scene Images / Smooth V-Zoom Keyframes (Nano Banana 3 -> 2.1 -> Pro -> 2 Lite)
      * Pass 3 (when Image + Video selected): Hero Video Clips (Omni Flash 1.2 / Veo 3.1 - Lite)
      * Pass 4: High-CTR 16:9 Thumbnails (Nano Banana 3 + locked CHAR_01)
  - Supports BOTH Agent Mode (<=24/part back-to-back) AND Standard Mode (per-beat references + auto_fallback)
  - Verifies downloaded local media files before rendering (detects missing, zero-byte, or corrupt clips)
  - Handles automatic safe-descriptor fallback when Google Flow rejects real-person names
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional

DEEPX_VERIFIED_MODELS = {
    "image_default": "Nano Banana 3",
    "image_hero": "Nano Banana 3",
    "image_fallback_1": "Nano Banana 2.1",
    "image_fallback_2": "Nano Banana Pro",
    "image_fast": "Nano Banana 2 Lite",
    "image_quota_fallback_chain": ["Nano Banana 3", "Nano Banana 2.1", "Nano Banana Pro", "Nano Banana 2 Lite"],
    "video_primary": "Omni Flash 1.2",
    "video_cinematic": "Veo 3.1 - Lite",
    "video_budget": "Veo 3.1 - Lite",
}

BLOCK_ERROR_SIGNATURES = (
    "unusual activity",
    "captcha",
    "public_error_unusual",
    "permission_denied",
    "http 403",
    "extension block",
)

NAME_POLICY_SIGNATURES = (
    "public figure",
    "real person",
    "celebrity",
    "person name",
    "policy violation",
    "cannot generate depictions of",
)


def chunk_list(items: List[Any], max_per_part: int = 24) -> List[List[Any]]:
    cap = max(1, min(24, int(max_per_part)))
    return [items[i : i + cap] for i in range(0, len(items), cap)]


def build_deepx_setup_checklist(project_dir: Path, project_id: str, aspect_ratio: str = "16:9") -> Dict[str, Any]:
    """Create the deterministic DeepX extension setup & verification blueprint for a project."""
    media_root = project_dir / "media"
    for sub in ("characters", "environments", "keyframes", "clips", "cutouts", "thumbnails", "audio"):
        (media_root / sub).mkdir(parents=True, exist_ok=True)
    (project_dir / "output").mkdir(parents=True, exist_ok=True)
    (project_dir / "plans").mkdir(parents=True, exist_ok=True)

    setup = {
        "schema": "video-project-deepx-setup/v1",
        "project_id": project_id,
        "project_dir": str(project_dir.resolve()),
        "aspect_ratio": aspect_ratio,
        "deepx_version_required": "1.2.8",
        "mcp_server_priority": ["extension_deepx-google-flow", "deepx-flow"],
        "deepx_flow_tool_mapping": {
            "deepx_check_login": "deepx_status",
            "deepx_generate (image)": "deepx_generate_image / deepx_batch_generate / flow_agent_dispatch",
            "deepx_generate (video)": "deepx_generate_video / deepx_batch_generate / flow_agent_dispatch",
            "deepx_job_status": "deepx_check_status",
            "flow_agent_set_instructions": "flow_agent_set_instructions",
        },
        "preflight_tool_sequence": [
            {"step": 1, "tool": "deepx_check_login", "fallback_mcp_tool": "deepx-flow:deepx_status", "args": {}, "purpose": "Verify Google Flow login session via extension_deepx-google-flow (or live deepx-flow MCP fallback)"},
            {"step": 2, "tool": "deepx_model_status", "fallback_mcp_tool": "deepx-flow:deepx_model_status", "args": {}, "purpose": "Confirm Nano Banana 3 -> 2.1 -> Pro -> 2 Lite quota chain & Omni Flash 1.2"},
            {"step": 3, "tool": "deepx_flow_agent_status", "fallback_mcp_tool": "deepx-flow:flow_agent_status", "args": {}, "purpose": "Inspect current Google Flow Agent panel state"},
        ],
        "operating_rules": {
            "always_ask_mode_before_batch": True,
            "agent_mode_max_per_part": 24,
            "standard_mode_auto_fallback_to_agent": True,
            "fallback_cooldown_minutes": 15,
            "min_poll_interval_seconds": 30,
            "download_concurrency": 8,
            "zero_padded_tag_format": "#001_scene_001",
            "retry_backoff_seconds": [30, 60, 120],
            "reference_lock_required": True,
        },
        "verified_models": DEEPX_VERIFIED_MODELS,
        "directories_initialized": {
            "characters": str((media_root / "characters").resolve()),
            "environments": str((media_root / "environments").resolve()),
            "keyframes": str((media_root / "keyframes").resolve()),
            "clips": str((media_root / "clips").resolve()),
            "cutouts": str((media_root / "cutouts").resolve()),
            "thumbnails": str((media_root / "thumbnails").resolve()),
            "audio": str((media_root / "audio").resolve()),
            "plans": str((project_dir / "plans").resolve()),
            "output": str((project_dir / "output").resolve()),
        },
    }
    (project_dir / "plans" / "deepx_setup.json").write_text(
        json.dumps(setup, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return setup


def build_deepx_batch_plan(
    prompt_pack: Dict[str, Any],
    character_bible: List[Dict[str, Any]],
    project_id: str,
    flow_project_id: Optional[str] = None,
    generation_mode: str = "standard",
    aspect_ratio: str = "16:9",
    clip_mode: str = "4s",
    environment_library: Optional[List[Dict[str, Any]]] = None,
    style_anchor: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Build exact DeepX v2.1 MCP tool invocation queues from a sanitized Prompt Pack.
    Enforces 100% AniDoc Character, Face, Line-Art & Environment Consistency:
      - Pass 1A: `STYLE_REF_01` Master Ink & Cel-Shading Style Anchor (Nano Banana Pro) FIRST
      - Pass 1B: `CHAR_XX` + `LOC_XX` generated referencing `STYLE_REF_01` (and age/weather variants
        referencing their `parent_ref` e.g. `CHAR_01_YOUNG` -> `CHAR_01`, `LOC_01_NIGHT` -> `LOC_01`)
      - Pass 2 (`Standard Mode`, Recommended): 100% Keyframe-First (`pass_2_vzoom_images` +
        `pass_2b_video_keyframes` with attached `CHAR_XX`/`LOC_XX`/`STYLE_REF_01` + same-scene previous
        beat anchor!) -> `pass_3_hero_videos` animated STRICTLY from locked `start_frame` keyframes
      - Agent Mode: contiguous chronological micro-batches (`<= 6` per part) grouped by exact
        `[CHAR_XX, LOC_XX, STYLE_REF_01]` signature so Flow Agent never scrambles beats or drops references
    """
    mode = "agent" if generation_mode == "agent" else "standard"
    prompts = prompt_pack.get("prompts", [])
    vzoom_images = [p for p in prompts if p["media_role"] == "vzoom_image"]
    hero_videos = [p for p in prompts if p["media_role"] == "hero_video"]
    envs = environment_library or []

    # Pass 1A: Master Ink & Cel-Shading Style Anchor (STYLE_REF_01) generated FIRST
    style_anchor_payload = None
    if style_anchor and style_anchor.get("prompt"):
        style_anchor_payload = {
            "tool": "deepx_generate",
            "args": {
                "generation_mode": "standard",
                "media_type": "image",
                "image_model": DEEPX_VERIFIED_MODELS["image_hero"],
                "aspect_ratio": aspect_ratio,
                "count": 1,
                "no_references": True,
                "auto_fallback": True,
                "download": True,
                "project_id": flow_project_id or project_id,
                "prompt": style_anchor["prompt"],
                "filename": "STYLE_REF_01.png",
                "wait_seconds": 30,
            },
        }

    # Pass 1B: Permanent Character Bible + Master Location Plates (referencing STYLE_REF_01 & parent_ref variants)
    char_payload = {
        "tool": "deepx_auto_character_pipeline",
        "args": {
            "project_id": flow_project_id or project_id,
            "aspect_ratio": aspect_ratio,
            "style_anchor_ref": "STYLE_REF_01" if style_anchor_payload else None,
            "characters": [
                {
                    "name": c["id"],
                    "prompt": c["turnaround_prompt"],
                    **({"parent_ref": c["parent_ref"]} if c.get("parent_ref") else {}),
                }
                for c in character_bible
            ],
            "locations": [
                {
                    "name": l["id"],
                    "prompt": l.get("establishing_prompt") or (
                        f"{l['id']} master establishing location plate matching @STYLE_REF_01 in crisp black-ink 2D graphic-novel style: "
                        f"{l.get('region_era', l['name'])}. Lighting: {l.get('lighting', 'dramatic chiaroscuro')}. "
                        f"Key props: {l.get('props', '')}. Empty scene with NO people — STRICTLY NO text, NO watermarks"
                    ),
                    **({"parent_ref": l["parent_ref"]} if l.get("parent_ref") else {}),
                }
                for l in envs
            ],
            "image_model": DEEPX_VERIFIED_MODELS["image_hero"],
            "wait_seconds": 30,
            "wait_for_completion": True,
        },
    }

    all_ref_handles = (["STYLE_REF_01"] if style_anchor_payload else []) + [c["id"] for c in character_bible] + [l["id"] for l in envs]
    style_lock = prompt_pack.get("style_lock", "")
    palette_bible = prompt_pack.get("color_palette_bible") or {}
    palette_lock_txt = palette_bible.get("palette_lock_prompt", "")
    has_style_anchor = bool(style_anchor_payload)

    def _resolve_strict_refs(item: Dict[str, Any]) -> List[str]:
        ordered: List[str] = []
        if has_style_anchor:
            ordered.append("STYLE_REF_01")
        raw = list(item.get("scene_refs") or [])
        if not raw:
            raw = list(item.get("character_refs") or [])
            loc_id = item.get("location_id")
            if loc_id and item.get("shot_type") != "illustrated_map":
                raw.append(loc_id)
        for r in raw:
            clean = str(r or "").lstrip("@#").strip().upper()
            if clean and clean not in ordered:
                ordered.append(clean)
        return ordered[:4]

    def _group_contiguous_by_refs(items: List[Dict[str, Any]], max_per_part: int = 6) -> List[Dict[str, Any]]:
        runs: List[Dict[str, Any]] = []
        for it in items:
            refs = _resolve_strict_refs(it)
            key = "+".join(refs) or "__NO_REF__"
            if runs and runs[-1]["key"] == key and len(runs[-1]["items"]) < max_per_part:
                runs[-1]["items"].append(it)
            else:
                runs.append({"key": key, "refs": refs, "items": [it]})
        return runs

    agent_continuity_instructions = "\n\n".join(
        p for p in [
            "ANIDOC STRICT CHARACTER, SCENE & UNIFIED COLOR PALETTE LOCK:",
            f"Visual Style: {style_lock}." if style_lock else "",
            f"UNIFIED COLOR PALETTE BIBLE ({palette_bible.get('palette_id', 'LOCKED')}): {palette_lock_txt}" if palette_lock_txt else "",
            "Characters (keep 100% identical face, hair, age, ink weight, and wardrobe across EVERY beat):\n"
            + "\n".join(f"- @{c['id']} ({c.get('name', c['id'])}): {c.get('safe_physical_descriptor', '')}" for c in character_bible)
            if character_bible else "",
            "Environments (keep 100% identical architecture, lighting temperature, and props):\n"
            + "\n".join(f"- @{l['id']} ({l.get('name', l['id'])}): {l.get('region_era', '')}. Lighting: {l.get('lighting', '')}" for l in envs)
            if envs else "",
            "MANDATORY LAW: Honor ALL attached reference chips (@STYLE_REF_01, @CHAR_XX, @LOC_XX). NEVER drop character identity or shift color palette between beats.",
        ] if p
    )

    # Pass 2: Scene Images / Smooth V-Zoom Keyframes (Nano Banana 3 -> 2.1 -> Pro -> 2 Lite)
    image_jobs: List[Dict[str, Any]] = []
    if mode == "agent":
        for part_idx, run in enumerate(_group_contiguous_by_refs(vzoom_images, max_per_part=24), start=1):
            part = run["items"]
            part_refs = run["refs"]
            image_jobs.append(
                {
                    "part": part_idx,
                    "count": len(part),
                    "required_references": part_refs,
                    "tool": "deepx_generate",
                    "args": {
                        "generation_mode": "agent",
                        "media_type": "image",
                        "image_model": DEEPX_VERIFIED_MODELS["image_default"],
                        "aspect_ratio": aspect_ratio,
                        "style_lock": style_lock,
                        "custom_instructions": agent_continuity_instructions,
                        "character_names": part_refs or all_ref_handles,
                        "references": part_refs,
                        "no_references": len(part_refs) == 0,
                        "strict_reference_lock": len(part_refs) > 0,
                        "max_per_part": 24,
                        "autopilot": True,
                        "auto_fallback": True,
                        "auto_fallback_model": True,
                        "download": True,
                        "download_concurrency": 8,
                        "project_id": flow_project_id or project_id,
                        "prompts": [p["final_prompt"] for p in part],
                        "wait_seconds": 30,
                    },
                }
            )
    else:
        for item in vzoom_images:
            refs = _resolve_strict_refs(item)
            image_jobs.append(
                {
                    "beat_index": item["beat_index"],
                    "prompt_tag": item["prompt_tag"],
                    "required_references": refs,
                    "tool": "deepx_generate",
                    "args": {
                        "generation_mode": "standard",
                        "media_type": "image",
                        "image_model": item.get("deepx_model", DEEPX_VERIFIED_MODELS["image_default"]),
                        "aspect_ratio": aspect_ratio,
                        "count": 1,
                        "references": refs,
                        "character_names": refs,
                        "no_references": len(refs) == 0,
                        "strict_reference_lock": len(refs) > 0,
                        "auto_fallback": True,
                        "download": True,
                        "project_id": flow_project_id or project_id,
                        "prompt": item["final_prompt"],
                        "fallback_prompt_no_real_names": item["safe_fallback_prompt"],
                        "wait_seconds": 30,
                    },
                }
            )

    # Pass 3: Hero Video Clips (Omni Flash 1.2 native 3-15s or Veo 3.1 - Fast) — contiguous ref-locked micro-batches <=6 in Agent Mode
    video_jobs: List[Dict[str, Any]] = []
    flow_dur_sec = 3 if clip_mode == "3s" else (4 if clip_mode == "4s" else (10 if clip_mode == "10s" else 15))
    if mode == "agent":
        for part_idx, run in enumerate(_group_contiguous_by_refs(hero_videos, max_per_part=6), start=1):
            part = run["items"]
            part_refs = run["refs"]
            video_jobs.append(
                {
                    "part": part_idx,
                    "count": len(part),
                    "required_references": part_refs,
                    "requires_extension_chain": False,
                    "tool": "deepx_generate",
                    "args": {
                        "generation_mode": "agent",
                        "media_type": "video",
                        "video_model": DEEPX_VERIFIED_MODELS["video_primary"],
                        "aspect_ratio": aspect_ratio,
                        "duration": flow_dur_sec,
                        "style_lock": style_lock,
                        "custom_instructions": agent_continuity_instructions,
                        "character_names": part_refs or all_ref_handles,
                        "references": part_refs,
                        "no_references": len(part_refs) == 0,
                        "strict_reference_lock": len(part_refs) > 0,
                        "max_per_part": 6,
                        "autopilot": True,
                        "auto_fallback": True,
                        "download": True,
                        "download_concurrency": 8,
                        "project_id": flow_project_id or project_id,
                        "prompts": [p["final_prompt"] for p in part],
                        "wait_seconds": 30,
                    },
                }
            )
    else:
        for item in hero_videos:
            refs = _resolve_strict_refs(item)
            item_model = item.get("deepx_model", DEEPX_VERIFIED_MODELS["video_primary"])
            item_dur = flow_dur_sec if "Omni Flash 1.2" in item_model else (10 if clip_mode == "10s" else (8 if clip_mode == "15s" else 4))
            video_jobs.append(
                {
                    "beat_index": item["beat_index"],
                    "prompt_tag": item["prompt_tag"],
                    "expected_keyframe": item.get("expected_keyframe"),
                    "required_references": refs,
                    "requires_extension_chain": clip_mode == "15s" and "Omni Flash 1.2" not in item_model,
                    "tool": "deepx_generate",
                    "args": {
                        "generation_mode": "standard",
                        "media_type": "video",
                        "video_model": item_model,
                        "aspect_ratio": aspect_ratio,
                        "duration": item_dur,
                        "start_frame": item.get("expected_keyframe"),
                        "references": refs,
                        "character_names": refs,
                        "mode": "startFrameToVideo" if item.get("expected_keyframe") else ("referenceImagesToVideo" if refs else "textToVideo"),
                        "no_references": len(refs) == 0,
                        "strict_reference_lock": len(refs) > 0,
                        "auto_fallback": True,
                        "download": True,
                        "project_id": flow_project_id or project_id,
                        "prompt": item["final_prompt"],
                        "fallback_prompt_no_real_names": item["safe_fallback_prompt"],
                        "wait_seconds": 30,
                    },
                }
            )

    keyframe_jobs: List[Dict[str, Any]] = []
    if mode == "standard":
        for item in hero_videos:
            if not item.get("expected_keyframe") or not item.get("keyframe_prompt"):
                continue
            refs = _resolve_strict_refs(item)
            keyframe_jobs.append(
                {
                    "beat_index": item["beat_index"],
                    "prompt_tag": item["prompt_tag"],
                    "expected_keyframe": item["expected_keyframe"],
                    "required_references": refs,
                    "same_scene_continuity": bool(item.get("same_scene_continuity")),
                    "same_scene_as_beat": item.get("same_scene_as_beat"),
                    "tool": "deepx_generate",
                    "args": {
                        "generation_mode": "standard",
                        "media_type": "image",
                        "image_model": DEEPX_VERIFIED_MODELS["image_default"],
                        "aspect_ratio": aspect_ratio,
                        "count": 1,
                        "references": refs,
                        "character_names": refs,
                        "no_references": len(refs) == 0,
                        "strict_reference_lock": len(refs) > 0,
                        "auto_fallback": True,
                        "download": True,
                        "project_id": flow_project_id or project_id,
                        "prompt": item["keyframe_prompt"],
                        "filename": item["expected_keyframe"],
                        "wait_seconds": 30,
                    },
                }
            )

    # Pass 4: High-CTR 16:9 Thumbnails (1 output per formula = 4 distinct thumbnails)
    thumb_prompts = prompt_pack.get("thumbnail_prompts", [])
    thumb_refs: List[str] = ["STYLE_REF_01"] if has_style_anchor else []
    if character_bible:
        thumb_refs.append(character_bible[0]["id"])
    if envs:
        thumb_refs.append(envs[0]["id"])
    thumb_payload = {
        "tool": "deepx_generate",
        "args": {
            "generation_mode": "standard",
            "media_type": "image",
            "image_model": DEEPX_VERIFIED_MODELS["image_hero"],
            "aspect_ratio": "16:9",
            "count": 1,
            "references": thumb_refs,
            "character_names": thumb_refs,
            "strict_reference_lock": len(thumb_refs) > 0,
            "auto_fallback": True,
            "download": True,
            "project_id": flow_project_id or project_id,
            "prompts": thumb_prompts,
            "wait_seconds": 30,
        },
    }

    return {
        "schema": "video-project-deepx-batch-plan/v3.4",
        "generation_pipeline": "image_only" if len(hero_videos) == 0 else "image_plus_video",
        "image_quota_fallback_chain": DEEPX_VERIFIED_MODELS["image_quota_fallback_chain"],
        "project_id": project_id,
        "generation_mode": mode,
        "strict_reference_lock": True,
        "color_palette_id": palette_bible.get("palette_id"),
        "aspect_ratio": aspect_ratio,
        "clip_mode": clip_mode,
        "summary": {
            "style_anchor_locked": bool(style_anchor_payload),
            "characters_to_lock": len(character_bible),
            "locations_to_lock": len(envs),
            "vzoom_image_beats": len(vzoom_images),
            "video_keyframes_to_lock": len(keyframe_jobs),
            "hero_video_beats": len(hero_videos),
            "image_agent_parts": math.ceil(len(vzoom_images) / 6) if vzoom_images else 0,
            "video_agent_parts": math.ceil(len(hero_videos) / 6) if hero_videos else 0,
            "thumbnail_concepts": len(thumb_prompts),
        },
        "recovery_policy": {
            "on_block_error_signatures": list(BLOCK_ERROR_SIGNATURES),
            "on_block_action": "deepx_flow_agent_toggle {active: true} -> 15 min Agent cooldown",
            "on_name_policy_signatures": list(NAME_POLICY_SIGNATURES),
            "on_name_policy_action": "Swap to safe_fallback_prompt (visual physical descriptor only) and retry once",
            "poll_tool": "deepx_job_status",
            "poll_wait_seconds": 30,
        },
        "passes": {
            "pass_1a_style_anchor": style_anchor_payload,
            "pass_1_characters": char_payload,
            "pass_2_vzoom_images": image_jobs,
            "pass_2b_video_keyframes": keyframe_jobs,
            "pass_3_hero_videos": video_jobs,
            "pass_4_thumbnails": thumb_payload,
        },
    }


def classify_deepx_error(error_message: str) -> Dict[str, Any]:
    """Deterministic recovery classifier preventing dummy failures during autopilot batches."""
    low = (error_message or "").lower()
    if any(sig in low for sig in BLOCK_ERROR_SIGNATURES):
        return {
            "category": "google_flow_block",
            "recoverable": True,
            "action": "switch_to_agent_mode",
            "cooldown_sec": 900,
            "tool_call": {"tool": "deepx_flow_agent_toggle", "args": {"active": True}},
        }
    if any(sig in low for sig in NAME_POLICY_SIGNATURES):
        return {
            "category": "name_policy_rejection",
            "recoverable": True,
            "action": "retry_with_safe_fallback_prompt",
            "cooldown_sec": 5,
        }
    if "429" in low or "rate" in low or "quota" in low or "timeout" in low:
        return {
            "category": "rate_limit_or_transient",
            "recoverable": True,
            "action": "exponential_backoff_retry",
            "backoff_sec": [30, 60, 120],
        }
    return {
        "category": "unknown_generation_error",
        "recoverable": False,
        "action": "quarantine_beat_and_report",
    }


def verify_downloaded_media(ledger: Dict[str, Any], media_dir: Path) -> Dict[str, Any]:
    """Verify every expected beat file exists, is non-corrupt (>2 KB), and has NO accidental duplicate hashes across beats."""
    present: List[str] = []
    missing: List[Dict[str, Any]] = []
    corrupt: List[Dict[str, Any]] = []
    duplicates: List[Dict[str, Any]] = []
    seen_hashes: Dict[str, str] = {}

    for beat in ledger.get("beats", []):
        fname = beat["expected_filename"]
        fpath = media_dir / fname
        if not fpath.exists():
            missing.append({"beat_index": beat["beat_index"], "expected_filename": fname, "media_role": beat["media_role"]})
        elif fpath.stat().st_size < 2048:
            corrupt.append({"beat_index": beat["beat_index"], "expected_filename": fname, "size_bytes": fpath.stat().st_size})
        else:
            digest = hashlib.md5(fpath.read_bytes()).hexdigest()
            if digest in seen_hashes:
                duplicates.append({"beat_index": beat["beat_index"], "expected_filename": fname, "duplicate_of": seen_hashes[digest]})
            else:
                seen_hashes[digest] = fname
            present.append(fname)

    # Check Pass-1 flow_references.json lock if project_dir structure exists
    project_dir = media_dir.parent.parent if media_dir.name == "clips" else media_dir.parent
    refs_file = project_dir / "plans" / "flow_references.json"
    refs_locked = False
    if refs_file.exists():
        try:
            rdata = json.loads(refs_file.read_text(encoding="utf-8"))
            by_h = rdata.get("by_handle") or {}
            chars_d = rdata.get("characters") or {}
            refs_locked = bool(by_h or chars_d)
        except Exception:
            refs_locked = False

    return {
        "total_expected": len(ledger.get("beats", [])),
        "present_count": len(present),
        "missing_count": len(missing),
        "corrupt_count": len(corrupt),
        "duplicate_count": len(duplicates),
        "references_locked_file": refs_locked,
        "ready_for_render": len(missing) == 0 and len(corrupt) == 0 and len(duplicates) == 0,
        "missing": missing,
        "corrupt": corrupt,
        "duplicates": duplicates,
    }
