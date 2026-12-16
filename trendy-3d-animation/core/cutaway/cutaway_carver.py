"""Pure-math 2D interval subdivision carver for arbitrary 3D cutaway sections.

Given a solid cutaway domain (x_min..x_max, z_min..z_max, depth Y=0..depth) and
any arbitrary list of named open-front cavities (rooms, shafts, tunnels, decks),
computes exact non-overlapping solid slabs AND dynamic plugs/caps with ZERO
Boolean operations and ZERO mesh artifacts. Works identically in Blender and Three.js.
"""

from __future__ import annotations
from typing import Dict, List, Any, Tuple


def _merge_cells(cells: List[Tuple[int, int, str, Any]], xs: List[float], zs: List[float]) -> List[Dict[str, Any]]:
    """Greedily merge adjacent grid cells that share the exact same visibility state."""
    by_state: Dict[Tuple[str, Any], set] = {}
    for ix, iz, kind, meta in cells:
        key = (kind, meta)
        by_state.setdefault(key, set()).add((ix, iz))

    slabs: List[Dict[str, Any]] = []
    for (kind, meta), coords in by_state.items():
        remaining = set(coords)
        while remaining:
            ix0, iz0 = min(remaining, key=lambda p: (p[1], p[0]))
            # Expand horizontally as far as possible
            ix1 = ix0
            while (ix1 + 1, iz0) in remaining:
                ix1 += 1
            # Expand vertically while the entire row span [ix0..ix1] is present
            iz1 = iz0
            while all((x, iz1 + 1) in remaining for x in range(ix0, ix1 + 1)):
                iz1 += 1
            for x in range(ix0, ix1 + 1):
                for z in range(iz0, iz1 + 1):
                    remaining.remove((x, z))
            x_a, x_b = xs[ix0], xs[ix1 + 1]
            z_a, z_b = zs[iz0], zs[iz1 + 1]
            if (x_b - x_a) < 1e-4 or (z_b - z_a) < 1e-4:
                continue
            slabs.append({
                "x0": round(x_a, 4),
                "x1": round(x_b, 4),
                "z0": round(z_a, 4),
                "z1": round(z_b, 4),
                "cx": round((x_a + x_b) * 0.5, 4),
                "cz": round((z_a + z_b) * 0.5, 4),
                "w": round(x_b - x_a, 4),
                "h": round(z_b - z_a, 4),
                "kind": kind,
                "meta": meta,
            })
    return slabs


def carve_cutaway_section(
    bounds_x: Tuple[float, float],
    bounds_z: Tuple[float, float],
    cavities: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Partition solid section [bounds_x] x [bounds_z] around any list of cavities.

    Each cavity dict:
      - x: [x0, x1]
      - z: [z0, z1]
      - open_frame: int (default 1; if > 1, earth plug stays until open_frame)
      - close_frame: int | None (optional; if set, solid cap drops in at close_frame)
      - material: str | None (optional override for plug/cap)
    Returns merged non-overlapping slab dicts with kind in {'solid', 'plug', 'cap'}.
    """
    x_min, x_max = float(bounds_x[0]), float(bounds_x[1])
    z_min, z_max = float(bounds_z[0]), float(bounds_z[1])

    x_pts = {x_min, x_max}
    z_pts = {z_min, z_max}
    norm_cavs = []
    for c in cavities:
        cx0 = max(x_min, min(x_max, float(c["x"][0])))
        cx1 = max(x_min, min(x_max, float(c["x"][1])))
        cz0 = max(z_min, min(z_max, float(c["z"][0])))
        cz1 = max(z_min, min(z_max, float(c["z"][1])))
        if cx1 - cx0 < 1e-4 or cz1 - cz0 < 1e-4:
            continue
        x_pts.add(cx0)
        x_pts.add(cx1)
        z_pts.add(cz0)
        z_pts.add(cz1)
        norm_cavs.append({
            "id": c.get("id", "cav"),
            "x0": cx0,
            "x1": cx1,
            "z0": cz0,
            "z1": cz1,
            "open_frame": int(c.get("open_frame", 1)),
            "close_frame": int(c["close_frame"]) if c.get("close_frame") is not None else None,
        })

    xs = sorted(x_pts)
    zs = sorted(z_pts)

    cells: List[Tuple[int, int, str, Any]] = []
    for ix in range(len(xs) - 1):
        mx = 0.5 * (xs[ix] + xs[ix + 1])
        for iz in range(len(zs) - 1):
            mz = 0.5 * (zs[iz] + zs[iz + 1])
            covering = [c for c in norm_cavs if c["x0"] <= mx <= c["x1"] and c["z0"] <= mz <= c["z1"]]
            if not covering:
                cells.append((ix, iz, "solid", None))
                continue
            # Check if always open from frame 1 without closing
            earliest_open = min(c["open_frame"] for c in covering)
            closing_frames = [c["close_frame"] for c in covering if c["close_frame"] is not None]
            if earliest_open <= 1 and not closing_frames:
                # Permanently carved cavity
                continue
            elif earliest_open > 1:
                # Earth plug stays solid until earliest_open, then opens cleanly!
                cells.append((ix, iz, "plug", earliest_open))
            elif closing_frames:
                # Starts open, then solid cap drops in at min(closing_frames)!
                cells.append((ix, iz, "cap", min(closing_frames)))

    return _merge_cells(cells, xs, zs)


def carve_top_surface_strips(
    bounds_x: Tuple[float, float],
    top_z: float,
    cavities: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Compute top surface (grass/sand/snow/topsoil) X-segments along Z=top_z,
    respecting cavities that breach the top surface (z1 >= top_z - 0.05)."""
    x_min, x_max = float(bounds_x[0]), float(bounds_x[1])
    breaching = []
    x_pts = {x_min, x_max}
    for c in cavities:
        if float(c["z"][1]) >= top_z - 0.05:
            cx0 = max(x_min, min(x_max, float(c["x"][0])))
            cx1 = max(x_min, min(x_max, float(c["x"][1])))
            if cx1 - cx0 > 1e-4:
                x_pts.add(cx0)
                x_pts.add(cx1)
                breaching.append({
                    "x0": cx0,
                    "x1": cx1,
                    "open_frame": int(c.get("open_frame", 1)),
                    "close_frame": int(c["close_frame"]) if c.get("close_frame") is not None else None,
                })
    xs = sorted(x_pts)
    strips: List[Dict[str, Any]] = []
    for i in range(len(xs) - 1):
        xa, xb = xs[i], xs[i + 1]
        if xb - xa < 1e-4:
            continue
        mx = 0.5 * (xa + xb)
        cov = [b for b in breaching if b["x0"] <= mx <= b["x1"]]
        if not cov:
            strips.append({"x0": round(xa, 4), "x1": round(xb, 4), "cx": round(mx, 4), "w": round(xb - xa, 4), "kind": "solid", "meta": None})
        else:
            earliest_open = min(b["open_frame"] for b in cov)
            closing = [b["close_frame"] for b in cov if b["close_frame"] is not None]
            if earliest_open > 1:
                strips.append({"x0": round(xa, 4), "x1": round(xb, 4), "cx": round(mx, 4), "w": round(xb - xa, 4), "kind": "plug", "meta": earliest_open})
            elif closing:
                strips.append({"x0": round(xa, 4), "x1": round(xb, 4), "cx": round(mx, 4), "w": round(xb - xa, 4), "kind": "cap", "meta": min(closing)})
    return strips
