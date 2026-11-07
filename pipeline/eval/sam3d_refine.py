"""Make SAM 3D Objects volumes consistent with the SAM 3 masks and LiDAR (whole kiwi / sweet potato, two real iPad scans).

    PYTHONPATH=. pipeline/.venv/bin/python -m pipeline.eval.sam3d_refine          # everything -> results/underside/refine/
    PYTHONPATH=. pipeline/.venv/bin/python -m pipeline.eval.sam3d_refine test     # synthetic-sphere carving assert

Everything lives in the support-plane frame of `underside_eval.load_real` (x,y in plane, z = height above the global
table plane, metres). Methods (see results/underside/refine.md):
  1 carve   voxelise the aligned SAM 3D mesh, drop voxels that project outside the item's SAM 3 mask in >= k views (or a
            fraction of the views that see them); pixels of the OTHER food item never carve, nor do out-of-image voxels.
            `hull` is the same carve applied to the whole grid (pure visual hull above the support).
  2 silfit  scale + in-plane translation + yaw of the mesh (resting on the support) maximising mean mask IoU
            (optionally + a LiDAR chamfer term).
  3 fuse    voxel intersection / majority / mean>=0.5 of the 2-3 aligned meshes per item.
  4 support local support surface s(x,y) fitted to non-food points 1-3 cm outside the item footprint (constant, plane
            or quadratic); all heights, rests and half-spaces are taken relative to it.
  5 combos  fuse -> carve -> support, ellipsoid -> carve.
"""
from __future__ import annotations

import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np
import open3d as o3d
from scipy import ndimage, optimize
from scipy.spatial import cKDTree

from pipeline.foodscan import underside as U
from pipeline.foodscan.volume import Plane, mesh_prism_volume

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "results" / "underside" / "refine"
ML = 1e6
TRUTH = {"kiwi": 90.0, "sweet potato": 252.0}      # mL: 95 g / 1.05 g/mL ; 270 g / 1.07 g/mL (mid of 245-260)
ZPLANE = Plane(np.array([0.0, 0.0, 1.0]), 0.0)
NONFOOD = (0, 253, 254)                            # lift labels: background, clutter, container
KS = {"k1": dict(k=1), "k2": dict(k=2), "f10": dict(frac=0.10)}      # carve rules


# ----------------------------------------------------------------------------- cameras and masks
@dataclass
class Cam:
    R: np.ndarray          # table frame -> camera (OpenCV: x right, y down, z forward)
    t: np.ndarray
    K: np.ndarray          # at mask resolution
    label: np.ndarray      # (H, W) uint8 SAM 3 instance ids (3 merged into 2 for the plate scan)
    index: int = -1
    _dm: dict = field(default_factory=dict)

    def project(self, X):
        Xc = X @ self.R.T + self.t
        z = Xc[:, 2]
        zs = np.where(z > 1e-6, z, 1e-6)
        return self.K[0, 0] * Xc[:, 0] / zs + self.K[0, 2], self.K[1, 1] * Xc[:, 1] / zs + self.K[1, 2], z

    def mask(self, iid, dil=0):
        key = (iid, dil)
        if key not in self._dm:
            m = (self.label == iid).astype(np.uint8)
            if dil:
                m = cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=dil)
            self._dm[key] = m.astype(bool)
        return self._dm[key]


def look_at_cam(eye, target, K, shape, label_fn):
    """Synthetic camera (tests). label_fn(origin, dirs (H*W,3)) -> uint8 labels."""
    f = target - eye
    f = f / np.linalg.norm(f)
    r = np.cross(f, [0, 0, 1.0])
    r /= np.linalg.norm(r)
    d = np.cross(f, r)
    R = np.stack([r, d, f])
    H, W = shape
    uu, vv = np.meshgrid(np.arange(W) + 0.5, np.arange(H) + 0.5)
    rays = np.stack([(uu - K[0, 2]) / K[0, 0], (vv - K[1, 2]) / K[1, 1], np.ones_like(uu)], -1).reshape(-1, 3) @ R
    return Cam(R, -R @ eye, K, label_fn(eye, rays).reshape(H, W))


def load_cams(scan: str, plane: Plane, n_max: int = 96):
    """Evenly spaced frames of a scan with their SAM 3 masks, ARKit poses, in the table frame."""
    from PIL import Image
    from pipeline.foodscan.loader import Scan
    sc = Scan(ROOT / "data" / "scans" / scan, poses="arkit")
    u, v = plane.basis()
    A = np.stack([u, v, plane.normal])
    b = np.array([0, 0, plane.d])
    sel = np.unique(np.linspace(0, len(sc.frames) - 1, min(n_max, len(sc.frames))).round().astype(int))
    cams = []
    for i in sel:
        fr = sc.frames[i]
        lab = np.array(Image.open(ROOT / "results" / "real_meals" / scan / "masks" / f"{fr.index:06d}.png"))
        lab[lab == 3] = 2
        s = lab.shape[1] / fr.rgb_size[0]
        K = fr.K_rgb.copy()
        K[:2] *= s                                  # continuous pixel coordinates scale linearly
        Rwc = fr.T_cw[:3, :3].T
        twc = -Rwc @ fr.T_cw[:3, 3]
        R = Rwc @ A.T
        cams.append(Cam(R, twc - R @ b, K, lab, fr.index))
    return cams, sc


def view_ok(cam: Cam, iid: int, pts_t: np.ndarray, food=(1, 2), min_in=0.5, min_hit=0.85):
    """A view is usable for an item when its LiDAR points project (mostly) into its SAM 3 mask: rejects frames where
    the item is lost, out of view or the pose has drifted."""
    if (cam.label == iid).sum() < 150:
        return False
    u, v, z = cam.project(pts_t)
    H, W = cam.label.shape
    inim = (z > 0.05) & (u >= 0) & (u < W) & (v >= 0) & (v < H)
    if inim.mean() < min_in:
        return False
    iu, iv = u[inim].astype(int), v[inim].astype(int)
    lab = cam.label[iv, iu]
    other = np.isin(lab, [f for f in food if f != iid])
    hit = cam.mask(iid, 2)[iv, iu]
    return bool(hit[~other].mean() >= min_hit) if (~other).sum() else False


# ----------------------------------------------------------------------------- grid, voxelisation, votes
@dataclass
class Grid:
    lo: np.ndarray
    p: float
    shape: tuple

    def centers(self):
        ax = [self.lo[i] + (np.arange(self.shape[i]) + 0.5) * self.p for i in range(3)]
        return np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)

    def lookup(self, occ, X, default=False):
        ij = np.floor((X - self.lo) / self.p).astype(int)
        ok = ((ij >= 0) & (ij < np.array(self.shape))).all(1)
        out = np.full(len(X), default)
        out[ok] = occ[ij[ok, 0], ij[ok, 1], ij[ok, 2]]
        return out


def make_grid(point_sets, p, margin=0.012, zmax_pad=0.01):
    P = np.vstack(point_sets)
    lo = np.floor((P.min(0) - margin) / p) * p
    hi = P.max(0) + np.array([margin, margin, zmax_pad])
    lo[2] = -2 * p
    return Grid(lo, p, tuple(np.ceil((hi - lo) / p).astype(int)))


def voxelise(V, F, g: Grid) -> np.ndarray:
    """Solid occupancy of voxel centres for a closed mesh that may contain inner shells (SAM 3D): voxels farther than
    one pitch from the surface are inside iff not connected to the grid border; near-surface voxels take the side of
    the closest triangle's plane that faces the outside (probed 2 pitches away). Unbiased, unlike shell voxelisation."""
    sc = o3d.t.geometry.RaycastingScene()
    sc.add_triangles(o3d.core.Tensor(np.asarray(V, np.float32)), o3d.core.Tensor(np.asarray(F, np.uint32)))
    C = g.centers()
    cp = sc.compute_closest_points(o3d.core.Tensor(C.astype(np.float32)))
    q, pid = cp["points"].numpy().astype(float), cp["primitive_ids"].numpy()
    tri = np.asarray(V)[np.asarray(F)[pid]]
    nrm = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-12
    band = (np.linalg.norm(C - q, axis=1) <= g.p).reshape(g.shape)
    lab, _ = ndimage.label(~band)
    edge = np.unique(np.concatenate([lab[0].ravel(), lab[-1].ravel(), lab[:, 0].ravel(), lab[:, -1].ravel(),
                                     lab[:, :, 0].ravel(), lab[:, :, -1].ravel()]))
    outside = np.isin(lab, edge[edge > 0])
    bi = np.flatnonzero(band.ravel())
    side = ((C[bi] - q[bi]) * nrm[bi]).sum(1)
    po = g.lookup(outside, q[bi] + 2 * g.p * nrm[bi], default=True)
    pn = g.lookup(outside, q[bi] - 2 * g.p * nrm[bi], default=True)
    band_out = ((side > 0) & po) | ((side < 0) & pn)
    inside = (~outside).ravel()
    inside[bi] = ~band_out
    return inside.reshape(g.shape)


def view_votes(g: Grid, cams, iid, food=(1, 2), dil=1):
    """Per view and voxel: out = projects inside the image onto a pixel that is not this item (dilated by `dil` px) and
    not the other food item; obs = voxel gives information in that view."""
    C = g.centers()
    out = np.zeros((len(cams), len(C)), bool)
    obs = np.zeros_like(out)
    other = np.zeros(256, bool)
    other[[f for f in food if f != iid]] = True
    for i, c in enumerate(cams):
        u, v, z = c.project(C)
        H, W = c.label.shape
        inim = (z > 0.05) & (u >= 0) & (u < W) & (v >= 0) & (v < H)
        iu, iv = np.clip(u.astype(int), 0, W - 1), np.clip(v.astype(int), 0, H - 1)
        inside = c.mask(iid, dil)[iv, iu]
        obs[i] = inim & (inside | ~other[c.label[iv, iu]])
        out[i] = obs[i] & ~inside
    return out, obs


def carve_mask(out, obs, sel, shape, k=None, frac=None):
    """Voxels to drop: out in >= k selected views, or in more than `frac` of the selected views that observe them."""
    no = out[sel].sum(0)
    if frac is not None:
        return (no > frac * np.maximum(obs[sel].sum(0), 1)).reshape(shape)
    return (no >= k).reshape(shape)


def silhouette(X, cam: Cam, p, win):
    """Binary silhouette (window = (y0, y1, x0, x1)) of solid voxel centres X of pitch p."""
    y0, y1, x0, x1 = win
    u, v, z = cam.project(X)
    px = cam.K[0, 0] * p / max(np.median(z), 1e-3)
    iu, iv = np.round(u - 0.5).astype(int) - x0, np.round(v - 0.5).astype(int) - y0
    ok = (iu >= 0) & (iu < x1 - x0) & (iv >= 0) & (iv < y1 - y0) & (z > 0.05)
    img = np.zeros((y1 - y0, x1 - x0), np.uint8)
    img[iv[ok], iu[ok]] = 1
    kk = 2 * int(np.ceil(px)) + 1
    img = cv2.morphologyEx(img, cv2.MORPH_CLOSE, np.ones((kk, kk), np.uint8))
    r = int(round(px / 2))
    if r:
        img = cv2.dilate(img, np.ones((2 * r + 1, 2 * r + 1), np.uint8))
    return ndimage.binary_fill_holes(img)


def view_window(cam: Cam, iid, X=None, pad=10):
    ys, xs = np.nonzero(cam.label == iid)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    if X is not None and len(X):
        u, v, z = cam.project(X[:: max(1, len(X) // 2000)])
        ok = z > 0.05
        if ok.any():
            x0, x1 = min(x0, int(u[ok].min())), max(x1, int(u[ok].max()) + 1)
            y0, y1 = min(y0, int(v[ok].min())), max(y1, int(v[ok].max()) + 1)
    H, W = cam.label.shape
    return max(y0 - pad, 0), min(y1 + pad, H), max(x0 - pad, 0), min(x1 + pad, W)


def mean_iou(X, cams, iid, p):
    """Mean over cams of IoU(silhouette of solid centres X, SAM 3 mask)."""
    out = []
    for c in cams:
        win = view_window(c, iid, X)
        s = silhouette(X, c, p, win)
        m = (c.label[win[0]:win[1], win[2]:win[3]] == iid)
        out.append((s & m).sum() / max((s | m).sum(), 1))
    return float(np.mean(out))


# ----------------------------------------------------------------------------- support surface
def _basis(xy, c, deg):
    d = (xy - c) / 0.05
    cols = [np.ones(len(d))]
    if deg >= 1:
        cols += [d[:, 0], d[:, 1]]
    if deg >= 2:
        cols += [d[:, 0] ** 2, d[:, 0] * d[:, 1], d[:, 1] ** 2]
    return np.stack(cols, 1)


@dataclass
class Support:
    deg: int                 # -1 = global table plane (s = 0), 0 = constant, 1 = plane, 2 = quadratic
    c: np.ndarray = None
    coef: np.ndarray = None
    info: dict = field(default_factory=dict)

    def __call__(self, xy):
        if self.deg < 0:
            return np.zeros(len(xy))
        return _basis(xy, self.c, self.deg) @ self.coef

    def flat(self, X):
        """Heights above the support for points X (z is replaced)."""
        Y = X.copy()
        Y[:, 2] = X[:, 2] - self(X[:, :2])
        return Y


def fit_support(item_pts_t, other_pts_t, bg_pts_t, deg, ring=(0.010, 0.030), other_clear=0.012, flat=None):
    """Support surface from non-food points in a ring `ring` metres outside the item's footprint (robust soft-L1).
    `flat` (bool per bg point) keeps only points on near-horizontal surface (drops rims, walls and item shoulders)."""
    if deg < 0:
        return Support(-1, info={"n": 0})
    c = item_pts_t[:, :2].mean(0)
    d = cKDTree(item_pts_t[:, :2]).query(bg_pts_t[:, :2])[0]
    do = cKDTree(other_pts_t[:, :2]).query(bg_pts_t[:, :2])[0] if len(other_pts_t) else np.full(len(bg_pts_t), 1.0)
    m = (d >= ring[0]) & (d <= ring[1]) & (do > other_clear) & (bg_pts_t[:, 2] < 0.04) & (bg_pts_t[:, 2] > -0.01)
    if flat is not None:
        m &= flat
    P = bg_pts_t[m]
    B = _basis(P[:, :2], c, deg)
    x0 = np.linalg.lstsq(B, P[:, 2], rcond=None)[0]
    r = optimize.least_squares(lambda x: B @ x - P[:, 2], x0, loss="soft_l1", f_scale=0.002)
    res = B @ r.x - P[:, 2]
    sup = Support(deg, c, r.x)
    s_item = sup(item_pts_t[:, :2])
    sup.info = {"n_ring": int(m.sum()), "ring_mad_mm": float(np.median(np.abs(res - np.median(res))) * 1e3),
                "s_centre_mm": float(sup(c[None])[0] * 1e3), "s_footprint_mean_mm": float(s_item.mean() * 1e3),
                "s_footprint_range_mm": [float(s_item.min() * 1e3), float(s_item.max() * 1e3)]}
    return sup


# ----------------------------------------------------------------------------- SAM 3D meshes
def ext_scale(Vf, pts_flat):
    """Scale (about the vertex mean) that matches the mesh height above the support and its long horizontal extent to the
    item's LiDAR points (p99 height, 2-98 pct length); same recipe as sam3d_real/analyze_real.py, in support-relative z."""
    hP = float(np.percentile(pts_flat[:, 2], 99))
    xy = pts_flat[:, :2] - pts_flat[:, :2].mean(0)
    ax = np.linalg.svd(xy, full_matrices=False)[2][0]
    LP = float(np.ptp(np.percentile(xy @ ax, [2, 98])) / 0.96)
    hM = float(np.ptp(Vf[:, 2]))
    LM = float(np.ptp(Vf[:, :2] @ ax))
    return float(np.sqrt(hP / hM * LP / LM))


def rest_on_support(V, sup: Support, scale=1.0):
    """Scale about the vertex mean, then lift/lower vertically so the mesh bottom touches the support surface."""
    V = (V - V.mean(0)) * scale + V.mean(0)
    V = V.copy()
    V[:, 2] -= (V[:, 2] - sup(V[:, :2])).min()
    return V


# ----------------------------------------------------------------------------- shapes as occupancy on the grid
def support_halfspace(g: Grid, sup: Support):
    C = g.centers()
    return ((C[:, 2] - sup(C[:, :2])) >= 0).reshape(g.shape)


def ellipsoid_occ(g: Grid, e: dict, sup: Support, shrink=0.0):
    """Fitted (support-relative) ellipsoid as occupancy above the support."""
    C = g.centers()
    uv = ZPLANE.project_2d(C)
    h = C[:, 2] - sup(C[:, :2])
    a, b, c = (max(e[k] - shrink, 1e-3) for k in ("a", "b", "c"))
    d = uv - np.array(e["c_xy"])
    th = e["theta"]
    xr = np.cos(th) * d[:, 0] + np.sin(th) * d[:, 1]
    yr = -np.sin(th) * d[:, 0] + np.cos(th) * d[:, 1]
    return (((xr / a) ** 2 + (yr / b) ** 2 + ((h - e["z0"]) / c) ** 2 <= 1) & (h >= 0)).reshape(g.shape)


def vol(occ, g: Grid, sup: Support | None = None):
    return float(occ.sum() * g.p ** 3 * ML)


def fuse(occs, rule):
    n = len(occs)
    cnt = np.sum(occs, 0)
    return {"inter": cnt == n, "maj": cnt > n / 2, "mean50": cnt >= n / 2, "union": cnt >= 1}[rule]


# ----------------------------------------------------------------------------- silhouette fit (method 2)
def transform_flat(Y, c, s, tx, ty, yaw, rz=1.0):
    """Y = (x, y, height above support). Scale by s about (c, base) (height by s * rz), rotate by yaw about c, translate."""
    d = Y[:, :2] - c
    cy, sy = np.cos(yaw), np.sin(yaw)
    xy = np.stack([cy * d[:, 0] - sy * d[:, 1], sy * d[:, 0] + cy * d[:, 1]], 1) * s + c + [tx, ty]
    return np.column_stack([xy, Y[:, 2] * s * rz])


def silfit(V, F, sup: Support, cams, iid, pts_real, lam=0.0, pitch=0.002, s0=(0.85, 1.0), aniso=False):
    """Fit scale s, translation (tx, ty), yaw of the mesh (always resting on the support) to the masks of `cams`:
    minimise (1 - mean IoU) + lam * mean LiDAR->surface distance [mm]. Nelder-Mead from two scale starts. Returns the
    transformed vertices (real table frame) and the fit record. `aniso` adds a free height/footprint scale ratio rz."""
    Vr = rest_on_support(V, sup)
    g = make_grid([Vr], pitch, margin=0.004)
    occ = voxelise(Vr, F, g)
    Cc = g.centers()
    flat = lambda X: np.column_stack([X[:, :2], X[:, 2] - sup(X[:, :2])])
    Y = flat(Cc[occ.ravel()])
    Yb = flat(Cc[(occ & ~ndimage.binary_erosion(occ)).ravel()])
    cxy = Y[:, :2].mean(0)
    Lp = pts_real[:: max(1, len(pts_real) // 1500)]

    def real(Y_, th):
        Z = transform_flat(Y_, cxy, *th)
        Z[:, 2] += sup(Z[:, :2])
        return Z

    def full(x):
        return np.append(x, 1.0) if len(x) == 4 else np.asarray(x)

    def cost(x, parts=False):
        th = full(x)
        s, tx, ty, yaw, rz = th
        pen = 10 * (max(0, abs(tx) - 0.015) + max(0, abs(ty) - 0.015) + max(0, 0.6 - s) + max(0, s - 1.25)
                    + max(0, abs(yaw) - 0.5) + max(0, 0.5 - rz) + max(0, rz - 1.5))
        iou = mean_iou(real(Y, th), cams, iid, pitch * s)
        ch = float(cKDTree(real(Yb, th)).query(Lp)[0].mean() * 1e3) if (lam or parts) else 0.0
        return (iou, ch) if parts else (1 - iou) + lam * ch + pen

    best = None
    for s_start in s0:
        sim = [[s_start, 0, 0, 0], [s_start + .06, 0, 0, 0], [s_start, .004, 0, 0], [s_start, 0, .004, 0],
               [s_start, 0, 0, .12]]
        if aniso:
            sim = [r + [1.0] for r in sim] + [[s_start, 0, 0, 0, 0.85]]
        sim = np.array(sim)
        r = optimize.minimize(cost, sim[0], method="Nelder-Mead",
                              options=dict(initial_simplex=sim, xatol=2e-4, fatol=1e-4, maxiter=400 if aniso else 250))
        if best is None or r.fun < best.fun:
            best = r
    th = full(best.x)
    iou, ch = cost(th, parts=True)
    Vt = real(flat(Vr), th)
    return Vt, {"scale": float(th[0]), "tx_mm": float(th[1] * 1e3), "ty_mm": float(th[2] * 1e3),
                "yaw_deg": float(np.degrees(th[3])), "rz": float(th[4]), "iou": iou, "chamfer_mm": ch}


# ----------------------------------------------------------------------------- synthetic check
def _sphere_label(c, r):
    def f(o, d):
        w = c - o
        t = d @ w / np.linalg.norm(d, axis=1) ** 2
        dist = np.linalg.norm(o + t[:, None] * d - c, axis=1)
        return ((dist < r) & (t > 0)).astype(np.uint8)
    return f


def demo(r_big=0.030, r_small=0.025, p=0.001):
    """A sphere carved against the silhouettes of a smaller sphere (synthetic cameras at 4 elevations, 12 azimuths)
    must recover the small sphere's volume within 5 %; with 90 % of the views disturbed by a clump of wrong mask
    pixels, the fraction rule (10 %) still must."""
    c = np.array([0, 0, r_small])
    K = np.array([[700.0, 0, 320], [0, 700, 240], [0, 0, 1]])
    cams = []
    for el in (10, 30, 50, 70):
        for az in np.arange(0, 360, 30):
            e, a = np.radians(el), np.radians(az + el)
            eye = c + 0.35 * np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
            cams.append(look_at_cam(eye, c, K, (480, 640), _sphere_label(c, r_small)))
    g = Grid(np.array([-0.04, -0.04, -2 * p]), p, (int(0.08 / p), int(0.08 / p), int(0.07 / p)))
    C = g.centers()
    big = (np.linalg.norm(C - [0, 0, r_small], axis=1) <= r_big).reshape(g.shape) & support_halfspace(g, Support(-1))
    out, obs = view_votes(g, cams, 1, food=(1,), dil=0)
    sel = np.arange(len(cams))
    truth = 4 / 3 * np.pi * r_small ** 3 * ML
    res = {"truth": truth, "big": vol(big, g)}
    for name, kw in (("k1", dict(k=1)), ("f10", dict(frac=0.1))):
        res[name] = vol(big & ~carve_mask(out, obs, sel, g.shape, **kw), g)
        assert abs(res[name] / truth - 1) < 0.05, (name, res)
    # robustness: 3 views lose the sphere's mask entirely (e.g. a missed detection)
    for i in (0, 5, 17):
        cams[i].label[:] = 0
    out, obs = view_votes(g, cams, 1, food=(1,), dil=0)
    res["f10_with_3_bad_views"] = vol(big & ~carve_mask(out, obs, sel, g.shape, frac=0.1), g)
    assert abs(res["f10_with_3_bad_views"] / truth - 1) < 0.05, res
    assert res["big"] > 1.5 * truth
    return res


def test_carve_recovers_small_sphere():
    demo()


# ----------------------------------------------------------------------------- real items
IDS = {"20261017_213105_scan": {"sweet potato": 1, "kiwi": 2}, "20261017_212836_scan": {"kiwi": 1, "sweet potato": 2}}
SUPPORTS = {"global": -1, "const": 0, "plane": 1, "quad": 2}
RULES = {"k1": dict(k=1), "k2": dict(k=2), "f10": dict(frac=0.10)}
SWEEP_RULES = {"k1": dict(k=1), "k2": dict(k=2), "k3": dict(k=3), "k5": dict(k=5), "f05": dict(frac=0.05),
               "f10": dict(frac=0.10), "f20": dict(frac=0.20)}


class Item:
    """One food item of one scan with everything the methods need, in the table frame."""

    def __init__(self, it, cams):
        self.scan, self.name, self.iid = it["scan"], it["name"], IDS[it["scan"]][it["name"]]
        plane = it["plane"]
        u, v = plane.basis()
        to_t = lambda X: np.stack([X @ u, X @ v, plane.height(X)], 1)
        self.key = f"{self.scan[9:15]} {self.name}"
        self.P = to_t(it["pts"])
        self.Vl, self.Fl = to_t(np.asarray(it["mesh"].vertices)), np.asarray(it["mesh"].triangles)
        z = np.load(ROOT / "results" / "real_meals" / self.scan / "lift.npz")
        xyz, lab = to_t(z["xyz"].astype(float)), z["lift_label"]
        self.other = xyz[np.isin(lab, [f for f in (1, 2) if f != self.iid])]
        nz = (z["normals"].astype(float) @ plane.normal)
        nb = np.isin(lab, NONFOOD)
        self.bg, self.bg_flat = xyz[nb], np.abs(nz[nb]) > np.cos(np.radians(20))
        self.cams = [c for c in cams if view_ok(c, self.iid, self.P)]
        self.dil = self.auto_dil()
        sdir = ROOT / "results" / "sam3d_real" / self.scan
        stored = {r["frame"]: r["ext_scale_rel"] for r in json.load(open(sdir / "rows.json"))
                  if r["item"] == self.name and r["mode"] == "pm" and r.get("status") == "ok"}
        self.meshes = []
        for ply in sorted(sdir.glob(f"{self.scan}__{self.name.replace(' ', '_')}__f*__aligned_pm.ply")):
            fr = ply.stem.split("__f")[1].split("__")[0]
            m = o3d.io.read_triangle_mesh(str(ply))
            self.meshes.append(dict(frame=fr, V=to_t(np.asarray(m.vertices)), F=np.asarray(m.triangles),
                                    ext_stored=stored[fr]))
        self.grids, self._votes = {}, {}
        self.supports = {k: fit_support(self.P, self.other, self.bg, d, flat=self.bg_flat) for k, d in SUPPORTS.items()}

    def auto_dil(self, q=0.95, dmax=12):
        """Mask tolerance in pixels: smallest dilation for which `q` of the item's own LiDAR points (pooled over views,
        other food's pixels excluded) project inside the dilated SAM 3 mask. Absorbs ARKit pose drift, TSDF fattening and
        mask boundary error without looking at the volumes."""
        for d in range(dmax + 1):
            hit = []
            for c in self.cams:
                u, v, z = c.project(self.P[::5])
                H, W = c.label.shape
                ok = (z > 0.05) & (u >= 0) & (u < W) & (v >= 0) & (v < H)
                iu, iv = u[ok].astype(int), v[ok].astype(int)
                oth = np.isin(c.label[iv, iu], [f for f in (1, 2) if f != self.iid])
                hit.append(c.mask(self.iid, d)[iv, iu][~oth])
            if np.concatenate(hit).mean() >= q:
                return d
        return dmax

    def grid(self, p):
        if p not in self.grids:
            self.grids[p] = make_grid([self.P] + [m["V"] for m in self.meshes], p, margin=0.012, zmax_pad=0.02)
        return self.grids[p]

    def votes(self, p, dil):
        if (p, dil) not in self._votes:
            self._votes = {(p, dil): view_votes(self.grid(p), self.cams, self.iid, dil=dil)}      # keep one (memory)
        return self._votes[(p, dil)]

    def views(self, n):
        i = np.unique(np.linspace(0, len(self.cams) - 1, min(n, len(self.cams))).round().astype(int))
        return i, np.setdiff1d(np.arange(len(self.cams)), i)


def iou_pair(item: Item, occ, g, sel, held, n=16):
    """Mean mask IoU of an occupancy over views used for carving (in-sample) and over the others (held-out)."""
    X = g.centers()[occ.ravel()]
    if len(X) < 10:
        return 0.0, 0.0
    pick = lambda idx: [item.cams[i] for i in idx[np.linspace(0, len(idx) - 1, min(n, len(idx))).round().astype(int)]] if len(idx) else []
    a, b = mean_iou(X, pick(sel), item.iid, g.p), (mean_iou(X, pick(held), item.iid, g.p) if len(held) else float("nan"))
    return a, b


def run_item(item: Item, sup_kind="global", p=0.001, nviews=48, dil=None, full=True, rules=RULES, fit=True, store=None):
    """All methods on one item with one support surface. Returns {method: {vols, iou_in, iou_held, kept}}."""
    sup = item.supports[sup_kind]
    g = item.grid(p)
    dil = item.dil if dil is None else dil
    out, obs = item.votes(p, dil)
    sel, held = item.views(nviews)
    cmask = {r: carve_mask(out, obs, sel, g.shape, **kw) for r, kw in rules.items()}
    half = support_halfspace(g, sup)
    res = {}

    def rec(name, occs, base=None, iou=True):
        vols = [vol(o, g) for o in occs]
        d = {"vols": vols}
        if iou:
            ious = [iou_pair(item, o, g, sel, held) for o in occs]
            d["iou_in"], d["iou_held"] = float(np.mean([a for a, _ in ious])), float(np.nanmean([b for _, b in ious]))
        if base is not None:
            d["kept"] = float(np.mean([v / max(vb, 1e-9) for v, vb in zip(vols, [vol(o, g) for o in base])]))
        res[name] = d
        if store is not None:
            store[name] = occs

    def carved(name, occs, iou=True):
        rec(name, occs, iou=iou)
        for r in rules:
            rec(f"{name}+{r}", [o & ~cmask[r] & half for o in occs], base=occs, iou=iou)

    flatP = sup.flat(item.P)
    flatP = flatP[flatP[:, 2] > 0.001]
    # ---- LiDAR-only baselines (envelope relative to the support)
    if full:
        lm = o3d.geometry.TriangleMesh(o3d.utility.Vector3dVector(sup.flat(item.Vl)), o3d.utility.Vector3iVector(item.Fl))
        env = mesh_prism_volume(lm, ZPLANE)
        res["envelope"] = {"vols": [env]}
        res["env/1.28"] = {"vols": [env / 1.28]}
        ec = U.ellipsoid_fit(flatP, ZPLANE, "clip")
        res["ellipsoid_clip"] = {"vols": [U._clipped_volume(ec)]}
        res["ellipsoid_clip-0.75"] = {"vols": [U._clipped_volume(ec, 0.00075)]}
    # ---- SAM 3D meshes at pointmap scale and extent-scaled, resting on the support
    Vpm, Vext, ext = [], [], []
    for m in item.meshes:
        Vr = rest_on_support(m["V"], sup)
        e = ext_scale(sup.flat(Vr), flatP)
        ext.append(e)
        Vpm.append(Vr)
        Vext.append(rest_on_support(m["V"], sup, e))
    occ_pm = [voxelise(V, m["F"], g) & half for V, m in zip(Vpm, item.meshes)]
    occ_ext = [voxelise(V, m["F"], g) & half for V, m in zip(Vext, item.meshes)]
    res["_ext_scale"] = {"vols": ext}
    carved("sam_pm", occ_pm, iou=full)
    carved("sam_ext", occ_ext, iou=full)
    # ---- multi-frame fusion
    for tag, occs in (("pm", occ_pm), ("ext", occ_ext)):
        for rule in ("inter", "maj", "mean50"):
            if len(occs) < 2:
                continue
            carved(f"fuse_{tag}_{rule}", [fuse(occs, rule)], iou=full)
    # ---- visual hull from the masks alone
    hull = half.copy()
    for r in rules:
        rec(f"hull+{r}", [hull & ~cmask[r]], base=[hull], iou=full)
    if not full:
        return res
    # ---- ellipsoid + carving
    for tag, sh in (("ell_clip", 0.0), ("ell_clip-0.75", 0.00075)):
        carved(tag, [ellipsoid_occ(g, ec, sup, sh)])
    if not fit:
        return res
    # ---- silhouette fit of scale / translation / yaw, then fusion and carving of the fitted meshes
    fit_cams = [item.cams[i] for i in sel[::2]]
    for tag, lam in (("silfit", 0.0), ("silfit+L", 0.02)):
        occs, recs = [], []
        for m, V in zip(item.meshes, Vpm):
            Vt, fr = silfit(V, m["F"], sup, fit_cams, item.iid, item.P, lam=lam)
            occs.append(voxelise(Vt, m["F"], g) & half)
            recs.append(fr)
        carved(tag, occs)
        res[tag]["fit"] = recs
        if len(occs) > 1:
            for rule in ("inter", "maj"):
                carved(f"fuse_{tag}_{rule}", [fuse(occs, rule)])
    res["_support"] = {"info": sup.info}
    return res



# ----------------------------------------------------------------------------- driver
def load_items():
    from pipeline.eval.underside_eval import load_real
    its, by, items = load_real(), {}, []
    for it in its:
        by.setdefault(it["scan"], []).append(it)
    for scan, L in by.items():
        cams, _ = load_cams(scan, L[0]["plane"])
        items += [Item(it, cams) for it in L]
    return items


def main():
    import time
    OUT.mkdir(parents=True, exist_ok=True)
    items = load_items()
    allres = {"meta": {i.key: {"n_views": len(i.cams), "dil_px": i.dil, "support": {k: s.info for k, s in i.supports.items()},
                               "frames": [m["frame"] for m in i.meshes]} for i in items},
              "main": {}, "sweep": {}}
    for k in SUPPORTS:
        allres["main"][k] = {}
    t0 = time.time()
    for it in items:
        for k in SUPPORTS:
            allres["main"][k][it.key] = run_item(it, k)
            print(f"[{time.time() - t0:.0f}s] main {it.key} support={k}", flush=True)
        for name, kw in ([(f"pitch_{p * 1e3:g}mm", dict(p=p)) for p in (0.002, 0.003)] +
                         [(f"views_{n}", dict(nviews=n)) for n in (6, 12, 24, 96)] +
                         [(f"dil_{d}", dict(dil=d)) for d in (0, 1, 2, 4, 6)] + [("rules", dict())]):
            allres["sweep"].setdefault(name, {})[it.key] = run_item(it, "global", full=False, rules=SWEEP_RULES, **kw)
            print(f"[{time.time() - t0:.0f}s] sweep {name} {it.key}", flush=True)
        it._votes = {}
        json.dump(allres, open(OUT / "results.json", "w"), default=float)
    print("done")


# ----------------------------------------------------------------------------- LiDAR free-space carving
def depth_free_votes(item: Item, g: Grid, sc, tol=0.003, min_conf=2):
    """Per selected view and voxel: voxel is in front of the observed LiDAR surface by more than `tol` (free space, so the
    item cannot be there). Uses the 3x3 minimum of valid depths so mixed edge pixels never carve, and ignores
    low-confidence depth. Occluders only make the observed depth smaller, so they never carve a voxel behind them."""
    C = g.centers()
    byidx = {f.index: f for f in sc.frames}
    free = np.zeros((len(item.cams), len(C)), bool)
    for i, c in enumerate(item.cams):
        fr = byidx[c.index]
        d = fr.masked_depth(min_conf=min_conf)
        dm = np.where(d > 0, d, np.inf)
        dm = ndimage.minimum_filter(dm, size=3)
        u, v, z = c.project(C)
        H, W = c.label.shape
        iu = np.floor(u / W * d.shape[1]).astype(int)
        iv = np.floor(v / H * d.shape[0]).astype(int)
        ok = (z > 0.05) & (u >= 0) & (u < W) & (v >= 0) & (v < H)
        dd = np.full(len(C), np.inf)
        dd[ok] = dm[iv[ok], iu[ok]]
        free[i] = ok & (z < dd - tol)
    return free


def run_depth(item: Item, sc, sup_kind="global", p=0.001, nviews=48, k=2, tol=0.003):
    """Mask carving (k=2) + LiDAR free-space carving (k views) for the main SAM 3D bases. Returns like run_item."""
    sup = item.supports[sup_kind]
    g = item.grid(p)
    out, obs = item.votes(p, item.dil)
    sel, held = item.views(nviews)
    cm = carve_mask(out, obs, sel, g.shape, k=2)
    fr = depth_free_votes(item, g, sc, tol=tol)
    dm = (fr[sel].sum(0) >= k).reshape(g.shape)
    del fr
    half = support_halfspace(g, sup)
    flatP = sup.flat(item.P)
    flatP = flatP[flatP[:, 2] > 0.001]
    occ_pm, occ_ext = [], []
    for m in item.meshes:
        Vr = rest_on_support(m["V"], sup)
        e = ext_scale(sup.flat(Vr), flatP)
        occ_pm.append(voxelise(Vr, m["F"], g) & half)
        occ_ext.append(voxelise(rest_on_support(m["V"], sup, e), m["F"], g) & half)
    res = {}

    def rec(name, occs):
        res[name] = {"vols": [vol(o, g) for o in occs], "frac_depth_removed": None}

    for tag, occs in (("sam_pm", occ_pm), ("sam_ext", occ_ext)):
        rec(f"{tag}+D", [o & ~dm for o in occs])
        rec(f"{tag}+k2+D", [o & ~cm & ~dm for o in occs])
        if len(occs) > 1:
            f = fuse(occs, "maj")
            rec(f"fuse_{tag[4:]}_maj+D", [f & ~dm])
            rec(f"fuse_{tag[4:]}_maj+k2+D", [f & ~cm & ~dm])
    rec("hull+D", [half & ~dm])
    rec("hull+k2+D", [half & ~cm & ~dm])
    ec = U.ellipsoid_fit(flatP, ZPLANE, "clip")
    e0 = ellipsoid_occ(g, ec, sup, 0.00075)
    rec("ell_clip-0.75+D", [e0 & ~dm])
    rec("ell_clip-0.75+k2+D", [e0 & ~cm & ~dm])
    # anisotropic silhouette fit (footprint scale and height scale free), alone and with the LiDAR chamfer term
    fit_cams = [item.cams[i] for i in sel[::2]]
    for tag, lam in (("silfitA", 0.0), ("silfitA+L", 0.02)):
        occs, recs = [], []
        for m in item.meshes:
            Vt, fr_ = silfit(rest_on_support(m["V"], sup), m["F"], sup, fit_cams, item.iid, item.P, lam=lam, aniso=True)
            occs.append(voxelise(Vt, m["F"], g) & half)
            recs.append(fr_)
        rec(tag, occs)
        rec(f"{tag}+k2", [o & ~cm for o in occs])
        rec(f"{tag}+D", [o & ~dm for o in occs])
        rec(f"{tag}+k2+D", [o & ~cm & ~dm for o in occs])
        res[tag]["fit"] = recs
        if len(occs) > 1:
            f = fuse(occs, "maj")
            rec(f"fuse_{tag}_maj", [f])
            rec(f"fuse_{tag}_maj+k2", [f & ~cm])
            rec(f"fuse_{tag}_maj+k2+D", [f & ~cm & ~dm])
    return res


# ----------------------------------------------------------------------------- figures
_SCANS = {}


def _rgb(scan, index):
    from pipeline.foodscan.loader import Scan
    sc = _SCANS.setdefault(scan, Scan(ROOT / "data" / "scans" / scan, poses="arkit"))
    fr = next(f for f in sc.frames if f.index == index)
    return cv2.resize(fr.rgb(), (960, 720))


def _contour(img, mask, col, th=1):
    cs, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    cv2.drawContours(img, cs, -1, col, th)


def fig_carve(item: Item, st, g, path):
    """Rows: single SAM 3D mesh (before: blue, after k=2 carve: green) and fused meshes; mask in red; 3 frames."""
    import matplotlib.pyplot as plt
    rows = [("SAM 3D mesh (pointmap scale)", st["sam_pm"][len(st["sam_pm"]) // 2], st["sam_pm+k2"][len(st["sam_pm"]) // 2])]
    if "fuse_pm_maj" in st:
        rows.append(("fused meshes (majority)", st["fuse_pm_maj"][0], st["fuse_pm_maj+k2"][0]))
    idx = np.linspace(8, len(item.cams) - 9, 3).round().astype(int)
    fig, axs = plt.subplots(len(rows), 3, figsize=(12, 4.1 * len(rows)), squeeze=False)
    for r, (title, before, after) in enumerate(rows):
        Xb, Xa = g.centers()[before.ravel()], g.centers()[after.ravel()]
        for j, ci in enumerate(idx):
            c = item.cams[ci]
            im = _rgb(item.scan, c.index)[:, :, ::-1].copy()
            m = c.label == item.iid
            for X, col in ((Xb, (255, 120, 0)), (Xa, (0, 220, 0))):
                w = view_window(c, item.iid, X)
                full = np.zeros(m.shape, bool)
                full[w[0]:w[1], w[2]:w[3]] = silhouette(X, c, g.p, w)
                _contour(im, full, col, 2)
            _contour(im, m, (0, 0, 255), 2)
            ys, xs = np.nonzero(m)
            im = im[max(ys.min() - 50, 0):ys.max() + 50, max(xs.min() - 50, 0):xs.max() + 50]
            ax = axs[r, j]
            ax.imshow(im[:, :, ::-1]); ax.axis("off")
            ib, ia = (mean_iou(X, [c], item.iid, g.p) for X in (Xb, Xa))
            ax.set_title(f"{title}, frame {c.index}\nIoU {ib:.2f} -> {ia:.2f}  (before {before.sum() * g.p ** 3 * ML:.0f} mL, "
                         f"after {after.sum() * g.p ** 3 * ML:.0f} mL)", fontsize=8)
    fig.suptitle(f"{item.key}: mask red, SAM 3D before blue, after carving green (k=2, mask tolerance {item.dil} px)", fontsize=10)
    fig.tight_layout(); fig.savefig(path, dpi=100); plt.close(fig)


def fig_sections(item: Item, st, g, sup: Support, path):
    """Long- and short-axis cross-sections of the occupancies with the LiDAR points and the support surface."""
    import matplotlib.pyplot as plt
    from scipy.ndimage import map_coordinates
    ref = st["sam_pm+k2"][len(st["sam_pm"]) // 2]
    X = g.centers()[ref.ravel()]
    c = X[:, :2].mean(0)
    w, V = np.linalg.eigh(np.cov((X[:, :2] - c).T))
    layers = [("SAM 3D (pointmap scale)", st["sam_pm"][len(st["sam_pm"]) // 2], "tab:blue", "-"),
              ("SAM 3D + carve k=2", ref, "tab:green", "-"),
              ("mask visual hull (k=2)", st["hull+k2"][0], "0.55", "--"),
              ("ellipsoid_clip-0.75", st["ell_clip-0.75"][0], "tab:orange", "-")]
    if "fuse_pm_maj+k2" in st:
        layers.insert(2, ("fused + carve k=2", st["fuse_pm_maj+k2"][0], "tab:purple", "-"))
    fig, axs = plt.subplots(1, 2, figsize=(13, 4.2))
    for ax, d, nm in zip(axs, (V[:, 1], V[:, 0]), ("long axis", "short axis")):
        s = np.arange(-0.055, 0.055, g.p)
        z = np.arange(-0.004, 0.075, g.p)
        S, Z = np.meshgrid(s, z, indexing="ij")
        xyz = np.stack([c[0] + S * d[0], c[1] + S * d[1], Z], -1).reshape(-1, 3)
        ijk = ((xyz - g.lo) / g.p - 0.5).T
        for lab, occ, col, ls in layers:
            f = map_coordinates(occ.astype(float), ijk, order=1, cval=0.0).reshape(S.shape)
            ax.contour(s * 1e3, z * 1e3, f.T, levels=[0.5], colors=[col], linestyles=ls, linewidths=1.6)
            ax.plot([], [], color=col, ls=ls, label=lab)
        rel = item.P[:, :2] - c
        near = np.abs(rel @ np.array([-d[1], d[0]])) < 0.003
        ax.scatter((rel[near] @ d) * 1e3, item.P[near, 2] * 1e3, s=3, c="k", label="LiDAR points (3 mm slab)")
        ss = c + s[:, None] * d
        ax.plot(s * 1e3, sup(ss) * 1e3, "r:", lw=2, label="local support" if sup.deg >= 0 else None)
        ax.axhline(0, c="k", lw=1.5, label="global table plane")
        ax.set_aspect("equal"); ax.set_xlabel(f"{nm} (mm)"); ax.set_ylabel("height above table plane (mm)"); ax.grid(alpha=.3)
    axs[0].legend(fontsize=7, loc="upper left")
    fig.suptitle(f"{item.key}: cross-sections through the carved centroid (truth {TRUTH[item.name]:.0f} mL)", fontsize=10)
    fig.tight_layout(); fig.savefig(path, dpi=100); plt.close(fig)


def fig_support(items, path):
    """Ring points and the fitted support heights for the four items."""
    import matplotlib.pyplot as plt
    fig, axs = plt.subplots(1, len(items), figsize=(4.6 * len(items), 4.2))
    for ax, it in zip(axs, items):
        c = it.P[:, :2].mean(0)
        m = np.linalg.norm(it.bg[:, :2] - c, axis=1) < 0.08
        m &= it.bg[:, 2] < 0.03
        sc = ax.scatter((it.bg[m, 0] - c[0]) * 100, (it.bg[m, 1] - c[1]) * 100, c=it.bg[m, 2] * 1e3, s=2, cmap="turbo", vmin=0, vmax=20)
        ax.scatter((it.P[:, 0] - c[0]) * 100, (it.P[:, 1] - c[1]) * 100, s=1, c="k")
        ax.set_aspect("equal"); ax.set_title(f"{it.key}\nring support: const {it.supports['const'].info['s_centre_mm']:.1f} / plane "
                                              f"{it.supports['plane'].info['s_centre_mm']:.1f} / quad {it.supports['quad'].info['s_centre_mm']:.1f} mm", fontsize=8)
        plt.colorbar(sc, ax=ax, shrink=0.7, label="height above global plane (mm)")
    fig.tight_layout(); fig.savefig(path, dpi=100); plt.close(fig)


def figures():
    OUT.mkdir(parents=True, exist_ok=True)
    items = load_items()
    fig_support(items, OUT / "support_rings.png")
    for it in items:
        for sk in ("global", "const"):
            st = {}
            run_item(it, sk, full=True, fit=False, store=st)
            g = it.grid(0.001)
            tag = f"{it.scan[9:15]}_{it.name.replace(' ', '_')}"
            if sk == "global":
                fig_carve(it, st, g, OUT / f"carve_{tag}.png")
            fig_sections(it, st, g, it.supports[sk], OUT / f"section_{tag}_{sk}.png")
        it._votes = {}
        print("figs", it.key, flush=True)


# ----------------------------------------------------------------------------- tables
def _med(res, method):
    return float(np.median(res[method]["vols"]))


def _errs(allres, sup, method, keys):
    return {k: 100 * (_med(allres["main"][sup][k], method) / TRUTH[k.split(" ", 1)[1]] - 1) for k in keys
            if method in allres["main"][sup][k]}


def mae_row(e, keys):
    pt = [abs(e[k]) for k in keys if k.startswith("213105") and k in e]
    pl = [abs(e[k]) for k in keys if k.startswith("212836") and k in e]
    al = [abs(e[k]) for k in keys if k in e]
    return np.mean(al), np.mean(pt), np.mean(pl)


def fig_bars(A, keys):
    """Mean absolute % error by method: all four items and towel scan only, global support vs local (constant) support."""
    import matplotlib.pyplot as plt
    methods = ["envelope", "env/1.28", "ellipsoid_clip", "ellipsoid_clip-0.75", "sam_pm", "sam_ext", "sam_pm+k1", "fuse_pm_maj+k1",
               "ell_clip+f10", "silfit+L", "silfitA+L", "hull+k2+D"]
    fig, axs = plt.subplots(1, 2, figsize=(13, 5.2), sharey=True)
    for ax, sup in zip(axs, ("global", "const")):
        y = np.arange(len(methods))
        for off, idx, col, lab in ((-0.2, 0, "tab:blue", "all 4 items"), (0.2, 1, "tab:orange", "towel scan 213105 (2 items)")):
            v = []
            for m in methods:
                e = _errs(A, sup, m, keys)
                v.append(mae_row(e, keys)[idx] if len(e) == len(keys) else np.nan)
            ax.barh(y + off, v, height=0.38, color=col, label=lab)
            for yy, x in zip(y + off, v):
                if np.isfinite(x):
                    ax.text(x + 0.3, yy, f"{x:.1f}", va="center", fontsize=7)
        ax.set_yticks(y); ax.set_yticklabels(methods); ax.invert_yaxis(); ax.axvline(4.3, c="g", ls=":", lw=1)
        ax.set_xlabel("mean |volume error| (%)"); ax.grid(axis="x", alpha=.3)
        ax.set_title("global table plane" if sup == "global" else "local support (constant, ring fit)")
    axs[0].legend(fontsize=8, loc="lower right")
    fig.suptitle("Volume error by method (kiwi 90 mL, sweet potato 252 mL). Dotted: prior best ellipsoid_clip-0.75, 4.3 %", fontsize=10)
    fig.tight_layout(); fig.savefig(OUT / "summary_errors.png", dpi=110); plt.close(fig)


def report():
    A = json.load(open(OUT / "results.json"))
    keys = list(A["meta"])
    if (OUT / "results_depth.json").exists():                 # extra pass: LiDAR free-space carving + anisotropic silhouette fit
        D = json.load(open(OUT / "results_depth.json"))
        for k in keys:
            for sup, r in D[k].items():
                A["main"][sup][k].update(r)
    L = []
    cols = [k.replace(" ", "\\ ", 0) for k in keys]
    head = "| method | " + " | ".join(keys) + " | MAE all | MAE 213105 (towel) | MAE 212836 (plate) |"
    sep = "|---|" + "---|" * (len(keys) + 3)

    def table(sup, methods, title):
        L.extend([f"### {title}", "", head, sep])
        for m in methods:
            e = _errs(A, sup, m, keys)
            if len(e) < len(keys):
                continue
            cells = [f"{_med(A['main'][sup][k], m):.0f} ({e[k]:+.0f}%)" for k in keys]
            a, b, c = mae_row(e, keys)
            L.append(f"| {m} | " + " | ".join(cells) + f" | {a:.1f} | {b:.1f} | {c:.1f} |")
        L.append("")

    HL = ["envelope", "env/1.28", "ellipsoid_clip", "ellipsoid_clip-0.75", "sam_pm", "sam_ext", "sam_pm+k1", "sam_pm+k2", "sam_pm+f10",
          "sam_ext+k2", "fuse_pm_maj", "fuse_pm_maj+k1", "fuse_pm_maj+k2", "hull+k2", "hull+k2+D", "ell_clip+k2", "ell_clip+f10",
          "silfit", "silfit+L", "silfit+k2", "silfit+L+k2", "silfitA+L", "silfitA+L+k2", "fuse_silfit+L_maj+k2"]
    for sup in SUPPORTS:
        table(sup, HL, f"HEADLINE, support = {sup}")
    allm = [m for m in A["main"]["global"][keys[0]] if not m.startswith("_")]
    for sup in SUPPORTS:
        table(sup, allm, f"All methods, support = {sup}")
    # carve diagnostics
    L += ["### Carving diagnostics (global support; kept = volume after / before; IoU = mean mask IoU in the carve views / held-out views)", "",
          "| method | item | kept | IoU before in / held | IoU after in / held |", "|---|---|---|---|---|"]
    for base in ("sam_pm", "sam_ext", "fuse_pm_maj", "silfit", "ell_clip-0.75"):
        for r in RULES:
            for k in keys:
                R_ = A["main"]["global"][k]
                if f"{base}+{r}" not in R_:
                    continue
                b, a = R_[base], R_[f"{base}+{r}"]
                L.append(f"| {base}+{r} | {k} | {a['kept']:.2f} | {b['iou_in']:.3f} / {b['iou_held']:.3f} | {a['iou_in']:.3f} / {a['iou_held']:.3f} |")
    L.append("")
    # sensitivity
    L += ["### Sensitivity (global support; MAE % over the four items / towel scan only)", "",
          "| variant | method | MAE all | MAE towel |", "|---|---|---|---|"]
    def swe(name, method):
        d = A["sweep"][name]
        e = {k: 100 * (float(np.median(d[k][method]["vols"])) / TRUTH[k.split(" ", 1)[1]] - 1) for k in keys if method in d.get(k, {})}
        a, b, _ = mae_row(e, keys) if len(e) == len(keys) else (float("nan"),) * 3
        return a, b
    for method in ("sam_pm+{r}", "fuse_pm_maj+{r}", "hull+{r}"):
        for r in SWEEP_RULES:
            a, b = swe("rules", method.format(r=r))
            L.append(f"| rule {r} (1 mm, 48 views, auto tol) | {method.format(r=r)} | {a:.1f} | {b:.1f} |")
    for name in ("pitch_2mm", "pitch_3mm", "views_6", "views_12", "views_24", "views_96", "dil_0", "dil_1", "dil_2", "dil_4", "dil_6"):
        for method in ("sam_pm+k2", "fuse_pm_maj+k2", "hull+k2", "sam_pm+f10", "fuse_pm_maj+f10"):
            if name in A["sweep"]:
                a, b = swe(name, method)
                L.append(f"| {name} | {method} | {a:.1f} | {b:.1f} |")
    L.append("")
    L += ["### Frame-to-frame spread of per-frame methods ((max - min) / median over the 2-3 SAM 3D frames, %), global support", "",
          "| method | " + " | ".join(keys) + " | mean |", "|---|" + "---|" * (len(keys) + 1)]
    for m in ("sam_pm", "sam_pm+k1", "sam_pm+k2", "sam_ext", "sam_ext+k2", "silfit", "silfit+k2", "silfit+L", "silfitA+L"):
        sp = []
        for k in keys:
            v = np.array(A["main"]["global"][k].get(m, {"vols": [np.nan]})["vols"])
            sp.append(100 * (v.max() - v.min()) / np.median(v) if len(v) > 1 else np.nan)
        L.append(f"| {m} | " + " | ".join(f"{x:.0f}" for x in sp) + f" | {np.nanmean(sp):.0f} |")
    L.append("")
    if (OUT / "results_zsens.json").exists():
        Z = json.load(open(OUT / "results_zsens.json"))
        L += ["### Support height moved by -2 / +2 mm (volume change in mL for the item, then in %), median over frames", "",
              "| method | " + " | ".join(keys) + " |", "|---|" + "---|" * len(keys)]
        for m in ("envelope", "ellipsoid_clip", "sam_pm", "sam_pm+k2", "sam_ext", "fuse_pm_maj", "fuse_pm_maj+k2", "hull+k2"):
            cells = []
            for k in keys:
                v = {d: float(np.median(Z[k][d][m])) for d in ("-2", "+0", "+2")}
                cells.append(f"{v['-2'] - v['+0']:+.1f} / {v['+2'] - v['+0']:+.1f} ({100 * (v['-2'] - v['+2']) / 2 / v['+0']:.0f}%/mm)")
            L.append(f"| {m} | " + " | ".join(cells) + " |")
        L.append("")
    L += ["### Meta", "", "```", json.dumps(A["meta"], indent=1), "```", ""]
    (OUT / "tables.md").write_text("\n".join(L))
    fig_bars(A, keys)
    print("\n".join(L))


def depth_main():
    from pipeline.foodscan.loader import Scan
    items = load_items()
    out = {}
    for it in items:
        sc = Scan(ROOT / "data" / "scans" / it.scan, poses="arkit")
        out[it.key] = {}
        for k in ("global", "const"):
            out[it.key][k] = run_depth(it, sc, k)
            print("depth", it.key, k, flush=True)
        it._votes = {}
        json.dump(out, open(OUT / "results_depth.json", "w"), default=float)
    print("done")


def zsens_main():
    """Volume change for the support surface (and so the resting height of every mesh) moved by -2 / +2 mm."""
    items = load_items()
    out = {}
    for it in items:
        out[it.key] = {}
        for dz in (-0.002, 0.0, 0.002):
            it.supports["dz"] = Support(0, it.P[:, :2].mean(0), np.array([dz]))
            r = run_item(it, "dz", full=True, fit=False, rules={"k2": dict(k=2)})
            out[it.key][f"{dz * 1e3:+.0f}"] = {m: v["vols"] for m, v in r.items() if not m.startswith("_")}
            print("zsens", it.key, dz, flush=True)
        it._votes = {}
    json.dump(out, open(OUT / "results_zsens.json", "w"), default=float)
    print("done")


if __name__ == "__main__":
    if sys.argv[1:] == ["test"]:
        r = demo()
        print({k: round(v, 2) for k, v in r.items()}, "ok")
    elif sys.argv[1:] == ["zsens"]:
        zsens_main()
    elif sys.argv[1:] == ["depth"]:
        depth_main()
    elif sys.argv[1:] == ["figs"]:
        figures()
    elif sys.argv[1:] == ["report"]:
        report()
    elif not sys.argv[1:]:
        main()
