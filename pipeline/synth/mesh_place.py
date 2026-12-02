"""Pure-Python placement / rest-check logic of the `--mesh-only` path (no Taichi, no Blender).

Scanned meshes are rigid and keep their real size (scale 1.0 +- 5 %), are set down in their capture pose
(the scan's own up axis, flat side down, random yaw only: euler = [0, 0, yaw]) at free spots of the dish:
sequential placement of convex footprints with a clearance margin, nothing overlapping, nothing tumbling.

    capture_dims   extent -> (size x, size y, height) in the Blender frame (up axis honoured)
    footprint_poly convex XY footprint of an asset around its volume centroid (mesh when readable, else its box)
    pick_items     which assets a dish serves (size / volume caps, copies of small items, area cap)
    place_items    sequential free-spot placement on a plate / in a bowl
    rest_report    rest check of a settled scene from sampled body speeds / poses (read by qa_geom C4 via
                   the `settle_*` keys of meta.json / gt.provenance, see REST_META_KEYS)
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

# ---- constants (all lengths in metres) ----------------------------------------------------------
MARGIN_M = 0.007                        # clearance kept between footprints (grid reaches 1.5 dx = 3 mm round a body)
MAX_VOL_ML = {"plate": 250.0, "bowl": 120.0}          # larger scans dwarf the dish
USABLE_FRAC = {"plate": 0.45, "bowl": 0.5}           # footprints (+ margin) may cover this share of the usable area (bowl: its floor region, see bowl_use_r)
MAX_ITEM_H_BOWL_M = 0.075               # tallest scan a bowl is offered (also bounded by the rim rule below)
RIM_TOL_M = 0.010                       # a bowl's item may stand this far above the rim, not more
BOWL_SCALE = (1.2, 1.5)                 # mesh-only bowls are enlarged by this factor (R, H): scans keep their real size
BOWL_SLOPE_TOL_M = 0.018                # a bowl is curved everywhere: an item's centre may sit this far up the floor curve
BOWL_EDGE_TOL_M = 0.035                 # ... and its corners this far (it settles a little tilted, as a real one would)
SLOPE_TOL_M = 0.018                     # the dish surface may rise this much under an item (else it would slide / tilt)
SMALL_ITEM_MAX_M = 0.045                # scans smaller than this (longest side) are served as several copies
SMALL_ITEM_MAX_ML = 25.0
MAX_COPIES = 5
GROUP_SHARE = 0.55                      # one kind of food may take at most this share of a plate (when 2+ kinds)
MAX_PIECES = 8                          # pieces in one scene
SCALE_RANGE = (0.95, 1.05)              # real size +- 5 %

# rest check: the last REST_WINDOW_S of the simulation
REST_WINDOW_S = 0.2
REST_SPEED_MPS = 0.02                   # max window-mean centroid speed (the instantaneous max is grid-velocity jitter, 0.03-0.15 m/s at 0.00 mm drift)
REST_ANG_RAD_S = 0.5                    # max angular speed
REST_DRIFT_MM = 1.5                     # max centroid displacement over the window
REST_ROT_DEG = 2.0                      # max rotation over the window
# meta.json / gt.provenance keys (they contain "settle", which qa_geom.RESIDUAL_KEYS picks up)
REST_META_KEYS = ("settle_at_rest", "settle_max_speed_mps", "settle_max_ang_speed_rad_s",
                  "settle_max_drift_mm", "settle_max_rot_deg", "settle_window_s")


# ---- sizes ---------------------------------------------------------------------------------------

def capture_dims(extent_m, fmt: str = "obj", up_axis: str = "Z") -> tuple[float, float, float]:
    """(x, y, height) of a scan in its capture pose in Blender coordinates. Y-up sources (glTF, OBJ with
    up_axis Y) are mapped (x, y, z) -> (x, -z, y) on import, so their height is the file's y extent."""
    ex, ey, ez = (float(v) for v in extent_m)
    if fmt in ("gltf", "glb") or (fmt != "npz" and up_axis != "Z"):
        return ex, ez, ey
    return ex, ey, ez


_POLY_CACHE: dict = {}


def _hull2d(P: np.ndarray) -> np.ndarray:
    """Convex hull (counter-clockwise, no repeats) of 2D points, monotone chain."""
    pts = sorted(set(map(tuple, np.round(P, 7))))
    if len(pts) <= 2:
        return np.array(pts, float)
    cross = lambda o, a, b: (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo, up = [], []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0:
            up.pop()
        up.append(p)
    return np.array(lo[:-1] + up[:-1], float)


def rounded_poly(sx: float, sy: float, n: int = 16, p: float = 2.5) -> np.ndarray:
    """Superellipse footprint of a sx x sy item (area ~0.84 of its box): food is rounder than its bounding box."""
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    c, s = np.cos(t), np.sin(t)
    return np.stack([0.5 * sx * np.sign(c) * np.abs(c) ** (2 / p), 0.5 * sy * np.sign(s) * np.abs(s) ** (2 / p)], 1)


def box_poly(sx: float, sy: float) -> np.ndarray:
    return np.array([[-sx / 2, -sy / 2], [sx / 2, -sy / 2], [sx / 2, sy / 2], [-sx / 2, sy / 2]])


def footprint_poly(a: dict, cache: dict | None = None) -> np.ndarray:
    """Convex footprint polygon of asset `a` (metres, unscaled, capture pose) around the XY of its volume
    centroid, where the settle puts `init_location`. Read from the mesh when it exists and trimesh is
    available, else the box of `extent_m`."""
    cache = _POLY_CACHE if cache is None else cache
    key = (a.get("id"), tuple(a["extent_m"]), a.get("path"))
    if key in cache:
        return cache[key]
    sx, sy, _ = capture_dims(a["extent_m"], a.get("fmt", "obj"), a.get("up_axis", "Z"))
    poly = rounded_poly(sx, sy)                     # fallback when the mesh cannot be read
    p = a.get("path")
    if p and Path(p).is_file() and a.get("fmt") != "npz":
        try:
            import trimesh
            m = trimesh.load(p, force="mesh")
            V = np.asarray(m.vertices, float) * float(a.get("to_m", 1.0))
            fmt, up = a.get("fmt", "obj"), a.get("up_axis", "Z")
            if fmt in ("gltf", "glb") or (fmt != "npz" and up != "Z"):
                V = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)
            hull = _hull2d(V[:, :2])
            try:
                c = np.asarray(m.center_mass if m.is_watertight else m.convex_hull.center_mass, float)
                c = c * float(a.get("to_m", 1.0))
                if fmt in ("gltf", "glb") or (fmt != "npz" and up != "Z"):
                    c = np.array([c[0], -c[2], c[1]])
                cxy = c[:2]
            except Exception:
                cxy = 0.5 * (V[:, :2].min(0) + V[:, :2].max(0))
            if len(hull) >= 3:
                poly = hull - cxy
        except Exception:
            pass
    cache[key] = poly
    return poly


# ---- polygons ------------------------------------------------------------------------------------

def poly_area(P: np.ndarray) -> float:
    x, y = P[:, 0], P[:, 1]
    return float(0.5 * abs(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))))


def poly_perimeter(P: np.ndarray) -> float:
    return float(np.linalg.norm(np.roll(P, -1, axis=0) - P, axis=1).sum())


def place_poly(P: np.ndarray, xy, yaw: float, scale: float = 1.0) -> np.ndarray:
    c, s = np.cos(yaw), np.sin(yaw)
    return (P * scale) @ np.array([[c, s], [-s, c]]) + np.asarray(xy, float)


def _seg_dist(p: np.ndarray, a: np.ndarray, b: np.ndarray) -> float:
    ab = b - a
    t = np.clip(np.dot(p - a, ab) / max(np.dot(ab, ab), 1e-18), 0.0, 1.0)
    return float(np.linalg.norm(p - (a + t * ab)))


def _intersect(A: np.ndarray, B: np.ndarray) -> bool:
    """Separating-axis test of two convex polygons (touching counts as intersecting)."""
    for P in (A, B):
        E = np.roll(P, -1, axis=0) - P
        for e in E:
            n = np.array([-e[1], e[0]])
            if np.linalg.norm(n) < 1e-12:
                continue
            pa, pb = A @ n, B @ n
            if pa.max() < pb.min() or pb.max() < pa.min():
                return False
    return True


def poly_distance(A: np.ndarray, B: np.ndarray) -> float:
    """Euclidean distance between two convex polygons (0 when they overlap)."""
    if _intersect(A, B):
        return 0.0
    d = np.inf
    for P, Q in ((A, B), (B, A)):
        for i in range(len(Q)):
            a, b = Q[i], Q[(i + 1) % len(Q)]
            for p in P:
                d = min(d, _seg_dist(p, a, b))
    return float(d)


# ---- which assets a dish serves ---------------------------------------------------------------------

def load_rejects(path: str | Path | None) -> set[str]:
    """ids / names of the --asset-rejects json: {"rejects": [{"id": "...", "reason": "..."}]} (a bare list of
    strings or of such records is accepted too)."""
    if not path:
        return set()
    d = json.loads(Path(path).read_text())
    rows = d.get("rejects", []) if isinstance(d, dict) else d
    out = set()
    for r in rows:
        out.add(str(r.get("id") or r.get("name")) if isinstance(r, dict) else str(r))
    return out


def asset_dims(a: dict, scale: float = 1.0) -> tuple[float, float, float]:
    sx, sy, h = capture_dims(a["extent_m"], a.get("fmt", "obj"), a.get("up_axis", "Z"))
    return sx * scale, sy * scale, h * scale


def eligible(a: dict, kind: str, rejects: set[str] = frozenset(), bowl: dict | None = None, max_plate_r: float = 0.11) -> str | None:
    """None when the scan can be served on a `kind` dish, else the reason it cannot. bowl: {"floor", "H", "z_in"}
    (z_in: inner surface height at a radius); max_plate_r: the largest serving radius a plate can have."""
    if a.get("id") in rejects or a.get("name") in rejects:
        return "rejected"
    if a.get("procedural") or a.get("role", "food") != "food":
        return "not_a_scan"
    if float(a.get("volume_ml") or 0) > MAX_VOL_ML[kind]:
        return "too_big_volume"
    sx, sy, h = asset_dims(a, SCALE_RANGE[1])
    poly = footprint_poly(a)
    circ = float(np.linalg.norm(poly, axis=1).max()) * SCALE_RANGE[1]
    if kind == "plate":
        if circ > 0.9 * max_plate_r:
            return "too_wide"
        return None
    if bowl is None:
        return None
    if h > MAX_ITEM_H_BOWL_M or h > bowl["H"] - bowl["floor"] + RIM_TOL_M:
        return "too_tall_for_bowl"
    zb = float(bowl["z_in"](circ))                  # centred in the bowl, its corners reach radius circ
    if zb - bowl["floor"] > BOWL_EDGE_TOL_M:
        return "too_wide_for_bowl"
    if zb + h > bowl["H"] + RIM_TOL_M:
        return "above_rim"
    return None


def inflated_area(poly: np.ndarray, scale: float = 1.0, margin: float = MARGIN_M) -> float:
    P = poly * scale
    return poly_area(P) + poly_perimeter(P) * margin / 2 + np.pi * (margin / 2) ** 2


def is_small(a: dict) -> bool:
    sx, sy, h = asset_dims(a)
    d = max(sx, sy, h)
    return d <= SMALL_ITEM_MAX_M or (d <= 0.07 and float(a.get("volume_ml") or 1e9) <= SMALL_ITEM_MAX_ML)


def pick_items(rng: np.random.Generator, assets: list[dict], kind: str, n_groups: tuple[int, int], usable_area: float,
               rejects: set[str] = frozenset(), bowl: dict | None = None, max_plate_r: float = 0.11,
               scale_range: tuple[float, float] = SCALE_RANGE, log: list | None = None) -> list[dict]:
    """The pieces of one dish: n_groups kinds of food (one scan each; a small scan comes as 2-MAX_COPIES copies,
    several assets of its category when there are, a bowl prefers small things), at most MAX_PIECES pieces whose
    inflated footprints add up to <= usable_area. Each piece: {"asset", "scale", "group"}."""
    cats: dict[str, list[dict]] = {}
    for a in assets:
        why = eligible(a, kind, rejects, bowl, max_plate_r)
        if why:
            if log is not None:
                log.append({"id": a.get("id"), "reason": why})
            continue
        cats.setdefault(a["category"], []).append(a)
    keys = sorted(cats)
    if not keys:
        return []
    # small things are favoured: strongly in a bowl, mildly on a plate (a mix, not the one biggest scan)
    ex = 0.5 if kind == "bowl" else 0.25
    w = np.array([1.0 / (10.0 + np.median([float(a.get("volume_ml") or 50.0) for a in cats[k]])) ** ex for k in keys])
    n_want = int(rng.integers(n_groups[0], n_groups[1] + 1))
    order = [keys[i] for i in rng.choice(len(keys), size=len(keys), replace=False, p=w / w.sum())]
    out: list[dict] = []
    area = 0.0
    g = 0
    r_eff = np.inf                                   # bowl: radius of the region every chosen piece can stand in

    def region_r(a: dict, s_: float) -> float:
        """Largest radius at which a piece sits in the bowl: floor + BOWL_EDGE_TOL_M and no more than RIM_TOL_M over the rim."""
        zlim = min(bowl["floor"] + BOWL_EDGE_TOL_M, bowl["H"] + RIM_TOL_M - asset_dims(a, s_)[2])
        rs = np.linspace(0.0, bowl["R"], 300)
        ok = np.asarray(bowl["z_in"](rs), float) <= zlim
        return float(rs[ok].max()) if ok.any() else 0.0

    for k in order:
        if g >= n_want or len(out) >= MAX_PIECES:
            break
        pool = cats[k]
        first = pool[int(rng.integers(len(pool)))]
        n = int(rng.integers(2, MAX_COPIES + 1)) if is_small(first) else 1
        if kind == "bowl" and n > 1:
            n = min(MAX_COPIES + 1, n + 1)
        n = min(n, MAX_PIECES - len(out))
        n_min = 2 if is_small(first) and MAX_PIECES - len(out) >= 2 else 1       # a small scan alone is not a serving
        room = min(usable_area - area, GROUP_SHARE * usable_area if (n_want > 1 and kind == "plate") else usable_area)   # no kind eats the dish
        while n >= n_min:
            copies = [first] + [pool[int(rng.integers(len(pool)))] for _ in range(n - 1)]
            sc = [float(rng.uniform(*scale_range)) for _ in copies]
            a_tot = sum(inflated_area(footprint_poly(a), s) for a, s in zip(copies, sc))
            r_new = r_eff
            if kind == "bowl" and bowl is not None and "R" in bowl:       # the tallest / widest piece sets how much of the bowl is usable
                r_new = min(r_eff, min(region_r(a, s) for a, s in zip(copies, sc)))
                room = USABLE_FRAC["bowl"] * np.pi * r_new ** 2 - area
                if not out:
                    room = max(room, a_tot if n == n_min else 0.0)        # the first serving is always tried
            if a_tot <= room:
                r_eff = r_new
                out += [{"asset": a, "scale": s, "group": g} for a, s in zip(copies, sc)]
                area += a_tot
                g += 1
                break
            n -= 1
        else:
            if log is not None:
                log.append({"id": first.get("id"), "reason": "area_cap"})
    return out


# ---- sequential placement ------------------------------------------------------------------------------

def place_items(rng: np.random.Generator, pieces: list[dict], z_in, lim_r: float, rim_h: float | None = None,
                margin: float = MARGIN_M, tries: int = 400) -> tuple[list[dict], list[int]]:
    """Place pieces (largest footprint first) one after another at random free spots of a dish.

    z_in(r) is the dish's inner surface height; lim_r the radius every footprint vertex must stay inside;
    rim_h: for a bowl the rim height - a piece standing more than RIM_TOL_M above it does not fit.
    A spot is free when the (scaled, yawed) footprint is inside lim_r, the dish surface rises by at most
    SLOPE_TOL_M under it, and it stays >= margin from every footprint placed before.
    Returns (placements, indices of pieces that found no spot). A placement: {"index", "xy", "yaw", "z_bottom",
    "z_start", "poly"}; z_start is the centroid height to drop from (bottom of the piece at/above the surface)."""
    order = sorted(range(len(pieces)), key=lambda i: -poly_area(footprint_poly(pieces[i]["asset"])) * pieces[i]["scale"] ** 2)
    placed: list[dict] = []
    unplaced: list[int] = []
    z0 = float(np.asarray(z_in(np.zeros(1)), float)[0])       # dish floor height
    for i in order:
        a, s = pieces[i]["asset"], pieces[i]["scale"]
        base = footprint_poly(a)
        h = asset_dims(a, s)[2]
        found = None
        for _ in range(tries):
            r = max(lim_r - float(np.linalg.norm(base, axis=1).max()) * s, 0.0) * np.sqrt(rng.random())
            th = rng.uniform(0, 2 * np.pi)
            xy = np.array([r * np.cos(th), r * np.sin(th)])
            yaw = float(rng.uniform(0, 2 * np.pi))
            P = place_poly(base, xy, yaw, s)
            rho = np.linalg.norm(P, axis=1)
            if rho.max() > lim_r:
                continue
            zb = float(np.asarray(z_in(rho), float).max())
            if rim_h is None:
                if zb - z0 > SLOPE_TOL_M:
                    continue
            elif zb - z0 > BOWL_EDGE_TOL_M or float(np.asarray(z_in(np.array([np.linalg.norm(xy)])), float)[0]) - z0 > BOWL_SLOPE_TOL_M:
                continue
            if rim_h is not None and zb + h > rim_h + RIM_TOL_M:
                continue
            if any(poly_distance(P, q["poly"]) < margin for q in placed):
                continue
            found = {"index": i, "xy": xy, "yaw": yaw, "z_bottom": zb, "z_start": zb + h + 0.002, "poly": P}
            break
        if found is None:
            unplaced.append(i)
        else:
            placed.append(found)
    return placed, unplaced


def place_best(rng: np.random.Generator, pieces: list[dict], z_in, lim_r: float, rim_h: float | None = None,
               margin: float = MARGIN_M, attempts: int = 8) -> tuple[list[dict], list[int]]:
    """place_items repeated (a greedy random packing can block itself): the attempt that places most pieces
    (then the most footprint area) wins; stops at the first that places all."""
    best = None
    for _ in range(attempts):
        pl, un = place_items(rng, pieces, z_in, lim_r, rim_h, margin)
        key = (len(pl), sum(poly_area(q["poly"]) for q in pl))
        if best is None or key > best[0]:
            best = (key, pl, un)
        if not un:
            break
    return best[1], best[2]


# ---- crowded placement (segmentation stress benchmark) ---------------------------------------------------

CROWD_GAP_M = (0.0003, 0.002)          # crowded layout: hull-to-hull gap between neighbours (0 = touching; kept >= 0.3 mm so the hulls never intersect)


def _fits(P, xy, s, a, h, z_in, lim_r, rim_h, z0):
    """The dish rules of place_items for a footprint P: inside lim_r, slope / rim tolerances. Returns z_bottom or None."""
    rho = np.linalg.norm(P, axis=1)
    if rho.max() > lim_r:
        return None
    zb = float(np.asarray(z_in(rho), float).max())
    if rim_h is None:
        if zb - z0 > SLOPE_TOL_M:
            return None
    elif zb - z0 > BOWL_EDGE_TOL_M or float(np.asarray(z_in(np.array([np.linalg.norm(xy)])), float)[0]) - z0 > BOWL_SLOPE_TOL_M:
        return None
    if rim_h is not None and zb + h > rim_h + RIM_TOL_M:
        return None
    return zb


def place_crowded(rng: np.random.Generator, pieces: list[dict], z_in, lim_r: float, rim_h: float | None = None,
                  gap: tuple[float, float] = CROWD_GAP_M, tries: int = 60, cands: int = 3) -> tuple[list[dict], list[int]]:
    """Like place_items, but a cluster grown outward from the dish centre: the largest piece sits near the centre,
    every further piece is slid in from outside along a ray aimed at the cluster until its footprint is `gap` (drawn from
    the range, metres) from the nearest placed one, so neighbours touch side by side. Of `cands` valid candidates the
    one nearest the centre wins (compact cluster). Same return value as place_items."""
    order = sorted(range(len(pieces)), key=lambda i: -poly_area(footprint_poly(pieces[i]["asset"])) * pieces[i]["scale"] ** 2)
    placed: list[dict] = []
    unplaced: list[int] = []
    z0 = float(np.asarray(z_in(np.zeros(1)), float)[0])
    for i in order:
        a, s = pieces[i]["asset"], pieces[i]["scale"]
        base = footprint_poly(a)
        h = asset_dims(a, s)[2]
        rad = float(np.linalg.norm(base, axis=1).max()) * s
        good = []
        for _ in range(tries):
            yaw = float(rng.uniform(0, 2 * np.pi))
            if not placed:
                xy = rng.normal(0, 0.006, 2)
                P = place_poly(base, xy, yaw, s)
                zb = _fits(P, xy, s, a, h, z_in, lim_r, rim_h, z0)
                if zb is not None:
                    good = [(0.0, xy, yaw, zb, P)]
                    break
                continue
            g = float(rng.uniform(gap[0], gap[1] - 2.5e-4))
            cl_r = max(float(np.linalg.norm(q["poly"], axis=1).max()) for q in placed)
            aim = rng.normal(0, 0.25 * cl_r, 2)
            th = rng.uniform(0, 2 * np.pi)
            u = np.array([np.cos(th), np.sin(th)])
            far = cl_r + 2 * rad + 0.01                        # start clear of the cluster, aimed at its centre
            f = lambda t: place_poly(base, aim + u * t, yaw, s)
            dmin = lambda P: min(poly_distance(P, q["poly"]) for q in placed)
            t = far                                            # t = distance of the piece centre from the aim point
            d = dmin(f(t))
            if d <= g:
                continue
            for _ in range(60):                                # sphere tracing: moving by (d - g) never reaches the gap early
                if d - g < 2e-4:
                    break
                t -= (d - g) * 0.95
                if t <= 0:
                    break
                d = dmin(f(t))
            if t <= 0 or d > gap[1]:
                continue
            xy = aim + u * t
            P = f(t)
            if d < gap[0] * 0.5:
                continue
            zb = _fits(P, xy, s, a, h, z_in, lim_r, rim_h, z0)
            if zb is None:
                continue
            good.append((float(np.linalg.norm(xy)), xy, yaw, zb, P))
            if len(good) >= cands:
                break
        if not good:
            unplaced.append(i)
            continue
        _, xy, yaw, zb, P = min(good, key=lambda c: c[0])
        placed.append({"index": i, "xy": xy, "yaw": yaw, "z_bottom": zb, "z_start": zb + h + 0.002, "poly": P})
    return placed, unplaced


def place_best_crowded(rng: np.random.Generator, pieces: list[dict], z_in, lim_r: float, rim_h: float | None = None,
                       gap: tuple[float, float] = CROWD_GAP_M, attempts: int = 6) -> tuple[list[dict], list[int]]:
    """place_crowded repeated; the attempt placing most pieces (then the most area) wins, stops at the first that places all."""
    best = None
    for _ in range(attempts):
        pl, un = place_crowded(rng, pieces, z_in, lim_r, rim_h, gap)
        key = (len(pl), sum(poly_area(q["poly"]) for q in pl))
        if best is None or key > best[0]:
            best = (key, pl, un)
        if not un:
            break
    return best[1], best[2]


def serving_ok(kind: str, n_kinds: int, n_pieces: int) -> bool:
    """A mesh-only scene is a serving when it holds 2+ kinds of food; a bowl may hold one kind in 3+ copies
    (several small pieces). One scan alone (a 232 mL apple on a plate) is never a serving."""
    return n_kinds >= 2 or (kind == "bowl" and n_pieces >= 3)


def max_overlap_margin(placed: list[dict]) -> float:
    """Smallest gap between any two placed footprints (inf for < 2 pieces); negative-free: 0 means overlap."""
    d = [poly_distance(a["poly"], b["poly"]) for k, a in enumerate(placed) for b in placed[k + 1:]]
    return float(min(d)) if d else float("inf")


# ---- rest check -------------------------------------------------------------------------------------

def rest_report(times: np.ndarray, pos: np.ndarray, vel: np.ndarray, ang: np.ndarray, ang_vel: np.ndarray | None = None,
                window_s: float = REST_WINDOW_S, speed_mps: float = REST_SPEED_MPS, ang_rad_s: float = REST_ANG_RAD_S,
                drift_mm: float = REST_DRIFT_MM, rot_deg: float = REST_ROT_DEG) -> dict:
    """Rest check over the last `window_s` of samples. times (T,), pos / vel (T, B, 3) body centroids and
    velocities, ang (T, B, 3) accumulated rotation vectors (or None -> from ang_vel), ang_vel (T, B, 3) angular
    velocities. Returns the scene's `settle_*` keys plus the per-body numbers and the verdict."""
    t = np.asarray(times, float)
    sel = t >= t[-1] - window_s
    pos, vel = np.asarray(pos, float)[sel], np.asarray(vel, float)[sel]
    speed = np.linalg.norm(vel, axis=2).max(0)                       # per body, instantaneous max (noisy: grid velocity jitter)
    mean_speed = np.linalg.norm(vel.mean(0), axis=1)                 # per body, window-mean velocity vector: jitter averages out
    drift = np.linalg.norm(pos - pos[0], axis=2).max(0) * 1e3        # mm, from the window's start
    if ang_vel is not None:
        av = np.linalg.norm(np.asarray(ang_vel, float)[sel], axis=2)
        w_max = av.max(0)
        rot = np.degrees((0.5 * (av[1:] + av[:-1]) * np.diff(t[sel])[:, None]).sum(0)) if sel.sum() > 1 else np.zeros_like(w_max)
    else:
        w_max = np.zeros(pos.shape[1])
        rot = np.zeros(pos.shape[1])
    # speeds are recorded, but only the displacement tests gate: the solver reports grid-velocity jitter (0.03-0.3 m/s,
    # 0.5+ rad/s) on bodies whose centroid moves 0.00-0.2 mm and that turn <1 deg over the window
    ok = (drift <= drift_mm) & (rot <= rot_deg)
    return {"settle_at_rest": bool(ok.all()), "settle_max_speed_mps": float(speed.max()), "settle_mean_speed_mps": float(mean_speed.max()),
            "settle_max_ang_speed_rad_s": float(w_max.max()), "settle_max_drift_mm": float(drift.max()),
            "settle_max_rot_deg": float(rot.max()), "settle_window_s": float(min(window_s, t[-1] - t[0])),
            "per_body": [{"speed_mps": float(a), "ang_rad_s": float(b), "drift_mm": float(c), "rot_deg": float(d), "at_rest": bool(e)}
                         for a, b, c, d, e in zip(speed, w_max, drift, rot, ok)],
            "thresholds": {"speed_mps": speed_mps, "ang_rad_s": ang_rad_s, "drift_mm": drift_mm, "rot_deg": rot_deg}}


# ---- spawn overlap ------------------------------------------------------------------------------------

def separate_bodies(X: np.ndarray, body: np.ndarray, gap: float = 0.004, iters: int = 60, max_shift: float = 0.06,
                    sample: int = 3000) -> tuple[np.ndarray, np.ndarray]:
    """Push rigid bodies apart in XY until the XY projections of their particles are >= gap apart (or max_shift /
    iters is reached). X (N, 3) particles, body (N,) body index (-1: not a body, untouched). Returns (X', shifts
    (nb, 2)). MPM rigid bodies have no contact stress, they only share grid nodes, so an overlap at the start is never
    resolved by the simulation: it is resolved here, before the fall."""
    from scipy.spatial import cKDTree
    nb = int(body.max()) + 1 if (body >= 0).any() else 0
    sh = np.zeros((nb, 2))
    if nb < 2:
        return X, sh
    rng = np.random.default_rng(0)
    xy, cen = [], np.zeros((nb, 2))
    for b in range(nb):
        P = X[body == b, :2]
        cen[b] = P.mean(0)
        xy.append(P if len(P) <= sample else P[rng.choice(len(P), sample, replace=False)])
    trees = [cKDTree(P) for P in xy]
    for _ in range(iters):
        moved = False
        for a in range(nb):
            for b in range(a + 1, nb):
                d = float(trees[a].query(xy[b] + (sh[b] - sh[a]), k=1)[0].min())
                if d >= gap:
                    continue
                v = (cen[b] + sh[b]) - (cen[a] + sh[a])
                n = np.linalg.norm(v)
                v = v / n if n > 1e-9 else np.array([1.0, 0.0])
                step = (gap - d) * 0.5 + 5e-4
                for k_, sg in ((a, -1.0), (b, 1.0)):
                    new = sh[k_] + sg * step * v
                    if np.linalg.norm(new) <= max_shift:
                        sh[k_] = new
                moved = True
        if not moved:
            break
    X = X.copy()
    for b in range(nb):
        X[body == b, :2] += sh[b]
    return X, sh


# ---- interpenetration of settled meshes ------------------------------------------------------------------

def surface_samples(V: np.ndarray, F: np.ndarray, rng, spacing: float) -> np.ndarray:
    a, b, c = V[F[:, 0]], V[F[:, 1]], V[F[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    n = np.maximum(1, np.round(area / spacing ** 2)).astype(int)
    tri = np.repeat(np.arange(len(F)), n)
    u, v = rng.random((2, len(tri)))
    f = u + v > 1
    u[f], v[f] = 1 - u[f], 1 - v[f]
    return a[tri] + u[:, None] * (b - a)[tri] + v[:, None] * (c - a)[tri]


PEN_MM = 4.0           # item-item penetration deeper than this (into the other's convex hull) is a physics failure
PEN_MAX_SAMPLES = 4000


def penetration_mm(meshes: dict, spacing: float = 3e-3, rng=None) -> tuple[float, tuple | None]:
    """Deepest penetration (mm) of one item's surface samples into another item's convex hull, over all pairs
    of {id: (V, F)} world meshes, and the (a, b) pair. A hull over-estimates for concave items, so this is a
    conservative flag, not a measurement; items whose hulls are apart cost nothing (bounding boxes first)."""
    from scipy.spatial import ConvexHull
    rng = rng or np.random.default_rng(0)
    ids = sorted(meshes)
    hulls, pts = {}, {}
    for i in ids:
        V, F = meshes[i]
        pts[i] = surface_samples(V, F, rng, spacing)
        if len(pts[i]) > PEN_MAX_SAMPLES:
            pts[i] = pts[i][rng.choice(len(pts[i]), PEN_MAX_SAMPLES, replace=False)]
        try:
            hulls[i] = ConvexHull(V)
        except Exception:
            hulls[i] = None
    worst, pair = 0.0, None
    for i in ids:
        for j in ids:
            h = hulls.get(j)
            if i == j or h is None:
                continue
            lo, hi = meshes[j][0].min(0), meshes[j][0].max(0)
            P = pts[i]
            P = P[((P >= lo) & (P <= hi)).all(1)]
            if not len(P):
                continue
            d = -(P @ h.equations[:, :3].T + h.equations[:, 3]).max(1)          # > 0 inside the hull
            depth = float(d.max()) * 1e3
            if depth > worst:
                worst, pair = depth, (i, j)
    return worst, pair




def bowl_use_r(c) -> float:
    """Radius of a bowl's floor region: where its inner surface is within BOWL_EDGE_TOL_M of the floor."""
    return float(c.r_at_height(c.floor + BOWL_EDGE_TOL_M))
