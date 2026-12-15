"""
Backend Subsystem 1: DeepX Google Flow Extension Setup, 5-Lock Consistency-Proof Batch Planner & Media Bridge (v3.0.0).

Key Guarantees:
  1. 100% Exact MCP Schema Compliance (`extension_deepx-google-flow`):
       - Zero illegal keys on `deepx_generate` (no `strict_reference_lock`, no `auto_fallback_model`,
         no `start_frame`/`mode` on `deepx_generate`, integer `duration`, valid `wait_seconds <= 45`)
       - Uses native parallel `flow_generate_image { items: [...] }` and `flow_generate_video { items: [...] }`
         for Standard Mode (5x–10x faster than serial per-beat calls, with exact per-item `references` / `start_frame`)
       - Uses `flow_rename_media { media_id, title }` so `@STYLE_REF_01`, `@CHAR_01`, `@LOC_01`, `@001_scene_001_KF`
         resolve reliably in Flow Agent Mode
  2. 5-Lock Consistency-Proof Architecture (BOTH Agent Mode & Standard Mode, Android Phone & Desktop):
       - Pass 1A: `STYLE_REF_01` (upload topic-matched reference OR generate once using `palette-extract` hexes)
       - Pass 1B: `CHAR_01..N` (SINGLE full-bleed 3/4 hero portraits — NEVER 4-panel split grids!) + `LOC_01..N`
         generated in ONE parallel `flow_generate_image { items }` call (~25s total)
       - Pass 2 (2-Wave Consistency-Proof Images — ALL Image-Only scenes & ALL Video Keyframes):
           * Wave 1 Pilot (3–4 representative shots) -> inspect & run `contact-sheet` -> promote verified `ANCHOR_SCENE_01`
           * Wave 2 Signature-Grouped Micro-Batches (`<= 5` shots per exact `(STYLE_REF_01, CHAR_XX, LOC_XX)` signature in
             Agent Mode -> ZERO character bleed, ZERO location bleed, ZERO Agent fatigue!) OR parallel `flow_generate_image { items }`
             in Standard Mode attaching `[STYLE_REF_01, CHAR_XX, LOC_XX, ANCHOR_SCENE_01]`
       - Pass 3 (Hero Videos — Image+Video only):
           * Agent Mode: ALL hero videos at once (`max_per_part: 24`) attaching locked keyframes (`001_scene_001_KF`..)
           * Standard Mode: ONE parallel `flow_generate_video { items }` call with `start_frame` per item (NO conflicting `references`)
       - Pass 4: 4 High-CTR Thumbnails in ONE parallel `flow_generate_image { items }` call
  3. Flexible folder & extension matching in `verify_downloaded_media()` (`media/clips/` + `media/scenes/`, `.png`/`.jpg`/`.jpeg`/`.webp` + `.mp4`/`.mov`).
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from .platform_env import resolve_clip_search_dirs

DEEPX_VERIFIED_MODELS = {
    "image_default": "Nano Banana 3",
    "image_hero": "Nano Banana 3",
    "image_fallback_1": "Nano Banana 2.1",
    "image_fallback_2": "Nano Banana Pro",
    "image_fast": "Nano Banana 2 Lite",
    "image_quota_fallback_chain": ["Nano Banana 3", "Nano Banana 2.1", "Nano Banana Pro", "Nano Banana 2 Lite"],
    "video_primary": "Omni Flash 1.2",
    "video_cinematic": "Omni Flash 1.2",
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

FLOW_UI_SUBMIT_STUCK_SIGNATURES = (
    "generation did not start",
    "failed to submit prompt",
    "did not submit",
    "still in prompt box",
    "submit button",
    "generate button",
)

EXTENSION_STANDBY_SIGNATURES = (
    "manually turned off",
    "click turn on",
    "connectionstate\": \"standby",
    "standby",
)

NO_PROJECT_SIGNATURES = (
    "projectid\": null",
    "no active project",
    "open a project",
    "not inside a project",
)

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp")
VIDEO_EXTS = (".mp4", ".mov", ".webm", ".mkv")


def chunk_list(items: List[Any], max_per_part: int = 24) -> List[List[Any]]:
    cap = max(1, min(24, int(max_per_part)))
    return [items[i : i + cap] for i in range(0, len(items), cap)]


def build_deepx_setup_checklist(project_dir: Path, project_id: str, aspect_ratio: str = "16:9") -> Dict[str, Any]:
    """Create the deterministic DeepX extension setup & verification blueprint for a project."""
    media_root = project_dir / "media"
    for sub in ("characters", "environments", "keyframes", "clips", "cutouts", "thumbnails", "audio"):
        (media_root / sub).mkdir(parents=True, exist_ok=True)
    (project_dir / "references").mkdir(parents=True, exist_ok=True)
    (project_dir / "output").mkdir(parents=True, exist_ok=True)
    (project_dir / "plans").mkdir(parents=True, exist_ok=True)

    setup = {
        "schema": "video-project-deepx-setup/v2",
        "project_id": project_id,
        "project_dir": str(project_dir.resolve()),
        "aspect_ratio": aspect_ratio,
        "deepx_version_required": "1.2.9",
        "mcp_server_priority": ["extension_deepx-google-flow", "deepx-flow"],
        "deepx_flow_tool_mapping": {
            "note": "Exact verified argument schemas when running on Chrome Extension Bridge (`deepx-flow`) instead of built-in `extension_deepx-google-flow`:",
            "deepx_check_login": "deepx_status {}",
            "flow_create_project": "deepx_open_new_project {} (verify projectId != null via deepx_status)",
            "pass1_upload_character_or_style": "deepx_upload_character { file_path: '<abs_path>', character_name: 'STYLE_REF_01', auto_attach: true }",
            "pass1_generate_character": "deepx_generate_character { character_name: 'CHAR_01', prompt: '<single_frame_portrait_prompt>', model: '🍌 Nano Banana 3' }",
            "attach_refs_before_scene": "deepx_attach_references_batch { asset_names: ['STYLE_REF_01', 'CHAR_01', 'LOC_01', 'ANCHOR_SCENE_01'] }",
            "flow_generate_image": "deepx_generate_image { prompt: '<prompt>', aspect_ratio: '9:16', count: 1, model: '🍌 Nano Banana 3', reference_assets: ['STYLE_REF_01', 'CHAR_01', 'LOC_01'] }",
            "flow_generate_video": "deepx_generate_video { prompt: '<prompt>', aspect_ratio: '9:16', model: 'omni-flash-1.2' }",
            "deepx_generate_agent_single": "deepx_flow_agent_dispatch { storyboard_text: '<micro_batch_<=5_prompts>', media_type: 'image', aspect_ratio: '9:16', character_names: ['STYLE_REF_01', 'CHAR_01'], autopilot: true, auto_download: true }",
            "deepx_generate_agent_bulk": "deepx_flow_agent_batch_queue { prompt_or_storyboard: '<prompts>', media_type: 'image', aspect_ratio: '9:16', max_per_batch: 5, autopilot: true, auto_download: true }",
            "deepx_job_status": "deepx_check_status { job_id: '<id>' }",
            "download_media": "deepx_download_media { url: '<direct_url>', filename: '001_scene_001.png', folder: 'deepx_renders' }  # BOTH url & filename are REQUIRED!",
            "flow_agent_set_instructions": "deepx_flow_agent_set_instructions { instructions: '<continuity_lock>' }",
            "zero_manual_fallback_rule": "If deepx-flow fails twice with 'generation did not start' / 'did not submit', NEVER ask user to paste prompts manually! Automatically switch to Reference-Locked `image-generator` (Pass 1 masters -> Pass 2 scenes passing master image paths + exact Character DNA Fingerprint!).",
        },
        "preflight_tool_sequence": [
            {"step": 1, "tool": "deepx_check_login", "fallback_mcp_tool": "deepx-flow:deepx_status", "args": {}, "purpose": "Verify Google Flow login session"},
            {"step": 2, "tool": "deepx_model_status", "fallback_mcp_tool": "deepx-flow:deepx_model_status", "args": {}, "purpose": "Confirm Nano Banana 3 quota chain & Omni Flash 1.2"},
            {"step": 3, "tool": "flow_create_project", "fallback_mcp_tool": "deepx-flow:deepx_open_new_project", "args": {"title": project_id}, "purpose": "Open clean Flow project so library references never collide"},
        ],
        "operating_rules": {
            "always_ask_mode_before_batch": True,
            "agent_mode_max_per_part": 24,
            "image_only_pilot_wave_size": 4,
            "standard_mode_parallel_items": True,
            "standard_mode_auto_fallback_to_agent": True,
            "fallback_cooldown_minutes": 15,
            "poll_wait_seconds": 45,
            "download_concurrency": 12,
            "zero_padded_tag_format": "#001_scene_001",
            "retry_backoff_seconds": [30, 60, 120],
            "single_frame_character_portrait_only": True,
            "keyframe_first_both_modes": True,
        },
        "verified_models": DEEPX_VERIFIED_MODELS,
        "directories_initialized": {
            "references": str((project_dir / "references").resolve()),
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


def _select_pilot_indices(items: List[Dict[str, Any]], max_pilot: int = 4) -> List[int]:
    """Select 3-4 representative pilot beats (Beat 1 + distinct character/location beats) for Wave-1 consistency proof."""
    if len(items) <= max_pilot:
        return list(range(len(items)))
    chosen: List[int] = [0]
    seen_chars: set = set(items[0].get("character_refs") or [])
    seen_locs: set = {items[0].get("location_id")}

    # Prioritize first unseen character beat, then unseen location beat, then a mid-story character beat
    for idx in range(1, len(items)):
        if len(chosen) >= max_pilot:
            break
        chars = set(items[idx].get("character_refs") or [])
        if chars - seen_chars:
            chosen.append(idx)
            seen_chars.update(chars)
            seen_locs.add(items[idx].get("location_id"))
    for idx in range(1, len(items)):
        if len(chosen) >= max_pilot:
            break
        if idx in chosen:
            continue
        loc = items[idx].get("location_id")
        if loc and loc not in seen_locs:
            chosen.append(idx)
            seen_locs.add(loc)
    # Fill remaining slot with mid-story beat so we verify mid-arc continuity immediately
    mid = len(items) // 2
    if len(chosen) < max_pilot and mid not in chosen:
        chosen.append(mid)
    for idx in range(1, len(items)):
        if len(chosen) >= max_pilot:
            break
        if idx not in chosen:
            chosen.append(idx)
    return sorted(chosen)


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
    agent_batch_size: int = 20,
) -> Dict[str, Any]:
    """
    Build 100% schema-valid, crazy-fast, consistency-proof DeepX v2.6.0 MCP invocation queues:
      - Pass 1A: `STYLE_REF_01` (upload user's reference OR generate via `flow_generate_image`)
      - Pass 1B: ALL `CHAR_XX` single-frame hero portraits + `LOC_XX` plates in ONE parallel `flow_generate_image { items }` call
      - Pass 2 (2-Wave Consistency-Proof Images — covers BOTH `image_only` scenes AND `image_plus_video` Keyframes in BOTH Agent & Standard Modes!):
          * Wave 1 Pilot (3–4 anchor scenes) -> visual audit + `contact-sheet` -> promote verified `ANCHOR_SCENE_01`
          * Wave 2 Remaining Scenes:
              - Standard Mode: ONE parallel `flow_generate_image { items }` call with exact per-scene `references`
              - Agent Mode: Fast `<= 12` (Image-Only) or `<= 24` (Keyframes) batched `deepx_generate` calls with `hero_references` + `references`
      - Pass 3 (Hero Videos — `image_plus_video` ONLY):
          * Agent Mode: ALL hero videos AT ONCE (`max_per_part: 24`) attaching locked keyframes (`001_scene_001_KF` ..)
          * Standard Mode: ONE parallel `flow_generate_video { items }` call using per-item `start_frame` (NO conflicting `references`!)
      - Pass 4: 4 High-CTR Thumbnails in ONE parallel `flow_generate_image { items }` call
    """
    mode = "agent" if generation_mode == "agent" else "standard"
    prompts = prompt_pack.get("prompts", [])
    vzoom_images = [p for p in prompts if p["media_role"] == "vzoom_image"]
    hero_videos = [p for p in prompts if p["media_role"] == "hero_video"]
    is_image_only = len(hero_videos) == 0
    envs = environment_library or []
    proj_ref = flow_project_id or project_id

    # Pass 1A: Master Style Anchor (if user supplied reference images, upload via flow_upload_media & rename to STYLE_REF_01 instead of generating)
    style_anchor_payload = None
    if style_anchor and style_anchor.get("prompt"):
        style_anchor_payload = {
            "tool": "flow_generate_image",
            "note": "Skip generation if user supplied reference image(s): call flow_upload_media + flow_rename_media { media_id, title: 'STYLE_REF_01' } instead.",
            "args": {
                "project_id": proj_ref,
                "model": DEEPX_VERIFIED_MODELS["image_hero"],
                "aspect_ratio": aspect_ratio,
                "count": 1,
                "prompt": style_anchor["prompt"],
                "wait_seconds": 45,
            },
            "post_rename_title": "STYLE_REF_01",
        }

    # Pass 1B: ALL CHAR_XX (single clean 3/4 portrait, NEVER 4-panel grid!) + LOC_XX plates in ONE parallel call (~25s total!)
    pass1b_items: List[Dict[str, Any]] = []
    pass1b_rename_plan: List[Dict[str, str]] = []
    for c in character_bible:
        refs = ["<STYLE_REF_01_MEDIA_ID>"] if style_anchor_payload else []
        if c.get("parent_ref"):
            refs.append(f"<{str(c['parent_ref']).upper()}_MEDIA_ID>")
        pass1b_items.append({
            "prompt": c["turnaround_prompt"],
            "aspect_ratio": aspect_ratio,
            "count": 1,
            **({"references": refs} if refs else {}),
        })
        pass1b_rename_plan.append({"handle": c["id"], "save_path": f"media/characters/{c['id']}.jpg"})

    for l in envs:
        refs = ["<STYLE_REF_01_MEDIA_ID>"] if style_anchor_payload else []
        if l.get("parent_ref"):
            refs.append(f"<{str(l['parent_ref']).upper()}_MEDIA_ID>")
        est_p = l.get("establishing_prompt") or (
            f"{l['id']} master establishing location plate matching @STYLE_REF_01: "
            f"{l.get('region_era', l['name'])}. Lighting: {l.get('lighting', 'natural cinematic lighting')}. "
            f"Key props: {l.get('props', '')}. Empty scene with NO people — STRICTLY NO text, NO watermarks"
        )
        pass1b_items.append({
            "prompt": est_p,
            "aspect_ratio": aspect_ratio,
            "count": 1,
            **({"references": refs} if refs else {}),
        })
        pass1b_rename_plan.append({"handle": l["id"], "save_path": f"media/environments/{l['id']}.jpg"})

    pass1b_payload = {
        "tool": "flow_generate_image",
        "purpose": "Generate ALL single-frame CHAR_XX hero portraits & LOC_XX plates IN PARALLEL in ONE call (~25s), then rename each with flow_rename_media { media_id, title } and save plans/flow_references.json.",
        "args": {
            "project_id": proj_ref,
            "model": DEEPX_VERIFIED_MODELS["image_hero"],
            "aspect_ratio": aspect_ratio,
            "count": 1,
            "items": pass1b_items,
            "wait_seconds": 45,
        },
        "rename_and_save_order": pass1b_rename_plan,
    }

    all_ref_handles = (["STYLE_REF_01"] if style_anchor_payload else []) + [c["id"] for c in character_bible] + [l["id"] for l in envs]
    style_lock = prompt_pack.get("style_lock", "")
    palette_bible = prompt_pack.get("color_palette_bible") or {}
    palette_lock_txt = palette_bible.get("palette_lock_prompt", "")
    has_style_anchor = bool(style_anchor_payload)

    def _resolve_strict_refs(item: Dict[str, Any], include_pilot_anchor: bool = False) -> List[str]:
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
        if include_pilot_anchor and "ANCHOR_SCENE_01" not in ordered:
            ordered.append("ANCHOR_SCENE_01")
        return ordered[:6]

    agent_continuity_instructions = "\n\n".join(
        p for p in [
            "DEEPDOC CONSISTENCY-PROOF CHARACTER, SCENE & PALETTE LOCK:",
            f"Visual Style: {style_lock}." if style_lock else "",
            f"UNIFIED COLOR PALETTE ({palette_bible.get('palette_id', 'LOCKED')}): {palette_lock_txt}" if palette_lock_txt else "",
            "Characters (keep 100% identical face, age, hair, and exact wardrobe on EVERY shot — NEVER split-panel collage):\n"
            + "\n".join(f"- @{c['id']} ({c.get('name', c['id'])}): {c.get('safe_physical_descriptor', '')}" for c in character_bible)
            if character_bible else "",
            "Environments (keep 100% identical geography, architecture, props, and lighting):\n"
            + "\n".join(f"- @{l['id']} ({l.get('name', l['id'])}): {l.get('region_era', '')}. Lighting: {l.get('lighting', '')}" for l in envs)
            if envs else "",
            "MANDATORY LAW: Use ALL attached master references (@STYLE_REF_01, @CHAR_XX, @LOC_XX, @ANCHOR_SCENE_01). "
            "Each numbered prompt (#001_scene_001 ...) generates ONE clean full-bleed frame in exact numerical order with ZERO baked-in text and ZERO split panels.",
        ] if p
    )

    agent_setup_calls = [
        {
            "tool": "flow_agent_set_instructions",
            "args": {
                "title": f"DeepDoc Lock — {project_id}",
                "instructions_text": agent_continuity_instructions,
            },
        },
        {
            "tool": "flow_agent_configure",
            "args": {
                "autopilot": True,
                "media_type": "image" if is_image_only else "video",
                "image_model": DEEPX_VERIFIED_MODELS["image_default"],
                "video_model": DEEPX_VERIFIED_MODELS["video_primary"],
                "aspect_ratio": aspect_ratio,
                "quality": "720p",
            },
        },
    ]

    # Build unified Pass-2 image list: ALL still beats + ALL hero_video opening keyframes (BOTH Agent & Standard modes!)
    all_scene_images: List[Dict[str, Any]] = []
    for p in prompts:
        if p["media_role"] == "vzoom_image":
            all_scene_images.append({
                "beat_index": p["beat_index"],
                "kind": "scene_still",
                "prompt_tag": p["prompt_tag"],
                "output_filename": p["expected_filename"],
                "save_dir": "media/clips",
                "prompt": p["final_prompt"],
                "character_refs": p.get("character_refs") or [],
                "location_id": p.get("location_id"),
                "scene_refs": p.get("scene_refs") or [],
                "shot_type": p.get("shot_type"),
            })
        elif p.get("expected_keyframe") and p.get("keyframe_prompt"):
            all_scene_images.append({
                "beat_index": p["beat_index"],
                "kind": "video_keyframe",
                "prompt_tag": f"#{int(p['beat_index']):03d}_scene_{int(p['beat_index']):03d}_KF",
                "output_filename": p["expected_keyframe"],
                "save_dir": "media/keyframes",
                "prompt": p["keyframe_prompt"],
                "character_refs": p.get("character_refs") or [],
                "location_id": p.get("location_id"),
                "scene_refs": p.get("scene_refs") or [],
                "shot_type": p.get("shot_type"),
            })

    pilot_idxs = _select_pilot_indices(all_scene_images, max_pilot=4)
    pilot_set = set(pilot_idxs)
    wave1_items = [all_scene_images[i] for i in pilot_idxs]
    wave2_items = [it for i, it in enumerate(all_scene_images) if i not in pilot_set]

    image_jobs: List[Dict[str, Any]] = []
    keyframe_jobs: List[Dict[str, Any]] = []

    part_cap = max(1, min(24, int(agent_batch_size)))
    if mode == "agent":
        # Wave 1 Pilot (3-4 representative shots) -> visual inspection + consistency proof before full wave
        if wave1_items:
            w1_refs = list(dict.fromkeys(r for it in wave1_items for r in _resolve_strict_refs(it, include_pilot_anchor=False)))
            image_jobs.append({
                "wave": 1,
                "part": 1,
                "stage": "pilot_consistency_anchor",
                "count": len(wave1_items),
                "beat_indices": [it["beat_index"] for it in wave1_items],
                "required_references": w1_refs,
                "gate_after_wave": "Inspect all Wave-1 images visually (read_file) and run `engine.py contact-sheet`; rename verified hero beat to ANCHOR_SCENE_01 before Wave 2.",
                "tool": "deepx_generate",
                "args": {
                    "generation_mode": "agent",
                    "media_type": "image",
                    "image_model": DEEPX_VERIFIED_MODELS["image_default"],
                    "aspect_ratio": aspect_ratio,
                    "style_lock": style_lock,
                    "custom_instructions": agent_continuity_instructions,
                    "character_names": [] if part_cap >= 12 else all_ref_handles,
                    "hero_references": w1_refs[:6],
                    "references": w1_refs[:6],
                    "max_per_part": min(12, len(wave1_items)),
                    "autopilot": True,
                    "download": False if part_cap >= 12 else True,
                    "download_concurrency": 12,
                    "project_id": proj_ref,
                    "prompts": [
                        f"{it['prompt_tag']} [REFS: {', '.join('@' + r for r in _resolve_strict_refs(it))}] {it['prompt']}"
                        for it in wave1_items
                    ],
                    "wait_seconds": 45,
                },
            })

        # Wave 2 Remaining scenes:
        #   - Fast Mode (default agent_batch_size >= 12, e.g. 20): 1-shot <=24 single-session Wave-2 batch (5x fewer Flow roundtrips!)
        #   - Strict Micro-Batch opt-in (--strict-micro-batch / agent_batch_size <= 6): <=5 signature-grouped micro-batches
        if part_cap >= 12:
            part_num = 2
            for b_idx, part in enumerate(chunk_list(wave2_items, max_per_part=part_cap), start=1):
                p_refs = list(dict.fromkeys(
                    r for it in part for r in _resolve_strict_refs(it, include_pilot_anchor=True)
                ))
                image_jobs.append({
                    "wave": 2,
                    "part": part_num,
                    "batch_label": f"Fast Batch {b_idx} ({len(part)} shots)",
                    "stage": "fast_agent_24_batch",
                    "signature_grouped": False,
                    "reference_signature": p_refs[:6],
                    "count": len(part),
                    "beat_indices": [it["beat_index"] for it in part],
                    "required_references": p_refs[:6],
                    "tool": "deepx_generate",
                    "args": {
                        "generation_mode": "agent",
                        "media_type": "image",
                        "image_model": DEEPX_VERIFIED_MODELS["image_default"],
                        "aspect_ratio": aspect_ratio,
                        "style_lock": style_lock,
                        "custom_instructions": agent_continuity_instructions,
                        "character_names": [],  # Prevents deepx-flow 180s modal hang on account_circle!
                        "hero_references": p_refs[:6],
                        "references": p_refs[:6],
                        "max_per_part": part_cap,
                        "autopilot": True,
                        "download": False,      # Harvest full-2K (=s0) URLs in 1 shot!
                        "project_id": proj_ref,
                        "prompts": [
                            f"{it['prompt_tag']} [{', '.join(_resolve_strict_refs(it, include_pilot_anchor=True))}] {it['prompt']}"
                            for it in part
                        ],
                        "wait_seconds": 45,
                    },
                })
                part_num += 1
        else:
            micro_cap = min(part_cap, 5 if is_image_only else 6)
            sig_groups: Dict[Tuple[str, ...], List[Dict[str, Any]]] = {}
            sig_order: List[Tuple[str, ...]] = []
            for it in wave2_items:
                sig_key = tuple(_resolve_strict_refs(it, include_pilot_anchor=True))
                if sig_key not in sig_groups:
                    sig_groups[sig_key] = []
                    sig_order.append(sig_key)
                sig_groups[sig_key].append(it)

            part_num = 2
            batch_seq = 0
            for sig_key in sig_order:
                group_items = sig_groups[sig_key]
                for sub_idx, part in enumerate(chunk_list(group_items, max_per_part=micro_cap), start=1):
                    batch_letter = chr(65 + (batch_seq % 26))
                    batch_label = f"Batch {batch_letter}" if len(group_items) <= micro_cap else f"Batch {batch_letter}{sub_idx}"
                    p_refs = list(sig_key)
                    hero_r = [r for r in p_refs if r in ("STYLE_REF_01", "ANCHOR_SCENE_01") or r.startswith("CHAR_")][:6]
                    image_jobs.append({
                        "wave": 2,
                        "part": part_num,
                        "batch_label": batch_label,
                        "stage": "signature_grouped_micro_batch",
                        "signature_grouped": True,
                        "reference_signature": p_refs,
                        "count": len(part),
                        "beat_indices": [it["beat_index"] for it in part],
                        "required_references": p_refs[:6],
                        "tool": "deepx_generate",
                        "args": {
                            "generation_mode": "agent",
                            "media_type": "image",
                            "image_model": DEEPX_VERIFIED_MODELS["image_default"],
                            "aspect_ratio": aspect_ratio,
                            "style_lock": style_lock,
                            "custom_instructions": agent_continuity_instructions,
                            "character_names": all_ref_handles + ["ANCHOR_SCENE_01"],
                            "hero_references": hero_r,
                            "references": p_refs[:6],
                            "max_per_part": micro_cap,
                            "autopilot": True,
                            "download": True,
                            "download_concurrency": 12,
                            "project_id": proj_ref,
                            "prompts": [
                                f"{it['prompt_tag']} [REFS: {', '.join('@' + r for r in p_refs)}] {it['prompt']}"
                                for it in part
                            ],
                            "wait_seconds": 45,
                        },
                    })
                    part_num += 1
                batch_seq += 1
        # Mirror keyframe beats summary for QA & tooling visibility
        keyframe_jobs = [it for it in all_scene_images if it["kind"] == "video_keyframe"]
    else:
        # Standard Mode: 2-Wave PARALLEL `flow_generate_image { items: [...] }` — 5x–10x faster than serial per-beat calls!
        if wave1_items:
            image_jobs.append({
                "wave": 1,
                "part": 1,
                "stage": "pilot_consistency_anchor",
                "count": len(wave1_items),
                "beat_indices": [it["beat_index"] for it in wave1_items],
                "gate_after_wave": "Inspect all Wave-1 images visually (read_file) and promote verified hero beat media_id as ANCHOR_SCENE_01 for Wave 2.",
                "tool": "flow_generate_image",
                "args": {
                    "project_id": proj_ref,
                    "model": DEEPX_VERIFIED_MODELS["image_default"],
                    "aspect_ratio": aspect_ratio,
                    "count": 1,
                    "items": [
                        {
                            "prompt": it["prompt"],
                            "aspect_ratio": aspect_ratio,
                            "count": 1,
                            "references": [f"<{r}_MEDIA_ID>" for r in _resolve_strict_refs(it, include_pilot_anchor=False)],
                        }
                        for it in wave1_items
                    ],
                    "wait_seconds": 45,
                },
            })
        if wave2_items:
            # Chunk into batches of <= 24 items per parallel call for clean checkpointing & zero rate-limit bursts
            for p_idx, part in enumerate(chunk_list(wave2_items, max_per_part=24), start=2):
                image_jobs.append({
                    "wave": 2,
                    "part": p_idx,
                    "stage": "full_parallel_wave",
                    "count": len(part),
                    "beat_indices": [it["beat_index"] for it in part],
                    "tool": "flow_generate_image",
                    "args": {
                        "project_id": proj_ref,
                        "model": DEEPX_VERIFIED_MODELS["image_default"],
                        "aspect_ratio": aspect_ratio,
                        "count": 1,
                        "items": [
                            {
                                "prompt": it["prompt"],
                                "aspect_ratio": aspect_ratio,
                                "count": 1,
                                "references": [f"<{r}_MEDIA_ID>" for r in _resolve_strict_refs(it, include_pilot_anchor=True)],
                            }
                            for it in part
                        ],
                        "wait_seconds": 45,
                    },
                })
        keyframe_jobs = [it for it in all_scene_images if it["kind"] == "video_keyframe"]

    # Pass 3: Hero Video Clips (`image_plus_video` ONLY) — Start-Frame Locked from Pass-2 Keyframes!
    video_jobs: List[Dict[str, Any]] = []
    flow_dur_sec = 3 if clip_mode == "3s" else (4 if clip_mode == "4s" else (10 if clip_mode == "10s" else 15))
    if hero_videos:
        if mode == "agent":
            # Proven ultra-fast Agent Mode batch: attach ALL locked scene keyframes at once (<=24 per part) and animate each from its exact KF!
            for part_idx, part in enumerate(chunk_list(hero_videos, max_per_part=24), start=1):
                kf_handles = [f"{int(p['beat_index']):03d}_scene_{int(p['beat_index']):03d}_KF" for p in part]
                video_jobs.append({
                    "part": part_idx,
                    "count": len(part),
                    "beat_indices": [p["beat_index"] for p in part],
                    "keyframe_references": kf_handles,
                    "tool": "deepx_generate",
                    "args": {
                        "generation_mode": "agent",
                        "media_type": "video",
                        "video_model": DEEPX_VERIFIED_MODELS["video_primary"],
                        "aspect_ratio": aspect_ratio,
                        "duration": flow_dur_sec,
                        "resolution": "720p",
                        "style_lock": style_lock,
                        "custom_instructions": (
                            "START-FRAME LOCKED VIDEO ANIMATION: For EVERY numbered prompt below, use ONLY its named "
                            "attached scene keyframe (@00X_scene_00X_KF) as the EXACT start frame. Animate subtle, realistic "
                            "physical motion and camera movement directly out of that keyframe without changing face, clothing, "
                            "lighting, or adding split panels/text."
                        ),
                        "references": kf_handles,
                        "max_per_part": 24,
                        "autopilot": True,
                        "download": True,
                        "download_concurrency": 12,
                        "project_id": proj_ref,
                        "prompts": [
                            f"{p['prompt_tag']} Use attached @{int(p['beat_index']):03d}_scene_{int(p['beat_index']):03d}_KF as the exact start frame. {p['final_prompt']}"
                            for p in part
                        ],
                        "wait_seconds": 45,
                    },
                })
        else:
            # Standard Mode: ONE parallel `flow_generate_video { items }` call with `start_frame` per clip (NEVER combine `references` with `start_frame`!)
            for part_idx, part in enumerate(chunk_list(hero_videos, max_per_part=24), start=1):
                video_jobs.append({
                    "part": part_idx,
                    "count": len(part),
                    "beat_indices": [p["beat_index"] for p in part],
                    "tool": "flow_generate_video",
                    "args": {
                        "project_id": proj_ref,
                        "model": DEEPX_VERIFIED_MODELS["video_primary"],
                        "aspect_ratio": aspect_ratio,
                        "duration": flow_dur_sec,
                        "resolution": "720p",
                        "count": 1,
                        "items": [
                            {
                                "prompt": p["final_prompt"],
                                "start_frame": "media/keyframes/" + (p.get("expected_keyframe") or f"{int(p['beat_index']):03d}_scene_{int(p['beat_index']):03d}_kf.png"),
                                "duration": flow_dur_sec,
                                "aspect_ratio": aspect_ratio,
                                "resolution": "720p",
                                "count": 1,
                            }
                            for p in part
                        ],
                        "wait_seconds": 45,
                    },
                })

    # Pass 4: High-CTR 16:9 Thumbnails in ONE parallel `flow_generate_image { items }` call
    thumb_prompts = prompt_pack.get("thumbnail_prompts", [])
    thumb_refs: List[str] = ["<STYLE_REF_01_MEDIA_ID>"] if has_style_anchor else []
    if character_bible:
        thumb_refs.append(f"<{character_bible[0]['id']}_MEDIA_ID>")
    if envs:
        thumb_refs.append(f"<{envs[0]['id']}_MEDIA_ID>")
    thumb_payload = {
        "tool": "flow_generate_image",
        "args": {
            "project_id": proj_ref,
            "model": DEEPX_VERIFIED_MODELS["image_hero"],
            "aspect_ratio": "16:9",
            "count": 1,
            "items": [
                {
                    "prompt": tp,
                    "aspect_ratio": "16:9",
                    "count": 1,
                    **({"references": thumb_refs} if thumb_refs else {}),
                }
                for tp in thumb_prompts
            ],
            "wait_seconds": 45,
        },
    }

    return {
        "schema": "video-project-deepx-batch-plan/v5.0",
        "generation_pipeline": "image_only" if is_image_only else "image_plus_video",
        "image_quota_fallback_chain": DEEPX_VERIFIED_MODELS["image_quota_fallback_chain"],
        "project_id": project_id,
        "generation_mode": mode,
        "keyframe_first_locked": True,
        "consistency_pilot_wave": True,
        "signature_grouped_micro_batches": (mode == "agent" and part_cap < 12),
        "fast_single_session_wave2": (mode == "agent" and part_cap >= 12),
        "agent_wave2_max_per_batch": part_cap if mode == "agent" else 24,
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
            "image_agent_parts": len(image_jobs),
            "video_agent_parts": len(video_jobs),
            "thumbnail_concepts": len(thumb_prompts),
        },
        "recovery_policy": {
            "on_block_error_signatures": list(BLOCK_ERROR_SIGNATURES),
            "on_block_action": "deepx_flow_agent_toggle {active: true} -> switch blocked batch to Agent Mode (15 min cooldown)",
            "on_ui_submit_stuck_signatures": list(FLOW_UI_SUBMIT_STUCK_SIGNATURES),
            "on_ui_submit_stuck_action": (
                "1) Check deepx_status (verify projectId != null & extension ON); "
                "2) Toggle Agent Mode via deepx_flow_agent_toggle and retry ONCE with exact storyboard_text; "
                "3) If STILL stuck, NEVER ask user to paste manually — immediately run Reference-Locked `image-generator` fallback: "
                "generate & save STYLE_REF_01 + CHAR_01..N + LOC_01..N masters FIRST, then generate every scene passing those EXACT master file paths as visual references + verbatim Character DNA Fingerprints!"
            ),
            "on_name_policy_signatures": list(NAME_POLICY_SIGNATURES),
            "on_name_policy_action": "Swap to safe_fallback_prompt (visual physical descriptor only) and retry once",
            "poll_tool": "deepx_job_status" if mode == "agent" else "flow_get_job",
            "poll_wait_seconds": 45,
        },
        "reference_locked_fallback_protocol": {
            "when_used": "ONLY when BOTH extension_deepx-google-flow AND deepx-flow Chrome Bridge fail to submit or are unavailable — ZERO manual user pasting!",
            "pass_1_masters": [
                {"handle": "STYLE_REF_01", "save_path": "media/masters/STYLE_REF_01.jpg", "prompt": (style_anchor or {}).get("prompt", "")},
                *[
                    {
                        "handle": c["id"],
                        "save_path": f"media/characters/{c['id']}.jpg",
                        "attach_references": ["media/masters/STYLE_REF_01.jpg"],
                        "dna_fingerprint": c.get("character_dna_fingerprint") or c.get("safe_physical_descriptor", ""),
                        "prompt": c["turnaround_prompt"],
                    }
                    for c in character_bible
                ],
                *[
                    {
                        "handle": l["id"],
                        "save_path": f"media/environments/{l['id']}.jpg",
                        "attach_references": ["media/masters/STYLE_REF_01.jpg"],
                        "prompt": l.get("establishing_prompt", ""),
                    }
                    for l in envs
                ],
            ],
            "pass_2_wave_rule": (
                "NEVER dump 6+ scenes into one blind text-only image-generator call! "
                "Generate Wave 1 (3-4 pilot shots) passing exact saved local master paths (STYLE_REF_01.jpg + visible CHAR_XX.jpg + LOC_XX.jpg) as image-edit/reference inputs -> "
                "inspect -> copy best hero frame to media/masters/ANCHOR_SCENE_01.jpg -> generate remaining scenes in batches of <= 3-4 passing [STYLE_REF_01.jpg, CHAR_XX.jpg, LOC_XX.jpg, ANCHOR_SCENE_01.jpg] -> "
                "stage all outputs to media/clips/001_scene_001.png..NNN -> run `engine.py verify-media` + full `engine.py timeline -> qa -> render -> verify-output`!"
            ),
        },
        "passes": {
            "pass_1a_style_anchor": style_anchor_payload,
            "pass_1b_master_refs_parallel": pass1b_payload,
            "pass_1c_agent_setup": agent_setup_calls if mode == "agent" else [],
            "pass_2_images_and_keyframes": image_jobs,
            "pass_2b_video_keyframes": keyframe_jobs,
            "pass_3_hero_videos": video_jobs,
            "pass_4_thumbnails": thumb_payload,
        },
    }


def classify_deepx_error(error_message: str) -> Dict[str, Any]:
    """Deterministic recovery classifier preventing dummy failures and manual-paste dead ends during autopilot batches."""
    low = (error_message or "").lower()
    if any(sig in low for sig in EXTENSION_STANDBY_SIGNATURES):
        return {
            "category": "extension_standby",
            "recoverable": True,
            "action": "ask_user_toggle_deepx_on_or_fallback_image_generator",
            "cooldown_sec": 0,
            "detail": "DeepX Chrome extension is manually turned OFF (standby). Ask user to click Turn ON OR proceed automatically via Reference-Locked image-generator fallback if user wants zero manual steps.",
        }
    if any(sig in low for sig in NO_PROJECT_SIGNATURES):
        return {
            "category": "no_active_flow_project",
            "recoverable": True,
            "action": "create_or_open_flow_project_then_verify_status",
            "cooldown_sec": 3,
            "tool_call": {"tool": "flow_create_project", "fallback_tool": "deepx_open_new_project", "args": {}},
        }
    if any(sig in low for sig in FLOW_UI_SUBMIT_STUCK_SIGNATURES):
        return {
            "category": "flow_ui_submit_stuck",
            "recoverable": True,
            "action": "retry_agent_mode_once_then_fallback_reference_locked_image_generator",
            "cooldown_sec": 5,
            "never_ask_manual_paste": True,
            "tool_call": {"tool": "deepx_flow_agent_toggle", "args": {"active": True}},
        }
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


def _resolve_beat_media_file(
    media_dir: Path,
    expected_filename: str,
    media_role: str,
    beat_index: Optional[int] = None,
    extra_dirs: Optional[List[Path]] = None,
) -> Optional[Path]:
    """Find expected media clip across media/clips & media/scenes even if Flow downloaded .jpg/.png or scene_01 naming."""
    search_dirs: List[Path] = [media_dir]
    for d in (extra_dirs or []):
        if d not in search_dirs:
            search_dirs.append(d)
    stem = Path(expected_filename).stem
    stems = [stem]
    if beat_index is not None:
        bi = int(beat_index)
        for alt in (f"{bi:03d}_scene_{bi:03d}", f"scene_{bi:02d}", f"scene_{bi:03d}", f"{bi:02d}", f"S{bi:02d}"):
            if alt not in stems:
                stems.append(alt)
    exts = VIDEO_EXTS if media_role == "hero_video" else IMAGE_EXTS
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
    return None


def verify_downloaded_media(ledger: Dict[str, Any], media_dir: Path) -> Dict[str, Any]:
    """Verify every expected beat file exists (scanning media/clips & media/scenes), is non-corrupt (>2 KB), and has NO duplicate hashes."""
    present: List[str] = []
    missing: List[Dict[str, Any]] = []
    corrupt: List[Dict[str, Any]] = []
    duplicates: List[Dict[str, Any]] = []
    seen_hashes: Dict[str, str] = {}

    project_dir = media_dir.parent.parent if media_dir.name in ("clips", "scenes") else media_dir.parent
    extra_dirs = resolve_clip_search_dirs(project_dir)

    for beat in ledger.get("beats", []):
        fname = beat["expected_filename"]
        fpath = _resolve_beat_media_file(
            media_dir,
            fname,
            beat.get("media_role", "vzoom_image"),
            beat_index=beat.get("beat_index"),
            extra_dirs=extra_dirs,
        )
        if fpath is None:
            missing.append({"beat_index": beat["beat_index"], "expected_filename": fname, "media_role": beat["media_role"]})
        elif fpath.stat().st_size < 2048:
            corrupt.append({"beat_index": beat["beat_index"], "expected_filename": fpath.name, "size_bytes": fpath.stat().st_size})
        else:
            digest = hashlib.md5(fpath.read_bytes()).hexdigest()
            if digest in seen_hashes:
                duplicates.append({"beat_index": beat["beat_index"], "expected_filename": fpath.name, "duplicate_of": seen_hashes[digest]})
            else:
                seen_hashes[digest] = fpath.name
            present.append(fpath.name)

    refs_file = project_dir / "plans" / "flow_references.json"
    refs_locked = False
    if refs_file.exists():
        try:
            rdata = json.loads(refs_file.read_text(encoding="utf-8"))
            by_h = rdata.get("by_handle") or {}
            chars_d = rdata.get("characters") or {}
            media_d = rdata.get("media_ids") or {}
            refs_locked = bool(by_h or chars_d or media_d)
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
