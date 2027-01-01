"""
CartoonX v3.0.0 — Google Vids Native Production Bridge (`vids_*` MCP Tools ONLY).

Zero Google Flow / DeepX dependencies! Every image, video, reference lock, Lyria music stem,
and export routes strictly through `extension_google-vids-studio` (`vids_*` MCP tools):

  1. Pre-Flight Handshake:
       `vids_instant_handshake` -> `vids_open_or_create` -> `vids_get_quota` -> `vids_get_options`
  2. 3-Slot Ingredients Lock (`vids_upload_anything` + `vids_lock_reference`):
       - Slot 1: `CHAR_01` (or primary subject on object/world shots)
       - Slot 2: `CHAR_02` / `PROP_01` (secondary character, animal, or symbolic hero prop)
       - Slot 3: `LOC_01` (empty establishing environment plate)
  3. Dual-Lane 2-Wave Zero-Drift Generation:
       - Pass 1A: `STYLE_REF_01` (3D material/lighting anchor, seeded from `palette-extract` if refs exist)
       - Pass 1B: Single-frame full-bleed 3/4 3D hero portraits (`CHAR_01..N`, NEVER 4-panel grids!)
                  + empty establishing plates (`LOC_01..N`)
       - Wave 1 Pilot: 3–4 representative shots -> visual inspect -> promote `ANCHOR_SCENE_01`
       - Wave 2 Dual-Lane:
           * `lane_a_hero` — shots containing `CHAR_01` (with full verbatim garment DNA on action shots!)
           * `lane_b_world_macro` — pure environment, animal, prop & macro shots (ZERO unrelated human refs!)
           * Automatic `vids_mode` selection: `create` | `animate` | `edit` (`edit` preserves exact geometry
             during cumulative state deltas like dust smudges, tears, wet sleeves, or chalkboard fixes!)
  4. Native 48 kHz Dual-Voice Audio & Per-Act Lyria Music:
       - `vids_music_master` generates distinct per-act instrumental stems (zero single-track monotony!)
       - `vids_voice_cutter` / preserved `48 kHz` embedded foley & non-verbal character vocalizations
       - `vids_take_manifest` + `vids_export` for clean master tracking
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from typing import Any, Dict, List, Optional

from .platform_env import resolve_clip_search_dirs

VIDS_VERIFIED_ENGINES = {
    "image_default": "Google Vids Native 3D Image (Nano Banana / Imagen)",
    "video_primary": "Google Vids Veo Native Video (24fps + 48kHz audio)",
    "video_animate": "Google Vids Animate (start-frame locked image-to-video)",
    "video_edit": "Google Vids Edit (cumulative state-delta frame edit)",
    "music_engine": "Google Vids Lyria Per-Act Music (`vids_music_master`)",
}

RATE_LIMIT_SIGNATURES = ("quota", "rate limit", "429", "too many requests", "exhausted")
LOGIN_SIGNATURES = ("sign in", "login", "unauthorized", "401", "session expired")
SAFETY_SIGNATURES = ("policy", "safety", "blocked", "public figure", "celebrity", "cannot generate")
TRANSIENT_SIGNATURES = ("timeout", "timed out", "network", "502", "503", "504", "try again")

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp")
VIDEO_EXTS = (".mp4", ".mov", ".webm", ".mkv")
STATE_DELTA_WORDS = (
    "wet", "mud", "dust", "smudge", "tear", "crying", "blood", "bruise", "bandag",
    "broken", "soaked", "ash", "soot", "chalk", "fix typo", "state_delta", "edit",
)


def chunk_list(items: List[Any], max_per_part: int = 12) -> List[List[Any]]:
    cap = max(1, min(24, int(max_per_part)))
    return [items[i : i + cap] for i in range(0, len(items), cap)]


def pack_three_slot_ingredients(raw_refs: List[str], lead_char: str = "CHAR_01") -> Dict[str, Any]:
    """Pack scene references deterministically into Google Vids' exact 3-Slot Ingredients budget."""
    dedup: List[str] = []
    for r in raw_refs or []:
        tok = str(r or "").strip().lstrip("@").upper()
        if tok and tok not in dedup:
            dedup.append(tok)

    chars = [r for r in dedup if r.startswith("CHAR_")]
    props = [r for r in dedup if r.startswith("PROP_") or r.startswith("ANIMAL_")]
    locs = [r for r in dedup if r.startswith("LOC_")]
    anchors = [r for r in dedup if r in ("STYLE_REF_01", "ANCHOR_SCENE_01")]

    # Keep hero first, then supporting/prop, then location. Never cram unrelated human refs onto pure world shots.
    ordered: List[str] = []
    if lead_char in chars:
        ordered.append(lead_char)
        for c in chars:
            if c != lead_char:
                ordered.append(c)
    else:
        ordered.extend(chars)
    ordered.extend(props)
    ordered.extend(locs)

    slot_items = ordered[:3]
    slots = {
        "slot_1": slot_items[0] if len(slot_items) >= 1 else None,
        "slot_2": slot_items[1] if len(slot_items) >= 2 else None,
        "slot_3": slot_items[2] if len(slot_items) >= 3 else None,
    }
    overflow = ordered[3:]
    return {
        "slots": slots,
        "ingredients_list": slot_items,
        "style_anchors_in_prompt": anchors,
        "overflow_refs": overflow,
    }


def infer_vids_mode(item: Dict[str, Any], media_role: str) -> str:
    """Choose Google Vids `create`, `animate`, or `edit` deterministically."""
    explicit = str(item.get("vids_mode") or "").strip().lower()
    if explicit in ("create", "animate", "edit"):
        return explicit
    blob = " ".join([
        str(item.get("continuity_state") or ""),
        str(item.get("visual_action") or ""),
        str(item.get("prompt") or item.get("final_prompt") or ""),
    ]).lower()
    if any(w in blob for w in STATE_DELTA_WORDS) and item.get("edit_source_ref"):
        return "edit"
    if media_role == "hero_video":
        return "animate"
    return "create"


def build_vids_setup_checklist(project_dir: Path, project_id: str, aspect_ratio: str = "9:16") -> Dict[str, Any]:
    """Initialize project folders and emit the exact Google Vids (`vids_*`) pre-flight blueprint."""
    media_root = project_dir / "media"
    for sub in ("characters", "environments", "keyframes", "clips", "cutouts", "thumbnails", "audio"):
        (media_root / sub).mkdir(parents=True, exist_ok=True)
    (project_dir / "references").mkdir(parents=True, exist_ok=True)
    (project_dir / "output").mkdir(parents=True, exist_ok=True)
    (project_dir / "plans").mkdir(parents=True, exist_ok=True)

    setup = {
        "schema": "cartoonx-google-vids-setup/v3",
        "backend": "google_vids_only",
        "project_id": project_id,
        "project_dir": str(project_dir.resolve()),
        "aspect_ratio": aspect_ratio,
        "mcp_server": "extension_google-vids-studio",
        "banned_backends": ["google_flow", "flow_*", "deepx_*", "browser_mcp_click_loops"],
        "preflight_tool_sequence": [
            {"step": 1, "tool": "vids_instant_handshake", "args": {}, "purpose": "Confirm live Google Vids extension bridge handshake"},
            {"step": 2, "tool": "vids_get_quota", "args": {}, "purpose": "Verify daily/session generation quota before dispatching"},
            {"step": 3, "tool": "vids_get_options", "args": {}, "purpose": "Inspect available aspect ratios, Veo & Lyria controls"},
            {"step": 4, "tool": "vids_open_or_create", "args": {"title": project_id}, "purpose": "Open clean Google Vids project canvas"},
        ],
        "reference_lock_workflow": {
            "upload_tool": "vids_upload_anything",
            "lock_tool": "vids_lock_reference",
            "ingredients_slots": {
                "slot_1": "CHAR_01 (Hero identity or primary animal/prop)",
                "slot_2": "CHAR_02 / PROP_01 (Secondary character, animal, or recurring prop)",
                "slot_3": "LOC_01 (Empty establishing location plate)",
            },
            "single_frame_portrait_rule": "Generate ONE clean full-bleed 3/4 3D portrait per character — NEVER 4-panel turnaround split grids!",
            "supporting_cast_rule": "Lock EVERY recurring secondary human AND animal (e.g. teacher, snail, pet) in CAST.json so zero identity drift occurs.",
        },
        "operating_rules": {
            "dual_lane_wave2": True,
            "lane_a": "Hero shots containing CHAR_01 (keep full verbatim garment DNA on action shots!)",
            "lane_b": "Pure world / animal / prop / macro shots (ZERO unrelated human refs!)",
            "wave1_pilot_size": 4,
            "zero_padded_tag_format": "#001_scene_001",
            "preserve_48khz_native_foley": True,
            "music_tool": "vids_music_master",
            "export_tool": "vids_export",
            "manifest_tool": "vids_take_manifest",
            "remove_gemini_vids_watermark": True,
        },
        "verified_engines": VIDS_VERIFIED_ENGINES,
        "directories_initialized": {
            "references": str((project_dir / "references").resolve()),
            "characters": str((media_root / "characters").resolve()),
            "environments": str((media_root / "environments").resolve()),
            "keyframes": str((media_root / "keyframes").resolve()),
            "clips": str((media_root / "clips").resolve()),
            "cutouts": str((media_root / "cutouts").resolve()),
            "thumbnails": str((media_root / "thumbnails").resolve()),
            "audio": str((media_root / "audio").resolve()),
        },
    }
    (project_dir / "plans" / "vids_setup.json").write_text(json.dumps(setup, indent=2, ensure_ascii=False), encoding="utf-8")
    return setup


def _select_pilot_indices(items: List[Dict[str, Any]], max_pilot: int = 4) -> List[int]:
    if not items:
        return []
    if len(items) <= max_pilot:
        return list(range(len(items)))
    chosen = [0]
    seen_chars = {tuple(items[0].get("character_refs") or [])}
    for idx in range(1, len(items)):
        sig = tuple(items[idx].get("character_refs") or [])
        if sig and sig not in seen_chars:
            chosen.append(idx)
            seen_chars.add(sig)
            if len(chosen) >= max_pilot - 1:
                break
    mid = len(items) // 2
    if mid not in chosen and len(chosen) < max_pilot:
        chosen.append(mid)
    last = len(items) - 1
    if last not in chosen and len(chosen) < max_pilot:
        chosen.append(last)
    return sorted(chosen[:max_pilot])


def build_vids_batch_plan(
    script_pkg: Dict[str, Any],
    prompt_pack: Dict[str, Any],
    project_id: str,
    aspect_ratio: str = "9:16",
    generation_mode: str = "dual_lane",
    agent_batch_size: int = 12,
    strict_micro_batch: bool = False,
) -> Dict[str, Any]:
    """
    Build a deterministic Dual-Lane 2-Wave Google Vids (`vids_*`) production plan.
    Uses 3-Slot Ingredients Lock, `create`/`animate`/`edit` modes, and per-act Lyria music stems.
    """
    prompts = list(prompt_pack.get("prompts") or [])
    chars = list(script_pkg.get("character_bible") or [])
    locs = list(script_pkg.get("location_bible") or [])
    style_anchor = dict(script_pkg.get("style_anchor") or {"id": "STYLE_REF_01"})
    lead_char = chars[0]["id"] if chars else "CHAR_01"

    # Pass 1A & 1B: Style anchor + single-frame 3D character portraits + empty location plates
    pass1_master_items: List[Dict[str, Any]] = []
    style_anchor_prompt = style_anchor.get("prompt") or style_anchor.get("anchor_prompt") or ""
    if style_anchor_prompt:
        pass1_master_items.append({
            "id": "STYLE_REF_01",
            "role": "style_anchor",
            "tool": "vids_generate",
            "vids_mode": "create",
            "aspect_ratio": aspect_ratio,
            "prompt": style_anchor_prompt,
            "lock_after_generate": {"tool": "vids_lock_reference", "handle": "@STYLE_REF_01"},
            "expected_path": "media/masters/STYLE_REF_01.png",
        })
    for c in chars:
        cid = str(c.get("id") or "CHAR_01").upper()
        pass1_master_items.append({
            "id": cid,
            "role": "character_single_frame_portrait",
            "tool": "vids_generate",
            "vids_mode": "create",
            "aspect_ratio": aspect_ratio,
            "prompt": c.get("turnaround_prompt") or c.get("safe_physical_descriptor", ""),
            "lock_after_generate": {"tool": "vids_lock_reference", "handle": f"@{cid}"},
            "expected_path": f"media/characters/{cid}.png",
        })
    for loc in locs:
        lid = str(loc.get("id") or "LOC_01").upper()
        loc_prompt = loc.get("establishing_prompt") or loc.get("plate_prompt") or loc.get("visual_description", "")
        pass1_master_items.append({
            "id": lid,
            "role": "location_empty_plate",
            "tool": "vids_generate",
            "vids_mode": "create",
            "aspect_ratio": aspect_ratio,
            "prompt": loc_prompt,
            "lock_after_generate": {"tool": "vids_lock_reference", "handle": f"@{lid}"},
            "expected_path": f"media/environments/{lid}.png",
        })

    # Pass 2: Normalize every scene prompt into 3-Slot Ingredients + True 3-Lane (hero / pure world / supporting cast)
    beat_by_idx = {int(b.get("beat_index", i + 1)): b for i, b in enumerate(script_pkg.get("beats") or [])}
    scene_items: List[Dict[str, Any]] = []
    for p in prompts:
        bi = int(p.get("beat_index", len(scene_items) + 1))
        b_src = beat_by_idx.get(bi, {})
        role = str(p.get("media_role") or b_src.get("media_role") or "vzoom_image")
        raw_refs = list(p.get("scene_refs") or b_src.get("scene_refs") or p.get("character_refs") or [])
        packed = pack_three_slot_ingredients(raw_refs, lead_char=lead_char)
        vids_mode = infer_vids_mode({**b_src, **p}, role)
        ing_chars = [r for r in packed["ingredients_list"] if r.startswith("CHAR_")]
        has_lead = lead_char in ing_chars
        if has_lead:
            lane = "lane_a_hero"
        elif not ing_chars:
            lane = "lane_b_world_macro"
        else:
            lane = "lane_c_supporting_cast"
        scene_items.append({
            "beat_index": bi,
            "tag": p.get("tag") or p.get("prompt_tag") or f"#{bi:03d}_scene_{bi:03d}",
            "media_role": role,
            "vids_mode": vids_mode,
            "lane": lane,
            "tool": "vids_generate",
            "aspect_ratio": aspect_ratio,
            "duration_sec": p.get("duration_sec") or b_src.get("duration_sec") or 3.0,
            "continuity_state": p.get("continuity_state") or b_src.get("continuity_state") or "",
            "expected_filename": p.get("expected_filename") or f"{bi:03d}_scene_{bi:03d}.{'mp4' if role == 'hero_video' else 'png'}",
            "ingredients_3_slots": packed["slots"],
            "ingredients_list": packed["ingredients_list"],
            "character_refs": ing_chars,
            "style_anchors_in_prompt": packed["style_anchors_in_prompt"],
            "overflow_refs_warning": packed["overflow_refs"],
            "prompt": p.get("keyframe_prompt") if role == "hero_video" else p.get("final_prompt", ""),
            "video_motion_prompt": p.get("final_prompt", "") if role == "hero_video" else None,
        })

    pilot_idx = set(_select_pilot_indices(scene_items, max_pilot=4))
    wave1_pilot = [it for i, it in enumerate(scene_items) if i in pilot_idx]
    wave2_all = [it for i, it in enumerate(scene_items) if i not in pilot_idx]
    lane_a_items = [it for it in wave2_all if it["lane"] == "lane_a_hero"]
    lane_b_items = [it for it in wave2_all if it["lane"] == "lane_b_world_macro"]
    lane_c_items = [it for it in wave2_all if it["lane"] == "lane_c_supporting_cast"]

    batch_cap = 5 if strict_micro_batch else max(1, min(24, int(agent_batch_size)))
    lane_a_batches = chunk_list(lane_a_items, batch_cap)
    lane_b_batches = chunk_list(lane_b_items, batch_cap)
    lane_c_batches = chunk_list(lane_c_items, batch_cap)

    # Pass 3: Hero Video animate queue (image+video pipeline)
    video_items = [it for it in scene_items if it["media_role"] == "hero_video"]

    # Pass 4: Per-act Google Vids Lyria Music Stems (`vids_music_master`)
    act_music_stems = [
        {"act": "Act 1 · Hook / Cold Open", "tool": "vids_music_master", "mood": "immediate tension or fragile quiet wonder, minimal sparse pulse", "target_db": -22.0},
        {"act": "Act 2 · World & Escalation", "tool": "vids_music_master", "mood": "curious warm storybook momentum, organic acoustic pluck & light percussion", "target_db": -20.0},
        {"act": "Act 3 · Turning Point / Silence Drop", "tool": "vids_music_master", "mood": "near-silent sub-breath drone for -32..-38 dB stillness drop before climax", "target_db": -34.0},
        {"act": "Act 4 · Climax / Hero Payoff", "tool": "vids_music_master", "mood": "soaring warm orchestral swell & heartfelt emotional release", "target_db": -16.0},
        {"act": "Act 5 · Echo Resolution", "tool": "vids_music_master", "mood": "tender resolved piano/harp tail fading cleanly into natural ambience", "target_db": -24.0},
    ]

    # Pass 5: Thumbnails (16:9 high-CTR, clean zero baked-in text)
    thumb_items = [
        {
            "id": f"THUMB_{i + 1:02d}",
            "tool": "vids_generate",
            "vids_mode": "create",
            "aspect_ratio": "16:9",
            "ingredients_list": [lead_char] if chars else [],
            "prompt": tp,
            "expected_path": f"media/thumbnails/THUMB_{i + 1:02d}.png",
        }
        for i, tp in enumerate(prompt_pack.get("thumbnail_prompts") or [])
    ]

    return {
        "schema": "cartoonx-google-vids-plan/v4.0",
        "backend": "google_vids_only",
        "project_id": project_id,
        "aspect_ratio": aspect_ratio,
        "generation_mode": generation_mode,
        "total_beats": len(scene_items),
        "batch_size_cap": batch_cap,
        "strict_micro_batch": bool(strict_micro_batch),
        "summary": {
            "pass1_masters": len(pass1_master_items),
            "wave1_pilot": len(wave1_pilot),
            "wave2_lane_a_hero": len(lane_a_items),
            "wave2_lane_b_world_macro": len(lane_b_items),
            "wave2_lane_c_supporting_cast": len(lane_c_items),
            "lane_a_batches": len(lane_a_batches),
            "lane_b_batches": len(lane_b_batches),
            "lane_c_batches": len(lane_c_batches),
            "video_animate_beats": len(video_items),
            "lyria_music_stems": len(act_music_stems),
            "thumbnails": len(thumb_items),
            "max_ingredients_slots": 3,
            "overflow_warnings": sum(1 for it in scene_items if it["overflow_refs_warning"]),
        },
        "passes": {
            "pass_1_masters": pass1_master_items,
            "pass_2_wave1_pilot": wave1_pilot,
            "pass_2_wave2_lane_a_hero_batches": lane_a_batches,
            "pass_2_wave2_lane_b_world_macro_batches": lane_b_batches,
            "pass_2_wave2_lane_c_supporting_cast_batches": lane_c_batches,
            "pass_3_video_animate": video_items,
            "pass_4_lyria_music_stems": act_music_stems,
            "pass_5_thumbnails": thumb_items,
        },
        "post_export_checklist": [
            "Record every winning take via `vids_take_manifest` (flagging any text typos like S03_v2 re-rolls!).",
            "Preserve embedded 48 kHz stereo foley & character non-verbal vocalizations from Veo clips.",
            "Strip Gemini/Google Vids corner watermark cleanly before final FFmpeg conform.",
            "Mix dual-voice audio (Voice 1 narrator + Voice 2 native 48 kHz foley + per-act Lyria stems) with a real -32..-38 dB stillness drop.",
            "Run `engine.py finalize --project <dir>` for Lock-4 contact sheet, 19-Gate QA, `-14 LUFS` render, and Lock-5 `qa_frames_strip.jpg`.",
        ],
    }


def classify_vids_error(error_message: str) -> Dict[str, Any]:
    low = (error_message or "").lower()
    if any(sig in low for sig in LOGIN_SIGNATURES):
        return {"category": "login_required", "recoverable": True, "action": "prompt_user_google_vids_login"}
    if any(sig in low for sig in RATE_LIMIT_SIGNATURES):
        return {"category": "quota_or_rate_limit", "recoverable": True, "action": "backoff_and_resume_lane", "backoff_sec": [30, 60, 120]}
    if any(sig in low for sig in SAFETY_SIGNATURES):
        return {"category": "policy_or_safety_filter", "recoverable": True, "action": "retry_with_safe_visual_descriptor"}
    if any(sig in low for sig in TRANSIENT_SIGNATURES):
        return {"category": "transient_network", "recoverable": True, "action": "exponential_backoff_retry", "backoff_sec": [15, 45, 90]}
    return {"category": "unknown_vids_error", "recoverable": False, "action": "quarantine_beat_and_reroll"}


def _resolve_beat_media_file(
    media_dir: Path,
    expected_filename: str,
    media_role: str,
    beat_index: Optional[int] = None,
    extra_dirs: Optional[List[Path]] = None,
) -> Optional[Path]:
    """Find expected media clip across media/clips & media/scenes with flexible stem/extension lookup."""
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
    """Verify every expected beat file exists, is non-corrupt (>2 KB), and has NO duplicate hashes."""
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

    refs_file = project_dir / "plans" / "vids_references.json"
    refs_locked = False
    if refs_file.exists():
        try:
            rdata = json.loads(refs_file.read_text(encoding="utf-8"))
            refs_locked = bool((rdata.get("by_handle") or {}) or (rdata.get("characters") or {}) or (rdata.get("ingredients") or {}))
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
