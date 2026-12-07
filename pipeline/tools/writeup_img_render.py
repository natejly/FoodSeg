"""Rendering and geometry helpers of the stage-2 process images (P4 reconstruction, P5 labels on 3-D points, P6 / P7 volume sections, P10 real scans).

No data and no data path in this file. Rendering is numpy only: an ORTHOGRAPHIC camera (so a scale bar along the image x axis is exact at every depth) and a z-buffered
splat renderer (points or mesh vertices drawn as small discs, Lambert shading from their normals, supersampled), so that no GPU or OpenGL is needed. Also here: the rigid
registration of a reconstruction onto the true camera path, the section of a triangle mesh by a vertical plane, and the even-odd raster fill of a section.
"""
from __future__ import annotations

import numpy as np


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def tangent_basis(up):
    """Two orthonormal vectors perpendicular to `up` (the same recipe as foodscan.volume.Plane.basis)."""
    up = unit(up)
    a = np.array([1.0, 0.0, 0.0]) if abs(up[0]) < 0.9 else np.array([0.0, 1.0, 0.0])
    e1 = unit(np.cross(up, a))
    return e1, np.cross(up, e1)


class View:
    """Orthographic camera looking at `target`, from `elev` degrees above the horizontal plane (perpendicular to `up`) and azimuth `azim` degrees
    (measured in the tangent basis of `up`, from e1 towards e2); `px_per_m` pixels per metre, image w x h pixels, target at the image centre."""

    def __init__(self, target, up, elev, azim, px_per_m, w, h):
        self.target, self.up, self.elev, self.azim = np.asarray(target, float), unit(up), float(elev), float(azim)
        self.px_per_m, self.w, self.h = float(px_per_m), int(w), int(h)
        e1, e2 = tangent_basis(self.up)
        a, el = np.radians(azim), np.radians(elev)
        self.hdir = np.cos(a) * e1 + np.sin(a) * e2                      # horizontal direction target -> camera
        self.fwd = -(np.cos(el) * self.hdir + np.sin(el) * self.up)       # viewing direction
        self.sup = -np.sin(el) * self.hdir + np.cos(el) * self.up         # image up
        self.right = np.cross(self.fwd, self.sup)

    def scaled(self, k: int) -> "View":
        return View(self.target, self.up, self.elev, self.azim, self.px_per_m * k, self.w * k, self.h * k)

    def project(self, P):
        d = np.asarray(P, float) - self.target
        return d @ self.right * self.px_per_m + self.w / 2, self.h / 2 - d @ self.sup * self.px_per_m, d @ self.fwd


def vertex_normals(V, F):
    """Area-weighted vertex normals of a triangle mesh (numpy only)."""
    V = np.asarray(V, float)
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    vn = np.zeros_like(V)
    for k in range(3):
        for c in range(3):
            vn[:, c] += np.bincount(F[:, k], weights=fn[:, c], minlength=len(V))
    n = np.linalg.norm(vn, axis=1, keepdims=True)
    return vn / np.maximum(n, 1e-12)


def splat(view: View, P, C, N=None, radius_mm: float = 1.2, ambient: float = 0.62, ss: int = 2, bg=(1.0, 1.0, 1.0), light=(-0.35, 0.60, 0.55)):
    """Z-buffered splat render. P (n,3) points, C (n,3) colours in [0,1] (or one colour (3,)), N (n,3) normals or None (no shading). Each point is a disc of
    `radius_mm`; the nearest disc wins per pixel; the image is rendered `ss` times larger and averaged down (anti-aliasing). Returns (img (h,w,3) float in [0,1], depth (h,w) float in metres along the viewing direction, inf where empty)."""
    P = np.asarray(P, float)
    C = np.broadcast_to(np.asarray(C, float), P.shape).copy() if np.ndim(C) == 1 else np.asarray(C, float).copy()
    v = view.scaled(ss)
    if N is not None:
        n = np.asarray(N, float).copy()
        n[(n @ v.fwd) > 0] *= -1                                                    # two-sided: the normal faces the camera
        L = unit(light[0] * v.right + light[1] * v.sup - light[2] * v.fwd)           # light from the upper left of the viewer
        C = np.clip(C * (ambient + (1 - ambient) * np.clip(n @ L, 0, 1))[:, None], 0, 1)
    x, y, z = v.project(P)
    rad = np.maximum(np.broadcast_to(np.asarray(radius_mm, float), (len(P),)) * 1e-3 * v.px_per_m, 0.6)      # disc radius per point, in pixels (radius_mm may be one value or one per point)
    Rmax = int(np.ceil(rad.max())) if len(P) else 1
    xi, yi = np.rint(x).astype(np.int64), np.rint(y).astype(np.int64)
    vis = np.nonzero((xi > -Rmax) & (xi < v.w + Rmax) & (yi > -Rmax) & (yi < v.h + Rmax))[0]
    pix_l, src_l = [], []
    for rv in np.unique(np.round(rad[vis], 2)):
        base = vis[np.round(rad[vis], 2) == rv]
        R = int(np.ceil(rv))
        for dy in range(-R, R + 1):
            for dx in range(-R, R + 1):
                if dx * dx + dy * dy > rv * rv + 1e-9:
                    continue
                X, Y = xi[base] + dx, yi[base] + dy
                m = (X >= 0) & (X < v.w) & (Y >= 0) & (Y < v.h)
                pix_l.append(Y[m] * v.w + X[m])
                src_l.append(base[m])
    base = vis
    img = np.empty((v.h * v.w, 3))
    img[:] = np.asarray(bg, float)
    depth = np.full(v.h * v.w, np.inf)
    if pix_l and len(base):
        pix, src = np.concatenate(pix_l), np.concatenate(src_l)
        zq = ((z[src] - z[base].min()) / (np.ptp(z[base]) + 1e-12) * 65535).astype(np.int64)
        order = np.argsort(pix * 65536 + zq, kind="stable")
        ps = pix[order]
        sel = order[np.r_[True, ps[1:] != ps[:-1]]]                                  # nearest entry of each pixel
        img[pix[sel]] = C[src[sel]]
        depth[pix[sel]] = z[src[sel]]
    img = img.reshape(v.h, v.w, 3)
    depth = depth.reshape(v.h, v.w)
    if ss > 1:
        img = img.reshape(view.h, ss, view.w, ss, 3).mean((1, 3))
        depth = depth.reshape(view.h, ss, view.w, ss).min((1, 3))
    return img, depth


def scale_bar(ax, view: View, length_m: float, label: str, x0: float = 0.04, y0: float = 0.055, color="#222222", size=6.5, halo=True):
    """A scale bar along the image x axis (exact in an orthographic view), at fractions (x0, y0) of the image; text above it."""
    import matplotlib.patheffects as pe
    xs, ys = x0 * view.w, (1 - y0) * view.h
    eff = [pe.withStroke(linewidth=2.2, foreground="white")] if halo else None
    ax.plot([xs, xs + length_m * view.px_per_m], [ys, ys], color=color, lw=1.6, solid_capstyle="butt", path_effects=eff)
    ax.text(xs + length_m * view.px_per_m / 2, ys - 0.012 * view.h, label, ha="center", va="bottom", fontsize=size, color=color, path_effects=eff)


# ------------------------------------------------------------------------------------------------------- registration
def rigid_fit(A, B):
    """(R, t) minimising sum |R a + t - b|^2 over the rows of A and B (Kabsch, no scale)."""
    ca, cb = A.mean(0), B.mean(0)
    U, _, Vt = np.linalg.svd((A - ca).T @ (B - cb))
    D = np.diag([1.0, 1.0, np.sign(np.linalg.det(Vt.T @ U.T))])
    R = Vt.T @ D @ U.T
    return R, cb - R @ ca


def register_cameras(T_a, T_b, axis_len: float = 0.3):
    """Rigid motion (R, t) that takes the camera path T_a (N,4,4 ARKit camera-to-world, the reconstruction's frame) onto T_b (the true path); it uses the camera
    centres and the points `axis_len` along each optical axis (ARKit cameras look along -z), so the rotation is fixed by the orientations as well.
    Returns R, t and the residuals (centre error per frame in mm, rotation error per frame in degrees) after the fit. Uses no scene geometry and no mask."""
    T_a, T_b = np.asarray(T_a, float), np.asarray(T_b, float)
    fa, fb = -T_a[:, :3, 2], -T_b[:, :3, 2]
    A = np.concatenate([T_a[:, :3, 3], T_a[:, :3, 3] + axis_len * fa])
    B = np.concatenate([T_b[:, :3, 3], T_b[:, :3, 3] + axis_len * fb])
    R, t = rigid_fit(A, B)
    ce = np.linalg.norm(T_a[:, :3, 3] @ R.T + t - T_b[:, :3, 3], axis=1) * 1e3
    Rr = np.einsum("ij,njk->nik", R, T_a[:, :3, :3])
    cosang = np.clip((np.einsum("nij,nij->n", Rr, T_b[:, :3, :3]) - 1) / 2, -1, 1)
    return R, t, ce, np.degrees(np.arccos(cosang))


# ----------------------------------------------------------------------------------------------------------- sections
def mesh_plane_segments(V, F, p0, m):
    """Segments (S,2,3) where the plane through p0 with normal m cuts the triangles (V (n,3), F (T,3))."""
    d = (np.asarray(V, float) - p0) @ unit(m)
    d[d == 0] = 1e-12
    dt = d[F]
    pos = dt > 0
    npos = pos.sum(1)
    mixed = (npos == 1) | (npos == 2)
    Fm, dm, pm, nm = F[mixed], dt[mixed], pos[mixed], npos[mixed]
    lone = np.argmax(np.where((nm == 1)[:, None], pm, ~pm), axis=1)
    ar = np.arange(len(Fm))
    iv = [Fm[ar, lone], Fm[ar, (lone + 1) % 3], Fm[ar, (lone + 2) % 3]]
    dl, d1, d2 = dm[ar, lone], dm[ar, (lone + 1) % 3], dm[ar, (lone + 2) % 3]
    V = np.asarray(V, float)
    pa = V[iv[0]] + (V[iv[1]] - V[iv[0]]) * (dl / (dl - d1))[:, None]
    pb = V[iv[0]] + (V[iv[2]] - V[iv[0]]) * (dl / (dl - d2))[:, None]
    return np.stack([pa, pb], 1)


def fill_even_odd(segs_sh, s_grid, h_grid):
    """Even-odd fill of the closed outline given as segments (S,2,2) of (s, h) onto the raster mask[i_s, i_h]: along each column the crossings are sorted and the
    spans between the 1st and 2nd, 3rd and 4th, ... crossing are inside (an odd last crossing, e.g. a hole in the mesh, is ignored)."""
    mask = np.zeros((len(s_grid), len(h_grid)), bool)
    s0, s1, h0, h1 = segs_sh[:, 0, 0], segs_sh[:, 1, 0], segs_sh[:, 0, 1], segs_sh[:, 1, 1]
    lo, hi = np.minimum(s0, s1), np.maximum(s0, s1)
    for j, s in enumerate(s_grid):
        m = (lo <= s) & (s < hi)
        if not m.any():
            continue
        hc = np.sort(h0[m] + (s - s0[m]) / (s1[m] - s0[m]) * (h1[m] - h0[m]))
        for a, b in zip(hc[0::2], hc[1::2]):
            mask[j, np.searchsorted(h_grid, a):np.searchsorted(h_grid, b, side="right")] = True
    return mask


def fill_between_bins(s, h, s_grid, h_grid, bin_mm: float = 0.5, min_pts: int = 1):
    """Raster mask of the vertical extent (lowest to highest sample) of the points (s, h) in bins of `bin_mm` along s: the section of a surface known by samples."""
    mask = np.zeros((len(s_grid), len(h_grid)), bool)
    b = np.floor((s - s_grid[0]) / (bin_mm * 1e-3)).astype(int)
    for k in np.unique(b):
        sel = b == k
        if sel.sum() < min_pts:
            continue
        lo, hi = h[sel].min(), h[sel].max()
        cols = (s_grid >= s_grid[0] + k * bin_mm * 1e-3) & (s_grid < s_grid[0] + (k + 1) * bin_mm * 1e-3)
        mask[cols, np.searchsorted(h_grid, lo):np.searchsorted(h_grid, hi, side="right")] = True
    return mask
