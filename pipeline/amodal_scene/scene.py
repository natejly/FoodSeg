"""Scene context for the amodal-first composition: voxel grid of the food budget, scene-level observed free space, support, visible ownership.

Frame: plane basis (u, v, n) of the harness plane; grid index (ia, ib, ih) -> a = a0 + (ia+.5) vox, b = b0 + (ib+.5) vox, h = (ih+.5) vox
(h = plane.height, absolute above the table plane); world x = a u + b v + (h - d) n.
Budget S = voxels that are (1) in a column under the visible food footprint, (2) above the dish support, (3) not above the visible top of the column,
(4) not seen past by >= min_votes views (carve survivors, scene level, no per-item hull).  Known-free = every voxel some views saw through.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

PROJ = Path(os.environ.get("S3D_PROJ", "/nfs/roberts/project/cpsc4900/cpsc4900_njl36"))
R2ROOT = PROJ / "resume_synthstack/out"
RANGES = {"v3val": range(240, 270), "v3test": range(270, 290), "v3": range(240, 290), "v4": range(1000, 1050)}


def paths(ds: str, scene: str) -> dict:
    n = int(scene[1:])
    if ds.startswith("v3"):
        raw = PROJ / "data/synth/nvpilot_v3" / ("val" if n < 270 else "test")
        dsr = "v3"
    else:
        raw = PROJ / "data/synth/nvpilot_v4_test/test"
        dsr = "v4"
    return dict(raw=raw / "scans" / scene, spec=raw / "specs" / scene, cl=R2ROOT / f"refine_{dsr}/scans/{scene}")


def scenes_of(ds: str) -> list[str]:
    return [f"s{n:06d}" for n in RANGES[ds]]


@dataclass
class Grid:
    a0: float
    b0: float
    vox: float
    shape: tuple

    def to_world(self, plane, ia, ib, ih):
        u, v = plane.basis()
        a = self.a0 + (np.asarray(ia) + .5) * self.vox
        b = self.b0 + (np.asarray(ib) + .5) * self.vox
        h = (np.asarray(ih) + .5) * self.vox
        return a[..., None] * u + b[..., None] * v + (h[..., None] - plane.d) * plane.normal

    def to_index(self, plane, X):
        u, v = plane.basis()
        return np.stack([(X @ u - self.a0) / self.vox - .5, (X @ v - self.b0) / self.vox - .5, plane.height(X) / self.vox - .5], 0)


class Scene:
    def __init__(self, ds: str, scene: str, vox: float = 0.003, pad: int = 10, forced_margin: float = 0.004, dirs: dict | None = None, dish: str = "gt"):
        from eval import sam3d_synth_prep as prep
        from foodscan.loader import Scan
        from foodscan.volume import CARVE_MIN_VOTES, CARVE_VOTE_FRAC, Plane, carve_plan, carve_survivors, depth_views
        P = dirs or paths(ds, scene)                      # dirs: dict(raw=scan dir with gt.json, spec=spec dir, cl=harness work dir with result.json / lift.npz)
        self.ds, self.scene, self.P, self.vox = ds, scene, P, vox
        res = json.loads((P["cl"] / "result.json").read_text())
        self.res = res
        self.items = res["items"]
        self.plane = Plane(np.array(res["plane_normal"]), float(res["plane_d"]))
        self.reg = (np.array(res["reg_R"]), np.array(res["reg_t"]))
        self.sup = prep.gt_support(P["raw"], self.plane, self.reg)
        z = np.load(P["cl"] / "lift.npz")
        pts, lab = z["xyz"].astype(float), z["lift_label"]
        self.dish = dish
        if dish == "est":                                  # GT-free dish estimate of eval.synthstack_gap (flat floor under the food)
            from eval.synthstack_gap import dish_support
            self.sup = dish_support(pts, lab, self.plane) or self.sup
        elif dish == "plane":                              # no dish model: the table plane
            from types import SimpleNamespace
            pl_ = self.plane
            self.sup = SimpleNamespace(relative_height=lambda p: pl_.height(p), height_at=lambda p: np.zeros(len(p)))
        food = np.where(lab >= 252, 0, lab)
        scan = Scan(P["cl"], poses="arkit")
        self.views = depth_views(scan, stride=1, min_conf=1)
        rh = self.sup.relative_height(pts)
        m = (food > 0) & (rh > 0.001) & (rh < 0.25)
        self.P_all, self.L_all = pts[m], food[m].astype(int)
        self.tree = cKDTree(self.P_all)
        pl = self.plane
        u, v = pl.basis()
        ab = np.stack([self.P_all @ u, self.P_all @ v], 1)
        hh = pl.height(self.P_all)
        lo = np.floor(ab.min(0) / vox).astype(int) - pad
        hi = np.ceil(ab.max(0) / vox).astype(int) + pad
        nh = int(np.ceil((hh.max() + 4 * vox) / vox))
        self.g = Grid(lo[0] * vox, lo[1] * vox, vox, (int(hi[0] - lo[0]), int(hi[1] - lo[1]), nh))
        nA, nB, nH = self.g.shape
        ij = np.clip(np.floor((ab - [self.g.a0, self.g.b0]) / vox).astype(int), 0, [nA - 1, nB - 1])
        top = np.full((nA, nB), -np.inf)
        np.maximum.at(top, (ij[:, 0], ij[:, 1]), hh)
        occ = np.isfinite(top)
        order = np.argsort(hh)
        toplab = np.zeros((nA, nB), int)
        toplab[ij[order, 0], ij[order, 1]] = self.L_all[order]          # highest point wins (last write)
        foot = ndi.binary_fill_holes(ndi.binary_closing(occ, iterations=2))
        idx = ndi.distance_transform_edt(~occ, return_distances=False, return_indices=True)
        self.top = np.where(foot, np.where(occ, top, top[idx[0], idx[1]]), -np.inf)
        self.toplab = np.where(foot, toplab[idx[0], idx[1]], 0)
        self.foot = foot
        ia, ib = np.meshgrid(np.arange(nA), np.arange(nB), indexing="ij")
        cw = self.g.to_world(pl, ia, ib, np.zeros_like(ia) - .5)       # column centres at plane height 0
        self.sup_h = self.sup.height_at(cw.reshape(-1, 3)).reshape(nA, nB)
        use, margin, info = carve_plan("auto", self.views, pl, self.P_all.mean(0))
        self.carve_used = bool(use)
        self.sigma = (info["sigma_mm"] or 4.0) / 1000
        self.margin = margin if use else forced_margin
        self.min_votes = max(CARVE_MIN_VOTES, int(np.ceil(CARVE_VOTE_FRAC * len(self.views))))
        I = np.stack(np.meshgrid(np.arange(nA), np.arange(nB), np.arange(nH), indexing="ij"), -1).reshape(-1, 3)
        X = self.g.to_world(pl, I[:, 0], I[:, 1], I[:, 2])
        self.surv = carve_survivors(X, self.views, margin=self.margin, min_votes=self.min_votes).reshape(nA, nB, nH)
        self.free = ~self.surv
        self.rebuild_S()
        self.free_depth = ndi.distance_transform_edt(self.free).astype(np.float32) * vox
        self.items_by_id = {int(i["id"]): i for i in self.items}

    def rebuild_S(self, carve: bool = True):
        """S from the current top / foot / sup_h (and the carve survivors if `carve`)."""
        nH = self.g.shape[2]
        hc = (np.arange(nH) + .5) * self.vox
        ok = (hc[None, None, :] >= self.sup_h[:, :, None]) & (hc[None, None, :] <= self.top[:, :, None]) & self.foot[:, :, None]
        self.S = (self.surv & ok) if carve else ok

    def free_pen(self, X):
        """Depth (m) of world points inside the observed free space (0 outside it)."""
        return ndi.map_coordinates(self.free_depth, self.g.to_index(self.plane, X), order=1, mode="nearest")

    def support_at(self, X):
        c = self.g.to_index(self.plane, X)[:2]
        return ndi.map_coordinates(self.sup_h, c, order=1, mode="nearest")

    def S_voxels(self):
        ia, ib, ih = np.nonzero(self.S)
        return ia, ib, ih, self.g.to_world(self.plane, ia, ib, ih)

    def item_points(self, iid):
        return self.P_all[self.L_all == iid]
