"""Ground-truth dish surface for the synthetic plated scenes, in the pipeline's own frame, and the helpers every dishfit_* module shares.

GT only for evaluation / the oracle arm (never an input of a non-oracle arm).

* `gt_dish_pts(sd)`: label-254 points of `gt/points.npz` (the dish mesh sampled all over, so the surface under the food exists).
* `register(pts, plane, sd)`: rigid trimmed ICP of the fused cloud (everything > 2 mm above the fitted table) onto the GT food + dish points, returns (R, t, resid) with
  x_gt = x_pipe R^T + t, so GT -> pipeline is (x - t) R.  Needed because the fused cloud sits in the pose-drifted frame (up to ~1-2 cm off GT).
* `GtDish`: the true INNER dish surface (top envelope: GT dish points within 1.5 mm of the highest point per 2 mm cell) as a height field over the plane's plan coordinates
  `f(uv)` (m above the fitted table plane); smooth by local averaging, nearest fill within 10 mm, 0 elsewhere.
* `effective_support(f, curved, uv_item, dz_min)`: what run_meal actually integrates against under an item: a curved dish (bowl revolution model, any dish_fn arm) is used
  as is, the stock plate band fit is used as the FLAT plane at its median under the item (and not at all below 1 mm).
* `footprint(uv, cell)`: the item's plan footprint cells (closed, holes filled) used to turn a height error into a volume error.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

CELL = 0.002
ENV_TOL = 0.0015
DZ_MIN = 0.001          # run_meal: a dish surface whose median under the item is <= 1 mm is ignored (table plane)


def gt_dish_pts(sd: Path) -> np.ndarray:
    z = np.load(Path(sd) / "gt/points.npz")
    return z["xyz"][z["label"] == 254].astype(float)


def register(pts: np.ndarray, plane, sd: Path, iters: int = 50, trim: float = 0.8, crop_m: float = 0.04):
    """(R, t, resid_mm): trimmed ICP of the fused above-table cloud near the dish onto the GT food + dish + clutter points (not the table), x_gt = x_pipe R^T + t.
    The scene cloud is cropped to the GT dish radius + `crop_m` around the dish centre (distractors / far clutter are not in the GT food + dish set); the start is the
    identity (the frames agree to a few cm)."""
    from eval.sam3d_synth_prep import reg_icp
    z = np.load(Path(sd) / "gt/points.npz")
    g = z["xyz"][z["label"] != 252].astype(float)
    dish = z["xyz"][z["label"] == 254].astype(float)
    c0 = dish.mean(0)
    rad = float(np.percentile(np.linalg.norm((dish - c0)[:, [0, 2]], axis=1), 99)) + crop_m
    h = plane.height(pts)
    near = np.linalg.norm((pts - c0)[:, [0, 2]], axis=1) < rad
    src = pts[(h > 0.002) & near]
    src = src[:: max(len(src) // 30000, 1)]
    gg = g[np.linalg.norm((g - c0)[:, [0, 2]], axis=1) < rad]
    R, t = reg_icp(src, gg[:: max(len(gg) // 60000, 1)], iters=iters, trim=trim)
    d, _ = cKDTree(gg).query(src @ R.T + t)
    return R, t, float(1e3 * np.median(d))


def to_pipe(xyz_gt: np.ndarray, reg) -> np.ndarray:
    return (xyz_gt - reg[1]) @ reg[0]


class GtDish:
    """True inner dish height field in the pipeline frame."""

    def __init__(self, sd: Path, plane, reg):
        c = to_pipe(gt_dish_pts(sd), reg)
        self.plane = plane
        uv, h = plane.project_2d(c), plane.height(c)
        ij = np.floor((uv - uv.min(0)) / CELL).astype(np.int64)
        _, inv = np.unique(ij, axis=0, return_inverse=True)
        inv = inv.ravel()
        hm = np.full(inv.max() + 1, -np.inf)
        np.maximum.at(hm, inv, h)
        top = h >= hm[inv] - ENV_TOL
        self.uv, self.h = uv[top], h[top]
        self.tree = cKDTree(self.uv)
        self.all_uv, self.all_h = uv, h
        # dish geometry in the TRUE GT frame (y up; the fitted plane and the registered frame are tilted by up to ~3 deg, which would skew rim / floor heights)
        z = np.load(Path(sd) / "gt/points.npz")
        raw = z["xyz"][z["label"] == 254].astype(float)
        ty = float(np.median(z["xyz"][z["label"] == 252][:, 1]))
        xz = raw[:, [0, 2]]
        k = np.floor((xz - xz.min(0)) / CELL).astype(np.int64)
        _, iv = np.unique(k, axis=0, return_inverse=True)
        iv = iv.ravel()
        ym = np.full(iv.max() + 1, -np.inf)
        np.maximum.at(ym, iv, raw[:, 1])
        top = raw[:, 1] >= ym[iv] - ENV_TOL
        e_xz, e_y = xz[top], raw[top, 1] - ty
        self.rim_h = float(np.percentile(e_y, 99.5))
        cxz = e_xz[e_y > self.rim_h - 0.004].mean(0)
        rr = np.linalg.norm(e_xz - cxz, axis=1)
        self.radius = float(np.percentile(rr, 99))
        self.floor_h_ = float(np.median(e_y[rr < 0.25 * self.radius])) if (rr < 0.25 * self.radius).sum() > 20 else float(np.percentile(e_y, 5))
        span = self.rim_h - self.floor_h_
        order = np.argsort(rr)
        rs, hs = rr[order], np.maximum.accumulate(e_y[order])            # running max of the envelope height along the radius (monotone profile)
        self.r_base = float(rs[np.searchsorted(hs, self.floor_h_ + 0.1 * span)]) if span > 0.002 else self.radius
        self.r_rim = float(rs[np.searchsorted(hs, self.rim_h - 0.1 * span)]) if span > 0.002 else self.radius
        c3 = to_pipe(np.array([[cxz[0], ty + self.floor_h_, cxz[1]]]), reg)
        self.centre = plane.project_2d(c3)[0]
        self.true_ty = ty

    def __call__(self, q: np.ndarray) -> np.ndarray:
        q = np.asarray(q)
        out = np.zeros(len(q))
        nb = self.tree.query_ball_point(q, r=0.0025)
        miss = []
        for i, n in enumerate(nb):
            if n:
                out[i] = float(np.mean(self.h[n]))
            else:
                miss.append(i)
        if miss:
            d, j = self.tree.query(q[miss], distance_upper_bound=0.010)
            ok = np.isfinite(d)
            out[np.array(miss)[ok]] = self.h[j[ok]]
        return out

    def zone(self, q: np.ndarray) -> np.ndarray:
        """Dish zone of plan points: 0 base (r <= r_base), 1 wall, 2 rim (r >= r_rim), radii of the true profile at 10 % / 90 % of the rim-floor height."""
        r = np.linalg.norm(q - self.centre, axis=1)
        return np.where(r >= self.r_rim, 2, np.where(r > self.r_base, 1, 0))

    def floor_h(self) -> float:
        return self.floor_h_


def effective_support(f, curved: bool, uv: np.ndarray, dz_min: float = DZ_MIN) -> np.ndarray:
    """Support height (m above table plane) under plan points `uv` of one item, as run_meal uses it."""
    hh = f(uv)
    dz = float(np.median(hh))
    if curved:
        return hh if dz > dz_min else np.zeros(len(uv))
    return np.full(len(uv), dz if dz > dz_min else 0.0)


def footprint(uv: np.ndarray, cell: float = CELL, close_mm: float = 6.0):
    """(cell centres (M,2), cell area m^2): item plan footprint = occupied cells, closed over `close_mm` and hole-filled."""
    lo = uv.min(0) - 0.01
    ij = np.floor((uv - lo) / cell).astype(int)
    shape = ij.max(0) + 3
    g = np.zeros(shape, bool)
    g[ij[:, 0], ij[:, 1]] = True
    k = max(int(round(close_mm / 1e3 / cell)), 1)
    g = ndimage.binary_closing(g, structure=np.ones((2 * k + 1, 2 * k + 1)), iterations=1)
    g = ndimage.binary_fill_holes(g)
    gi = np.argwhere(g)
    return lo + (gi + 0.5) * cell, cell * cell


def load_json(p: Path) -> dict:
    return json.loads(Path(p).read_text())
