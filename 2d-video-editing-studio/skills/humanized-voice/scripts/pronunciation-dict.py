#!/usr/bin/env python3
"""
pronunciation-dict.py — Cartesia Sonic 3.6 Pronunciation Dictionary Manager & IPA Validator.

Manages studio/project pronunciations in me/voice/pronunciations.json and syncs them
to the Cartesia API (POST/PATCH/GET /pronunciation-dicts/) using Cartesia-Version: 2026-08-14
and Authorization: Bearer (API key loaded securely from CARTESIA_API_KEY, workspace .env,
or ~/.config/cartesia/env — never hardcoded or printed).

Subcommands:
  sync    Validate IPA + create/update studio pronunciation dictionary on Cartesia and save ID in me/voice/profile.json
  list    List all pronunciation dictionaries on the Cartesia account
  add     Add or update a word -> pronunciation rule locally and optionally --sync immediately
  show    Print local me/voice/pronunciations.json entries
  check   Validate all IPA <<...>> entries against Cartesia's exact Sonic 3.6 English 41-symbol inventory
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

API_BASE = "https://api.cartesia.ai"
API_VERSION = "2026-08-14"

MG_ROOT = Path(__file__).resolve().parents[3]
VOICE_DIR = (MG_ROOT / "audio" / "voice") if (MG_ROOT / "audio" / "voice").is_dir() else (MG_ROOT / "me" / "voice")
PRON_FILE = VOICE_DIR / "pronunciations.json"
PROFILE_FILE = VOICE_DIR / "profile.json"

# Exact Cartesia Sonic 3 / 3.5 / 3.6 English IPA 41-symbol inventory
SONIC3_EN_IPA = {
    # 24 consonants
    "p", "b", "t", "d", "k", "ɡ", "tʃ", "dʒ", "f", "v", "θ", "ð",
    "s", "z", "ʃ", "ʒ", "h", "m", "n", "ŋ", "l", "ɹ", "j", "w",
    # 15 vowels
    "i", "ɪ", "ɛ", "æ", "ɑ", "ɔ", "ʊ", "u", "ə", "ɝ",
    "eɪ", "aɪ", "ɔɪ", "aʊ", "oʊ",
    # 2 stress marks
    "ˈ", "ˌ",
}

LOOKALIKE_HINTS = {
    "g": "Use U+0261 script 'ɡ' instead of keyboard 'g'",
    "r": "Use U+0279 turned 'ɹ' instead of keyboard 'r'",
    "'": "Use U+02C8 stress 'ˈ' instead of apostrophe \"'\"",
    "ʌ": "Use 'ə' instead of 'ʌ'",
    "ɚ": "Use 'ɝ' instead of 'ɚ'",
    "ɾ": "Use 't' instead of flap 'ɾ'",
    "ː": "Remove length mark 'ː' (unsupported in Sonic 3 English IPA)",
}


def load_api_key(explicit: str | None = None) -> str:
    if explicit and explicit.strip():
        return explicit.strip()
    env_val = os.environ.get("CARTESIA_API_KEY", "").strip()
    if env_val:
        return env_val
    for cand in [MG_ROOT / ".env", Path.home() / ".config" / "cartesia" / "env"]:
        if cand.is_file():
            for line in cand.read_text(encoding="utf-8").splitlines():
                line = line.strip()
                if line.startswith("CARTESIA_API_KEY="):
                    val = line.split("=", 1)[1].strip().strip('"').strip("'")
                    if val:
                        return val
    sys.exit("pronunciation-dict: missing CARTESIA_API_KEY (set env var or ~/.config/cartesia/env)")


def api_request(method: str, path: str, key: str, payload: dict[str, Any] | None = None) -> Any:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(
        f"{API_BASE}{path}",
        data=data,
        headers={
            "Authorization": f"Bearer {key}",
            "Cartesia-Version": API_VERSION,
            "Content-Type": "application/json",
        },
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw.strip() else {}
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")
        sys.exit(f"pronunciation-dict: HTTP {e.code} on {method} {path}: {body[:400]}")


def validate_ipa_string(pron: str) -> list[str]:
    """Validate <<...|...>> blocks against Cartesia's Sonic 3.6 English IPA inventory."""
    errs = []
    for m in re.finditer(r"<<([^>]+)>>", pron):
        tokens = [t.strip() for t in m.group(1).split("|")]
        for tok in tokens:
            if not tok:
                errs.append(f"Empty IPA token in '{pron}'")
            elif tok not in SONIC3_EN_IPA:
                hint = LOOKALIKE_HINTS.get(tok, "not in Sonic 3.6 English IPA 41-symbol inventory")
                errs.append(f"Invalid IPA symbol '{tok}' in '{pron}' ({hint})")
        # Warn on ə|ɹ sequence
        for a, b in zip(tokens, tokens[1:]):
            if a == "ə" and b == "ɹ":
                errs.append(f"Never write 'ə|ɹ' in '{pron}'; use single symbol 'ɝ'")
    return errs


def validate_items(items: list[dict[str, Any]]) -> list[str]:
    errs = []
    seen_ci: dict[str, str] = {}
    for it in items:
        word = str(it.get("text", "")).strip()
        pron = str(it.get("pronunciation", "")).strip()
        cs = bool(it.get("case_sensitive", False))
        if not word or not pron:
            errs.append(f"Missing text or pronunciation in {it}")
            continue
        errs.extend(validate_ipa_string(pron))
        low = word.lower()
        if not cs and low in seen_ci:
            errs.append(f"Collision: '{word}' (case-insensitive) collides with '{seen_ci[low]}'")
        seen_ci[low] = word
    return errs


def sync_dictionary(key: str, pron_file: Path = PRON_FILE) -> dict[str, Any]:
    doc = json.loads(pron_file.read_text(encoding="utf-8"))
    name = doc.get("name", "studio-master-pronunciations")
    desc = doc.get("description", "")
    items = doc.get("items", [])

    errs = validate_items(items)
    if errs:
        for e in errs:
            print(f"[IPA ERROR] {e}", file=sys.stderr)
        sys.exit(f"pronunciation-dict: aborted sync due to {len(errs)} validation error(s)")

    # Check if dictionary already exists on Cartesia (by saved ID or name)
    profile = json.loads(PROFILE_FILE.read_text(encoding="utf-8")) if PROFILE_FILE.is_file() else {}
    saved_id = profile.get("pronunciation_dict_id")

    existing = api_request("GET", "/pronunciation-dicts/?limit=100", key).get("data", [])
    match = None
    for d in existing:
        if saved_id and d.get("id") == saved_id:
            match = d
            break
    if not match:
        for d in existing:
            if d.get("name") == name:
                match = d
                break

    if match:
        dict_id = match["id"]
        res = api_request(
            "PATCH",
            f"/pronunciation-dicts/{dict_id}",
            key,
            {"name": name, "items": items},
        )
        action = "updated"
    else:
        res = api_request(
            "POST",
            "/pronunciation-dicts/",
            key,
            {"name": name, "description": desc, "items": items},
        )
        dict_id = res["id"]
        action = "created"

    # Persist synced dictionary ID into me/voice/profile.json
    if PROFILE_FILE.is_file():
        profile["pronunciation_dict_id"] = dict_id
        profile["pronunciation_dict_name"] = name
        PROFILE_FILE.write_text(json.dumps(profile, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return {"action": action, "id": dict_id, "name": name, "items_count": len(items), "response": res}


def main() -> None:
    ap = argparse.ArgumentParser(description="Manage Cartesia Sonic 3.6 pronunciation dictionaries.")
    ap.add_argument("--api-key", default=None)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_sync = sub.add_parser("sync", help="Validate and sync local pronunciations.json to Cartesia API.")
    p_sync.add_argument("--file", default=str(PRON_FILE))

    sub.add_parser("list", help="List pronunciation dictionaries on your Cartesia account.")

    p_show = sub.add_parser("show", help="Show local pronunciation dictionary items.")
    p_show.add_argument("--file", default=str(PRON_FILE))

    p_check = sub.add_parser("check", help="Validate IPA syntax in local pronunciation dictionary.")
    p_check.add_argument("--file", default=str(PRON_FILE))

    p_add = sub.add_parser("add", help="Add or update a pronunciation entry locally (and optionally sync).")
    p_add.add_argument("text", help="Word or phrase to match")
    p_add.add_argument("pronunciation", help="Sounds-like text or Sonic 3.6 IPA <<...>>")
    p_add.add_argument("--case-sensitive", action="store_true")
    p_add.add_argument("--sync", action="store_true", help="Immediately sync to Cartesia API after adding")
    p_add.add_argument("--file", default=str(PRON_FILE))

    args = ap.parse_args()

    if args.cmd == "check":
        doc = json.loads(Path(args.file).read_text(encoding="utf-8"))
        errs = validate_items(doc.get("items", []))
        if errs:
            for e in errs:
                print(f"FAIL: {e}")
            sys.exit(1)
        print(f"PASS: {len(doc.get('items', []))} pronunciation item(s) validated cleanly.")
        return

    if args.cmd == "show":
        doc = json.loads(Path(args.file).read_text(encoding="utf-8"))
        for it in doc.get("items", []):
            cs = "CS" if it.get("case_sensitive") else "ci"
            print(f"  [{cs}] {it['text']} -> {it['pronunciation']}")
        print(f"Total: {len(doc.get('items', []))} rules")
        return

    if args.cmd == "add":
        pfile = Path(args.file)
        doc = json.loads(pfile.read_text(encoding="utf-8")) if pfile.is_file() else {"name": "studio-master-pronunciations", "items": []}
        errs = validate_ipa_string(args.pronunciation)
        if errs:
            sys.exit("\n".join(errs))
        items = [it for it in doc.get("items", []) if it["text"].lower() != args.text.lower()]
        items.append({
            "text": args.text,
            "pronunciation": args.pronunciation,
            "case_sensitive": bool(args.case_sensitive),
        })
        doc["items"] = items
        pfile.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"[pronunciation-dict] Saved '{args.text}' -> '{args.pronunciation}' ({len(items)} total)")
        if args.sync:
            key = load_api_key(args.api_key)
            res = sync_dictionary(key, pfile)
            print(f"[pronunciation-dict] {res['action'].upper()} on Cartesia: id={res['id']} ({res['items_count']} items)")
        return

    key = load_api_key(args.api_key)
    if args.cmd == "list":
        res = api_request("GET", "/pronunciation-dicts/?limit=100", key)
        data = res.get("data", [])
        print(f"Cartesia Pronunciation Dictionaries ({len(data)}):")
        for d in data:
            print(f"  - {d['id']} | {d['name']} | items={len(d.get('items') or [])} | access={d.get('access')}")
    elif args.cmd == "sync":
        res = sync_dictionary(key, Path(args.file))
        print(f"[pronunciation-dict] {res['action'].upper()} on Cartesia: id={res['id']} | name={res['name']} | items={res['items_count']}")


if __name__ == "__main__":
    main()
