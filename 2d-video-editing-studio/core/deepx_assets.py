#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""deepx_assets.py -- ELEMENTS.tsv -> elements/raw/ through the built-in DeepX Google Flow engine
(default, $0) or optional direct Nano Banana 3 Gemini API (`--provider gemini-api`).

Calls this plugin's own MCP tool `studio_generate_assets` (AntiGem plugin host, port 8865), which
checks the Google login, generates every missing asset in Agent Mode or Standard mode, re-sends
blocked prompts through Agent Mode on an "unusual activity / extension" error, and writes
elements/raw/<name>.<ext>. Nothing is ever pasted into Google Flow by hand.

USAGE (inside a project folder):
    python studio.py generate --mode agent        # with Google Flow Agent Mode (<=24 prompts per part)
    python studio.py generate --mode standard     # without Agent Mode (auto Agent fallback)
    python studio.py generate --status            # done / missing, no generation
    python studio.py generate --mode agent --regen bg_city ct_rifle
    python studio.py generate --provider gemini-api --resolution 2k --thinking-level High
Exit code 3 = the agent must ask the user (generation mode) or the user must sign in to Google.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import re
import shutil
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Sequence, Tuple

EXT_ID = os.environ.get("DEEPX_PLUGIN_ID", "2d-video-editing-studio")
MCP_URL = os.environ.get("DEEPX_MCP_URL", f"http://127.0.0.1:8865/mcp?extension={EXT_ID}")
DEFAULT_MODEL = "Nano Banana 3"
MODEL_FALLBACK_LADDER = ("Nano Banana 3", "Nano Banana Pro", "Nano Banana 2.1")
IMG_EXTS = (".png", ".jpg", ".jpeg", ".webp")
MIN_ASSET_BYTES = 1024


def get_device_id() -> Optional[str]:
    """Read AntiGem/Flow device ID strictly from environment variables (never hardcoded)."""
    val = (os.environ.get("ANTIGEM_DEVICE_ID") or os.environ.get("FLOW_DEVICE_ID") or "").strip()
    return val or None


DEVICE_ID: Optional[str] = get_device_id()


def _normalize_thinking_level(level: str) -> str:
    lv = str(level or "Medium").strip().lower()
    if lv in ("low", "minimal", "min"):
        return "Low"
    if lv in ("high", "hi", "max"):
        return "High"
    return "Medium"


def _normalize_resolution(res: str) -> str:
    r = str(res or "2k").strip().lower()
    if r in ("1k", "2k", "4k", "8k"):
        return r
    return "2k"


def _mcp_url() -> str:
    ext = os.environ.get("DEEPX_PLUGIN_ID", EXT_ID)
    return os.environ.get("DEEPX_MCP_URL", f"http://127.0.0.1:8865/mcp?extension={ext}")


def call(
    tool: str,
    args: Dict[str, Any],
    timeout: int = 200,
    retries: int = 3,
    backoff: float = 1.0,
) -> Dict[str, Any]:
    """Invoke a DeepX MCP tool over the local AntiGem bridge with transient network retries."""
    dev_id = get_device_id()
    if not dev_id:
        raise RuntimeError(
            "ANTIGEM_DEVICE_ID / FLOW_DEVICE_ID is not set in the environment. "
            "Export ANTIGEM_DEVICE_ID to call the local DeepX HTTP bridge, or invoke the "
            "MCP tool `studio_generate_assets` directly from AntiGem."
        )
    body = json.dumps({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "tools/call",
        "params": {"name": tool, "arguments": args},
    }).encode("utf-8")
    url = _mcp_url()
    last_err: Optional[Exception] = None
    attempts = max(1, int(retries))

    for attempt in range(attempts):
        req = urllib.request.Request(
            url,
            data=body,
            headers={"X-Device-Id": dev_id, "Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read().decode("utf-8")
            resp = json.loads(raw)
            break
        except urllib.error.HTTPError as e:
            last_err = e
            # Retry only on 5xx / 429 transient server errors; fail fast on 4xx client errors
            if e.code in (429, 500, 502, 503, 504) and attempt + 1 < attempts:
                time.sleep(backoff * (2 ** attempt))
                continue
            raise RuntimeError(f"HTTP {e.code} from DeepX bridge: {e.reason}") from e
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            last_err = e
            if attempt + 1 < attempts:
                time.sleep(backoff * (2 ** attempt))
                continue
            raise RuntimeError(f"DeepX bridge network error after {attempts} attempt(s): {e}") from e
        except ValueError as e:
            raise RuntimeError(f"Invalid JSON response from DeepX bridge: {e}") from e
    else:
        raise RuntimeError(f"DeepX bridge failed: {last_err}")

    if not isinstance(resp, dict):
        raise RuntimeError(f"Unexpected MCP response payload: {type(resp).__name__}")
    if "error" in resp:
        raise RuntimeError(resp["error"])
    res = resp.get("result") or {}
    text = "".join(c.get("text", "") for c in res.get("content", []) if isinstance(c, dict))
    try:
        data = json.loads(text) if text else {}
    except ValueError:
        data = {"text": text}
    if res.get("isError"):
        raise RuntimeError(data.get("error") if isinstance(data, dict) else text)
    if not isinstance(data, dict):
        return {"result": data}
    return data


def _scan_dir_images(directory: str) -> Dict[str, str]:
    """Case-insensitive image index `{stem: full_path}` skipping 0-byte / stub files (<= 1024B)."""
    found: Dict[str, str] = {}
    if not os.path.isdir(directory):
        return found
    try:
        entries = sorted(os.scandir(directory), key=lambda e: e.name)
    except OSError:
        return found
    for entry in entries:
        if not entry.is_file():
            continue
        stem, ext = os.path.splitext(entry.name)
        if ext.lower() not in IMG_EXTS:
            continue
        try:
            if entry.stat().st_size <= MIN_ASSET_BYTES:
                continue
        except OSError:
            continue
        found.setdefault(stem, entry.path)
    return found


def find_existing_asset(name: str, project_dir: str = ".") -> Optional[str]:
    """Locate an existing non-stub asset for `name` in elements/cut/ or elements/raw/ (case-insensitive)."""
    for sub in ("elements/cut", "elements/raw"):
        idx = _scan_dir_images(os.path.join(project_dir, sub))
        if name in idx:
            return idx[name]
    return None


def read_elements_tsv(elements: str) -> List[Dict[str, str]]:
    """Read ELEMENTS.tsv cleanly, skipping blank rows, missing names, and `kind == 'video'`."""
    out: List[Dict[str, str]] = []
    with open(elements, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t")
        for row in reader:
            if not row:
                continue
            clean = {
                str(k).strip(): str(v).strip()
                for k, v in row.items()
                if k is not None and v is not None
            }
            if not any(clean.values()):
                continue
            if clean.get("kind", "").lower() == "video":
                continue
            name = clean.get("name") or clean.get("id") or ""
            if not name:
                continue
            clean["name"] = name
            out.append(clean)
    return out


def detect_duplicates(raw_dir: str = "elements/raw", warn: bool = True) -> Dict[str, List[str]]:
    """Scan `raw_dir` for identical MD5 hashes across distinct asset files and warn on duplicate tiles."""
    if not os.path.isdir(raw_dir):
        return {}
    by_md5: Dict[str, List[str]] = {}
    for entry in sorted(os.scandir(raw_dir), key=lambda e: e.name):
        if not entry.is_file():
            continue
        _, ext = os.path.splitext(entry.name)
        if ext.lower() not in IMG_EXTS:
            continue
        try:
            if entry.stat().st_size <= MIN_ASSET_BYTES:
                continue
        except OSError:
            continue
        h = hashlib.md5()
        with open(entry.path, "rb") as fh:
            for chunk in iter(lambda: fh.read(65536), b""):
                h.update(chunk)
        by_md5.setdefault(h.hexdigest(), []).append(entry.name)

    dups = {digest: names for digest, names in by_md5.items() if len(names) > 1}
    if dups and warn:
        print(f"⚠ Duplicate image tile warning in {raw_dir}:")
        for digest, names in dups.items():
            stems = [os.path.splitext(n)[0] for n in names]
            print(
                f"  · MD5 {digest[:10]} shared by {len(names)} files: {', '.join(names)} "
                f"(rerun with --regen {' '.join(stems[1:])})"
            )
    return dups


def status(elements: str, project_dir: str = ".") -> None:
    rows = read_elements_tsv(elements)
    cut_idx = _scan_dir_images(os.path.join(project_dir, "elements/cut"))
    raw_idx = _scan_dir_images(os.path.join(project_dir, "elements/raw"))
    names = [r["name"] for r in rows]
    missing = [n for n in names if n not in cut_idx and n not in raw_idx]
    print(f"{len(names)} images: {len(names) - len(missing)} done, {len(missing)} missing")
    for n in missing[:40]:
        print("  · " + n)
    detect_duplicates(os.path.join(project_dir, "elements/raw"), warn=True)


def _load_nano_banana():
    here = os.path.dirname(os.path.abspath(__file__))
    if here not in sys.path:
        sys.path.insert(0, here)
    import nano_banana as nb  # noqa: E402
    return nb


def _resolve_provider(requested: str, allow_paid_api: bool = False) -> str:
    req = str(requested or "flow").strip().lower()
    if req == "gemini-api":
        return "gemini-api"
    if req == "auto":
        nb = _load_nano_banana()
        caps = nb.capabilities()
        env_opt_in = (
            os.environ.get("USE_GEMINI_API", "").strip().lower() in ("1", "true", "yes", "on")
            or os.environ.get("DEEPX_USE_GEMINI_API", "").strip().lower() in ("1", "true", "yes", "on")
        )
        if caps.get("direct_api_ready") and (allow_paid_api or env_opt_in):
            return "gemini-api"
        if caps.get("direct_api_ready") and not (allow_paid_api or env_opt_in):
            print(
                "ℹ --provider auto: Gemini API is available, staying on free DeepX Google Flow ($0) "
                "until opted in via --allow-paid-api or USE_GEMINI_API=1."
            )
    return "flow"


def _row_is_transparent(row: Dict[str, str]) -> bool:
    raw = str(row.get("transparent", "")).strip().lower()
    if raw in ("1", "true", "yes"):
        return True
    if raw in ("0", "false", "no"):
        return False
    # For direct Gemini API, props/sheets default to native transparent PNG unless prompt requests magenta
    kind = row.get("kind", "").lower()
    prompt_l = row.get("prompt", "").lower()
    if kind in ("prop", "sheet") and "#ff00ff" not in prompt_l and "0xff00ff" not in prompt_l:
        return True
    return False


def generate_via_gemini_api(
    elements: str,
    project_dir: str = ".",
    only: Optional[Sequence[str]] = None,
    regen: Optional[Sequence[str]] = None,
    style_lock: Optional[str] = None,
    thinking_level: str = "Medium",
    resolution: str = "2k",
    model: Optional[str] = None,
) -> int:
    """Route asset generation cleanly through `core/nano_banana.py` `NanoBanana3Client`."""
    nb = _load_nano_banana()
    caps = nb.capabilities()
    if not caps.get("direct_api_ready"):
        print(
            "✗ Direct Gemini API (`gemini-nano-banana-3`) is not ready: "
            f"has_key={caps.get('direct_api_has_key')}, google-genai={caps.get('direct_api_sdk_version')} "
            "(requires GEMINI_API_KEY and google-genai >= 3.8.0). Use default `--provider flow` ($0) instead.",
            file=sys.stderr,
        )
        return 1

    rows = read_elements_tsv(elements)
    only_set = set(only or [])
    regen_set = set(regen or [])
    if only_set:
        rows = [r for r in rows if r["name"] in only_set]

    raw_dir = os.path.join(project_dir, "elements/raw")
    os.makedirs(raw_dir, exist_ok=True)
    for n in regen_set:
        for ext in IMG_EXTS:
            for cand in (os.path.join(raw_dir, n + ext), os.path.join(raw_dir, n + ext.upper())):
                if os.path.isfile(cand):
                    os.remove(cand)

    pending: List[Dict[str, str]] = []
    twins: List[Tuple[str, str]] = []
    leader_by_key: Dict[str, str] = {}
    for r in rows:
        name = r["name"]
        prompt = r.get("prompt", "").strip()
        if not prompt:
            continue
        if name not in regen_set and find_existing_asset(name, project_dir):
            continue
        ar = r.get("aspect_ratio") or ("16:9" if r.get("kind") == "bg" else "1:1")
        ref = r.get("ref", "")
        trans = _row_is_transparent(r)
        key = f"{ar}|{ref}|{trans}|{prompt}"
        if key in leader_by_key:
            twins.append((name, leader_by_key[key]))
            continue
        leader_by_key[key] = name
        pending.append(r)

    if not pending and not twins:
        print(f"✓ All {len(rows)} assets already exist in elements/ — zero API calls.")
        detect_duplicates(raw_dir, warn=True)
        return 0

    def _split_refs(val: str) -> List[str]:
        return [tok.strip() for tok in re.split(r"[,|;]+", str(val or "")) if tok.strip()]

    pending_names = {r["name"] for r in pending}
    phase1 = [r for r in pending if not any(ref in pending_names for ref in _split_refs(r.get("ref", "")))]
    phase2 = [r for r in pending if any(ref in pending_names for ref in _split_refs(r.get("ref", "")))]

    api_model = nb.API_DEFAULT_MODEL
    if model and str(model).lower().startswith("gemini-"):
        api_model = str(model)

    client = nb.NanoBanana3Client()
    saved = 0
    failed: List[str] = []

    for phase in (phase1, phase2):
        for r in phase:
            name = r["name"]
            prompt = r["prompt"].strip()
            if style_lock and style_lock not in prompt:
                prompt = f"{prompt} Style lock: {style_lock}"
            ar = r.get("aspect_ratio") or ("16:9" if r.get("kind") == "bg" else "1:1")
            refs: List[str] = []
            for ref_name in _split_refs(r.get("ref", "")):
                ref_path = find_existing_asset(ref_name, project_dir) or (ref_name if os.path.isfile(ref_name) else None)
                if ref_path and ref_path not in refs:
                    refs.append(ref_path)
            row_think = r.get("thinking_level") or thinking_level
            row_res = (r.get("resolution") or resolution or "2k").upper()
            trans = _row_is_transparent(r)
            out_path = os.path.join(raw_dir, f"{name}.png")
            print(f"▶ [gemini-api] {name} ({ar}, {row_res}, thinking={row_think}, transparent={trans})", flush=True)
            try:
                client.generate(
                    prompt=prompt,
                    out_path=out_path,
                    aspect_ratio=ar,
                    image_size=row_res,
                    transparent=trans,
                    thinking_level=row_think,
                    references=refs or None,
                    model=api_model,
                )
                saved += 1
            except Exception as e:
                print(f"  ✗ {name} failed: {e}", file=sys.stderr)
                failed.append(name)

    for twin_name, leader_name in twins:
        src = find_existing_asset(leader_name, project_dir)
        if src:
            ext = os.path.splitext(src)[1].lower() or ".png"
            shutil.copy2(src, os.path.join(raw_dir, f"{twin_name}{ext}"))
            saved += 1
        else:
            failed.append(twin_name)

    detect_duplicates(raw_dir, warn=True)
    print(f"{'✓' if not failed else '⚠'} gemini-api saved {saved}/{len(pending) + len(twins)} asset(s) to elements/raw/")
    if failed:
        print("  missing: " + " ".join(failed[:40]))
    return 0 if not failed else 1


def main(argv: Optional[Sequence[str]] = None) -> None:
    ap = argparse.ArgumentParser(description="Generate ELEMENTS.tsv assets with the DeepX Google Flow engine or Gemini API")
    ap.add_argument("--elements", default="ELEMENTS.tsv")
    ap.add_argument("--mode", choices=["agent", "standard"], default=os.environ.get("FLOW_GENERATION_MODE") or None)
    ap.add_argument("--agent", action="store_true", help="same as --mode agent")
    ap.add_argument("--standard", action="store_true", help="same as --mode standard")
    ap.add_argument("--only", nargs="*")
    ap.add_argument("--regen", nargs="*")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--style-lock", dest="style_lock", default=None, help="Optional persistent style lock string")
    ap.add_argument("--thinking-level", dest="thinking_level", default="Medium", help="Low | Medium | High (default Medium)")
    ap.add_argument("--resolution", default="2k", help="1k | 2k (default 2k)")
    ap.add_argument("--max-wait", dest="max_wait", type=int, default=900, help="Maximum polling wait in seconds (default 900)")
    ap.add_argument(
        "--provider",
        choices=["flow", "gemini-api", "auto"],
        default=os.environ.get("DEEPX_PROVIDER") or "flow",
        help="Asset backend: flow (default, $0), gemini-api (direct NB3 API), or auto",
    )
    ap.add_argument("--allow-paid-api", action="store_true", help="Opt into paid Gemini API when using --provider auto")
    ap.add_argument("--status", action="store_true")
    a, _ = ap.parse_known_args(argv)

    if not os.path.exists(a.elements):
        sys.exit(f"Missing {a.elements} -- run `python studio.py prompts` first.")
    if a.status:
        status(a.elements)
        return

    thinking = _normalize_thinking_level(a.thinking_level)
    resolution = _normalize_resolution(a.resolution)
    provider = _resolve_provider(a.provider, allow_paid_api=a.allow_paid_api)

    if provider == "gemini-api":
        rc = generate_via_gemini_api(
            elements=a.elements,
            project_dir=os.path.abspath("."),
            only=a.only,
            regen=a.regen,
            style_lock=a.style_lock,
            thinking_level=thinking,
            resolution=resolution,
            model=a.model,
        )
        sys.exit(rc)

    mode = "agent" if a.agent else "standard" if a.standard else a.mode
    # 4-Tier Orderly Quota Fallback Ladder:
    #   Tier 1: Nano Banana 3 -> Tier 2: Nano Banana Pro -> Tier 3: Nano Banana 2.1 -> Tier 4: Anti-Gravity Agent Loop
    ladder = [a.model] + [m for m in MODEL_FALLBACK_LADDER if m != a.model]
    quota_hints = ("quota", "limit", "exhausted", "429", "capacity", "rate", "credit", "daily", "unavailable")
    final_done = False
    last_r: Dict[str, Any] = {}

    for tier_idx, tier_model in enumerate(ladder, 1):
        args: Dict[str, Any] = {
            "project_dir": os.path.abspath("."),
            "elements": a.elements,
            "model": tier_model,
            "thinking_level": thinking,
            "image_resolution": resolution,
            "wait_seconds": 20,
        }
        if mode:
            args["generation_mode"] = mode
        if a.style_lock:
            args["style_lock"] = a.style_lock
        if a.only:
            args["only"] = a.only
        if a.regen and tier_idx == 1:
            args["regen"] = a.regen

        try:
            r = call("studio_generate_assets", args)
        except Exception as e:
            err_s = str(e)
            if tier_idx < len(ladder) and any(k in err_s.lower() for k in quota_hints):
                print(f"⚠ Tier {tier_idx} ({tier_model}) hit limit ({err_s[:90]}) -> shifting to {ladder[tier_idx]}...", flush=True)
                continue
            print(f"⚠ Google Flow unavailable ({err_s[:120]}) -> preparing Tier 4 Anti-Gravity Agent Loop fallback...", flush=True)
            break

        if not isinstance(r, dict):
            sys.exit(f"Unexpected response from studio_generate_assets: {r!r}")
        if r.get("all_done"):
            print("✓ " + str(r.get("message", "All assets already exist.")))
            detect_duplicates("elements/raw", warn=True)
            return
        if r.get("action_required") == "LOGIN_REQUIRED":
            print("⚠ " + str(r.get("message", "Sign in to Google in the Flow tab, then run this again.")))
            sys.exit(3)
        if r.get("action_required") == "ASK_GENERATION_MODE":
            print(f"ASK_GENERATION_MODE: {r.get('question')}  -> rerun with --mode agent  or  --mode standard")
            sys.exit(3)

        job = r.get("job_id")
        if not job:
            err = str(r.get("error") or r.get("message") or r)
            if tier_idx < len(ladder):
                print(f"⚠ Tier {tier_idx} ({tier_model}) did not start ({err[:100]}) -> shifting to {ladder[tier_idx]}...", flush=True)
                continue
            last_r = r
            break

        print(f"▶ [Tier {tier_idx}: {tier_model}] {r.get('stage')}  (job {job})", flush=True)
        last = str(r.get("stage") or "")
        max_wait = max(1, int(a.max_wait))
        deadline = time.monotonic() + max_wait

        while r.get("status") not in ("done", "failed", "cancelled"):
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                sys.exit(
                    f"✗ Timed out waiting for DeepX job {job} after {max_wait}s "
                    f"(last stage: {last}). Rerun `python studio.py generate` to resume."
                )
            poll_wait = int(min(30, max(1, remaining)))
            try:
                polled = call("deepx_job_status", {"job_id": job, "wait_seconds": poll_wait}, timeout=poll_wait + 60)
            except Exception as e:
                sys.exit(f"✗ Lost contact while polling job {job}: {e}")
            if not isinstance(polled, dict) or not polled:
                sys.exit(f"✗ Empty status payload while polling job {job}")
            r = polled
            stage = str(r.get("stage") or "")
            if stage != last:
                last = stage
                print("  … " + last, flush=True)

        last_r = r
        done_ok = r.get("status") == "done" and not r.get("missing")
        print(("✓ " if done_ok else "⚠ ") + f"[{tier_model}] " + str(r.get("stage")))
        if done_ok:
            final_done = True
            break
        err_txt = str(r.get("error") or "")
        if tier_idx < len(ladder):
            print(f"↻ Shifting remaining assets from {tier_model} -> {ladder[tier_idx]} ({err_txt[:80]})", flush=True)

    detect_duplicates("elements/raw", warn=True)
    if final_done:
        sys.exit(0)

    # Tier 4 Automatic Handoff: Google Flow exhausted -> export manifest for Anti-Gravity Agent Continuous Loop
    try:
        import antigravity_loop
        mpath = antigravity_loop.build_manifest(os.path.abspath("."))
        studio_root = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
        print(
            "\nFALLBACK_TO_ANTIGRAVITY_LOOP: Google Flow tiers (Nano Banana 3 -> Pro -> 2.1) exhausted.\n"
            f"  Manifest ready: {mpath}\n"
            f"  Run via run_workflow -> ScriptPath: {os.path.join(studio_root, 'scripts', 'antigravity-bulk-loop.py')}\n"
            f"  Args: {{\"project\": \"{os.path.abspath('.')}\"}}"
        )
        sys.exit(4)
    except Exception:
        if last_r.get("error"):
            print("  error: " + str(last_r["error"]))
        if last_r.get("missing"):
            print("  missing: " + " ".join(str(x) for x in last_r["missing"][:40]))
        sys.exit(1)


if __name__ == "__main__":
    main()
