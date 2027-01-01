"""
Private Local API Key Vault for CartoonX (`~/.cartoonx/credentials.json`).

Security & Zero-Leak Guarantees:
  1. Keys are stored ONLY on the user's local device under `~/.cartoonx/credentials.json`
     (or `$CARTOONX_CONFIG_DIR/credentials.json`), strictly OUTSIDE the plugin folder,
     project folder, `project_state.json`, and any git repository.
  2. POSIX directory permissions are restricted to `0700` and file permissions to `0600`
     (owner read/write only).
  3. Status/save helpers ALWAYS mask secrets (`sk_c••••9a2f`) and NEVER echo raw keys
     to terminal logs, JSON reports, or chat output.
  4. Once saved by a user, CartoonX auto-loads their key seamlessly across all future
     projects and sessions so the audience is NEVER asked repeatedly for the same key.
"""

from __future__ import annotations

import json
import os
import stat
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

PROVIDER_ENV_MAP: Dict[str, Tuple[str, ...]] = {
    "cartesia": ("CARTESIA_API_KEY",),
    "elevenlabs": ("ELEVENLABS_API_KEY", "XI_API_KEY"),
    "gemini": ("GEMINI_API_KEY", "GOOGLE_AI_STUDIO_API_KEY", "GOOGLE_API_KEY"),
    "openai": ("OPENAI_API_KEY",),
}

PROVIDER_ALIASES: Dict[str, str] = {
    "cartesia": "cartesia",
    "elevenlabs": "elevenlabs",
    "eleven": "elevenlabs",
    "xi": "elevenlabs",
    "gemini": "gemini",
    "google": "gemini",
    "google_ai_studio": "gemini",
    "aistudio": "gemini",
    "openai": "openai",
}


def normalize_provider(provider: str) -> str:
    key = str(provider or "").strip().lower()
    if key in PROVIDER_ALIASES:
        return PROVIDER_ALIASES[key]
    raise ValueError(f"Unsupported API key provider '{provider}'. Choose one of: {', '.join(PROVIDER_ENV_MAP.keys())}")


def get_credentials_path() -> Path:
    override = os.environ.get("CARTOONX_CONFIG_DIR", "").strip()
    base = Path(override).expanduser() if override else (Path.home() / ".cartoonx")
    return base / "credentials.json"


def mask_secret(secret: str) -> str:
    val = str(secret or "").strip()
    if not val:
        return ""
    if len(val) <= 8:
        return "••••"
    return f"{val[:4]}••••{val[-4:]}"


def _load_vault_raw() -> Dict[str, Any]:
    path = get_credentials_path()
    if not path.is_file():
        return {"schema": "cartoonx-local-vault/v1", "keys": {}, "preferences": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return {"schema": "cartoonx-local-vault/v1", "keys": {}, "preferences": {}}
        keys = data.get("keys") if isinstance(data.get("keys"), dict) else {}
        prefs = data.get("preferences") if isinstance(data.get("preferences"), dict) else {}
        return {"schema": "cartoonx-local-vault/v1", "keys": dict(keys), "preferences": dict(prefs)}
    except Exception:
        return {"schema": "cartoonx-local-vault/v1", "keys": {}, "preferences": {}}


def _write_vault_raw(payload: Dict[str, Any]) -> Path:
    path = get_credentials_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    if os.name != "nt":
        try:
            os.chmod(path.parent, stat.S_IRWXU)
        except OSError:
            pass
    tmp = path.with_suffix(".tmp")
    text = json.dumps(payload, indent=2, ensure_ascii=False) + "\n"
    if os.name != "nt":
        fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, stat.S_IRUSR | stat.S_IWUSR)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(text)
        except Exception:
            try:
                tmp.unlink()
            except OSError:
                pass
            raise
        try:
            os.chmod(tmp, stat.S_IRUSR | stat.S_IWUSR)
        except OSError:
            pass
    else:
        tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)
    if os.name != "nt":
        try:
            os.chmod(path, stat.S_IRUSR | stat.S_IWUSR)
        except OSError:
            pass
    return path


def get_api_key(provider: str) -> Tuple[str, str]:
    """
    Resolve an API key for `provider` returning `(key_value, source)` where `source`
    is `'env'`, `'saved_vault'`, or `'none'`.
    """
    norm = normalize_provider(provider)
    for env_name in PROVIDER_ENV_MAP[norm]:
        val = os.environ.get(env_name, "").strip()
        if val:
            return val, "env"
    vault = _load_vault_raw()
    saved = str((vault.get("keys") or {}).get(norm) or "").strip()
    if saved:
        return saved, "saved_vault"
    return "", "none"


def get_saved_default_voice(provider: str) -> str:
    norm = normalize_provider(provider)
    vault = _load_vault_raw()
    voices = (vault.get("preferences") or {}).get("default_voice")
    if isinstance(voices, dict):
        return str(voices.get(norm) or "").strip()
    return ""


def save_api_key(
    provider: str,
    api_key: str,
    default_voice: Optional[str] = None,
) -> Dict[str, Any]:
    """Save an API key privately under `~/.cartoonx/credentials.json` (`0600`) and return masked confirmation."""
    norm = normalize_provider(provider)
    clean_key = str(api_key or "").strip()
    if not clean_key:
        raise ValueError("API key cannot be empty.")
    vault = _load_vault_raw()
    vault.setdefault("keys", {})[norm] = clean_key
    if default_voice is not None and str(default_voice).strip():
        prefs = vault.setdefault("preferences", {})
        dv = prefs.setdefault("default_voice", {})
        if isinstance(dv, dict):
            dv[norm] = str(default_voice).strip()
    path = _write_vault_raw(vault)
    return {
        "saved": True,
        "provider": norm,
        "masked": mask_secret(clean_key),
        "default_voice": get_saved_default_voice(norm),
        "vault_path": str(path),
        "stored_locally_only": True,
    }


def clear_saved_credentials(provider: Optional[str] = None) -> Dict[str, Any]:
    """Delete one saved provider key or wipe the entire local credentials vault."""
    path = get_credentials_path()
    if provider:
        norm = normalize_provider(provider)
        vault = _load_vault_raw()
        existed = norm in (vault.get("keys") or {})
        (vault.get("keys") or {}).pop(norm, None)
        dv = (vault.get("preferences") or {}).get("default_voice")
        if isinstance(dv, dict):
            dv.pop(norm, None)
        if vault.get("keys") or (isinstance(dv, dict) and dv):
            _write_vault_raw(vault)
        elif path.exists():
            path.unlink()
        return {"cleared": True, "provider": norm, "existed": existed, "vault_path": str(path)}
    existed = path.exists()
    if existed:
        path.unlink()
    return {"cleared": True, "provider": "all", "existed": existed, "vault_path": str(path)}


def get_credentials_status() -> Dict[str, Any]:
    """Return strictly masked status of all voice API providers (NEVER returns raw keys)."""
    vault_path = get_credentials_path()
    providers: Dict[str, Dict[str, Any]] = {}
    for prov in PROVIDER_ENV_MAP:
        val, src = get_api_key(prov)
        providers[prov] = {
            "configured": bool(val),
            "source": src,
            "masked": mask_secret(val) if val else "",
            "saved_default_voice": get_saved_default_voice(prov),
        }
    return {
        "schema": "cartoonx-credentials-status/v1",
        "vault_path": str(vault_path),
        "vault_exists": vault_path.is_file(),
        "never_stored_in_repo": True,
        "providers": providers,
    }
