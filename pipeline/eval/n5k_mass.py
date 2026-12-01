"""N5k dish-mass arms M0-M5 on the stored single-frame SAM 3 label maps (results/n5k_e2e/MASS_PREREG.md). CPU only.

    python -m eval.n5k_mass run N5K_ROOT DEPTH_DIR SEGDIR IDS OUT [--workers 8] [--configs all|pick:<key>,..]
DEPTH_DIR/<dish>/depth_raw.png; SEGDIR/<dish>.npz (lab_B0, meta_B0). Per dish and config: mass, kcal, items, zero-volume items, unnamed mass.
"""
from __future__ import annotations

import argparse
import itertools
import json
from multiprocessing import Pool
from pathlib import Path

import cv2
import numpy as np

cv2.setNumThreads(1)

from eval.n5k_e2e import MIN_PX, _price, ids_of
from eval.nutrition5k import BOWL_RIM, CX, CY, F_PX, ON_SCALE_RIM, dish_volume, load_depth_m, ring_plane
from foodscan import matching
from foodscan.volume import height_map_volume

T_GRID, X_GRID, U_GRID = (150, 300, 600), (None, 0.6, 0.8), (False, True)
NEST_AREA = 0.25      # nested fragment must be under this fraction of its host
UNNAMED_MIN_BOUNDARY = 10
THICK_MIN = 0.002     # M4, m: food thickness above the fitted dish surface under this = container, not food


def configs():
    c = {"M0": {}, "M1": {"union": 1}, "M4": {"excl": 1}}
    for T, X, U in itertools.product(T_GRID, X_GRID, U_GRID):
        k = f"{T}_{X}_{int(U)}"
        c[f"M2_{k}"] = {"clean": (T, X, U)}
        c[f"M3_{k}"] = {"clean": (T, X, U), "union": 1}
        c[f"M5_{k}"] = {"clean": (T, X, U), "union": 1, "excl": 1}
    return c


class Frame:
    def __init__(self, depth):
        self.depth = depth
        H, W = depth.shape
        v, u = np.mgrid[0:H, 0:W]
        self.valid = depth > 0
        self.X, self.Y = (u - CX) * depth / F_PX, (v - CY) * depth / F_PX
        self.area = (depth / F_PX) ** 2 * 1e4          # cm2 per pixel
        self.mean_area = float(np.mean(self.area[self.valid])) if self.valid.any() else (0.359 / F_PX) ** 2 * 1e4

    def pts(self, mask):
        m = mask & self.valid
        return np.stack([self.X[m], self.Y[m], self.depth[m]], -1)


def er(m):
    return cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0


def item_geom(fr, plane, m, union_vol=False):
    """v (cm3, B0's per-item grid volume), fp cm2, hh mm, shr (pixel-height share, unnormalised)."""
    pts = fr.pts(er(m))
    h = plane.height(pts) if len(pts) else np.zeros(0)
    ok = (h > 0) & (h < 0.15)
    v = height_map_volume(pts[ok], plane) if ok.sum() >= 4 else 0.0
    allp = fr.pts(m)
    hv = plane.height(allp) if len(allp) else np.zeros(0)
    fp = float(np.sum(fr.area[m & fr.valid]) + (m & ~fr.valid).sum() * fr.mean_area)
    nv = len(hv)
    shr = float(np.sum(np.clip(hv, 0, 0.15) * (allp[:, 2] / F_PX) ** 2) * 1e6 * (m.sum() / nv)) if nv else 0.0   # m*cm2 -> mm-ish, only ratios used
    return {"v": float(v), "fp": fp, "hh": float(1000 * np.percentile(hv, 98)) if nv else 0.0, "shr": shr, "px": int(m.sum())}


def contact(lab, m):
    """Counts of neighbouring labels in the 1-px ring around mask m, and the ring size."""
    ring = (cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) & ~m
    ls = lab[ring]
    u, c = np.unique(ls, return_counts=True)
    return dict(zip(u.tolist(), c.tolist())), int(ring.sum())


def clean(fr, lab, inst, cfg):
    T, X, U = cfg
    lab, inst = lab.copy(), dict(inst)
    union = np.isin(lab, list(inst))
    plane = ring_plane(fr.depth, union)
    for g in list(inst):                                   # 1. tiny and zero-volume items
        m = lab == g
        if m.sum() < T or item_geom(fr, plane, m)["v"] <= 0:
            lab[m] = 0
            del inst[g]
    if X is not None:                                      # 2. nested fragments
        for g in sorted(inst, key=lambda g: (lab == g).sum()):
            if g not in inst:
                continue
            m = lab == g
            cn, rs = contact(lab, m)
            best = max(((c, h) for h, c in cn.items() if h in inst and h != g and (lab == h).sum() > m.sum() / NEST_AREA), default=None)
            if best and rs and best[0] / rs >= X:
                lab[m] = best[1]
                del inst[g]
    if U:                                                  # 3. unnamed fragments into the longest-boundary named neighbour
        for g in [g for g, n in inst.items() if n == "food"]:
            m = lab == g
            cn, _ = contact(lab, m)
            best = max(((c, h) for h, c in cn.items() if h in inst and inst[h] != "food"), default=None)
            if best and best[0] >= UNNAMED_MIN_BOUNDARY:
                lab[m] = best[1]
                del inst[g]
    return lab, inst


def container_excl(fr, lab, inst):
    """M4: mask pixels on the fitted dish surface (thickness < 2 mm: rim, wall, bare plate). Dishes off the scale: nothing."""
    union = np.isin(lab, list(inst))
    maps = {}
    try:
        r = dish_volume(fr.depth, union, maps=maps)
    except Exception:                                      # noqa: BLE001
        return np.zeros_like(union), False
    if r["n_dishes"] == 0 or r["dish_rim_mm"] < 1000 * ON_SCALE_RIM:
        return np.zeros_like(union), False
    t = maps["dish_thick"]
    ex = union & fr.valid & (np.isfinite(t) & (t < THICK_MIN))
    return ex, True


def evaluate(fr, lab0, inst0, c):
    lab, inst = (clean(fr, lab0, inst0, c["clean"]) if "clean" in c else (lab0, inst0))
    union = np.isin(lab, list(inst))
    plane = ring_plane(fr.depth, union)            # plane always from the full union (as B0): a ring on the excluded rim would tilt it
    ex, bowlish = container_excl(fr, lab, inst) if c.get("excl") else (np.zeros_like(union), False)
    masks = {g: (lab == g) & ~ex for g in inst}
    geo = {g: item_geom(fr, plane, m) for g, m in masks.items() if m.any()}
    vu = None
    if c.get("union"):
        pts = fr.pts(er(union & ~ex))
        h = plane.height(pts) if len(pts) else np.zeros(0)
        ok = (h > 0) & (h < 0.15)
        vu = height_map_volume(pts[ok], plane) if ok.sum() >= 4 else 0.0
        tot = sum(x["shr"] for x in geo.values())
        for x in geo.values():
            x["v"] = vu * x["shr"] / tot if tot > 0 else 0.0
    m = k = unn = 0.0
    nz = 0
    for g, x in geo.items():
        if x["v"] <= 0:
            nz += 1
            continue
        p = _price(inst[g], x["v"], x["fp"], x["hh"])
        m += p["mass"]
        k += p["mass"] * p["kcal100"] / 100
        if inst[g] == "food":
            unn += p["mass"]
    return {"mass": m, "kcal": k, "items": len(inst), "zero": nz, "unnamed": unn, "sumv": sum(x["v"] for x in geo.values()), "vu": vu}


def one(args):
    root, ddir, segdir, d, keys = args
    matching.set_level("L1")
    depth = load_depth_m(Path(ddir) / d / "depth_raw.png")
    z = np.load(Path(segdir) / f"{d}.npz")
    lab = z["lab_B0"]
    if lab.shape != depth.shape:
        lab = cv2.resize(lab, depth.shape[::-1], interpolation=cv2.INTER_NEAREST)
    inst = {int(g): n for g, n in json.loads(str(z["meta_B0"])).items()}
    fr = Frame(depth)
    cs = configs()
    out = {}
    for k in keys:
        try:
            out[k] = evaluate(fr, lab, inst, cs[k]) if inst else {"mass": 0.0, "kcal": 0.0, "items": 0, "zero": 0, "unnamed": 0.0, "sumv": 0.0, "vu": None}
        except Exception as e:                             # noqa: BLE001
            out[k] = {"error": repr(e), "mass": 0.0, "kcal": 0.0, "items": 0, "zero": 0, "unnamed": 0.0, "sumv": 0.0, "vu": None}
    return d, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("n5k"); ap.add_argument("depth"); ap.add_argument("seg"); ap.add_argument("ids"); ap.add_argument("out")
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--keys", default="all")
    a = ap.parse_args()
    keys = list(configs()) if a.keys == "all" else [k for k in configs() if k in ("M0", "M1", "M4") or k.startswith("M2_")] if a.keys == "pass1" else a.keys.split(",")
    ids = ids_of(a.ids)
    with Pool(a.workers) as p:
        res = dict(p.imap_unordered(one, [(a.n5k, a.depth, a.seg, d, keys) for d in ids], chunksize=2))
    Path(a.out).write_text(json.dumps(res))
    print("done", len(res), "dishes", len(keys), "configs")


if __name__ == "__main__":
    main()
