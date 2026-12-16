# -*- coding: utf-8 -*-
"""asset_planner.py: decide HOW MANY images a video needs, of WHAT kind, for WHICH line (V4.0).

How the V4.0 planner works:
  * the STYLE + `--pace` decide the density (`BEAT_S * PACE[pace]`, or an explicit float in seconds).
  * the SCRIPT decides where data/number beats belong: a line with a date, count, currency, or
    percentage gets a data/number beat (`spline_chart`, `calc_card`, `kpi_ring`, counter, chart).
  * variety is planned, not hoped for: every beat gets a type (`scene` / `asset` / `reuse` / `text`),
    scene beats rotate shot sizes cleanly, and every image gets an archetype from the style's menu.
  * timestamps in `PLAN.json` and the `PLAN.md` density map come from actual cumulative VO.tsv line
    intervals, never from an approximate `b_idx * beat_s` guess.

Output: PLAN.json (machine-readable, used by `studio.py lint`) and PLAN.md (the brief to write SHOTS.json from).

usage:  python studio.py plan [--style finance|vox|stickman|sticker|noir|doodle|arcade] [--pace fast|normal|calm|<seconds>]
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import os
import re
import sys
from typing import Any, Dict, List, Optional, Sequence, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "engine"))
import layouts  # noqa: F401,E402  (registers style layouts before styles are read)
import styles   # noqa: E402

PACE: Dict[str, float] = {"fast": 0.8, "normal": 1.0, "calm": 1.4}
SIZES = ["wide", "medium", "close", "detail", "medium", "close", "wide", "detail"]

NUM_WORDS = set("""एक दो तीन चार पाँच पांच छह छः सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह पन्द्रह सोलह सत्रह अठारह
उन्नीस बीस तीस चालीस पचास साठ सत्तर अस्सी नब्बे सौ सैकड़ों हज़ार हजार लाख करोड़ करोड़ों प्रतिशत फ़ीसदी
hundred thousand million billion trillion percent percentage lakh crore dollar dollars rupee rupees""".split())
CLEAN = re.compile(r"[।॥?,.!\"'“”‘’:;—–\-…()\[\]]")

FINANCE_ALIASES = {
    "finance", "finance_editorial", "finance_doc", "finance_stickman",
    "money", "wealth", "investing", "fintech", "economics", "pov_finance",
}

FINANCE_PLAN: Dict[str, Any] = {
    "beat_s": 1.0,
    "mix": {"scene": 0.30, "asset": 0.50, "reuse": 0.05, "text": 0.15},
    "menu": {
        "scene": [
            "2D cel-shaded narrative scene: back view of young Indian office worker outside modest home door at night, warm amber doorway light vs deep blue night, holding steel tiffin and brown leather satchel",
            "2D cel-shaded narrative scene: weary office worker inside crowded metro train holding overhead strap, muted flat grey commuter silhouettes in background so colored hero pops cleanly",
            "2D cel-shaded narrative scene: stressed worker at wooden office desk at night with silver laptop and tall stack of labeled project binders against dark city skyline window",
            "2D cel-shaded narrative scene: over-the-shoulder rack-focus angle of open laptop showing household bills beside a framed family portrait on the grey wall behind",
            "2D cel-shaded narrative scene: worker standing nervously outside glass office cabin door before meeting stern turbaned boss behind mahogany desk",
            "2D flat vector-ink explainer backdrop: clean midnight slate studio grid with subtle emerald upward curve space",
            "2D flat vector-ink explainer backdrop: warm editorial cream paper stage with clean split comparison floor",
        ],
        "asset": [
            "2D cel-shaded cartoon gold coin #F5B700 with embossed rim and crisp 3.5px charcoal outline, no people",
            "2D cel-shaded cartoon stack of emerald banknotes #22C55E with gold paper band, isometric 3/4 view, no people",
            "2D cel-shaded cartoon dark leather wallet opening cleanly with cash peeking out, no people",
            "2D cel-shaded cartoon matte-black credit card with gold chip and red alert stripe, zero readable numbers, no people",
            "2D cel-shaded cartoon slate calculator with emerald equals button, blank screen, no people",
            "2D cel-shaded cartoon cream piggy bank with gold coin slot, clean ink linework, no people",
            "2D cel-shaded cartoon modern house with slate roof and emerald window, clean editorial ink, no people",
            "2D cel-shaded cartoon heavy circular steel bank vault door with gold dial accent, no people",
            "2D cel-shaded cartoon cream financial ledger sheet with bar lines and crimson stamp corner, no people",
            "2D cel-shaded cartoon glass and brass hourglass with golden sand symbolizing compounding, no people",
            "2D cel-shaded cartoon 3-tier stainless steel tiffin box (dabba) with metal handle, no people",
            "2D cel-shaded cartoon interlocking emerald and gold flowchart gears for algorithm explanations, no people",
        ],
    },
    "accents": [
        "emerald gain #22C55E accent",
        "bullion gold #F5B700 accent",
        "crimson loss #EF4444 accent",
        "institutional cobalt #3B82F6 accent",
    ],
}

# Real V4.0 engine camera moves & interactive editorial widgets
V4_CAMERAS = ("push_in", "pull_out", "pan_left", "pan_right", "pan_spread", "parallax_drift", "drift")
V4_WIDGETS = ("spline_chart", "calc_card", "kpi_ring", "color_wipe", "state_swap", "kraft_tape")


def has_number(text: str) -> bool:
    if re.search(r"[\d%$₹€£]", text):
        return True
    return any(CLEAN.sub("", w).lower() in NUM_WORDS for w in text.split())


def plan_for_style(style_name: str) -> Dict[str, Any]:
    """Resolve the planning profile for `style_name`, with flagship V4.0 `finance` support."""
    key = str(style_name or "noir").strip()
    if key in styles.PLANS:
        return styles.PLANS[key]
    if key.lower() in FINANCE_ALIASES:
        return styles.PLANS.get("finance") or FINANCE_PLAN
    return styles.plan_for(key)


def parse_pace(pace_raw: str, style_beat_s: float) -> float:
    """Resolve `--pace` (`fast` | `normal` | `calm` | float seconds) honoring style `BEAT_S`."""
    raw = str(pace_raw or "normal").strip()
    low = raw.lower()
    if low in PACE:
        return round(max(0.25, float(style_beat_s) * PACE[low]), 3)
    if re.fullmatch(r"\d+(?:\.\d+)?", raw):
        val = float(raw)
        if val <= 0.0:
            raise SystemExit(
                f"Invalid --pace {pace_raw!r}: must be a positive number of seconds (e.g. 2.5) "
                "or one of: fast, normal, calm."
            )
        return round(val, 3)
    raise SystemExit(
        f"Invalid --pace {pace_raw!r}: expected 'fast', 'normal', 'calm', or a positive number "
        "of seconds (e.g. 1.8, 2.5, 3.5)."
    )


def allocate(durs: Sequence[float], total: int) -> List[int]:
    """Allocate `total` visual beats proportionally across line durations (min 1 beat/line,
    honoring `--pace` and style `BEAT_S` with zero hardcoded 1.1s override)."""
    n_lines = len(durs)
    if n_lines == 0:
        return []
    safe_durs = [max(0.0, float(d)) for d in durs]
    target = max(n_lines, int(total)) if total > 0 else n_lines
    counts = [1] * n_lines
    extra = target - n_lines
    if extra <= 0:
        return counts

    total_dur = sum(safe_durs)
    if total_dur <= 0.0:
        # Degenerate zero-duration fallback: spread extra beats evenly without ZeroDivisionError
        base, rem = divmod(extra, n_lines)
        for i in range(n_lines):
            counts[i] += base + (1 if i < rem else 0)
        return counts

    # Largest-remainder (Hamilton) proportional allocation of extra beats
    quotas = [d / total_dur * extra for d in safe_durs]
    floors = [int(math.floor(q)) for q in quotas]
    for i in range(n_lines):
        counts[i] += floors[i]
    rem = extra - sum(floors)
    if rem > 0:
        order = sorted(range(n_lines), key=lambda i: (quotas[i] - floors[i], safe_durs[i]), reverse=True)
        for i in order[:rem]:
            counts[i] += 1
    return counts


def assign_types(counts: Sequence[int], lines: Sequence[Dict[str, str]], mix: Dict[str, float]) -> List[Tuple[int, str]]:
    kinds = [k for k, v in mix.items() if v > 0]
    if not kinds:
        kinds = ["scene", "asset", "text"]
    deficit = {k: 0.0 for k in kinds}
    out: List[Tuple[int, str]] = []
    for li, n in enumerate(counts):
        for _ in range(n):
            for k in kinds:
                deficit[k] += mix.get(k, 0.0)
            allowed = list(kinds)
            if len(out) < 2 and "reuse" in allowed and len(allowed) > 1:
                allowed.remove("reuse")                    # nothing to re-frame yet
            if len(out) >= 2 and out[-1][1] == out[-2][1] and len(allowed) > 1:
                t = out[-1][1]
                streak = 2
                while streak < len(out) and out[-streak - 1][1] == t:
                    streak += 1
                if not (mix.get(t, 0.0) >= 0.55 and streak < 4) and t in allowed:
                    allowed.remove(t)
            pick = max(allowed, key=lambda k: deficit[k])
            deficit[pick] -= 1.0
            out.append((li, pick))

    # A line that states a number / date / currency gets a number/widget beat up to style's text cap
    if mix.get("text", 0) > 0:
        cap = math.ceil(len(out) * mix["text"] * 1.5)
        have = sum(1 for _, t in out if t == "text")
        spans, pos = [], 0
        for li, n in enumerate(counts):
            spans.append((li, list(range(pos, pos + n))))
            pos += n
        numbered = sorted(
            (
                x for x in spans
                if has_number(lines[x[0]].get("text", ""))
                and len(x[1]) >= 2
                and not any(out[i][1] == "text" for i in x[1])
            ),
            key=lambda x: -sum(
                1 for w in lines[x[0]].get("text", "").split()
                if CLEAN.sub("", w).lower() in NUM_WORDS or re.search(r"[\d%$₹€£]", w)
            ),
        )
        for li, idx in numbered:
            if have >= cap:
                break
            out[idx[-1]] = (li, "text")
            have += 1
    return out


def _read_vo_lines(path: str = "VO.tsv") -> List[Dict[str, str]]:
    rows: List[Dict[str, str]] = []
    with open(path, encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t"):
            if not r:
                continue
            lid = str(r.get("id") or "").strip()
            start_s = str(r.get("start") or "").strip()
            end_s = str(r.get("end") or "").strip()
            if not lid and not start_s and not end_s:
                continue
            rows.append({
                "id": lid or f"{len(rows) + 1:02d}",
                "start": start_s or "0.0",
                "end": end_s or start_s or "0.0",
                "text": str(r.get("text") or "").strip(),
            })
    return rows


def _style_choreography_notes(style: str) -> List[str]:
    low = str(style or "").lower()
    if low in FINANCE_ALIASES:
        return [
            "- **Data & Finance Widgets**: Use `spline_chart` for compounding curves, `calc_card` for animated cashflow arithmetic, `kpi_ring` for target ratios, and `kraft_tape` for pinned archival notes.",
            "- **Box-Stickman Reactions**: Use `state_swap` for 2-frame pose/expression snaps (calm -> shock) without uncanny puppet jitter.",
            "- **Cameras**: Drive analytical momentum with `push_in`, `pull_out`, `parallax_drift`, and calm `drift`.",
            "- **Transitions**: Connect chapters with `smooth_zoom`, `luma_wipe`, `paper_slide`, or clean `fade`.",
        ]
    if low in ("documentary", "vox", "vox_documentary", "paper", "collage"):
        return [
            "- **Editorial Reveals & Layering**: Pair silver-gelatin B&W backdrops with vivid hero cutouts via `color_wipe`, `kraft_tape` annotations, and `spline_chart` / `kpi_ring` data beats.",
            "- **Cameras**: Use `pan_spread` across wide collage spreads, `parallax_drift` on 3-layer cutouts, plus `push_in`, `pan_left`, `pan_right`, and `drift`.",
            "- **Transitions**: Use `paper_slide`, `luma_wipe`, `smooth_zoom`, and `slide`.",
        ]
    if low in ("stickman", "stickman_hybrid", "explainer", "stick_figure"):
        return [
            "- **Story Beats & Reactions**: Use `state_swap` 2-frame reaction pairs (calm -> shock / think -> aha) and clean `calc_card` / `kraft_tape` callouts.",
            "- **Cameras**: Keep motion crisp with `push_in`, `pull_out`, `pan_left`, `pan_right`, `parallax_drift`, and `drift`.",
            "- **Transitions**: Use snappy `whip`, `slide`, `smooth_zoom`, or clean hard cuts.",
        ]
    return [
        "- **V4.0 Cameras**: Use supported camera moves: `push_in`, `pull_out`, `pan_left`, `pan_right`, `pan_spread`, `parallax_drift`, or `drift`.",
        "- **V4.0 Editorial Widgets**: Balance imagery with `spline_chart`, `calc_card`, `kpi_ring`, `color_wipe`, `state_swap`, and `kraft_tape` where the narration calls for proof or emphasis.",
        "- **Emphasis Discipline**: At most 2 rubber stamps per video; vary emphasis across `seal`, `tape`, `scrawl`, `tab`, `kraft_tape`, or forensic callouts.",
    ]


def main(argv: Optional[Sequence[str]] = None) -> None:
    ap = argparse.ArgumentParser(description="Style- and pace-aware V4.0 visual beat planner")
    ap.add_argument("--style", default=None)
    ap.add_argument("--pace", default="normal", help="fast | normal | calm | seconds per beat")
    a = ap.parse_args(argv)

    if not os.path.exists("VO.tsv"):
        raise SystemExit("plan needs VO.tsv -- run `python studio.py voice` first")

    style = a.style
    for f in ("SHOTS.json", "EDIT.json"):
        if not style and os.path.exists(f):
            try:
                style = json.load(open(f, encoding="utf-8")).get("style")
            except Exception:
                pass
    style = style or "noir"
    plan = plan_for_style(style)

    lines = _read_vo_lines("VO.tsv")
    if not lines:
        raise SystemExit("VO.tsv is empty -- run `python studio.py voice` with a non-empty LINES.tsv first")

    starts: List[float] = []
    ends: List[float] = []
    durs: List[float] = []
    for r in lines:
        s_t = float(r["start"])
        e_t = float(r["end"])
        starts.append(s_t)
        ends.append(max(s_t, e_t))
        durs.append(max(0.0, e_t - s_t))

    if sum(durs) <= 0.0:
        print("⚠ VO.tsv reports 0.0s total duration; falling back to word-count duration estimates.", file=sys.stderr)
        cursor = 0.0
        starts, ends, durs = [], [], []
        for r in lines:
            est = max(1.0, len(r.get("text", "").split()) * 0.35)
            starts.append(cursor)
            ends.append(cursor + est)
            durs.append(est)
            cursor += est

    dur = max(ends[-1] + 1.0, sum(durs) + 1.0, 1.0)
    beat_s = parse_pace(a.pace, float(plan["beat_s"]))
    total = max(len(lines), math.ceil(dur / beat_s))
    counts = allocate(durs, total)

    typed = assign_types(counts, lines, plan["mix"])
    menu = plan["menu"]
    beats: List[Dict[str, Any]] = []
    n_scene, n_asset, last_size = 0, 0, None
    for n, (li, t) in enumerate(typed, 1):
        b: Dict[str, Any] = {"n": n, "line": lines[li]["id"], "type": t}
        if t == "scene" and menu.get("scene"):
            size = SIZES[n_scene % len(SIZES)]
            if size == last_size:
                size = SIZES[(n_scene + 1) % len(SIZES)]
            last_size = size
            b["size"] = size
            b["archetype"] = menu["scene"][n_scene % len(menu["scene"])]
            n_scene += 1
        elif t == "asset" and menu.get("asset"):
            b["archetype"] = menu["asset"][(n_asset * 5 + li) % len(menu["asset"])]
            n_asset += 1
        elif t in ("scene", "asset"):
            b["type"] = "text"
        if plan.get("accents"):
            b["accent"] = plan["accents"][n % len(plan["accents"])]
        beats.append(b)

    # Assign exact cumulative beat timestamps from VO.tsv line intervals
    beat_times: List[float] = []
    pos = 0
    for li, n_b in enumerate(counts):
        l_start = starts[li]
        l_dur = durs[li]
        step = (l_dur / n_b) if n_b > 0 else 0.0
        for j in range(n_b):
            t_b = l_start + j * step
            beat_times.append(t_b)
            beats[pos]["t"] = round(t_b, 2)
            pos += 1

    count = {k: sum(1 for b in beats if b["type"] == k) for k in ("scene", "asset", "reuse", "text")}
    images = count["scene"] + count["asset"]

    act1_end = max(1.0, dur * 0.20)
    act2_end = max(act1_end + 1.0, dur * 0.80)
    sig_beat_time = dur * 0.65

    # Density segments computed from ACTUAL cumulative beat timestamps (not b_idx * beat_s)
    seg_len = 6.0
    n_segs = max(1, math.ceil(dur / seg_len))
    density_rows: List[str] = []
    for s_idx in range(n_segs):
        t0 = s_idx * seg_len
        t1 = min(dur, (s_idx + 1) * seg_len)
        is_last = s_idx == n_segs - 1
        if is_last:
            b_count = sum(1 for tb in beat_times if t0 <= tb <= t1)
        else:
            b_count = sum(1 for tb in beat_times if t0 <= tb < t1)
        if b_count >= 4:
            density = "HIGH DENSITY (rapid-cut energy)"
        elif b_count >= 2:
            density = "MEDIUM DENSITY (steady narrative)"
        else:
            density = "LOW DENSITY (breathing hold)"
        density_rows.append(f"| {t0:04.1f}s - {t1:04.1f}s | **{density}** | {b_count} visual beat(s) |")

    claude_director = {
        "energy_arc": {
            "act1_hook_end_s": round(act1_end, 1),
            "act2_development_end_s": round(act2_end, 1),
            "signature_hero_beat_s": round(sig_beat_time, 1),
            "act3_resolution_end_s": round(dur, 1),
        },
        "density_segments": n_segs,
        "cameras": list(V4_CAMERAS),
        "widgets": list(V4_WIDGETS),
    }

    with open("PLAN.json", "w", encoding="utf-8") as pj:
        json.dump(
            {
                "style": style,
                "pace": a.pace,
                "beat_s": beat_s,
                "duration": round(dur, 3),
                "total_beats": len(beats),
                "counts": count,
                "images": images,
                "claude_director": claude_director,
                "beats": beats,
            },
            pj,
            ensure_ascii=False,
            indent=1,
        )

    gap = float(os.environ.get("FLOW_GUARD_GAP", "1.3"))
    out = [
        f"# Asset plan — style **{style}** — {dur / 60:.1f} min, {len(lines)} lines (pace: `{a.pace}`)", "",
        f"A new visual beat every **{beat_s:.2f} s** → **{len(beats)} beats**. How they are realised:", "",
        "| kind | beats | what it is |", "|---|---|---|",
        f"| **scene** | {count['scene']} | full-frame generated image (wide / medium / close / detail) |",
        f"| **asset** | {count['asset']} | isolated cut-out on magenta or native RGBA PNG (portrait, map, prop, stickman pose, ...) |",
        f"| reuse | {count['reuse']} | camera cut / re-frame of an existing image (`push_in`, `pull_out`, `pan_spread`): **no new image** |",
        f"| text | {count['text']} | data widget / typography (`spline_chart`, `calc_card`, `kpi_ring`, counter, headline): **no image** |", "",
        f"**Images to generate: {images}** (one dedicated prompt each, no two alike).",
        f"Flow time: ~{images * gap / 60:.1f} min to submit at {gap:g} s apart + ~2 min for the last ones to finish.", "",
        "Rules for SHOTS.json: every image shot needs `line`, `cue` (a word spoken in that line), `archetype`, and for "
        "scenes `size`. Run `python studio.py lint` before `prompts`: it rejects duplicates and weak variety.", "",
        "## V4.0 Video Director Blueprint", "",
        "### 1. Energy Arc (3-Act Narrative Architecture)",
        f"- **Act 1: Attention Hook (00:00 - {act1_end:.1f}s)**: High visual clarity, establishes stakes immediately.",
        f"- **Act 2: Narrative Development & Escalation ({act1_end:.1f}s - {act2_end:.1f}s)**: Evidence & visual progression. **SIGNATURE HERO VISUAL BEAT** lands around **{sig_beat_time:.1f}s**.",
        f"- **Act 3: Climax & Resolution ({act2_end:.1f}s - {dur:.1f}s)**: Payoff, decisive closing imagery, energy settles cleanly into final thesis.", "",
        "### 2. Effects Density & Pacing Map (Actual Cumulative Beat Timestamps)",
        "| Time Window | Density Level | Beats / Technique |",
        "|---|---|---|",
    ] + density_rows + [
        "",
        "### 3. Director's V4.0 Camera & Widget Choreography (for `EDIT.json`)",
        "- **Supported V4.0 Cameras**: `push_in`, `pull_out`, `pan_left`, `pan_right`, `pan_spread`, `parallax_drift`, `drift`.",
        "- **Supported V4.0 Widgets**: `spline_chart`, `calc_card`, `kpi_ring`, `color_wipe`, `state_swap`, `kraft_tape`.",
    ] + _style_choreography_notes(style) + [
        "",
        "## Beats per line", "", "| line | sec | beats | plan |", "|---|---|---|---|",
    ]

    byline: Dict[str, List[Dict[str, Any]]] = {}
    for b in beats:
        byline.setdefault(b["line"], []).append(b)
    for r, d in zip(lines, durs):
        parts = []
        for b in byline.get(r["id"], []):
            s = b["type"]
            if b.get("size"):
                s += f"·{b['size']}"
            if b.get("archetype"):
                s += f"·{b['archetype']}"
            parts.append(s)
        out.append(f"| {r['id']} | {d:.1f} | {len(parts)} | {' ⟶ '.join(parts)} |")

    with open("PLAN.md", "w", encoding="utf-8") as pm:
        pm.write("\n".join(out) + "\n")
    print("\n".join(out[:17]))
    print("\nper-line brief: PLAN.md  ·  machine plan: PLAN.json")


if __name__ == "__main__":
    main()
