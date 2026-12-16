#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""core/antigravity_loop.py — Compiles SHOTS.json / ELEMENTS.tsv into an
`antigravity-loop-manifest.json` ready for `run_workflow` with `scripts/antigravity-bulk-loop.py`.

Provides Option 2 (Anti-Gravity Agent Continuous Loop) alongside Option 1 (Google Flow DeepX MCP)
so users can pick either engine per project without rewriting a single shot or prompt.
"""
import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "engine"))
import styles as eng_styles


def build_manifest(project_dir=".", out_name="antigravity-loop-manifest.json", style_override=None, aspect_override=None, route="all"):
    """Build manifest for Anti-Gravity Nano Banana 3 Loop.
    route='all'    -> all shots into Anti-Gravity Loop (with Master Style Anchor + Character DNA Lock).
    route='hybrid' -> Smart Dual-Engine split: character/narrative scenes stay on Google Flow
                      (`ELEMENTS_FLOW.tsv`, Nano Banana 3 -> Pro -> 2.1), while motion-graphic cutouts,
                      props, sprites & highlight visuals route to Anti-Gravity Nano Banana 3 Loop!
    """
    proj = Path(project_dir).resolve()
    shots_json = proj / "SHOTS.json"
    elements_tsv = proj / "ELEMENTS.tsv"

    style_name = style_override or "noir"
    aspect = aspect_override or "16:9"
    character_refs = []
    location_refs = []
    shots = []
    flow_shots = []

    def _split_refs(val):
        if isinstance(val, list):
            return [str(x).strip() for x in val if str(x).strip()]
        return [x.strip() for x in re.split(r"[,|;]+", str(val or "")) if x.strip()]

    if shots_json.is_file():
        data = json.loads(shots_json.read_text(encoding="utf-8"))
        style_name = style_override or data.get("style", style_name)
        aspect = aspect_override or data.get("aspect", aspect)
        st = eng_styles.get(style_name)
        pr_lock = st.get("prompt", {}).get("lock", "")
        # Optional explicit character / cast refs with immutable DNA fingerprint & aliases
        world = data.get("world") if isinstance(data.get("world"), dict) else {}
        raw_chars = data.get("characters", data.get("cast", []))
        if not raw_chars and isinstance(world.get("characters"), dict):
            raw_chars = [
                {"id": k, "name": k, **(v if isinstance(v, dict) else {"dna": str(v)})}
                for k, v in world["characters"].items()
            ]
        for c in raw_chars:
            if isinstance(c, dict) and (c.get("id") or c.get("name")):
                character_refs.append({
                    "id": c.get("id") or c.get("name"),
                    "name": c.get("name") or c.get("id"),
                    "aliases": c.get("aliases", []),
                    "dna": c.get("dna") or c.get("character_dna_fingerprint") or c.get("prompt", ""),
                    "source": c.get("source", ""),
                    "prompt": c.get("prompt") or c.get("dna") or c.get("character_dna_fingerprint", ""),
                    "aspect": c.get("aspect", "1:1"),
                    "transparent": bool(c.get("transparent", False)),
                })
        # Optional recurring location / room / world plates locked in Phase 1 for consistent scenes
        raw_locs = data.get("locations", [])
        if not raw_locs and isinstance(world.get("locations"), dict):
            raw_locs = [
                {"id": k, "name": k, **(v if isinstance(v, dict) else {"prompt": str(v)})}
                for k, v in world["locations"].items()
            ]
        for loc in raw_locs:
            if isinstance(loc, dict) and (loc.get("id") or loc.get("name")):
                lid = loc.get("id") or loc.get("name")
                lprompt = (loc.get("prompt") or loc.get("desc") or loc.get("look") or "").strip()
                if lprompt and pr_lock and pr_lock[:32].lower() not in lprompt.lower():
                    lprompt = f"{lprompt}. Visual style lock: {pr_lock}"
                location_refs.append({
                    "id": lid,
                    "name": loc.get("name") or lid,
                    "aliases": loc.get("aliases", []),
                    "source": loc.get("source", ""),
                    "prompt": lprompt,
                    "aspect": loc.get("aspect", aspect),
                })
        # Map ELEMENTS.tsv prompts if already compiled (they carry full style lock + technical lens notes)
        tsv_prompts = {}
        if elements_tsv.is_file():
            with elements_tsv.open("r", encoding="utf-8") as f:
                for row in csv.DictReader(f, delimiter="\t"):
                    nm = (row.get("name") or row.get("id") or "").strip()
                    if nm:
                        tsv_prompts[nm] = row
        for item in data.get("shots", data.get("scenes", [])):
            sid = (item.get("name") or item.get("id") or "").strip()
            if not sid:
                continue
            kind = (item.get("kind") or item.get("type") or "scene").lower()
            is_cutout = kind in ("asset", "cutout", "sprite", "sticker", "prop")
            tsv_row = tsv_prompts.get(sid, {})
            prompt = (tsv_row.get("prompt") or item.get("prompt") or item.get("desc") or "").strip()
            if not prompt:
                # Auto-assemble rich prompt from structured SHOTS.json fields when ELEMENTS.tsv hasn't been compiled yet
                parts = []
                if item.get("subject"):
                    parts.append(str(item["subject"]).strip())
                if is_cutout:
                    if item.get("material"):
                        parts.append(str(item["material"]).strip())
                    if item.get("view"):
                        parts.append(str(item["view"]).strip())
                    parts.append("centered cleanly on flat solid pure #FF00FF magenta background, zero cast shadow on background, no text, no border")
                else:
                    if item.get("location") and str(item["location"]).strip().lower() not in str(item.get("subject", "")).lower():
                        parts.append(f"setting: {str(item['location']).strip()}")
                    if item.get("lighting"):
                        parts.append(f"lighting: {str(item['lighting']).strip()}")
                    if item.get("composition"):
                        parts.append(str(item["composition"]).strip())
                prompt = ". ".join(p.rstrip(".") for p in parts if p)
            if pr_lock and pr_lock[:32].lower() not in prompt.lower():
                prompt = f"{prompt}. Visual style lock: {pr_lock}" if prompt else f"Visual style lock: {pr_lock}"
            merged_refs = list(dict.fromkeys(_split_refs(item.get("refs")) + _split_refs(item.get("ref")) + _split_refs(tsv_row.get("ref"))))
            shots.append({
                "id": sid,
                "prompt": prompt,
                "aspect": item.get("aspect", "1:1" if is_cutout else aspect),
                "transparent": is_cutout,
                "refs": merged_refs,
            })
    elif elements_tsv.is_file():
        with elements_tsv.open("r", encoding="utf-8") as f:
            for row in csv.DictReader(f, delimiter="\t"):
                sid = (row.get("name") or row.get("id") or "").strip()
                prompt = (row.get("prompt") or "").strip()
                kind = (row.get("kind") or row.get("type") or "scene").strip().lower()
                if not sid or not prompt:
                    continue
                is_cutout = kind in ("asset", "cutout", "sprite", "sticker", "prop")
                shots.append({
                    "id": sid,
                    "prompt": prompt,
                    "aspect": (row.get("aspect") or row.get("aspect_ratio") or ("1:1" if is_cutout else aspect)).strip(),
                    "transparent": is_cutout,
                    "refs": _split_refs(row.get("ref")),
                })
    else:
        raise FileNotFoundError(f"No SHOTS.json or ELEMENTS.tsv found in {proj}")

    st = eng_styles.get(style_name)
    pal_spec = eng_styles.SPECS.get(style_name, {}).get("PALETTE", {})
    pal_tokens = ", ".join(f"{k}={v['hex']}" for k, v in pal_spec.items() if isinstance(v, dict) and "hex" in v)

    first_scene = next((s for s in shots if not s.get("transparent")), shots[0] if shots else None)
    style_anchor = (
        {"id": first_scene["id"], "prompt": first_scene["prompt"], "aspect": first_scene["aspect"]}
        if first_scene else None
    )

    if route == "hybrid":
        # Smart Dual-Engine Hybrid Routing:
        #   - Google Flow (Nano Banana 3 -> Pro -> 2.1): character-consistent & narrative full-bleed scenes
        #   - Anti-Gravity Nano Banana 3 Loop: motion-graphic cutouts, props, sprites, highlight plates
        ag_shots = []
        for s in shots:
            if s.get("transparent") or s.get("engine") == "antigravity":
                ag_shots.append(s)
            else:
                flow_shots.append(s)
        if flow_shots:
            flow_tsv = proj / "ELEMENTS_FLOW.tsv"
            with flow_tsv.open("w", encoding="utf-8", newline="") as f:
                w = csv.writer(f, delimiter="\t")
                w.writerow(["name", "kind", "aspect_ratio", "ref", "prompt"])
                for fs in flow_shots:
                    w.writerow([fs["id"], "scene", fs["aspect"], ",".join(fs.get("refs") or []), fs["prompt"]])
            print(f"✓ [Hybrid Route] Google Flow scenes ({len(flow_shots)}) -> {flow_tsv}")
        shots_for_loop = ag_shots if ag_shots else shots
    else:
        shots_for_loop = shots

    manifest = {
        "engine": "antigravity-bulk-loop",
        "route": route,
        "style": style_name,
        "aspect": aspect,
        "palette_lock": pal_tokens,
        "style_lock": st.get("prompt", {}).get("lock", ""),
        "style_anchor": style_anchor,
        "character_refs": character_refs,
        "location_refs": location_refs,
        "google_flow_scene_count": len(flow_shots),
        "shots": shots_for_loop,
    }
    out_path = proj / out_name
    out_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"✓ wrote {out_path} ({len(shots_for_loop)} Anti-Gravity Loop shots, route={route}, style={style_name}, aspect={aspect})")
    return out_path


def main():
    ap = argparse.ArgumentParser(description="Build antigravity-loop-manifest.json for run_workflow")
    ap.add_argument("--project", default=".", help="Project folder containing SHOTS.json / ELEMENTS.tsv")
    ap.add_argument("--style", default=None, help="Optional style override")
    ap.add_argument("--aspect", default=None, help="Optional aspect override (16:9 or 9:16)")
    ap.add_argument("--route", choices=["all", "hybrid"], default="all",
                    help="all = every shot in Anti-Gravity Loop; hybrid = Flow for character scenes + Anti-Gravity for motion graphics/cutouts")
    ap.add_argument("--out", default="antigravity-loop-manifest.json")
    a = ap.parse_args()
    build_manifest(a.project, a.out, a.style, a.aspect, route=a.route)


if __name__ == "__main__":
    main()
