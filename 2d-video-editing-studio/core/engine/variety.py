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
    "finance":     ["smooth_glide", "smooth_zoom", "anamorphic_wipe", "whip_pan_blur", "luma_wipe", "smooth_morph", "swish_wipe", "iris_reveal"],
    "vox":         ["rack_dissolve", "smooth_zoom", "whip_paper", "smooth_glide", "luma_wipe", "anamorphic_wipe", "iris_reveal", "smooth_morph"],
    "documentary": ["rack_dissolve", "smooth_zoom", "whip_paper", "smooth_glide", "luma_wipe", "anamorphic_wipe", "iris_reveal", "smooth_morph"],
    "box":         ["rack_dissolve", "smooth_zoom", "whip_paper", "smooth_glide", "luma_wipe", "anamorphic_wipe", "iris_reveal", "smooth_morph"],
    "stickman":    ["smooth_glide", "smooth_zoom", "whip_pan_blur", "iris_reveal", "smooth_morph", "swish_wipe", "paper_slide"],
    "noir":        ["film_burn", "smooth_zoom", "dip", "luma_wipe", "iris_reveal", "smooth_morph", "fade"],
    "cinematic":   ["film_burn", "smooth_zoom", "dip", "luma_wipe", "iris_reveal", "smooth_morph", "fade"],
    "doodle":      ["whip_paper", "smooth_glide", "swish_wipe", "smooth_zoom", "paper_slide", "fade"],
    "arcade":      ["crt_power", "vhs_glitch", "pixel_dissolve", "whip_pan_blur", "iris_reveal", "flash", "slide"],
    # Specialty / legacy styles
    "kinetic":     ["whip_pan_blur", "smooth_zoom", "smooth_glide", "swish_wipe", "smooth_morph", "fade"],
    "toon":        ["paper_slide", "smooth_zoom", "whip_paper", "smooth_glide", "iris_reveal", "fade"],
}
CAMERAS = {
    "finance":     ["push_in", "pan_right", "pull_out", "pan_left", "drift", "dolly_drift", "breath"],
    "vox":         ["push_in", "pan_right", "pull_out", "pan_left", "drift", "dolly_drift", "breath"],
    "documentary": ["push_in", "pan_right", "pull_out", "pan_left", "drift", "dolly_drift", "breath"],
    "box":         ["push_in", "pan_right", "pull_out", "pan_left", "drift", "dolly_drift", "breath"],
    "stickman":    ["breath", "dolly_drift", "punch_react", "pan_right", "push_in", "pan_left", "pull_out"],
    "noir":        ["pan_right", "parallax_drift", "pan_left", "rise", "dolly_drift", "pull_out", "push_in"],
    "cinematic":   ["pan_right", "parallax_drift", "pan_left", "rise", "dolly_drift", "pull_out", "push_in"],
    "doodle":      ["breath", "dolly_drift", "pan_right", "push_in", "pan_left", "drift", "pull_out"],
    "arcade":      ["pan_right", "drift", "pan_left", "push_in", "pull_out", "dolly_drift", "breath"],
    "kinetic":     ["push_in", "pan_right", "pull_out", "pan_left", "drift", "dolly_drift", "breath"],
    "toon":        ["breath", "dolly_drift", "pan_right", "push_in", "pan_left", "pull_out", "drift"],
}
DIORAMA_MOVES = ["dolly_in", "yaw_orbit", "road_pan", "pull_reveal", "low_sweep", "horizon_drift"]
ENTRANCES = ["rise", "pop", "drop", "slide", "snap", "slide_l", "fade", "blur_focus", "punch_zoom", "glitch_snap"]
STYLE_ENTRANCES = {
    "finance":     ["blur_focus", "ae_slide_up", "rise", "slide", "ae_scale_blur", "slide_l", "depth_focus", "fade"],
    "vox":         ["rise", "slide", "snap", "blur_focus", "slide_l", "drop", "fade", "pop"],
    "documentary": ["rise", "slide", "snap", "blur_focus", "slide_l", "drop", "fade", "pop"],
    "box":         ["rise", "slide", "snap", "blur_focus", "slide_l", "drop", "fade", "pop"],
    "stickman":    ["squash_pop", "crash_in", "ae_slide_up", "slide", "pop", "slide_l", "drop", "rise"],
    "noir":        ["fade", "depth_focus", "blur_focus", "slide", "slide_l", "ae_glow_reveal", "rise"],
    "cinematic":   ["fade", "depth_focus", "blur_focus", "slide", "slide_l", "ae_glow_reveal", "rise"],
    "doodle":      ["sketch_draw", "blur_reveal", "pop", "slide", "rise", "slide_l", "snap", "fade"],
    "arcade":      ["glitch_snap", "punch_zoom", "slam", "pop", "slide", "slide_l", "drop", "snap"],
}
TITLE_ENTRANCES = {
    "finance":     ["blur_reveal", "word_pop", "mask", "char_reveal", "laser_reveal"],
    "arcade":      ["blur_reveal", "word_pop", "mask", "char_reveal", "laser_reveal"],
    "default":     ["blur_reveal", "word_pop", "mask", "char_reveal"],
}
BIGTEXT_ENTRANCES = ["grow", "blur_focus", "rise", "fade", "slide", "slide_l"]

_PROC_BG_NAMES = frozenset({
    "", "auto", "paper", "grid", "mat", "chalk", "stage", "board", "dark", "night",
    "noir", "plain", "cream", "white", "crumple", "kraft", "cork", "notebook",
    "crt_grid", "studio_glow", "gradient_card", "blueprint", "archival_linen",
    "editorial_cream", "finance_slate", "finance_obsidian", "cinema_3d_dark",
    "cinema_3d_light", "vox_sky_white", "vox_sky_dark", "stickman_card",
    "procedural_clouds", "procedural_mountains",
})
_NO_ENTER_TYPES = frozenset({
    "arrow", "string", "loops", "rule", "vline", "pin", "fly", "cross",
    "particles", "light_rays", "cursor", "camcorder_hud", "iris_spotlight",
    "hand_oval", "timeline", "character", "kicker", "stamp", "kraft_tape",
})
_DIORAMA_MOVE_PROFILES = {
    "dolly_in": (
        {"x": -0.05, "y": 0.01, "z": 0.98, "yaw": -1.3, "pitch": 0.4, "ease": "ae_ease"},
        {"x": 0.01, "y": 0.0, "z": 1.06, "yaw": 0.3, "pitch": 0.1, "hold": 0.06, "ease": "ae_ease"},
        {"x": 0.05, "y": -0.01, "z": 1.13, "yaw": 1.5, "pitch": -0.3, "ease": "ae_ease"},
    ),
    "yaw_orbit": (
        {"x": 0.06, "y": 0.0, "z": 1.02, "yaw": -3.0, "pitch": 0.4, "ease": "ae_ease"},
        {"x": 0.0, "y": -0.01, "z": 1.07, "yaw": 0.1, "pitch": 0.0, "hold": 0.06, "ease": "ae_ease"},
        {"x": -0.06, "y": 0.0, "z": 1.11, "yaw": 3.0, "pitch": -0.4, "ease": "ae_ease"},
    ),
    "road_pan": (
        {"x": -0.20, "y": 0.0, "z": 1.02, "yaw": -1.8, "pitch": 0.2, "hold": 0.05, "ease": "ae_ease"},
        {"x": 0.02, "y": -0.01, "z": 1.06, "yaw": 0.4, "pitch": 0.0, "hold": 0.08, "ease": "ae_ease"},
        {"x": 0.20, "y": 0.0, "z": 1.09, "yaw": 1.8, "pitch": -0.2, "ease": "ae_ease"},
    ),
    "pull_reveal": (
        {"x": 0.04, "y": -0.01, "z": 1.14, "yaw": 2.0, "pitch": -0.3, "ease": "ae_ease"},
        {"x": 0.0, "y": 0.0, "z": 1.05, "yaw": 0.2, "pitch": 0.0, "hold": 0.06, "ease": "ae_ease"},
        {"x": -0.04, "y": 0.01, "z": 0.97, "yaw": -1.6, "pitch": 0.3, "ease": "ae_ease"},
    ),
    "low_sweep": (
        {"x": 0.10, "y": 0.03, "z": 1.01, "yaw": 1.6, "pitch": 1.2, "ease": "ae_ease"},
        {"x": 0.0, "y": 0.0, "z": 1.07, "yaw": -0.2, "pitch": 0.2, "hold": 0.06, "ease": "ae_ease"},
        {"x": -0.10, "y": -0.02, "z": 1.12, "yaw": -1.8, "pitch": -0.8, "ease": "ae_ease"},
    ),
    "horizon_drift": (
        {"x": 0.16, "y": -0.01, "z": 1.01, "yaw": 1.4, "pitch": 0.2, "ease": "ae_ease"},
        {"x": 0.0, "y": 0.0, "z": 1.05, "yaw": 0.0, "pitch": 0.0, "hold": 0.06, "ease": "ae_ease"},
        {"x": -0.16, "y": 0.01, "z": 1.08, "yaw": -1.5, "pitch": -0.2, "ease": "ae_ease"},
    ),
}


def _pick_from_bank(bank, recent, cursor):
    """Pick the next item from `bank` avoiding the last 2 items (no repeats & no A-B-A ping-pong)."""
    if not bank:
        return None, cursor
    n = len(bank)
    recent2 = set(recent[-2:])
    for off in range(n):
        cand = bank[(cursor + off) % n]
        if cand not in recent2:
            return cand, cursor + off + 1
    prev = recent[-1] if recent else None
    for off in range(n):
        cand = bank[(cursor + off) % n]
        if cand != prev:
            return cand, cursor + off + 1
    return bank[cursor % n], cursor + 1


def _infer_diorama_move(d3):
    """Return canonical diorama camera_move name (inferring from `stops` when omitted)."""
    if not isinstance(d3, dict):
        return "dolly_in"
    raw = str(d3.get("camera_move") or "").strip().lower()
    if raw:
        return "road_pan" if raw == "pan_2stop" else raw
    stops = d3.get("stops")
    if isinstance(stops, list) and len(stops) >= 2 and isinstance(stops[0], dict) and isinstance(stops[-1], dict):
        s0, s1 = stops[0], stops[-1]
        dx = float(s1.get("x", 0.0)) - float(s0.get("x", 0.0))
        dz = float(s1.get("z", 1.0)) - float(s0.get("z", 1.0))
        dyaw = float(s1.get("yaw", 0.0)) - float(s0.get("yaw", 0.0))
        dpitch = float(s1.get("pitch", 0.0)) - float(s0.get("pitch", 0.0))
        if dx <= -0.22:
            return "horizon_drift"
        if dx >= 0.22:
            return "road_pan"
        if dz <= -0.05:
            return "pull_reveal"
        if abs(dyaw) >= 4.0:
            return "yaw_orbit"
        if dpitch <= -1.2:
            return "low_sweep"
    return "dolly_in"


def _adapt_diorama_stops(d3, new_move):
    """Apply `new_move` choreography to `d3['stops']` while preserving any explicit voice-locked `at` cues."""
    if not isinstance(d3, dict):
        return
    prof = _DIORAMA_MOVE_PROFILES.get(new_move, _DIORAMA_MOVE_PROFILES["dolly_in"])
    old_stops = d3.get("stops") if isinstance(d3.get("stops"), list) else []
    if len(old_stops) > 3 and any(isinstance(s, dict) and s.get("at") is not None for s in old_stops):
        # Preserve multi-cue voice-locked timelines; gently mirror x/yaw direction and adapt z sweep
        adapted = []
        n_s = max(1, len(old_stops) - 1)
        z0, z1 = float(prof[0]["z"]), float(prof[2]["z"])
        p0, p1 = float(prof[0]["pitch"]), float(prof[2]["pitch"])
        for k, st in enumerate(old_stops):
            if not isinstance(st, dict):
                adapted.append(st)
                continue
            sc_st = dict(st)
            frac = k / float(n_s)
            if "x" in sc_st:
                sc_st["x"] = round(-float(sc_st["x"]), 3)
            if "yaw" in sc_st:
                sc_st["yaw"] = round(-float(sc_st["yaw"]), 2)
            sc_st["z"] = round(z0 + (z1 - z0) * frac, 3)
            sc_st["pitch"] = round(p0 + (p1 - p0) * frac, 2)
            adapted.append(sc_st)
        d3["stops"] = adapted
        return

    s0 = dict(prof[0], t=0.0)
    s1 = dict(prof[1])
    s2 = dict(prof[2], t=1.0)
    # Preserve any voice-locked `"at"` cue from an existing middle stop
    mid_at = None
    mid_t = None
    if len(old_stops) >= 3 and isinstance(old_stops[1], dict):
        mid_at = old_stops[1].get("at")
        mid_t = old_stops[1].get("t")
    elif old_stops:
        for st in old_stops:
            if isinstance(st, dict) and st.get("at") is not None:
                mid_at = st.get("at")
                break
    if mid_at is not None:
        s1["at"] = mid_at
    else:
        s1["t"] = float(mid_t) if mid_t is not None else 0.54
    d3["stops"] = [s0, s1, s2]


def _default_enter_for_item(d, look):
    """Infer the effective entrance animation name for item dict `d` matching render.py defaults."""
    t = str(d.get("type") or "").strip().lower()
    if t in ("title", "quote"):
        if d.get("box") == "strip":
            return "wipe"
        return "mask"
    if t in ("asset", "photo", "state_swap", "color_wipe", "photo_popout", "assembly"):
        frame = d.get("frame") or ((look or {}).get("asset_frame") if t != "photo" else (look or {}).get("photo_frame"))
        return {
            "sticker": "pop", "polaroid": "drop", "paper": "slide", "card": "rise",
            "torn": "snap", "torn_strip": "snap", "cutout": "snap", "vox_cutout": "snap",
            "archival_photo": "drop", "medal": "pop", "retro": "pop", "flat": "rise", "gilt": "drop",
        }.get(frame, "rise")
    if t == "bigtext":
        return "grow"
    if t == "keyword":
        if d.get("box") in ("doodle_circle", "highlighter"):
            return "pop"
        return "wipe"
    if t in ("bento_card", "stat_card", "calc_card", "bar_chart", "bar_race", "highlight_sweep", "list"):
        return "rise"
    if t in ("kpi_ring", "metric_bar", "hp_bar", "balance_scale", "psychology_meter",
             "clock", "clocks", "pie", "speech_bubble", "thought_bubble", "badge", "ransom", "callout"):
        return "pop"
    if t in ("counter", "odometer", "spline_chart", "redact"):
        return "fade"
    if t == "comic_burst":
        return "punch_zoom"
    if t in ("block", "lower_third"):
        return "wipe"
    return "rise"


def _is_enter_tracked(d):
    """Return True if item dict `d` participates in anti-repetition entrance tracking."""
    if not isinstance(d, dict) or d.get("_skip"):
        return False
    t = str(d.get("type") or "").strip().lower()
    if not t or t in _NO_ENTER_TYPES:
        return False
    if t == "keyword" and d.get("box") in ("kraft_tape", "manifesto_stack"):
        return False
    if t in ("title", "quote") and (
        d.get("box") == "manifesto_stack"
        or d.get("enter") == "manifesto_stack"
        or d.get("anim") == "manifesto_stack"
    ):
        return False
    return True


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
    """Mutates spec['scenes'] and item dicts in place to enforce motif budgets AND strict
    zero-consecutive-repeat choreography across transitions, cameras/diorama moves, and entrances.
    Returns a report dict for `check`."""
    cfg = spec.get("variety", {}) or {}
    auto = cfg.get("auto", True)
    budget = dict(DEFAULT_BUDGET, **(cfg.get("budget") or {}))
    gap = int(cfg.get("rubber_gap", 3))
    st = _canon(style_name, look)
    taste = look.get("emphasis") or TASTE.get(st, TASTE["noir"])
    kick = look.get("kickers") or KICKERS.get(st, KICKERS["noir"])
    if st in TRANSITIONS:
        trans = [x for x in TRANSITIONS[st] if x and x != "cut"]
    else:
        trans = [x for x in (look.get("transitions") or []) if x and x != "cut"]
        if not trans:
            trans = [look.get("transition", "fade")]
    cam_bank = list(CAMERAS.get(st, CAMERAS["finance"]))
    enter_bank = list(STYLE_ENTRANCES.get(st, ENTRANCES))
    title_enter_bank = list(TITLE_ENTRANCES.get(st, TITLE_ENTRANCES["default"]))
    depth_presets = ["truck_right_dolly", "crane_reveal", "hero_orbit_3d", "truck_left_dolly", "archival_float"]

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
        "entrances_varied": 0, "transitions_varied": 0, "cameras_varied": 0,
        "accents": [], "accents_dropped": [], "accents_redesigned": [],
        "accent_used": accent_used, "accent_budget": accent_budget,
        "motifs": [], "motif_over": [], "hand_oval_colors": [], "scene_motif_cap": scene_motif_cap,
    }
    last_fam, last_rubber_scene = None, -99
    last_kv = None
    chapter = 0

    recent_trans = []
    trans_cursor = 0
    cut_streak = 0
    transition_repeats = 0

    recent_cams = []
    cam_cursor = 0
    recent_d3_moves = []
    d3_cursor = 0
    recent_d25_presets = []
    d25_cursor = 0
    camera_repeats = 0

    recent_primary_enters = []
    enter_cursor = 0
    title_enter_cursor = 0
    bigtext_enter_cursor = 0
    enter_repeats = 0

    for si, sc in enumerate(spec.get("scenes", [])):
        sid = sc.get("id", f"{si + 1:02d}")
        scene_motifs = {"kraft_tape": 0, "hand_oval": 0}

        # 1. Transitions: ZERO consecutive identical transitions + anti-ping-pong + cut-streak guard
        if si >= 1:
            raw_tr = sc.get("transition")
            tr_norm = str(raw_tr).strip().lower() if raw_tr else ""
            prev_tr = recent_trans[-1] if recent_trans else None
            too_many_cuts = (tr_norm == "cut" and st != "stickman" and cut_streak >= 2)
            is_tr_repeat = (
                bool(prev_tr)
                and tr_norm == prev_tr
                and tr_norm not in ("", "cut")
            )
            is_tr_pingpong = (
                len(recent_trans) >= 2
                and tr_norm in recent_trans[-2:]
                and tr_norm not in ("", "cut")
            )
            if auto and not sc.get("lock_transition"):
                if not tr_norm or is_tr_repeat or is_tr_pingpong or too_many_cuts:
                    new_tr, trans_cursor = _pick_from_bank(trans, recent_trans, trans_cursor)
                    if new_tr:
                        if tr_norm != new_tr:
                            rep["transitions_varied"] += 1
                        sc["transition"] = new_tr
                        tr_norm = new_tr
            else:
                eff_chk = tr_norm or str(look.get("transition") or "fade").strip().lower()
                if (bool(prev_tr) and eff_chk == prev_tr and eff_chk not in ("", "cut")) or (
                    eff_chk == "cut" and st != "stickman" and cut_streak >= 2
                ):
                    transition_repeats += 1
            eff_tr = str(sc.get("transition") or look.get("transition") or "fade").strip().lower()
            cut_streak = (cut_streak + 1) if eff_tr == "cut" else 0
            recent_trans.append(eff_tr)
            rep["transitions"].append(sc.get("transition", look.get("transition")))

        # 2. Cameras & Diorama 3D Camera Moves: ZERO back-to-back repeats
        d3 = sc.get("diorama_3d") if isinstance(sc.get("diorama_3d"), dict) else None
        if d3 is None and isinstance(sc.get("depth25d"), dict) and sc["depth25d"].get("diorama"):
            d3 = sc["depth25d"]
        is_d3 = bool(d3) or str(sc.get("camera") or "").strip().lower() in ("diorama_3d", "diorama_pan")
        if is_d3:
            cur_mv = _infer_diorama_move(d3)
            prev_mv = recent_d3_moves[-1] if recent_d3_moves else None
            is_d3_rep = bool(prev_mv and cur_mv == prev_mv)
            is_d3_pp = bool(len(recent_d3_moves) >= 2 and cur_mv in recent_d3_moves[-2:])
            if is_d3_rep or (auto and is_d3_pp):
                if auto and not sc.get("lock_camera"):
                    new_mv, d3_cursor = _pick_from_bank(DIORAMA_MOVES, recent_d3_moves, d3_cursor)
                    if new_mv:
                        if d3 is None:
                            d3 = sc.setdefault("diorama_3d", {"enabled": True, "diorama": True})
                        d3["camera_move"] = new_mv
                        _adapt_diorama_stops(d3, new_mv)
                        cur_mv = new_mv
                        rep["cameras_varied"] += 1
                elif is_d3_rep:
                    camera_repeats += 1
            elif d3 is not None and not d3.get("camera_move") and auto:
                d3["camera_move"] = cur_mv
            recent_d3_moves.append(cur_mv)
            recent_cams.append(f"diorama_3d:{cur_mv}")
        else:
            raw_cam = sc.get("camera")
            bg_name = str(sc.get("bg") or "").strip().lower()
            is_likely_img = bool(bg_name) and (bg_name not in _PROC_BG_NAMES)
            if raw_cam is not None:
                eff_cam = str(raw_cam).strip().lower()
            elif is_likely_img:
                eff_cam = str(look.get("camera") or cam_bank[0]).strip().lower()
            else:
                eff_cam = "still"

            prev_cam = recent_cams[-1] if recent_cams else None
            locked_still = (eff_cam == "still" and bool(sc.get("lock_camera")))
            # Do not flag/mutate omitted procedural-card "still" defaults, only explicit or non-still repeats
            is_cam_rep = (
                bool(prev_cam)
                and eff_cam == prev_cam
                and not locked_still
                and (eff_cam != "still" or raw_cam is not None)
            )
            is_cam_pp = (
                len(recent_cams) >= 2
                and eff_cam in recent_cams[-2:]
                and not locked_still
                and eff_cam != "still"
            )
            if is_cam_rep or (auto and is_cam_pp):
                if auto and not sc.get("lock_camera"):
                    new_cam, cam_cursor = _pick_from_bank(cam_bank, recent_cams, cam_cursor)
                    if new_cam:
                        sc["camera"] = new_cam
                        eff_cam = new_cam
                        rep["cameras_varied"] += 1
                elif is_cam_rep:
                    if eff_cam != "still":
                        camera_repeats += 1
            # Also guard consecutive depth25d presets (e.g. Noir 2.5D stages)
            d25 = sc.get("depth25d") if isinstance(sc.get("depth25d"), dict) else None
            if d25 and d25.get("preset"):
                cur_pr = str(d25["preset"]).strip()
                prev_pr = recent_d25_presets[-1] if recent_d25_presets else None
                if prev_pr and cur_pr == prev_pr:
                    if auto and not sc.get("lock_camera"):
                        new_pr, d25_cursor = _pick_from_bank(depth_presets, recent_d25_presets, d25_cursor)
                        if new_pr:
                            d25["preset"] = new_pr
                            cur_pr = new_pr
                            rep["cameras_varied"] += 1
                    else:
                        camera_repeats += 1
                recent_d25_presets.append(cur_pr)
            recent_cams.append(eff_cam)

        # 3. Items: motifs, emphasis, kickers, AND strict zero-consecutive-repeat entrances
        scene_prev_enter = None
        scene_primary_recorded = False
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

            # Strict ZERO consecutive entrance repeats (both primary across scenes AND sibling within scene)
            if _is_enter_tracked(d):
                raw_e = d.get("enter")
                eff_e = str(raw_e).strip() if raw_e else _default_enter_for_item(d, look)
                prev_primary = recent_primary_enters[-1] if recent_primary_enters else None
                is_primary = not scene_primary_recorded
                repeats_primary = bool(is_primary and prev_primary and eff_e == prev_primary)
                repeats_sibling = bool((not is_primary) and scene_prev_enter and eff_e == scene_prev_enter)
                pingpong_primary = bool(
                    is_primary and len(recent_primary_enters) >= 2
                    and eff_e in recent_primary_enters[-2:]
                )
                if repeats_primary or repeats_sibling or (auto and pingpong_primary):
                    if auto and not d.get("lock_enter"):
                        is_title_like = (t in ("title", "quote") and d.get("box") not in ("strip", "manifesto_stack"))
                        avoid = list(recent_primary_enters[-2:])
                        if scene_prev_enter:
                            avoid.append(scene_prev_enter)
                        if is_title_like:
                            new_e, title_enter_cursor = _pick_from_bank(title_enter_bank, avoid, title_enter_cursor)
                        elif t == "bigtext":
                            new_e, bigtext_enter_cursor = _pick_from_bank(BIGTEXT_ENTRANCES, avoid, bigtext_enter_cursor)
                        else:
                            new_e, enter_cursor = _pick_from_bank(enter_bank, avoid, enter_cursor)
                        if new_e:
                            d["enter"] = new_e
                            d["_enter"] = new_e
                            eff_e = new_e
                            rep["entrances_varied"] += 1
                    elif repeats_primary or repeats_sibling:
                        enter_repeats += 1
                scene_prev_enter = eff_e
                if is_primary:
                    recent_primary_enters.append(eff_e)
                    scene_primary_recorded = True

    rep["used"] = used
    rep["budget"] = budget
    rep["anti_repeat"] = {
        "transition_repeats": transition_repeats,
        "camera_repeats": camera_repeats,
        "enter_repeats": enter_repeats,
        "transitions_varied": rep["transitions_varied"],
        "cameras_varied": rep["cameras_varied"],
        "entrances_varied": rep["entrances_varied"],
    }
    return rep


def summary(rep):
    """Human-readable lines for `studio.py check`."""
    out = []
    used = {k: v for k, v in rep["used"].items() if v}
    out.append("design variety: emphasis " + (", ".join(f"{k} {v}/{rep['budget'].get(k, 0)}" for k, v in used.items()) or "none")
               + f" · kickers {len(set(rep['kickers']))} designs · transitions {len(set(rep['transitions']))} kinds"
               + (f" · {rep['entrances_varied']} repeated entrances varied" if rep["entrances_varied"] else ""))
    ar = rep.get("anti_repeat") or {}
    tot_rep = int(ar.get("transition_repeats", 0)) + int(ar.get("camera_repeats", 0)) + int(ar.get("enter_repeats", 0))
    tot_var = int(ar.get("transitions_varied", 0)) + int(ar.get("cameras_varied", 0)) + int(ar.get("entrances_varied", 0))
    if tot_rep == 0:
        var_note = (
            f" (auto-varied {ar.get('transitions_varied', 0)} tr / "
            f"{ar.get('cameras_varied', 0)} cam / {ar.get('entrances_varied', 0)} enter)"
            if tot_var else ""
        )
        out.append(f"   ✓ anti-repetition: 0 back-to-back repeats{var_note}")
    else:
        out.append(
            f"   ⚠ anti-repetition: {ar.get('transition_repeats', 0)} transition / "
            f"{ar.get('camera_repeats', 0)} camera / {ar.get('enter_repeats', 0)} entrance repeat(s)"
        )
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
