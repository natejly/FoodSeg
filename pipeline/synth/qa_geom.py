"""Geometry / camera checks of the synthetic-scene QA gate (see synth.qa_common).

Every check is  f(scene: SceneData, assets: dict | None = None, thresh: dict | None = None) -> {name: result}
and works from the ground-truth surface samples (gt/points.npz, WORLD frame: z up, table z = 0, metres) plus gt.json /
frames.jsonl; no meshes, no Blender. All numbers live in GEOM_THRESH (override per call with `thresh`).

Groups: B1 item-item, B2 item-container, B3 item-table penetration; C1 floating, C2 off-container, C3 over-rim,
C4 rest stability; D1/D2 volume consistency; E1-E4 camera framing. Items that are "offending" are listed in the result
field `items` (item ids) when a check warns / fails.
"""
from __future__ import annotations

import functools
import json
import math

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import ConvexHull, cKDTree

from .qa_common import CONTAINER_ID, DISTRACTOR_ID, grade, res

# Every entry: value or {"warn":..,"fail":..}; units in the name. `lower_is_worse` ones are listed in _LOWER_WORSE.
GEOM_THRESH: dict = {
    # --- shared -----------------------------------------------------------------------------------------------
    "vox_mm": 2.0,                    # voxel pitch of the occupancy grids: ~ the 1.5-2 mm sample spacing (finer = holes)
    "k_robust": 10,                   # k-th largest sample instead of the max: ignores <= k-1 stray samples (noise, spikes)
    "contact_tol_mm": 4.0,            # 'touching': sample spacing (2 mm) on both surfaces + 1-2 mm soft contact / settle slack
    "max_samples": 150000,            # cap of points handed to a cKDTree / voxel grid (speed)
    # --- B1 item-item -------------------------------------------------------------------------------------------
    "B1_depth_mm": {"warn": 4.0, "fail": 6.0},      # penetration depth: voxel quantisation (+-2) + sample spacing (2) = ~4 mm noise floor; the mf3dplate validator flagged > 5 mm
    "B1_overlap_frac": {"warn": 0.03, "fail": 0.05},  # overlap volume / smaller item volume; validator used 5 % as a problem
    "B1_open_ratio": 0.6,             # solid-voxel volume / gt volume below this -> surface is open, interior unusable (skipped)
    # --- B2 / B3 -------------------------------------------------------------------------------------------------
    "B2_depth_mm": {"warn": 3.0, "fail": 5.0},      # normal depth below the container top surface; 2 mm height-field cell + 1-2 mm normal soft contact
    "B3_table_mm": {"warn": 3.0, "fail": 6.0},      # below the table plane z=0; same as B2 (contact tolerance: 2 mm sample spacing + 1-2 mm soft contact)
    "B3_base_mm": {"warn": 3.0, "fail": 6.0},       # below the container underside (item through the dish base); same as B2
    "hf_cell_mm": 2.0,                # height-field cell of the container: = sample spacing
    # --- C1 floating / C4 stability --------------------------------------------------------------------------------
    "C1_gap_mm": {"warn": 6.0, "fail": 12.0},       # unsupported gap: 1.5x contact tol warns; > 12 mm is visibly airborne (validator: floating > 5 mm to dish and > 3 to items)
    "C4_tip_mm": {"warn": 5.0, "fail": 15.0},       # CoM outside the support hull by this much (xy)
    "C4_tip_rel": {"warn": 0.05, "fail": 0.20},     # ... relative to the item's horizontal width; warn/fail need BOTH mm and rel
    "C4_min_support_pts": 6,          # fewer support samples: item considered unmeasurable for stability
    # --- C2 / C3 container footprint ------------------------------------------------------------------------------
    "C2_centroid_margin_mm": 0.0,     # centroid beyond the outer rim edge by more than this -> fail (centre of food off the dish)
    "C2_outside_share": {"warn": 0.25, "fail": 0.5},  # share of samples beyond the outer rim edge; a quarter hanging over is already odd
    "C2_table_z_mm": 4.0,             # 'resting on the table': sample z below this (dish floor >= 4 mm, so inside-the-dish items never qualify)
    "C2_table_off_margin_mm": 3.0,    # ... and farther than this beyond the outer rim edge
    "C2_table_min_samples": 50,       # >= this many such samples (~ 2 cm^2 of table contact at 2 mm spacing)
    "C3_excess_mm": {"warn": 15.0, "fail": 30.0},   # radial excess beyond the rim; plates may carry a stable overhang (real data: p90 14 mm, p99 32 mm)
    "C3_share": {"warn": 0.25, "fail": 0.40},       # share of samples (volume proxy) beyond the rim (real data p99 0.37)
    "C3_rim_margin_mm": 2.0,          # CoM above the bowl rim height + this and outside the inner rim edge
    # --- D volume ---------------------------------------------------------------------------------------------------
    "D1_rel_err": {"warn": 0.02, "fail": 0.05},     # |gt / (asset x |det pose|) - 1|; validator flagged 2 %
    "D1b_rel_err": {"warn": 0.30},    # warn only: voxel solid volume vs gt volume (2 mm voxels bias thin items; open surfaces excluded)
    "D2_scene_vol_tol": 0.10,         # = manifest.VOLUME_TOL
    "D2_hull_slack": 0.02,            # hull_volume_ml >= volume_ml * (1 - slack)
    # --- E camera ---------------------------------------------------------------------------------------------------
    "E1_margin": 0.02,                # fraction of the image size a container point may exceed the border and still count 'inside'
    "E1_inside_frac": 0.8,            # a frame is 'mostly in view' when this share of container samples projects inside
    "E1_frac_mostly": {"warn": 0.5, "fail": 0.25},  # fraction of frames mostly in view; plate touches the border in ~1/4 of frames by design
    "E2_near_m": {"warn": 0.10, "fail": 0.06},      # min of noise-free gt depth_clean: camera within a few cm of visible geometry = near-plane clipping risk (real data p10 0.127, p50 0.154); LiDAR 0.18 m min range is the sensor model's dropouts, not a render defect
    "E2_cam_warn_m": 0.05,            # camera-to-nearest-GT-sample distance below this warns at most (info otherwise)
    "E3_outside_frac": 0.005,         # an item is 'cut' in a frame when more than this share of its samples is outside the image
    "E3_cut_frame_frac": {"warn": 0.25, "fail": 0.50},  # fraction of frames with any cut item
    "E4_range_deg": {"warn": 250.0, "fail": 180.0},     # covered azimuth range (generator sweeps 1.6-2.0 pi on 85 % of the frames)
}
_LOWER_WORSE = {"E1_frac_mostly", "E2_near_m", "E4_range_deg"}

# item shapes / names whose rest stability is not meaningful (poured mounds, sheets, leaf piles)
STABILITY_EXEMPT_SHAPES = ("pile", "sheet", "leaf", "cloth", "topping", "fill")
UNMEASURABLE_NAMES = ("leaf", "leaves", "lettuce", "cloth", "salad-sheet")

# keys looked for in meta.json / gt.json (provenance, render) as physics settle residuals
RESIDUAL_KEYS = ("settle", "residual", "velocity", "kinetic", "max_speed", "vel_")


def _T(thresh):
    t = dict(GEOM_THRESH)
    if thresh:
        t.update(thresh)
    return t


def _wf(t, name):
    v = t[name]
    return float(v["warn"]), float(v.get("fail", float("inf")) if name not in _LOWER_WORSE else v["fail"])


def _grade(t, name, value, msg="", **extra):
    w, f = _wf(t, name)
    return grade(value, w, f, higher_is_worse=name not in _LOWER_WORSE, msg=msg, **extra)


def _safe(*names):
    """Never raise: a crash becomes a failing record for every name of the check."""
    def deco(fn):
        @functools.wraps(fn)
        def wrapper(scene, assets=None, thresh=None):
            try:
                return fn(scene, assets, _T(thresh))
            except Exception as e:  # noqa: BLE001
                return {n: res("fail", None, None, f"could not evaluate: {type(e).__name__}: {e}") for n in names}
        wrapper.names = names
        return wrapper
    return deco


def _na(names, msg):
    return {n: res("na", None, None, msg) for n in names}


def _worst(*rs):
    order = {"pass": 0, "na": 0, "warn": 1, "fail": 2}
    return max(rs, key=lambda r: order[r["status"]])


def _kth(x, k):
    """k-th largest of x (0.0 when fewer than k values)."""
    x = np.asarray(x, float)
    if x.size < k:
        return 0.0
    return float(np.partition(x, x.size - k)[x.size - k])


def _sub(P, n, seed=0):
    if len(P) <= n:
        return P
    return P[np.random.default_rng(seed).choice(len(P), n, replace=False)]


# ----------------------------------------------------------------------------------------------------------------
# scene context (cached on the SceneData)
# ----------------------------------------------------------------------------------------------------------------
class _Ctx:
    def __init__(self, scene, t):
        pts = scene.points()
        if pts is None:
            raise ValueError("gt/points.npz missing or unreadable")
        if not scene.gt:
            raise ValueError("gt.json missing or unreadable")
        X, lab = pts
        self.items = [it for it in scene.items if "id" in it]
        self.P = {it["id"]: X[lab == it["id"]] for it in self.items}
        self.C = X[lab == CONTAINER_ID]
        self.clutter = X[lab == DISTRACTOR_ID]
        self.info = {it["id"]: it for it in self.items}
        self.cont = scene.gt.get("container") or {}


def _ctx(scene, t) -> _Ctx:
    c = scene._cache
    if "qa_geom_ctx" not in c:
        c["qa_geom_ctx"] = _Ctx(scene, t)
    return c["qa_geom_ctx"]


def _name(ctx, i):
    return ctx.info[i].get("name", str(i))


# ----------------------------------------------------------------------------------------------------------------
# voxel solids from surface samples
# ----------------------------------------------------------------------------------------------------------------
_S26 = np.ones((3, 3, 3), bool)


class _Vox:
    """Solid occupancy of one item on the global lattice idx = floor(p / pitch): sealed shell, interior, core, EDT."""

    def __init__(self, P, pitch):
        self.pitch = pitch
        idx = np.floor(P / pitch).astype(np.int64)
        pad = 3
        self.lo = idx.min(0) - pad
        shape = tuple(idx.max(0) - self.lo + pad + 1)
        occ = np.zeros(shape, bool)
        j = idx - self.lo
        occ[j[:, 0], j[:, 1], j[:, 2]] = True
        self.n_occ = int(occ.sum())
        sealed = ndi.binary_dilation(occ, _S26)
        lab, _ = ndi.label(~sealed)
        outside = lab == lab[0, 0, 0]
        self.interior = ~outside
        self.core = self.interior & ~sealed
        solid = ndi.binary_erosion(self.interior, _S26)
        # a surface voxel layer counts as a full voxel but holds only half of its volume on average
        self.volume_ml = max(0.0, (float(solid.sum()) - 0.5 * self.n_occ)) * pitch ** 3 * 1e6
        self.edt = ndi.distance_transform_edt(self.interior).astype(np.float32) if self.core.any() else None
        self.solid = solid

    def _lookup(self, P):
        j = np.floor(P / self.pitch).astype(np.int64) - self.lo
        ok = np.all((j >= 0) & (j < np.array(self.core.shape)), axis=1)
        return j, ok

    def depth_mm(self, P):
        """Per sample: depth below B's surface (mm) for samples inside the core, else 0 (surface voxel = EDT 2 voxels)."""
        j, ok = self._lookup(P)
        d = np.zeros(len(P))
        if self.edt is None or not ok.any():
            return d
        jj = j[ok]
        inside = self.core[jj[:, 0], jj[:, 1], jj[:, 2]]
        e = self.edt[jj[:, 0], jj[:, 1], jj[:, 2]]
        d[np.flatnonzero(ok)] = np.where(inside, np.maximum(e - 2.0, 0.0) * self.pitch * 1e3, 0.0)
        return d

    def overlap_ml(self, other):
        """Volume (mL) of self's solid inside other's core (>= 1 voxel below other's surface); touching surfaces give 0."""
        lo = np.maximum(self.lo, other.lo)
        hi = np.minimum(self.lo + np.array(self.core.shape), other.lo + np.array(other.core.shape))
        if (hi <= lo).any():
            return 0.0
        sl = lambda o: tuple(slice(l - s, h - s) for l, h, s in zip(lo, hi, o.lo))  # noqa: E731
        n = max(float((self.solid[sl(self)] & other.core[sl(other)]).sum()), float((other.solid[sl(other)] & self.core[sl(self)]).sum()))
        return n * self.pitch ** 3 * 1e6


def _voxels(scene, ctx, t) -> dict:
    """item id -> {"vox": _Vox | None, "closed": bool, "note": str}; cached per scene (keyed by pitch)."""
    key = ("qa_geom_vox", t["vox_mm"], t["B1_open_ratio"])
    if key in scene._cache:
        return scene._cache[key]
    out = {}
    for i, P in ctx.P.items():
        if len(P) < 50:
            out[i] = {"vox": None, "closed": False, "note": "too few samples"}
            continue
        try:
            v = _Vox(_sub(P, int(t["max_samples"])), t["vox_mm"] * 1e-3)
        except Exception as e:  # noqa: BLE001
            out[i] = {"vox": None, "closed": False, "note": f"voxelisation failed: {type(e).__name__}"}
            continue
        gv = float(ctx.info[i].get("volume_ml") or 0.0)
        closed = v.core.any() and gv > 0 and v.volume_ml >= t["B1_open_ratio"] * gv
        out[i] = {"vox": v, "closed": bool(closed), "note": "" if closed else
                  f"open surface (solid {v.volume_ml:.1f} mL vs gt {gv:.1f} mL)"}
    scene._cache[key] = out
    return out


# ----------------------------------------------------------------------------------------------------------------
# B1
# ----------------------------------------------------------------------------------------------------------------
_B1 = ("B1_item_item_depth", "B1_item_item_overlap")


@_safe(*_B1)
def check_b1(scene, assets, t):
    ctx = _ctx(scene, t)
    vox = _voxels(scene, ctx, t)
    k = int(t["k_robust"])
    ids = sorted(ctx.P)
    pairs, skipped = [], {}
    for i in ids:
        if not vox[i]["closed"]:
            skipped[i] = vox[i]["note"]
    for a_i in range(len(ids)):
        for b_i in range(a_i + 1, len(ids)):
            a, b = ids[a_i], ids[b_i]
            va, vb = vox[a], vox[b]
            d_ab = d_ba = None
            if vb["closed"]:
                d_ab = _kth(vb["vox"].depth_mm(ctx.P[a]), k)
            if va["closed"]:
                d_ba = _kth(va["vox"].depth_mm(ctx.P[b]), k)
            if d_ab is None and d_ba is None:
                continue
            row = {"a": a, "b": b, "a_name": _name(ctx, a), "b_name": _name(ctx, b),
                   "depth_mm": max(x for x in (d_ab, d_ba) if x is not None), "depth_a_into_b_mm": d_ab, "depth_b_into_a_mm": d_ba}
            if va["closed"] and vb["closed"]:
                ml = va["vox"].overlap_ml(vb["vox"])
                small = min(float(ctx.info[a].get("volume_ml") or 0), float(ctx.info[b].get("volume_ml") or 0))
                row["overlap_ml"] = ml
                row["overlap_frac"] = ml / small if small > 0 else float("nan")
            pairs.append(row)
    note = "; ".join(f"item {i} skipped ({n})" for i, n in skipped.items())
    if not pairs:
        msg = "no item pair measurable" + (f" ({note})" if note else "")
        return _na(_B1, msg)
    wd = max(pairs, key=lambda r: r["depth_mm"])
    r1 = _grade(t, "B1_depth_mm", wd["depth_mm"],
                f"worst pair {wd['a']} {wd['a_name']} / {wd['b']} {wd['b_name']}: {wd['depth_mm']:.1f} mm" + (f"; {note}" if note else ""),
                pairs=pairs, skipped=skipped, worst_pair=[wd["a"], wd["b"]])
    if r1["status"] != "pass":
        r1["items"] = [wd["a"], wd["b"]]
    withov = [r for r in pairs if "overlap_frac" in r and np.isfinite(r["overlap_frac"])]
    if not withov:
        r2 = res("na", None, None, "no pair with two closed interiors" + (f" ({note})" if note else ""), pairs=pairs, skipped=skipped)
    else:
        wo = max(withov, key=lambda r: r["overlap_frac"])
        r2 = _grade(t, "B1_overlap_frac", wo["overlap_frac"],
                    f"worst pair {wo['a']} {wo['a_name']} / {wo['b']} {wo['b_name']}: {wo['overlap_ml']:.2f} mL = {100 * wo['overlap_frac']:.1f} % of the smaller",
                    pairs=pairs, skipped=skipped, worst_pair=[wo["a"], wo["b"]])
        if r2["status"] != "pass":
            r2["items"] = [wo["a"], wo["b"]]
    return {_B1[0]: r1, _B1[1]: r2}


# ----------------------------------------------------------------------------------------------------------------
# container height fields (B2 / B3)
# ----------------------------------------------------------------------------------------------------------------
class _HF:
    """Top and bottom surface height fields of the container samples on an xy grid."""

    def __init__(self, C, cell):
        self.cell = cell
        self.lo = np.floor(C[:, :2].min(0) / cell).astype(np.int64) - 2
        n = np.floor(C[:, :2].max(0) / cell).astype(np.int64) - self.lo + 3
        j = np.floor(C[:, :2] / cell).astype(np.int64) - self.lo
        top = np.full(tuple(n), -np.inf)
        bot = np.full(tuple(n), np.inf)
        np.maximum.at(top, (j[:, 0], j[:, 1]), C[:, 2])
        np.minimum.at(bot, (j[:, 0], j[:, 1]), C[:, 2])
        valid = np.isfinite(top)
        # close single-cell holes: fill cells from the nearest valid one when a closing of the mask covers them
        closed = ndi.binary_closing(valid, np.ones((3, 3), bool), iterations=1)
        _, (ii, jj) = ndi.distance_transform_edt(~valid, return_indices=True)
        self.top = np.where(closed, top[ii, jj], np.nan)
        self.bot = np.where(closed, bot[ii, jj], np.nan)
        gy, gx = np.gradient(np.where(np.isfinite(self.top), self.top, 0.0), cell)
        slope2 = gx ** 2 + gy ** 2
        self.cos = 1.0 / np.sqrt(1.0 + slope2)
        # top-surface samples only (not the outer wall / underside): within 1 mm + one cell of slope below the cell top
        top_c, _, _ = self.look(C)
        slope = np.sqrt(1.0 / np.maximum(self.look(C)[2], 1e-3) ** 2 - 1.0)
        keep = np.isfinite(top_c) & (C[:, 2] >= top_c - (1e-3 + slope * cell))
        self.top_pts = C[keep]
        self.top_tree = cKDTree(self.top_pts) if keep.sum() >= 10 else None

    def look(self, P):
        j = np.floor(P[:, :2] / self.cell).astype(np.int64) - self.lo
        ok = np.all((j >= 0) & (j < np.array(self.top.shape)), axis=1)
        jc = np.where(ok[:, None], j, 0)
        top = np.where(ok, self.top[jc[:, 0], jc[:, 1]], np.nan)
        bot = np.where(ok, self.bot[jc[:, 0], jc[:, 1]], np.nan)
        cs = np.where(ok, self.cos[jc[:, 0], jc[:, 1]], 1.0)
        return top, bot, cs


def _hf(scene, ctx, t):
    key = ("qa_geom_hf", t["hf_cell_mm"])
    if key not in scene._cache:
        scene._cache[key] = _HF(_sub(ctx.C, int(t["max_samples"])), t["hf_cell_mm"] * 1e-3) if len(ctx.C) >= 100 else None
    return scene._cache[key]


@_safe("B2_item_container")
def check_b2(scene, assets, t):
    ctx = _ctx(scene, t)
    hf = _hf(scene, ctx, t)
    if hf is None:
        return _na(("B2_item_container",), "no container samples")
    k = int(t["k_robust"])
    rows = []
    for i, P in ctx.P.items():
        top, _, cs = hf.look(P)
        # signed: below the height field (inside the dish material / under its surface) -> positive; magnitude = true
        # 3D distance to the nearest top-surface sample, which needs no slope correction (cos(slope) kept as fallback)
        below = np.isfinite(top) & (P[:, 2] < top)
        d = np.zeros(len(P))
        if hf.top_tree is not None and below.any():
            d[below] = hf.top_tree.query(P[below], k=1)[0] * 1e3
        elif below.any():
            d[below] = (top - P[:, 2])[below] * cs[below] * 1e3
        d = d[np.isfinite(top)]
        rows.append({"id": i, "name": _name(ctx, i), "depth_mm": _kth(d, k) if d.size else 0.0, "n_in_footprint": int(d.size)})
    if not rows:
        return _na(("B2_item_container",), "no items")
    w = max(rows, key=lambda r: r["depth_mm"])
    r = _grade(t, "B2_depth_mm", w["depth_mm"], f"item {w['id']} {w['name']} {w['depth_mm']:.1f} mm below the container surface", per_item=rows)
    if r["status"] != "pass":
        r["items"] = [x["id"] for x in rows if x["depth_mm"] > _wf(t, "B2_depth_mm")[0]]
    return {"B2_item_container": r}


@_safe("B3_item_table")
def check_b3(scene, assets, t):
    ctx = _ctx(scene, t)
    hf = _hf(scene, ctx, t)
    k = int(t["k_robust"])
    rows = []
    for i, P in ctx.P.items():
        tab = _kth(np.maximum(-P[:, 2], 0) * 1e3, k)
        base = 0.0
        if hf is not None:
            _, bot, _ = hf.look(P)
            b = (bot - P[:, 2]) * 1e3
            b = b[np.isfinite(b)]
            base = _kth(np.maximum(b, 0), k) if b.size else 0.0
        rows.append({"id": i, "name": _name(ctx, i), "below_table_mm": tab, "below_container_base_mm": base})
    if not rows:
        return _na(("B3_item_table",), "no items")
    wt = max(rows, key=lambda r: r["below_table_mm"])
    wb = max(rows, key=lambda r: r["below_container_base_mm"])
    rt = _grade(t, "B3_table_mm", wt["below_table_mm"], f"item {wt['id']} {wt['name']} {wt['below_table_mm']:.1f} mm below the table")
    rb = _grade(t, "B3_base_mm", wb["below_container_base_mm"], f"item {wb['id']} {wb['name']} {wb['below_container_base_mm']:.1f} mm below the container base")
    out = _worst(rt, rb)
    out = dict(out, per_item=rows, below_table_mm=wt["below_table_mm"], below_container_base_mm=wb["below_container_base_mm"])
    if out["status"] != "pass":
        out["items"] = sorted({x["id"] for x in rows if x["below_table_mm"] > _wf(t, "B3_table_mm")[0]
                               or x["below_container_base_mm"] > _wf(t, "B3_base_mm")[0]})
    return {"B3_item_table": out}


# ----------------------------------------------------------------------------------------------------------------
# support chain (C1, C4)
# ----------------------------------------------------------------------------------------------------------------
def _support(scene, ctx, t):
    key = ("qa_geom_support", t["contact_tol_mm"], t["max_samples"])
    if key in scene._cache:
        return scene._cache[key]
    tol = t["contact_tol_mm"] * 1e-3
    ids = sorted(ctx.P)
    samp = {i: _sub(ctx.P[i], 8000, seed=i) for i in ids}
    trees = {i: cKDTree(samp[i]) for i in ids}
    ground = [g for g in (_sub(ctx.C, int(t["max_samples"])), ctx.clutter) if len(g)]
    gtree = cKDTree(np.concatenate(ground)) if ground else None
    d_ground = {}
    for i in ids:
        dz = max(float(samp[i][:, 2].min()), 0.0)          # table plane z = 0 (samples below it touch it)
        dg = float(gtree.query(samp[i], k=1)[0].min()) if gtree is not None else np.inf
        d_ground[i] = min(dz, dg)
    d_pair = {}
    for a in ids:
        for b in ids:
            if a < b:
                d_pair[(a, b)] = d_pair[(b, a)] = float(trees[b].query(samp[a], k=1)[0].min())
    supported = {i for i in ids if d_ground[i] <= tol}
    changed = True
    while changed:
        changed = False
        for i in ids:
            if i not in supported and any(d_pair[(i, j)] <= tol for j in supported):
                supported.add(i)
                changed = True
    gap = {}
    for i in ids:
        cand = [d_ground[i]] + [d_pair[(i, j)] for j in supported if j != i]
        gap[i] = min(cand)
    out = {"supported": supported, "gap_m": gap, "d_ground": d_ground, "d_pair": d_pair, "gtree": gtree, "trees": trees}
    scene._cache[key] = out
    return out


@_safe("C1_floating")
def check_c1(scene, assets, t):
    ctx = _ctx(scene, t)
    if not ctx.P:
        return _na(("C1_floating",), "no items")
    s = _support(scene, ctx, t)
    gaps = {i: s["gap_m"][i] * 1e3 for i in sorted(ctx.P)}
    wi = max(gaps, key=gaps.get)
    r = _grade(t, "C1_gap_mm", gaps[wi], f"item {wi} {_name(ctx, wi)} floats {gaps[wi]:.1f} mm above its support",
               gaps_mm=[gaps[i] for i in sorted(gaps)], per_item=[{"id": i, "name": _name(ctx, i), "gap_mm": gaps[i], "supported": i in s["supported"]} for i in sorted(gaps)],
               n_unsupported=len(ctx.P) - len(s["supported"]))
    if r["status"] != "pass":
        r["items"] = [i for i in gaps if gaps[i] > _wf(t, "C1_gap_mm")[0]]
    return {"C1_floating": r}


# ----------------------------------------------------------------------------------------------------------------
# container footprint (C2, C3)
# ----------------------------------------------------------------------------------------------------------------
NBIN = 180


class _Rim:
    """Outer rim radius as a function of azimuth from the container samples (handles square plates)."""

    def __init__(self, C):
        self.centre = (C[:, :2].min(0) + C[:, :2].max(0)) / 2
        d = C[:, :2] - self.centre
        th = np.arctan2(d[:, 1], d[:, 0])
        b = ((th + np.pi) / (2 * np.pi) * NBIN).astype(int) % NBIN
        r = np.hypot(d[:, 0], d[:, 1])
        rm = np.zeros(NBIN)
        np.maximum.at(rm, b, r)
        good = rm > 0
        if not good.all():
            xs = np.arange(NBIN)
            rm = np.interp(xs, xs[good], rm[good], period=NBIN)
        self.rout = ndi.maximum_filter1d(rm, 3, mode="wrap")
        self.z_top = float(C[:, 2].max())

    def r_out(self, P):
        d = P[:, :2] - self.centre
        th = np.arctan2(d[:, 1], d[:, 0])
        b = ((th + np.pi) / (2 * np.pi) * NBIN).astype(int) % NBIN
        return np.hypot(d[:, 0], d[:, 1]), self.rout[b]


def _rim(scene, ctx):
    if "qa_geom_rim" not in scene._cache:
        scene._cache["qa_geom_rim"] = _Rim(ctx.C) if len(ctx.C) >= 100 else None
    return scene._cache["qa_geom_rim"]


@_safe("C2_off_container")
def check_c2(scene, assets, t):
    ctx = _ctx(scene, t)
    rim = _rim(scene, ctx)
    rows, bad, warn = [], [], []
    flagged = [i for i, it in ctx.info.items() if it.get("off_container")]
    for i, P in ctx.P.items():
        row = {"id": i, "name": _name(ctx, i), "off_container_flag": bool(ctx.info[i].get("off_container"))}
        if rim is not None:
            r, ro = rim.r_out(P)
            cen = P.mean(0)
            rc, roc = rim.r_out(cen[None])
            row["centroid_excess_mm"] = float((rc[0] - roc[0]) * 1e3)
            row["outside_share"] = float((r > ro).mean())
            low = P[:, 2] < t["C2_table_z_mm"] * 1e-3
            row["table_off_samples"] = int((low & (r > ro + t["C2_table_off_margin_mm"] * 1e-3)).sum())
            if row["centroid_excess_mm"] > t["C2_centroid_margin_mm"]:
                bad.append((i, "centroid beyond the rim"))
            if row["table_off_samples"] >= t["C2_table_min_samples"]:
                bad.append((i, "resting on the table outside the dish"))
            w, f = _wf(t, "C2_outside_share")
            if row["outside_share"] > f:
                bad.append((i, f"{100 * row['outside_share']:.0f} % of the item beyond the rim"))
            elif row["outside_share"] > w:
                warn.append((i, f"{100 * row['outside_share']:.0f} % of the item beyond the rim"))
        if row["off_container_flag"]:
            bad.append((i, "gt off_container flag"))
        rows.append(row)
    if not rows:
        return _na(("C2_off_container",), "no items")
    if rim is None and not flagged:
        return {"C2_off_container": res("na", None, None, "no container samples (only the gt off_container flag is available)", per_item=rows)}
    wm = max((r_.get("outside_share", 0) for r_ in rows), default=0)
    if bad:
        st, msg, its = "fail", "; ".join(f"item {i} {_name(ctx, i)}: {m}" for i, m in bad), sorted({i for i, _ in bad})
    elif warn:
        st, msg, its = "warn", "; ".join(f"item {i} {_name(ctx, i)}: {m}" for i, m in warn), sorted({i for i, _ in warn})
    else:
        st, msg, its = "pass", "", []
    out = res(st, wm, {"outside_share": t["C2_outside_share"], "centroid_margin_mm": t["C2_centroid_margin_mm"]}, msg,
              per_item=rows, off_container_flags=flagged)
    if its:
        out["items"] = its
    return {"C2_off_container": out}


@_safe("C3_over_rim")
def check_c3(scene, assets, t):
    ctx = _ctx(scene, t)
    kind = ctx.cont.get("kind")
    rim = _rim(scene, ctx)
    if rim is None:
        return _na(("C3_over_rim",), "no container samples")
    if kind not in ("bowl", "plate"):
        return _na(("C3_over_rim",), f"container kind {kind!r} not handled")
    k = int(t["k_robust"])
    rim_w = float(ctx.cont.get("rim_w") or 0.005)
    H = float(ctx.cont.get("H") or rim.z_top)
    rows = []
    for i, P in ctx.P.items():
        r, ro = rim.r_out(P)
        ex = (r - ro) * 1e3
        cen = P.mean(0)
        rc, roc = rim.r_out(cen[None])
        com_hi = bool(kind == "bowl" and cen[2] > H + t["C3_rim_margin_mm"] * 1e-3 and rc[0] > roc[0] - rim_w)
        rows.append({"id": i, "name": _name(ctx, i), "excess_mm": max(_kth(ex, k), 0.0), "share_beyond": float((ex > 0).mean()), "com_above_rim_outside": com_hi})
    if not rows:
        return _na(("C3_over_rim",), "no items")
    we = max(rows, key=lambda r: r["excess_mm"])
    ws = max(rows, key=lambda r: r["share_beyond"])
    re_ = _grade(t, "C3_excess_mm", we["excess_mm"], f"item {we['id']} {we['name']} hangs {we['excess_mm']:.1f} mm over the rim")
    rs = _grade(t, "C3_share", ws["share_beyond"], f"item {ws['id']} {ws['name']}: {100 * ws['share_beyond']:.0f} % of samples beyond the rim")
    out = _worst(re_, rs)
    hi = [r_["id"] for r_ in rows if r_["com_above_rim_outside"]]
    if hi and out["status"] != "fail":
        out = res("fail", out["value"], out["threshold"], f"item(s) {hi}: centre of mass above the bowl rim and outside it")
    out = dict(out, per_item=rows, max_excess_mm=we["excess_mm"], max_share=ws["share_beyond"])
    if out["status"] != "pass":
        w_e, w_s = _wf(t, "C3_excess_mm")[0], _wf(t, "C3_share")[0]
        out["items"] = sorted({r_["id"] for r_ in rows if r_["excess_mm"] > w_e or r_["share_beyond"] > w_s or r_["com_above_rim_outside"]})
    return {"C3_over_rim": out}


# ----------------------------------------------------------------------------------------------------------------
# C4 stability
# ----------------------------------------------------------------------------------------------------------------
def _dist_to_hull(pt, xy):
    """Distance of pt to the convex hull of xy (0 inside); degenerate hulls fall back to the nearest point."""
    try:
        h = ConvexHull(xy)
    except Exception:  # noqa: BLE001
        return float(np.min(np.hypot(*(xy - pt).T)))
    if np.all(h.equations[:, :2] @ pt + h.equations[:, 2] <= 1e-12):
        return 0.0
    V = xy[h.vertices]
    best = np.inf
    for a, b in zip(V, np.roll(V, -1, axis=0)):
        ab = b - a
        s = np.clip(np.dot(pt - a, ab) / max(np.dot(ab, ab), 1e-18), 0, 1)
        best = min(best, float(np.linalg.norm(pt - (a + s * ab))))
    return best


def _residual_keys(scene):
    found = {}
    for label, d in (("meta", scene.meta), ("gt.provenance", (scene.gt or {}).get("provenance")), ("gt.render", (scene.gt or {}).get("render"))):
        if isinstance(d, dict):
            for kk, v in d.items():
                if any(s in str(kk).lower() for s in RESIDUAL_KEYS):
                    found[f"{label}.{kk}"] = v
    return found


@_safe("C4_stability")
def check_c4(scene, assets, t):
    ctx = _ctx(scene, t)
    if not ctx.P:
        return _na(("C4_stability",), "no items")
    s = _support(scene, ctx, t)
    vox = _voxels(scene, ctx, t)
    tol = t["contact_tol_mm"] * 1e-3
    gtree = s["gtree"]
    rows = []
    for i, P in ctx.P.items():
        it = ctx.info[i]
        shp = (it.get("shape") or {}).get("kind", "")
        nm = str(it.get("name", "")).lower()
        row = {"id": i, "name": _name(ctx, i)}
        if it.get("fill") or shp in STABILITY_EXEMPT_SHAPES or any(u in nm for u in UNMEASURABLE_NAMES):
            row["exempt"] = True
            rows.append(row)
            continue
        if i not in s["supported"]:
            row["skipped"] = "unsupported (see C1)"
            rows.append(row)
            continue
        v = vox[i]["vox"] if vox[i]["closed"] else None
        if v is not None:
            com = (np.array(ndi.center_of_mass(v.solid)) + v.lo + 0.5) * v.pitch
            row["com_source"] = "voxels"
        else:
            com = P.mean(0)
            row["com_source"] = "samples"
        sup = P[P[:, 2] <= tol]
        if gtree is not None:
            sup = np.concatenate([sup, P[gtree.query(P, k=1)[0] <= tol]])
        for j in s["supported"]:
            if j != i and s["d_pair"][(i, j)] <= tol:
                sup = np.concatenate([sup, P[s["trees"][j].query(P, k=1)[0] <= tol]])
        if len(sup) < t["C4_min_support_pts"]:
            row["skipped"] = "too few support points"
            rows.append(row)
            continue
        dist = _dist_to_hull(com[:2], sup[:, :2]) * 1e3
        width = float(np.ptp(P[:, :2], axis=0).max() * 1e3)
        row.update(tip_mm=dist, tip_rel=dist / max(width, 1.0), width_mm=width, n_support=int(len(sup)))
        rows.append(row)
    meas = [r for r in rows if "tip_mm" in r]
    resid = _residual_keys(scene)
    note = "settle residual keys: " + ", ".join(resid) if resid else "no settle/velocity residual keys in meta/gt"
    if not meas:
        return {"C4_stability": res("na", None, None, "no measurable item; " + note, per_item=rows, residuals=resid)}
    tw, tf = _wf(t, "C4_tip_mm")
    rw, rf = _wf(t, "C4_tip_rel")
    fail = [r for r in meas if r["tip_mm"] > tf and r["tip_rel"] > rf]
    warn = [r for r in meas if r["tip_mm"] > tw and r["tip_rel"] > rw]
    wr = max(meas, key=lambda r: r["tip_mm"])
    st = "fail" if fail else "warn" if warn else "pass"
    bad = fail or warn
    msg = f"worst item {wr['id']} {wr['name']}: CoM {wr['tip_mm']:.1f} mm outside its support ({100 * wr['tip_rel']:.0f} % of width); {note}"
    out = res(st, wr["tip_mm"], {"tip_mm": t["C4_tip_mm"], "tip_rel": t["C4_tip_rel"]}, msg, per_item=rows, residuals=resid)
    if bad:
        out["items"] = [r["id"] for r in bad]
    return {"C4_stability": out}


# ----------------------------------------------------------------------------------------------------------------
# D1 / D2
# ----------------------------------------------------------------------------------------------------------------
_D1 = ("D1_volume_vs_asset", "D1b_volume_vs_points")


def _exempt_volume(it):
    shp = it.get("shape") or {}
    src = " ".join(str(it.get(k, "")) for k in ("volume_source", "source")) + " " + str(shp.get("kind", "")) + " " + str(it.get("name", ""))
    return any(w in src.lower() for w in ("cloth", "leaf", "leaves", "lettuce"))


@_safe(*_D1)
def check_d1(scene, assets, t):
    ctx = _ctx(scene, t)
    out = {}
    # D1: gt vs asset record
    if assets is None:
        out[_D1[0]] = res("na", None, None, "no asset index given")
    else:
        rows = []
        for it in ctx.items:
            rec = assets.get(it.get("asset_id")) if it.get("asset_id") else None
            if rec is None or "volume_ml" not in rec or it.get("fill") or _exempt_volume(it) or not it.get("pose_arkit"):
                continue
            det = abs(float(np.linalg.det(np.array(it["pose_arkit"], float)[:3, :3])))
            exp = float(rec["volume_ml"]) * det
            gv = float(it.get("volume_ml") or 0)
            rows.append({"id": it["id"], "name": it.get("name"), "gt_ml": gv, "expected_ml": exp,
                         "rel_err": abs(gv - exp) / exp if exp > 0 else float("inf")})
        if not rows:
            out[_D1[0]] = res("na", None, None, "no item with an asset record to compare")
        else:
            w = max(rows, key=lambda r: r["rel_err"])
            r = _grade(t, "D1_rel_err", w["rel_err"], f"item {w['id']} {w['name']}: gt {w['gt_ml']:.1f} mL vs asset x scale^3 {w['expected_ml']:.1f} mL", per_item=rows)
            if r["status"] != "pass":
                r["items"] = [x["id"] for x in rows if x["rel_err"] > _wf(t, "D1_rel_err")[0]]
            out[_D1[0]] = r
    # D1b: voxel solid volume vs gt volume (warn only)
    vox = _voxels(scene, ctx, t)
    rows = []
    for i, v in vox.items():
        if v["closed"] and not ctx.info[i].get("fill"):
            gv = float(ctx.info[i].get("volume_ml") or 0)
            rows.append({"id": i, "name": _name(ctx, i), "points_ml": v["vox"].volume_ml, "gt_ml": gv, "rel_err": abs(v["vox"].volume_ml - gv) / gv})
    if not rows:
        out[_D1[1]] = res("na", None, None, "no item with a closed interior")
    else:
        w = max(rows, key=lambda r: r["rel_err"])
        r = _grade(t, "D1b_rel_err", w["rel_err"], f"item {w['id']} {w['name']}: voxel {w['points_ml']:.1f} mL vs gt {w['gt_ml']:.1f} mL", per_item=rows)
        if r["status"] == "fail":
            r["status"] = "warn"
        if r["status"] != "pass":
            r["items"] = [x["id"] for x in rows if x["rel_err"] > _wf(t, "D1b_rel_err")[0]]
        out[_D1[1]] = r
    return out


@_safe("D2_volume_internal")
def check_d2(scene, assets, t):
    gt = scene.gt
    if not gt:
        raise ValueError("gt.json missing")
    fails, warns = [], []
    rows = []
    for it in scene.items:
        i, nm = it.get("id"), it.get("name")
        v = it.get("volume_ml")
        row = {"id": i, "name": nm}
        if not (isinstance(v, (int, float)) and math.isfinite(v) and v > 0):
            fails.append((i, f"volume_ml {v!r} not finite > 0"))
            rows.append(row)
            continue
        m = it.get("mass_g")
        if m is None:
            warns.append((i, "mass_g is null"))
        elif not (isinstance(m, (int, float)) and math.isfinite(m) and m > 0):
            fails.append((i, f"mass_g {m!r} not finite > 0"))
        sv = it.get("scene_volume_ml")
        if sv is not None:
            row["scene_rel_diff"] = abs(sv - v) / v
            if not math.isfinite(sv) or row["scene_rel_diff"] > t["D2_scene_vol_tol"]:
                fails.append((i, f"scene_volume_ml {sv} vs volume_ml {v:.1f}"))
        hv = it.get("hull_volume_ml")
        if hv is not None and (not math.isfinite(hv) or hv < v * (1 - t["D2_hull_slack"])):
            warns.append((i, f"hull_volume_ml {hv} < volume_ml {v:.1f}"))
        ev = it.get("volume_envelope_ml")
        if ev is not None and not (isinstance(ev, (int, float)) and math.isfinite(ev) and ev > 0):
            warns.append((i, f"volume_envelope_ml {ev!r} not finite > 0"))
        if it.get("off_container"):
            fails.append((i, "off_container flag set"))
        rows.append(row)
    if not scene.items:
        fails.append((None, "no items in gt.json"))
    bad = fails or warns
    st = "fail" if fails else "warn" if warns else "pass"
    msg = "; ".join(f"item {i}: {m}" for i, m in bad)
    out = res(st, len(fails) + len(warns), {"scene_vol_tol": t["D2_scene_vol_tol"], "hull_slack": t["D2_hull_slack"]}, msg, per_item=rows,
              note="volume_envelope_ml is not bounded by volume/hull in real data (envelope can be < volume or > hull), only checked finite")
    if bad:
        out["items"] = sorted({i for i, _ in bad if i is not None})
    return {"D2_volume_internal": out}


# ----------------------------------------------------------------------------------------------------------------
# E camera checks
# ----------------------------------------------------------------------------------------------------------------
def _frames(scene):
    fr = scene.frames
    if not fr:
        raise ValueError(scene.err("frames") or "frames.jsonl missing or empty")
    return fr


@_safe("E1_container_in_frame")
def check_e1(scene, assets, t):
    ctx = _ctx(scene, t)
    fr = _frames(scene)
    if len(ctx.C) < 100:
        return _na(("E1_container_in_frame",), "no container samples")
    C = _sub(ctx.C, 5000)
    m = t["E1_margin"]
    full, share = [], []
    for i in range(len(fr)):
        W, H = scene.image_size(i)
        uv, z = scene.project(C, i)
        ok = (z > 0) & (uv[:, 0] >= -m * W) & (uv[:, 0] <= (1 + m) * W) & (uv[:, 1] >= -m * H) & (uv[:, 1] <= (1 + m) * H)
        full.append(bool(ok.all()))
        share.append(float(ok.mean()))
    share = np.array(share)
    mostly = float((share >= t["E1_inside_frac"]).mean())
    r = _grade(t, "E1_frac_mostly", mostly, f"{100 * mostly:.0f} % of frames show >= {100 * t['E1_inside_frac']:.0f} % of the container; fully inside in {100 * np.mean(full):.0f} %",
               frac_fully_inside=float(np.mean(full)), frac_mostly_inside=mostly, min_share=float(share.min()), per_frame_share=share.round(3).tolist())
    return {"E1_container_in_frame": r}


def _read_f32(path):
    a = np.fromfile(path, dtype="<f4")
    return a[np.isfinite(a) & (a > 0)]


@_safe("E2_near_plane")
def check_e2(scene, assets, t):
    fr = _frames(scene)
    ctx = _ctx(scene, t)
    clean = [_read_f32(p) for p in scene.files("gt/depth_clean", "f32")]
    noisy = [_read_f32(p) for p in scene.files("depth", "f32")]
    clean_min = min((float(a.min()) for a in clean if a.size), default=None)
    noisy_min = min((float(a.min()) for a in noisy if a.size), default=None)
    allp = [ctx.C] + [P for P in ctx.P.values()] + ([ctx.clutter] if len(ctx.clutter) else [])
    allp = np.concatenate([p for p in allp if len(p)]) if any(len(p) for p in allp) else np.zeros((0, 3))
    cam_min = None
    if len(allp):
        tree = cKDTree(_sub(allp, int(t["max_samples"])))
        pos = np.array([scene.cam_to_world(i)[:3, 3] for i in range(len(fr))])
        cam_min = float(tree.query(pos, k=1)[0].min())
    vals = {"depth_clean_min_m": clean_min, "depth_noisy_min_m": noisy_min, "cam_to_gt_min_m": cam_min}
    if clean_min is None:
        r = res("na", None, None, "no gt/depth_clean files; " + ", ".join(f"{k_} {v:.3f}" for k_, v in vals.items() if v is not None), **vals)
    else:
        r = _grade(t, "E2_near_m", clean_min, "closest visible geometry " + ", ".join(f"{k_} {v:.3f}" for k_, v in vals.items() if v is not None), **vals)
    if cam_min is not None and cam_min < t["E2_cam_warn_m"] and r["status"] in ("pass", "na"):
        r = dict(r, status="warn", msg=r["msg"] + f"; camera only {cam_min:.3f} m from a GT sample")
    return {"E2_near_plane": r}


@_safe("E3_food_cut_by_border")
def check_e3(scene, assets, t):
    ctx = _ctx(scene, t)
    fr = _frames(scene)
    if not ctx.P:
        return _na(("E3_food_cut_by_border",), "no items")
    S = {i: _sub(P, 1500, seed=i) for i, P in ctx.P.items()}
    cut_n = {i: 0 for i in S}
    any_cut = 0
    for f in range(len(fr)):
        W, H = scene.image_size(f)
        c_any = False
        for i, P in S.items():
            uv, z = scene.project(P, f)
            ins = (z > 0) & (uv[:, 0] >= 0) & (uv[:, 0] < W) & (uv[:, 1] >= 0) & (uv[:, 1] < H)
            share_out = 1.0 - ins.mean()
            if 0 < ins.mean() and share_out > t["E3_outside_frac"]:
                cut_n[i] += 1
                c_any = True
        any_cut += c_any
    frac = any_cut / len(fr)
    wi = max(cut_n, key=cut_n.get)
    r = _grade(t, "E3_cut_frame_frac", frac, f"{any_cut}/{len(fr)} frames cut a food item; worst item {wi} {_name(ctx, wi)} in {cut_n[wi]} frames",
               per_item=[{"id": i, "name": _name(ctx, i), "frames_cut": cut_n[i]} for i in cut_n])
    if r["status"] != "pass":
        r["items"] = [i for i in cut_n if cut_n[i] > 0.25 * len(fr)] or [wi]
    return {"E3_food_cut_by_border": r}


@_safe("E4_orbit_azimuth")
def check_e4(scene, assets, t):
    try:
        fr = _frames(scene)
    except Exception as e:  # noqa: BLE001
        return _na(("E4_orbit_azimuth",), f"frames.jsonl not usable ({e}); see the structure check")
    ctx = _ctx(scene, t)
    pos = np.array([scene.cam_to_world(i)[:3, 3] for i in range(len(fr))])
    centre = ((ctx.C[:, :2].min(0) + ctx.C[:, :2].max(0)) / 2) if len(ctx.C) >= 100 else np.zeros(2)
    d = pos[:, :2] - centre
    az = np.sort(np.mod(np.arctan2(d[:, 1], d[:, 0]), 2 * np.pi))
    if len(az) < 2:
        return _na(("E4_orbit_azimuth",), "fewer than 2 frames")
    gaps = np.diff(np.concatenate([az, [az[0] + 2 * np.pi]]))
    rng = 360.0 - math.degrees(float(gaps.max()))
    hd = np.hypot(d[:, 0], d[:, 1])
    elev = np.degrees(np.arctan2(pos[:, 2], hd))
    r = _grade(t, "E4_range_deg", rng, f"azimuth range {rng:.0f} deg, elevation {elev.min():.0f}-{elev.max():.0f} deg, distance {np.hypot(hd, pos[:, 2]).min():.2f}-{np.hypot(hd, pos[:, 2]).max():.2f} m",
               elevation_deg=[float(elev.min()), float(elev.max())], elevation_range_deg=float(np.ptp(elev)),
               distance_m=[float(np.hypot(hd, pos[:, 2]).min()), float(np.hypot(hd, pos[:, 2]).max())],
               horizontal_distance_m=[float(hd.min()), float(hd.max())])
    return {"E4_orbit_azimuth": r}


CHECKS = [check_b1, check_b2, check_b3, check_c1, check_c2, check_c3, check_c4, check_d1, check_d2,
          check_e1, check_e2, check_e3, check_e4]


def run_all(scene, assets=None, thresh=None) -> dict:
    out = {}
    for fn in CHECKS:
        out.update(fn(scene, assets, thresh))
    return out
