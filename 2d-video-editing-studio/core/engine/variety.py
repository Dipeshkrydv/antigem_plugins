# -*- coding: utf-8 -*-
"""variety.py -- the Creative Director pass (V4.0).

Why it exists: earlier versions let the agent put a red rubber stamp in nearly every scene (CASE CLOSED, VERIFIED,
NO STRUGGLE, MASS CASUALTY, UNSOLVED ... 5-6 identical slams in one video). One motif repeated that often stops being
emphasis and starts looking cheap. This pass runs over the WHOLE edit before anything is drawn and makes design
decisions the way a senior editor would:

  * MOTIF BUDGET   every emphasis design has a per-video budget. The rubber stamp (the loudest one) is allowed
                   at most twice, and never in scenes closer than 3 apart. Every other "stamp" beat is re-designed
                   as a different emphasis family: seal / tape / scrawl / tab (core/engine/kit.py).
  * SCENE MOTIFS   editorial paper motifs (`kraft_tape` and `hand_oval`) are capped at max 2 per scene, with
                   `hand_oval` alternating red / yellow automatically so consecutive callouts stay distinct.
  * NO NEIGHBOURS  two consecutive emphasis beats never share a design; two consecutive kickers never share a
                   design; an entrance animation never repeats three times in a row; scene transitions rotate
                   through the style's own V4.0 vocabulary instead of one default.
  * STYLE TASTE    each of the 7 official styles (finance, vox, stickman, sticker, noir, doodle, arcade) ranks the
                   families, kickers, and transitions it prefers, so substitutions stay strictly on-genre.
  * RESPECT        anything the edit states explicitly ("design": "rubber", "enter": "pop", "transition": "flash")
                   is kept. It still counts against the budget, and `studio.py check` reports any overrun.

EDIT.json controls (all optional):
  "variety": {"auto": true,                       false = report only, change nothing
              "budget": {"rubber": 2, "seal": 1, "tape": 3, "scrawl": 3, "tab": 3},
              "scene_motif_cap": {"kraft_tape": 2, "hand_oval": 2},
              "rubber_gap": 3}                     scenes between two rubber stamps
"""
from __future__ import annotations

DEFAULT_BUDGET = {
    "rubber": 2, "stamp": 2, "seal": 1, "tape": 3, "scrawl": 3, "tab": 3,
    "burst": 2, "circle": 2, "underline": 2,
    "kraft_tape": 8, "hand_oval": 8,
}
DEFAULT_ACCENT_BUDGET = {"burst": 2, "circle": 2, "underline": 2, "kraft_tape": 8, "hand_oval": 8}
DEFAULT_SCENE_MOTIF_CAP = {"kraft_tape": 2, "hand_oval": 2}
HAND_OVAL_COLORS = ("red", "yellow")

# V4.0 style vocabularies: which emphasis designs each style reaches for first (first = signature hit)
TASTE = {
    "finance":     ["tab", "tape", "rubber", "seal", "scrawl"],
    "vox":         ["tape", "tab", "scrawl", "rubber", "seal"],
    "documentary": ["tape", "tab", "scrawl", "rubber", "seal"],
    "stickman":    ["scrawl", "tape", "tab", "seal", "rubber"],
    "noir":        ["rubber", "tab", "tape", "seal", "scrawl"],
    "doodle":      ["scrawl", "tape", "tab", "seal", "rubber"],
    "arcade":      ["seal", "stamp", "rubber", "tape", "scrawl", "tab"],
    # Specialty / legacy styles
    "cinematic":   ["tab", "tape", "rubber", "scrawl", "seal"],
    "box":         ["tape", "tab", "scrawl", "rubber", "seal"],
    "kinetic":     ["tape", "scrawl", "tab", "rubber", "seal"],
    "toon":        ["scrawl", "tape", "seal", "tab", "rubber"],
}
KICKERS = {
    "finance":     ["rule", "index", "bar", "bracket"],
    "vox":         ["rule", "index", "chip", "bar"],
    "documentary": ["rule", "index", "chip", "bar"],
    "stickman":    ["chip", "rule", "bracket"],
    "noir":        ["cinema_clean"],
    "doodle":      ["rule", "chip", "index"],
    "arcade":      ["bracket", "index", "chip"],
    # Specialty / legacy styles
    "cinematic":   ["cinema_clean"],
    "box":         ["chip", "index", "rule"],
    "kinetic":     ["index", "chip", "rule"],
    "toon":        ["chip", "rule", "bracket"],
}
TRANSITIONS = {
    "finance":     ["whip_paper", "smooth_zoom", "luma_wipe", "fade", "iris"],
    "vox":         ["whip_paper", "paper_slide", "smooth_zoom", "luma_wipe", "fade"],
    "documentary": ["whip_paper", "paper_slide", "smooth_zoom", "luma_wipe", "fade"],
    "stickman":    ["whip_paper", "paper_slide", "smooth_zoom", "slide"],
    "noir":        ["film_burn", "dip", "iris", "fade", "smooth_zoom", "luma_wipe"],
    "doodle":      ["whip_paper", "paper_slide", "fade", "smooth_zoom"],
    "arcade":      ["pixel_dissolve", "iris", "slide", "whip", "flash"],
    # Specialty / legacy styles
    "cinematic":   ["film_burn", "fade", "dip", "smooth_zoom", "iris_wipe", "luma_wipe"],
    "box":         ["whip_paper", "paper_slide", "smooth_zoom", "luma_wipe", "fade"],
    "kinetic":     ["whip", "smooth_zoom", "slide", "fade"],
    "toon":        ["paper_slide", "smooth_zoom", "whip", "fade"],
}
ENTRANCES = ["rise", "pop", "drop", "slide", "snap", "slide_l", "fade", "blur_focus", "punch_zoom", "glitch_snap"]


def _canon(style_name, look):
    s = (look.get("variety_style") or style_name or "noir").lower()
    return {
        "finance_doc": "finance", "finance_documentary": "finance", "finance_editorial": "finance",
        "wealth": "finance", "economy": "finance", "economics": "finance", "business": "finance",
        "money": "finance", "investing": "finance", "fintech": "finance", "pov_finance": "finance",
        "vox_documentary": "vox", "paper": "vox", "collage": "vox", "box_paper": "vox",
        "documentary": "vox",
        "stickman_hybrid": "stickman", "explainer": "stickman", "stick_figure": "stickman",
        "crime": "noir", "suspense": "noir", "truecrime": "noir", "suspense_crime": "noir",
        "thriller": "noir", "cinematic_doc": "noir", "documentary_cinema": "noir",
        "investigative": "noir", "history_doc": "noir", "geopolitics": "noir", "mystery": "noir",
        "hand_drawn": "doodle", "hand_drawn_doodle": "doodle", "crayon": "doodle",
        "sketchbook": "doodle", "whiteboard": "doodle",
        "retro": "arcade", "8bit": "arcade", "16bit": "arcade", "pixel": "arcade",
        "retro_arcade": "arcade", "retro_8bit": "arcade", "arcade_8bit": "arcade",
        "vhs": "arcade", "synthwave": "arcade", "retro_hybrid": "arcade", "crt": "arcade",
        "cute": "toon", "cartoon": "toon", "cute_toon": "toon",
    }.get(s, s)


def direct(spec, style_name, look):
    """Mutates the item dicts of spec['scenes'] in place (private keys: _family, _kv, _kidx, _enter, _oval_color;
    scene 'transition' only when the edit left it empty). Returns a report dict for `check`."""
    cfg = spec.get("variety", {}) or {}
    auto = cfg.get("auto", True)
    budget = dict(DEFAULT_BUDGET, **(cfg.get("budget") or {}))
    gap = int(cfg.get("rubber_gap", 3))
    st = _canon(style_name, look)
    taste = look.get("emphasis") or TASTE.get(st, TASTE["noir"])
    kick = look.get("kickers") or KICKERS.get(st, KICKERS["noir"])
    trans = look.get("transitions") or TRANSITIONS.get(st, [look.get("transition", "fade")])
    used = {f: 0 for f in budget}
    accent_budget = dict(DEFAULT_ACCENT_BUDGET, **(cfg.get("accent_budget") or {}))
    scene_motif_cap = dict(DEFAULT_SCENE_MOTIF_CAP, **(cfg.get("scene_motif_cap") or {}))
    oval_palette = tuple(cfg.get("hand_oval_colors") or HAND_OVAL_COLORS)
    burst_gap = int(cfg.get("burst_gap", 3))
    accent_used = {k: 0 for k in accent_budget}
    last_burst_scene = -99
    last_oval_color = None
    rep = {
        "emphasis": [], "redesigned": [], "over": [], "unknown": [], "kickers": [], "transitions": [],
        "entrances_varied": 0, "accents": [], "accents_dropped": [], "accents_redesigned": [],
        "accent_used": accent_used, "accent_budget": accent_budget,
        "motifs": [], "motif_over": [], "hand_oval_colors": [], "scene_motif_cap": scene_motif_cap,
    }
    last_fam, last_rubber_scene = None, -99
    last_kv = None
    enters = []
    chapter = 0
    for si, sc in enumerate(spec.get("scenes", [])):
        sid = sc.get("id", f"{si + 1:02d}")
        scene_motifs = {"kraft_tape": 0, "hand_oval": 0}
        if si and not sc.get("transition") and auto:
            sc["transition"] = trans[si % len(trans)]
        if si:
            rep["transitions"].append(sc.get("transition", look.get("transition")))
        for d in sc.get("items", []):
            t = d.get("type")
            if t == "stamp":
                fam = d.get("design") or d.get("family")
                if fam:
                    if fam not in budget:
                        rep["unknown"].append((sid, d.get("text", ""), fam))
                        fam = "rubber"
                else:
                    fam = "rubber"
                    if auto:
                        ok = [f for f in taste if used.get(f, 0) < budget.get(f, 0) and f != last_fam
                              and not (f == "rubber" and si - last_rubber_scene < gap)]
                        ok.sort(key=lambda f: (used.get(f, 0), taste.index(f)))     # spread designs, taste breaks ties
                        fam = ok[0] if ok else min(taste, key=lambda f: (f == last_fam, used.get(f, 0)))
                        if fam != "rubber":
                            rep["redesigned"].append((sid, d.get("text", ""), fam))
                used[fam] = used.get(fam, 0) + 1
                if used[fam] > budget.get(fam, 0):
                    rep["over"].append((sid, d.get("text", ""), fam))
                if fam == "rubber":
                    last_rubber_scene = si
                last_fam = fam
                d["_family"] = fam
                rep["emphasis"].append(fam)
            elif t == "kicker":
                chapter += 1
                kv = d.get("design")
                if not kv:
                    kv = kick[0]
                    if auto:
                        opts = [k for k in kick if k != last_kv]
                        kv = opts[(chapter - 1) % len(opts)] if opts else kick[0]
                d["_kv"], d["_kidx"] = kv, chapter
                last_kv = kv
                rep["kickers"].append(kv)
            elif t in ("asset", "photo"):
                e = d.get("enter")
                if e is None and auto and len(enters) >= 2 and enters[-1] == enters[-2]:
                    alt = [x for x in ENTRANCES if x != enters[-1]]
                    e = alt[(len(enters) + si) % len(alt)]
                    d["_enter"] = e
                    rep["entrances_varied"] += 1
                enters.append(e or d.get("frame") or "default")

                # Accent / doodle motif budget enforcement (burst max 2x per video, >= 3 scenes apart)
                acc = d.get("accent")
                if acc and acc not in ("kraft_tape", "hand_oval"):
                    if acc in accent_budget:
                        is_burst = (acc == "burst")
                        over_budget = accent_used.get(acc, 0) >= accent_budget.get(acc, 2)
                        too_close = is_burst and (si - last_burst_scene < burst_gap)
                        if over_budget or too_close:
                            if auto:
                                alt_acc = None
                                if is_burst and not over_budget:
                                    alt_acc = next((a for a in ("circle", "underline") if accent_used.get(a, 0) < accent_budget.get(a, 2)), None)
                                if alt_acc:
                                    d["accent"] = alt_acc
                                    accent_used[alt_acc] = accent_used.get(alt_acc, 0) + 1
                                    rep["accents"].append(alt_acc)
                                    rep["accents_redesigned"].append((sid, d.get("name", ""), acc, alt_acc))
                                else:
                                    d["accent"] = None
                                    rep["accents_dropped"].append((sid, d.get("name", ""), acc))
                            else:
                                rep["over"].append((sid, d.get("name", ""), acc))
                        else:
                            accent_used[acc] = accent_used.get(acc, 0) + 1
                            if is_burst:
                                last_burst_scene = si
                            rep["accents"].append(acc)

            # V4.0 editorial paper motif budget awareness: kraft_tape (max 2/scene)
            uses_kraft = (
                t == "kraft_tape"
                or d.get("accent") == "kraft_tape"
                or d.get("frame") == "kraft_tape"
                or bool(d.get("kraft_tape"))
            )
            if uses_kraft:
                cap = int(scene_motif_cap.get("kraft_tape", 2))
                vid_cap = int(accent_budget.get("kraft_tape", 8))
                item_label = d.get("name") or d.get("text") or t or "item"
                if scene_motifs["kraft_tape"] >= cap or accent_used.get("kraft_tape", 0) >= vid_cap:
                    rep["motif_over"].append((sid, item_label, "kraft_tape"))
                    if auto:
                        if d.get("accent") == "kraft_tape":
                            d["accent"] = None
                        if d.get("frame") == "kraft_tape":
                            d["frame"] = "clean"
                        if d.get("kraft_tape"):
                            d["kraft_tape"] = False
                        if t == "kraft_tape":
                            d["_skip"] = True
                        rep["accents_dropped"].append((sid, item_label, "kraft_tape"))
                    else:
                        rep["over"].append((sid, item_label, "kraft_tape"))
                else:
                    scene_motifs["kraft_tape"] += 1
                    accent_used["kraft_tape"] = accent_used.get("kraft_tape", 0) + 1
                    rep["accents"].append("kraft_tape")
                    rep["motifs"].append(("kraft_tape", None))

            # V4.0 editorial paper motif budget awareness: hand_oval (max 2/scene, red/yellow alternation)
            uses_oval = (
                t == "hand_oval"
                or d.get("accent") == "hand_oval"
                or d.get("box") == "hand_oval"
                or bool(d.get("hand_oval"))
            )
            if uses_oval:
                cap = int(scene_motif_cap.get("hand_oval", 2))
                vid_cap = int(accent_budget.get("hand_oval", 8))
                item_label = d.get("name") or d.get("text") or t or "item"
                if scene_motifs["hand_oval"] >= cap or accent_used.get("hand_oval", 0) >= vid_cap:
                    rep["motif_over"].append((sid, item_label, "hand_oval"))
                    if auto:
                        if d.get("accent") == "hand_oval":
                            d["accent"] = None
                        if d.get("box") == "hand_oval":
                            d["box"] = "marker"
                        if d.get("hand_oval"):
                            d["hand_oval"] = False
                        if t == "hand_oval":
                            d["_skip"] = True
                        rep["accents_dropped"].append((sid, item_label, "hand_oval"))
                    else:
                        rep["over"].append((sid, item_label, "hand_oval"))
                else:
                    scene_motifs["hand_oval"] += 1
                    accent_used["hand_oval"] = accent_used.get("hand_oval", 0) + 1
                    explicit_col = d.get("oval_color") or (d.get("color") if t == "hand_oval" else None)
                    if explicit_col:
                        col = str(explicit_col).lower() if isinstance(explicit_col, str) else explicit_col
                    else:
                        if len(oval_palette) >= 2:
                            col = oval_palette[1] if last_oval_color == oval_palette[0] else oval_palette[0]
                        else:
                            col = oval_palette[0] if oval_palette else "red"
                    d["_oval_color"] = col
                    d.setdefault("oval_color", col)
                    if col in oval_palette:
                        last_oval_color = col
                    rep["accents"].append("hand_oval")
                    rep["motifs"].append(("hand_oval", col))
                    rep["hand_oval_colors"].append(col)

    rep["used"] = used
    rep["budget"] = budget
    return rep


def summary(rep):
    """Human-readable lines for `studio.py check`."""
    out = []
    used = {k: v for k, v in rep["used"].items() if v}
    out.append("design variety: emphasis " + (", ".join(f"{k} {v}/{rep['budget'].get(k, 0)}" for k, v in used.items()) or "none")
               + f" · kickers {len(set(rep['kickers']))} designs · transitions {len(set(rep['transitions']))} kinds"
               + (f" · {rep['entrances_varied']} repeated entrances varied" if rep["entrances_varied"] else ""))
    acc_used = {k: v for k, v in rep.get("accent_used", {}).items() if v}
    if acc_used:
        oval_info = ""
        if rep.get("hand_oval_colors"):
            oval_info = f" · hand_oval colors: {'/'.join(str(c) for c in rep['hand_oval_colors'])}"
        out.append("   ✦ accents: " + ", ".join(f"{k} {v}/{rep['accent_budget'].get(k, 2)}" for k, v in acc_used.items())
                   + " (motif budgets enforced)" + oval_info)
    for sid, txt, fam in rep["redesigned"]:
        out.append(f"   ↻ scene {sid}: stamp {txt!r} re-designed as {fam} (rubber-stamp budget / no repeats)")
    for sid, name, acc in rep.get("accents_dropped", []):
        out.append(f"   ✂ scene {sid}: asset {name!r} accent {acc!r} removed (exceeded motif budget / per-scene limit)")
    for sid, name, acc, alt in rep.get("accents_redesigned", []):
        out.append(f"   ↻ scene {sid}: asset {name!r} accent {acc!r} re-designed as {alt} (spacing / variety)")
    return out


def warnings(rep):
    w = [f"scene {sid}: stamp {txt!r} has unknown design {fam!r} (use rubber / stamp / seal / tape / scrawl / tab) -> rubber"
         for sid, txt, fam in rep.get("unknown", [])]
    for sid, txt, fam in rep["over"]:
        w.append(f"scene {sid}: {fam} {txt!r} exceeds the motif budget ({rep['budget'].get(fam, rep.get('scene_motif_cap', {}).get(fam, 2))}) -- "
                 f"the same emphasis design repeated this often looks cheap; drop it or use another beat type")
    em = rep["emphasis"]
    if any(a == b for a, b in zip(em, em[1:])):
        w.append("two consecutive emphasis beats use the same design -- vary them (or let variety.auto decide)")
    ovals = rep.get("hand_oval_colors", [])
    if any(a == b for a, b in zip(ovals, ovals[1:])):
        w.append("two consecutive hand_oval highlights share the same color -- alternate red and yellow")
    return w
