"""
antigravity-bulk-loop.py (v2.1) — Anti-Gravity Agent Continuous Resumable Video/Image
Generation Loop (10 to 1,000+ Assets) for 2D Video Editing Studio via `run_workflow`.

Extracted & adapted directly from `motion graphic/skills/make-motion/scripts/bulk-images-workflow.py`.
Runs Option 2 (Anti-Gravity Agent Loop) as a drop-in companion to Option 1 (Google Flow DeepX MCP):
  - ZERO browser login waits, ZERO manual pasting, 100% resumable checkpointing!
  - Every single scene, backdrop, character, sprite, prop, and exhibit is AI-generated
    with Master Style Anchor + Character Ref locking (ZERO boring geometric placeholders!).

Capabilities:
  1. Continuous Sliding Concurrency Loop (`asyncio.Semaphore`, 1..16 parallel `image-generator` workers):
     - The instant any shot finishes, the next shot starts — never stalls on the slowest worker.
     - Scales from 6-shot Shorts to 1,000+ shot long-form documentaries with atomic per-shot
       checkpointing (`elements/raw/bulk-checkpoint.json`) and automatic resume.
     - Exponential-backoff retries (`max_retries`, default 2) on transient errors; one failure
       NEVER cancels other in-flight workers.
  2. Unbreakable Style & Character Consistency Lock:
     - Phase 1 locks ONE Master Style Anchor (`style_anchor`, generated or existing `"source"` image)
       + all recurring `character_refs` (generated OR user photos via `"source": "refs/hero.jpg"`).
     - Phase 2 injects `[style_anchor, *shot.refs]` automatically into EVERY scene & cutout.
  3. Native 2D Video Editing Studio Integration + Auto Transparent RGBA Cutout Extraction:
     - Reads `antigravity-loop-manifest.json` (or `flow-assets.json`), OR auto-imports `ELEMENTS.tsv`!
     - Saves full-bleed scenes to `elements/raw/<id>.png`.
     - Saves transparent assets/sprites/stickers (`"transparent": true`) to BOTH `elements/raw/<id>.png`
       AND true 32-bit RGBA `elements/cut/<id>.png` via macOS Apple Vision (`scripts/matte_cut.sh`,
       <0.15s/image on Apple Silicon) with automatic cross-platform fallback to `core/key.py`!

Expected Args (passed to `run_workflow`):
  {
    "project": "/abs/path/to/project",
    "manifest": "antigravity-loop-manifest.json",  # falls back to flow-assets.json or ELEMENTS.tsv
    "concurrency": 12,                             # active parallel workers (1..16, default 12)
    "max_retries": 2,                              # retries per shot (default 2)
    "aspect": "16:9",                              # default aspect ratio ("16:9" or "9:16")
    "palette_lock": ""                             # optional locked palette hexes / style lock
  }
"""
import asyncio
import csv
import json
import os
import pathlib
import platform
import shutil
import subprocess
import sys
import time

IS_ANDROID = (
    os.environ.get("IS_MOBILE") in ("1", "true", "True")
    or os.environ.get("ANDROID_ROOT") is not None
    or os.environ.get("ANDROID_DATA") is not None
    or pathlib.Path("/data/data/com.termux").exists()
    or os.environ.get("TERMUX_VERSION") is not None
    or os.environ.get("ANTIGEM_MOBILE") is not None
)

RESULT_SCHEMA = {
    "type": "object",
    "properties": {
        "saved_path": {"type": "string", "description": "Absolute path to the generated PNG/JPG image file."},
        "status": {"type": "string", "enum": ["ok", "failed"]},
        "note": {"type": "string"},
    },
    "required": ["saved_path", "status"],
}

proj = pathlib.Path(args["project"]).resolve()
raw_conc = int(args.get("concurrency", args.get("batch_size", 4 if IS_ANDROID else 12)))
# Android phone LMK protection: cap active parallel workers at 6 on mobile to avoid OOM kills
concurrency = max(1, min(6 if IS_ANDROID else 16, raw_conc))
max_retries = max(0, min(5, int(args.get("max_retries", 2))))
default_aspect = str(args.get("aspect", "9:16" if IS_ANDROID else "16:9"))
palette_lock = str(args.get("palette_lock", ""))

# Dynamically locate studio root, matte_cut.sh, and core/key.py (zero hardcoded user paths)
studio_root = pathlib.Path(WORKSPACES[0]).resolve() if WORKSPACES else proj
for cand in (proj, studio_root, studio_root / "2d-video-editing-studio"):
    if (cand / "scripts" / "matte_cut.sh").is_file():
        studio_root = cand
        break
matte_script = studio_root / "scripts" / "matte_cut.sh"
key_script = studio_root / "core" / "key.py"

# Resolve manifest: explicit arg -> antigravity-loop-manifest.json -> flow-assets.json -> auto-parse ELEMENTS.tsv
manifest_name = args.get("manifest", "antigravity-loop-manifest.json")
spec_path = proj / manifest_name
if not spec_path.is_file():
    for alt in ("antigravity-loop-manifest.json", "flow-assets.json"):
        if (proj / alt).is_file():
            spec_path = proj / alt
            break

if spec_path.is_file():
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
elif (proj / "ELEMENTS.tsv").is_file():
    shots_tsv = []
    with (proj / "ELEMENTS.tsv").open("r", encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            name = (row.get("name") or row.get("id") or "").strip()
            prompt = (row.get("prompt") or "").strip()
            kind = (row.get("kind") or row.get("type") or "scene").strip().lower()
            if not name or not prompt:
                continue
            shots_tsv.append({
                "id": name,
                "prompt": prompt,
                "aspect": (row.get("aspect") or default_aspect).strip() or default_aspect,
                "transparent": kind in ("asset", "cutout", "sprite", "sticker", "prop", "character"),
            })
    spec = {
        "style_anchor": (
            {"id": shots_tsv[0]["id"], "prompt": shots_tsv[0]["prompt"], "aspect": shots_tsv[0]["aspect"]}
            if shots_tsv else None
        ),
        "character_refs": [],
        "shots": shots_tsv,
    }
else:
    raise FileNotFoundError(
        f"antigravity-bulk-loop: missing {manifest_name}, flow-assets.json, or ELEMENTS.tsv in {proj}"
    )

# Support BOTH 2d-video-editing-studio layout (elements/raw + elements/cut) and make-motion layout (assets/flow)
use_studio_dirs = bool(args.get("studio_layout", True))
if use_studio_dirs:
    raw_out = proj / "elements" / "raw"
    cut_out = proj / "elements" / "cut"
else:
    raw_out = proj / "assets" / "flow"
    cut_out = proj / "assets" / "flow"
raw_out.mkdir(parents=True, exist_ok=True)
cut_out.mkdir(parents=True, exist_ok=True)
ckpt_path = raw_out / "bulk-checkpoint.json"
ckpt = json.loads(ckpt_path.read_text(encoding="utf-8")) if ckpt_path.is_file() else {"completed": {}, "failed": {}}


def save_checkpoint():
    tmp = ckpt_path.with_suffix(".tmp")
    tmp.write_text(json.dumps(ckpt, indent=2) + "\n", encoding="utf-8")
    tmp.replace(ckpt_path)


def resolve_existing_path(p_str: str) -> pathlib.Path | None:
    if not p_str:
        return None
    p = pathlib.Path(p_str)
    if p.is_file():
        return p.resolve()
    for base in (proj, raw_out, cut_out, proj / "refs"):
        rel = base / p_str
        if rel.is_file():
            return rel.resolve()
    return None


def extract_transparent_cutout(src_img: pathlib.Path, out_png: pathlib.Path) -> tuple[bool, str]:
    """Android-first transparent RGBA cutout extraction:
    - Primary cross-platform (Android Termux / Linux / Windows): pure-Python `core/key.py` chroma-key unmixing
    - Optional macOS accelerator: Apple Vision `scripts/matte_cut.sh` when running on Darwin (non-mobile).
    """
    if not IS_ANDROID and platform.system() == "Darwin" and matte_script.is_file():
        proc = subprocess.run(
            ["bash", str(matte_script), str(src_img), str(out_png)],
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0 and out_png.is_file() and out_png.stat().st_size > 1024:
            return True, "apple-vision-rgba"
    # Primary Android / cross-platform keyer (zero macOS dependencies!)
    if key_script.is_file():
        proc = subprocess.run(
            [sys.executable, str(key_script), str(src_img), str(out_png)],
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0 and out_png.is_file() and out_png.stat().st_size > 1024:
            return True, "android-native-key-rgba"
    shutil.copy2(src_img, out_png)
    return False, "matte unavailable; copied raw RGB"


async def generate_one(
    item_id: str,
    prompt: str,
    aspect: str,
    ref_paths: list[str],
    role_title: str,
    transparent: bool = False,
    allow_text: bool = False,
    dna_notes: list[str] | None = None,
) -> dict:
    raw_target = raw_out / f"{item_id}.png"
    final_target = (cut_out / f"{item_id}.png") if transparent else raw_target
    if final_target.is_file() and final_target.stat().st_size > 2048:
        ckpt["completed"][item_id] = str(final_target)
        return {"id": item_id, "status": "cached", "path": str(final_target)}

    ref_block = ""
    valid_refs = [p for p in ref_paths if p and pathlib.Path(p).is_file()]
    if valid_refs:
        ref_lines = "\n".join(f"  - {p}" for p in valid_refs)
        ref_block = (
            "\nMANDATORY VISUAL & CHARACTER CONSISTENCY REFERENCES (match exact facial identity, proportions, "
            "hair, outfit colors, lighting, color palette, material finish, and art direction):\n"
            + ref_lines
            + "\n"
        )

    dna_block = ""
    if dna_notes:
        dna_lines = "\n".join(f"  - {d}" for d in dna_notes if d)
        if dna_lines:
            dna_block = (
                "\nIMMUTABLE CHARACTER DNA FINGERPRINT (NEVER alter face, age, hair, or outfit):\n"
                + dna_lines
                + "\n"
            )

    pal_block = f"\nLOCKED COLOR PALETTE / STYLE LOCK: {palette_lock}\n" if palette_lock else ""

    if transparent:
        if not IS_ANDROID and platform.system() == "Darwin" and matte_script.is_file():
            bg_spec = "a pure, flat, uniform solid dark-neutral studio backdrop (#0B0F1A, zero gradients, zero checkerboard, zero cast shadows)"
        else:
            bg_spec = "a pure, flat, uniform solid #FF00FF chroma-key magenta backdrop (zero gradients, zero cast shadows)"
        framing_rules = (
            f"Strict isolation rules: Render ONLY the single isolated hero object/character/sprite/sticker centered "
            f"with generous 15% clean margin on ALL sides against {bg_spec}, zero watermarks, zero text, "
            f"so background removal extracts razor-clean transparent alpha edges."
        )
    else:
        text_rule = (
            "Allow only explicitly requested emblem letters; ZERO watermarks or stray text."
            if allow_text
            else "ZERO text, ZERO letters, ZERO watermarks, ZERO logos, ZERO UI inside the image."
        )
        framing_rules = (
            f"Strict rules: {text_rule} Full-bleed richly detailed artwork with cinematic depth, lighting, "
            f"and intentional negative space for motion-graphics typography."
        )

    full_prompt = (
        f"Generate ONE ultra-premium studio-grade image saved as PNG/JPG.\n"
        f"Target aspect ratio: {aspect}.\n"
        f"{framing_rules}\n"
        f"{pal_block}{ref_block}{dna_block}\n"
        f"ART DIRECTION & CINEMATOGRAPHER BRIEF:\n{prompt}\n\n"
        f"Return the exact absolute file path of the saved image in `saved_path`."
    )

    last_err = "unknown error"
    for attempt in range(max_retries + 1):
        try:
            res = await agent(full_prompt, RESULT_SCHEMA, role=role_title, type_name="image-generator")
            src = pathlib.Path(res.get("saved_path", ""))
            if res.get("status") == "ok" and src.is_file() and src.stat().st_size > 1024:
                shutil.copy2(src, raw_target)
                if transparent:
                    ok_m, note_m = await asyncio.to_thread(extract_transparent_cutout, raw_target, final_target)
                    ckpt["completed"][item_id] = str(final_target)
                    ckpt["failed"].pop(item_id, None)
                    save_checkpoint()
                    return {"id": item_id, "status": "ok", "path": str(final_target), "raw": str(raw_target),
                            "transparent": ok_m, "note": note_m}
                ckpt["completed"][item_id] = str(raw_target)
                ckpt["failed"].pop(item_id, None)
                save_checkpoint()
                return {"id": item_id, "status": "ok", "path": str(raw_target)}
            last_err = res.get("note") or f"invalid output path: {src}"
        except Exception as e:
            last_err = str(e)

        if attempt < max_retries:
            wait_s = 2.0 * (2 ** attempt)
            log(f"Retry {attempt + 1}/{max_retries} for {item_id} after {wait_s:.0f}s ({last_err[:80]})")
            await asyncio.sleep(wait_s)

    ckpt["failed"][item_id] = last_err
    save_checkpoint()
    return {"id": item_id, "status": "failed", "error": last_err}


t_start = time.time()

# =============================================================================
# PHASE 1: LOCK MASTER STYLE ANCHOR + CHARACTER / SUBJECT REFERENCE CARDS
# =============================================================================
phase("1. Master Style Anchor & Character Reference Lock")
anchor_path = None
style_anchor = spec.get("style_anchor")
if isinstance(style_anchor, dict):
    existing_anchor = resolve_existing_path(style_anchor.get("source", ""))
    if existing_anchor:
        anchor_path = str(existing_anchor)
        log(f"Using existing Style Anchor -> {anchor_path}")
    elif style_anchor.get("prompt"):
        aid = style_anchor.get("id", "style-anchor-01")
        r = await generate_one(
            aid,
            style_anchor["prompt"],
            style_anchor.get("aspect", default_aspect),
            [],
            f"Style Anchor ({aid})",
            transparent=bool(style_anchor.get("transparent", False)),
            allow_text=bool(style_anchor.get("allow_text", False)),
        )
        if r["status"] in ("ok", "cached"):
            anchor_path = r["path"]
            log(f"Style anchor locked -> {anchor_path}")
        else:
            log(f"WARN: style anchor failed: {r.get('error')}")

char_ref_map: dict[str, str] = {}
char_dna_map: dict[str, str] = {}
char_alias_map: dict[str, list[str]] = {}
char_refs = spec.get("character_refs") or []
primary_char_id = char_refs[0]["id"] if char_refs else None
if char_refs:
    sem_c = asyncio.Semaphore(min(concurrency, len(char_refs)))

    async def _prep_char(c):
        cid = c["id"]
        dna = (c.get("dna") or c.get("character_dna_fingerprint") or c.get("prompt") or "").strip()
        if dna:
            char_dna_map[cid] = f"{cid}: {dna}"
        aliases = [cid.lower()]
        for a_tok in [c.get("name", ""), *(c.get("aliases") or [])]:
            if a_tok and str(a_tok).strip():
                aliases.append(str(a_tok).strip().lower())
        char_alias_map[cid] = list(dict.fromkeys(aliases))
        existing = resolve_existing_path(c.get("source", ""))
        if existing:
            return cid, {"id": cid, "status": "existing", "path": str(existing)}
        async with sem_c:
            refs = [anchor_path] if anchor_path else []
            for extra in (c.get("refs") or []):
                ep = resolve_existing_path(extra)
                if ep:
                    refs.append(str(ep))
            # Enforce single continuous 3/4 reference portrait (NEVER split turnaround collage!)
            c_prompt = (
                f"Single continuous 3/4 medium-close character reference portrait (NEVER a multi-panel split turnaround collage): "
                f"{c.get('prompt') or dna}"
            )
            r = await generate_one(
                cid,
                c_prompt,
                c.get("aspect", "1:1"),
                refs,
                f"Character Ref ({cid})",
                transparent=bool(c.get("transparent", False)),
                allow_text=bool(c.get("allow_text", False)),
                dna_notes=[char_dna_map[cid]] if cid in char_dna_map else None,
            )
            return cid, r

    char_results = await asyncio.gather(*(_prep_char(c) for c in char_refs), return_exceptions=True)
    for item in char_results:
        if isinstance(item, tuple):
            cid, r = item
            if r.get("status") in ("ok", "cached", "existing") and r.get("path"):
                char_ref_map[cid] = r["path"]
    log(f"Character/Subject refs locked: {len(char_ref_map)}/{len(char_refs)} (Android={IS_ANDROID})")

# Recurring Location Master Plates (Phase 1 Lock — keeps repeated rooms/places identical across long videos)
loc_ref_map: dict[str, str] = {}
loc_alias_map: dict[str, list[str]] = {}
loc_refs = spec.get("location_refs") or []
if loc_refs:
    sem_l = asyncio.Semaphore(min(concurrency, len(loc_refs)))

    async def _prep_loc(loc):
        lid = loc["id"]
        aliases = [lid.lower()]
        for a_tok in [loc.get("name", ""), *(loc.get("aliases") or [])]:
            if a_tok and str(a_tok).strip():
                aliases.append(str(a_tok).strip().lower())
        loc_alias_map[lid] = list(dict.fromkeys(aliases))
        existing = resolve_existing_path(loc.get("source", ""))
        if existing:
            return lid, {"id": lid, "status": "existing", "path": str(existing)}
        async with sem_l:
            refs = [anchor_path] if anchor_path else []
            l_prompt = (
                "Master establishing environment plate (empty reusable location anchor — clear walls, lighting, "
                f"and layout for scene continuity across chapters): {loc.get('prompt') or loc.get('name') or lid}"
            )
            r = await generate_one(
                lid,
                l_prompt,
                loc.get("aspect", default_aspect),
                refs,
                f"Location Ref ({lid})",
                transparent=False,
                allow_text=False,
            )
            return lid, r

    loc_results = await asyncio.gather(*(_prep_loc(loc) for loc in loc_refs), return_exceptions=True)
    for item in loc_results:
        if isinstance(item, tuple):
            lid, r = item
            if r.get("status") in ("ok", "cached", "existing") and r.get("path"):
                loc_ref_map[lid] = r["path"]
    log(f"Location/Scene refs locked: {len(loc_ref_map)}/{len(loc_refs)}")

# =============================================================================
# PHASE 2: CONTINUOUS SLIDING-CONCURRENCY LOOP (10 TO 1,000+ SHOTS)
# =============================================================================
shots = spec.get("shots") or []
pending = [
    s for s in shots
    if not ((cut_out if s.get("transparent") else raw_out) / f"{s['id']}.png").is_file()
]
cached_n = len(shots) - len(pending)
phase(f"2. Anti-Gravity Continuous Bulk Loop ({len(pending)} pending / {len(shots)} total @ {concurrency} workers)")
log(f"Total shots: {len(shots)} | Cached: {cached_n} | Pending: {len(pending)} | Workers: {concurrency}")

sem = asyncio.Semaphore(concurrency)
done_count = cached_n
ok_new = 0
fail_new = 0


async def _run_shot(s: dict) -> dict:
    global done_count, ok_new, fail_new
    async with sem:
        refs: list[str] = []
        dna_notes: list[str] = []
        if anchor_path and not s.get("skip_style_anchor"):
            refs.append(anchor_path)
        matched_cids: list[str] = []
        matched_lids: list[str] = []
        for rid in (s.get("refs") or []):
            if rid in char_ref_map:
                if char_ref_map[rid] not in refs:
                    refs.append(char_ref_map[rid])
                matched_cids.append(rid)
            elif rid in loc_ref_map:
                if loc_ref_map[rid] not in refs:
                    refs.append(loc_ref_map[rid])
                matched_lids.append(rid)
            else:
                ep = resolve_existing_path(rid)
                if ep and str(ep) not in refs:
                    refs.append(str(ep))
        # Auto-detect recurring characters and locations mentioned in the shot prompt so continuity NEVER drops!
        p_low = str(s.get("prompt") or "").lower()
        for cid, aliases in char_alias_map.items():
            if cid in matched_cids or cid not in char_ref_map:
                continue
            if any(al in p_low for al in aliases):
                refs.append(char_ref_map[cid])
                matched_cids.append(cid)
        if not s.get("transparent"):
            for lid, aliases in loc_alias_map.items():
                if lid in matched_lids or lid not in loc_ref_map:
                    continue
                if any(al in p_low for al in aliases):
                    refs.append(loc_ref_map[lid])
                    matched_lids.append(lid)
        # Optional protagonist default lock if manifest enables auto_attach_primary and shot has no explicit skip
        if not matched_cids and primary_char_id and spec.get("auto_attach_primary") and not s.get("no_character"):
            if primary_char_id in char_ref_map:
                refs.append(char_ref_map[primary_char_id])
                matched_cids.append(primary_char_id)
        for cid in matched_cids:
            if cid in char_dna_map:
                dna_notes.append(char_dna_map[cid])

        r = await generate_one(
            s["id"],
            s["prompt"],
            s.get("aspect", default_aspect),
            refs,
            f"Shot {s['id']}",
            transparent=bool(s.get("transparent", False)),
            allow_text=bool(s.get("allow_text", False)),
            dna_notes=dna_notes or None,
        )
        done_count += 1
        if r["status"] in ("ok", "cached"):
            ok_new += 1
        else:
            fail_new += 1

        if done_count % 5 == 0 or done_count == len(shots):
            elapsed = max(0.1, time.time() - t_start)
            rate = ok_new / (elapsed / 60.0) if ok_new else 0.0
            log(f"Progress: {done_count}/{len(shots)} ({ok_new} ok, {fail_new} failed | {rate:.1f} imgs/min)")
        return r


if pending:
    await asyncio.gather(*(_run_shot(s) for s in pending), return_exceptions=True)

save_checkpoint()
elapsed_total = round(time.time() - t_start, 1)

summary = {
    "engine": "antigravity-bulk-loop",
    "project": str(proj),
    "style_anchor": anchor_path,
    "character_refs": char_ref_map,
    "location_refs": loc_ref_map,
    "concurrency": concurrency,
    "total_shots": len(shots),
    "cached_before_run": cached_n,
    "generated_ok": ok_new,
    "failed": fail_new,
    "elapsed_sec": elapsed_total,
    "raw_dir": str(raw_out),
    "cut_dir": str(cut_out),
    "checkpoint": str(ckpt_path),
}
print(json.dumps(summary, indent=2))
