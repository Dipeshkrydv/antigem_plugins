# -*- coding: utf-8 -*-
"""3D Style registry & spec contract for 3D Video Editing Studio.

Auto-loads the 6 official 3D animation style packs from this folder and exposes:
  OFFICIAL, STYLES, SPECS, RECIPES, DESIGN, PLANS
  canonical(name), get(name), list_styles(), plan_for(name), lint_official()
"""
import importlib.util
import os
import re
import traceback

OFFICIAL = (
    "toon_short_3d",
    "cutaway_3d",
    "anatomy_3d",
    "psychology_3d",
    "documentary_3d",
    "movie_explain_3d",
    "mythology_3d",
    "anime_3d",
    "stickman_3d",
    "puppet_3d",
    "sticker_3d",
    "vox_3d",
    "doodle_3d",
    "noir_3d",
    "arcade_3d",
    "survival_3d",
    "blocky_story",
)

SPEC_FIELDS = ("PALETTE", "TYPE", "MOTION", "RECIPES", "DESIGN")
REQUIRED_TAGS = ("hook", "number", "compare", "outro")
USE_FOR_TAGS = {
    "hook", "fact", "number", "compare", "quote", "action", "person", "place",
    "object", "list", "chart", "revelation", "tension", "verdict", "outro", "climax", "transition"
}
PROMPT_KEYS = ("lock", "clarity", "medium", "lighting", "palette", "camera", "mood", "quality", "negative", "asset_medium")
BANNED_IN_PROMPTS = (
    "hindi", "casually explained", "alan becker", "vox", "johnny harris",
    "netflix", "nintendo", "mario", "pokemon", "sega", "disney", "pixar", "marvel", "roblox"
)

STYLES = {}
_CANON = {}
SPECS = {}
RECIPES = {}
DESIGN = {}
EXAMPLES = {}
PLANS = {}


def hex_rgb(hx):
    h = str(hx).lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


PALETTE_TO_LOOK = {
    "canvas": ("bg",),
    "ink": ("ink",),
    "muted": ("muted",),
    "accent1": ("accent",),
    "accent2": ("accent2",),
    "accent3": ("accent3",),
}


def canonical(name):
    return _CANON.get(name, name)


def _apply_palette(st, pal):
    look = st.setdefault("look", {})
    for role, keys in PALETTE_TO_LOOK.items():
        if role in pal:
            v = pal[role]
            rgb = hex_rgb(v["hex"] if isinstance(v, dict) else v)
            for k in keys:
                look[k] = rgb


def _load_modules():
    sdir = os.path.dirname(os.path.realpath(__file__))
    for fn in sorted(os.listdir(sdir)):
        if not fn.endswith(".py") or fn.startswith("_"):
            continue
        mod_name = fn[:-3]
        path = os.path.join(sdir, fn)
        try:
            spec = importlib.util.spec_from_file_location(f"studio3d_style_{mod_name}", path)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
        except Exception:
            print(f"⚠ styles/{fn}: failed to load\n{traceback.format_exc()}")
            continue
        if not hasattr(mod, "STYLE"):
            continue
        canon = getattr(mod, "NAME", mod_name)
        if hasattr(mod, "PALETTE"):
            _apply_palette(mod.STYLE, mod.PALETTE)
        STYLES[canon] = mod.STYLE
        _CANON[canon] = canon
        for al in getattr(mod, "ALIASES", ()):
            if al in OFFICIAL:
                continue
            STYLES[al] = mod.STYLE
            _CANON[al] = canon
        plan = {
            "beat_s": getattr(mod, "BEAT_S", 1.1),
            "mix": getattr(mod, "MIX", {"scene": 0.45, "asset": 0.35, "reuse": 0.10, "text": 0.10}),
            "menu": getattr(mod, "MENU", {"scene": [], "asset": []}),
            "accents": getattr(mod, "ACCENTS", []),
        }
        for k in [canon, *getattr(mod, "ALIASES", ())]:
            PLANS[k] = plan
            if hasattr(mod, "RECIPES"):
                RECIPES[k] = mod.RECIPES
            if hasattr(mod, "DESIGN"):
                DESIGN[k] = mod.DESIGN
            if hasattr(mod, "EXAMPLES"):
                EXAMPLES[k] = mod.EXAMPLES
            SPECS[k] = {
                "module": canon,
                "LABEL": getattr(mod, "LABEL", canon),
                "_defined": [f for f in SPEC_FIELDS if hasattr(mod, f)],
                **{f: getattr(mod, f) for f in ("PALETTE", "TYPE", "MOTION") if hasattr(mod, f)},
            }


_load_modules()


def get(name):
    key = canonical(name)
    if key not in STYLES:
        raise SystemExit(f"unknown 3D style {name!r}; choose one of: {', '.join(OFFICIAL)}")
    return STYLES[key]


def plan_for(name):
    return PLANS.get(canonical(name), {"beat_s": 1.1, "mix": {"scene": 0.45, "asset": 0.35, "reuse": 0.1, "text": 0.1}, "menu": {"scene": [], "asset": []}})


def list_styles():
    out = []
    for c in OFFICIAL:
        aliases = sorted({k for k, v in _CANON.items() if v == c and k != c})
        out.append((c, aliases))
    return out


def lint_official():
    probs = []
    for name in OFFICIAL:
        P = lambda m: probs.append((name, m))  # noqa: E731
        if name not in STYLES:
            P("not loaded")
            continue
        st, spec = STYLES[name], SPECS.get(name, {})
        missing = [f for f in SPEC_FIELDS if f not in spec.get("_defined", [])]
        if missing:
            P(f"module lacks {', '.join(missing)}")
        pal = spec.get("PALETTE", {})
        for role in ("canvas", "ink", "muted", "accent1", "accent2", "accent3"):
            if role not in pal:
                P(f"PALETTE has no {role!r}")
        pr = st.get("prompt", {})
        for k in PROMPT_KEYS:
            if not pr.get(k):
                P(f"prompt has no {k!r}")
        blob = " ".join(str(v) for v in pr.values()).lower()
        for bad in BANNED_IN_PROMPTS:
            if re.search(rf"\b{re.escape(bad)}\b", blob):
                P(f"prompt mentions banned brand/creator {bad!r}")
        rec = RECIPES.get(name, {})
        if len(rec) < 6:
            P(f"only {len(rec)} recipes (need 6+)")
        tags = {t for r in rec.values() for t in r.get("use_for", ())}
        for t in REQUIRED_TAGS:
            if t not in tags:
                P(f"no recipe tagged use_for {t!r}")
        for rn, r in rec.items():
            bad = [t for t in r.get("use_for", ()) if t not in USE_FOR_TAGS]
            if not r.get("use_for"):
                P(f"recipe {rn}: no use_for tags")
            if bad:
                P(f"recipe {rn}: unknown tags {bad}")
            if "shot" not in r and "layout" not in r:
                P(f"recipe {rn}: missing 'shot' or 'layout' spec")
        plan = PLANS.get(name, {})
        if abs(sum(plan.get("mix", {}).values()) - 1) > 0.05:
            P("MIX does not sum to 1")
    return probs
