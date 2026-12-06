"""s3dfit_ceil: the ceilings and diagnostics of stage 1a of track MAIN/s3dfit (docs/S3D_FIT.md 0.12): pure geometry on arrays (no file is read here; `eval.s3dfit_data` loads the inputs).

    Solid / AllSpace / Empty      a shape as a soft occupancy field occ(x) in [0, 1] on a regular grid in its own frame, placed by x = A x_l + b (A = s R, a similarity, or any affine map)
    Survivors, compositions       V_close, V_tight, V_mesh of a placed shape on the capture's grid (0.12 (b)): the survivors of the carve capture, 27 sub-points per 2 mm voxel (the budget's `sub = 3`)
    IoU, sim_icp, align_oracle    the oracle alignment of a SAM 3D mesh to the true shape: 7 parameters (similarity) and the 8-parameter read-out with a separate vertical scale (0.12 (d))
    chamfer_mm, extent_diag       the symmetric Chamfer distance; the extent step of the midterm on the observed points and on the true shape, per quantity (0.12 (e))

Units: metres in every frame, volumes in mL.  The true shape and the oracle placements use the truth: nothing here is an input of a fit.
"""
from __future__ import annotations

import numpy as np
from scipy import ndimage, optimize
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

from eval import s3deasy_fit as F
from eval.splat_c_fit import survivor_cells
from eval.splat_s3d.s3d_icp import umeyama
from eval.surfbias_truth import sub_offsets

SUB = 3                       # sub-points per voxel edge (the budget's sub = 3: 27 per 2 mm voxel)
REACH_M = 0.004               # the 4 mm rule of S_hid (splat_c_fit.DOBS_M)
CLIP = 0.5                    # X is clipped to [0, 0.5 x survivors] (S_hid, docs/SPLAT_FUSION.md C.3)
CELL_TOL_M = 0.002            # coverage of the true surface by observed points: 2 mm
SHARP = 4.0                   # IoU only: the trilinear field of a binary-ish solid is blurred over a voxel; its 0.5 level set is the unbiased surface, so the field is sharpened about 0.5 (slope SHARP, clipped)


# ------------------------------------------------------------------------------------------------------------------------------ shapes
class Solid:
    """A solid as a soft occupancy field F (values in [0, 1]) on a regular grid in its LOCAL frame and its placement x = A x_l + b.  `c0` = the local coordinates of the CENTRE of array index (0, 0, 0), `pitch` =
    the voxel size (local units, uniform).  order 1: trilinear interpolation of F (0 outside the grid); order 0: the nearest voxel (the lookup of `surfbias_truth.ItemTruth.inside`, for binary solids)."""

    def __init__(self, F_, c0, pitch: float, A=None, b=None, order: int = 1):
        self.F = np.asarray(F_, np.float32)
        self.c0 = np.asarray(c0, float)
        self.pitch = float(pitch)
        self.A = np.eye(3) if A is None else np.asarray(A, float)
        self.b = np.zeros(3) if b is None else np.asarray(b, float)
        self.order = int(order)
        self._Ainv_T = np.linalg.inv(self.A).T
        self._Fp = np.pad(self.F, 1) if self.order == 1 else None          # one zero layer round the field: scipy's mode "constant" does not interpolate between the last sample and the edge

    def placed(self, A2, b2) -> "Solid":
        """The same solid carried by one more map x' = A2 x + b2 (after the current placement)."""
        A2, b2 = np.asarray(A2, float), np.asarray(b2, float)
        return Solid(self.F, self.c0, self.pitch, A2 @ self.A, A2 @ self.b + b2, self.order)

    @property
    def det(self) -> float:
        return abs(float(np.linalg.det(self.A)))

    def volume_ml(self) -> float:
        return float(self.F.sum(dtype=np.float64)) * self.pitch ** 3 * self.det * 1e6

    def occ(self, X) -> np.ndarray:
        """occ(x) at the points X (N, 3) of the frame the solid is placed in."""
        X = np.asarray(X, float).reshape(-1, 3)
        g = ((X - self.b) @ self._Ainv_T - self.c0) / self.pitch
        if self.order == 1:
            return ndimage.map_coordinates(self._Fp, (g + 1.0).T, order=1, mode="constant", cval=0.0)
        if self.order == 0:
            idx = np.floor(g + 0.5).astype(np.int64)
            ok = ((idx >= 0) & (idx < np.array(self.F.shape))).all(1)
            out = np.zeros(len(X))
            out[ok] = self.F[idx[ok, 0], idx[ok, 1], idx[ok, 2]]
            return out
        raise ValueError(f"order {self.order}")

    def mesh_ml(self, n: np.ndarray, d: float) -> float:
        """V_mesh: the volume of the solid above the plane (n, d) (height = x . n + d), with a one-voxel soft clip at the plane: weight clip(h / p + 0.5, 0, 1), p = the voxel size in the placed frame."""
        idx = np.argwhere(self.F > 0)
        w = self.F[idx[:, 0], idx[:, 1], idx[:, 2]].astype(np.float64)
        x = (self.c0 + idx * self.pitch) @ self.A.T + self.b
        h = x @ np.asarray(n, float) + float(d)
        p = self.pitch * self.det ** (1.0 / 3.0)
        return float((w * np.clip(h / p + 0.5, 0.0, 1.0)).sum() * self.pitch ** 3 * self.det * 1e6)


class AllSpace:
    """occ = 1 everywhere (the identity V_close = v_carve + hidden_ml)."""

    def occ(self, X):
        return np.ones(len(np.asarray(X).reshape(-1, 3)))

    def mesh_ml(self, n, d):
        return None


class Empty:
    """occ = 0 everywhere (the identity V_close = v_carve + hidden_ml - (survivors farther than 4 mm from P))."""

    def occ(self, X):
        return np.zeros(len(np.asarray(X).reshape(-1, 3)))

    def mesh_ml(self, n, d):
        return 0.0


# ------------------------------------------------------------------------------------------------------------------------------ the compositions of a placed shape
class Survivors:
    """The survivors of an item's carve capture as points: centres `x` (ns, 3) in the run's frame, their distance `d` to the nearest point of Pall (every lift point of the item in the carve run), the 4 mm mask `far`,
    the 27 sub-point offsets `sub` of a voxel and the voxel volume `cell_ml` (mL)."""

    def __init__(self, cap: dict, Pall: np.ndarray):
        X, S = survivor_cells(cap)
        idx = np.nonzero(S)
        self.x = X[idx].astype(float)
        self.vox = float(cap["vox"])
        self.cell_ml = self.vox ** 3 * 1e6
        self.sub = sub_offsets(self.vox, SUB, np.asarray(cap["u"], float), np.asarray(cap["v"], float), np.asarray(cap["n"], float))
        Pall = np.asarray(Pall, float)
        self.d = cKDTree(Pall).query(self.x)[0] if len(self.x) and len(Pall) else np.full(len(self.x), np.inf)
        self.far = self.d > REACH_M
        self.surv_ml = float(len(self.x) * self.cell_ml)
        self.far_ml = float(self.far.sum() * self.cell_ml)

    def membership(self, shape, chunk: int = 200_000) -> np.ndarray:
        """m_s: the mean of occ over the 27 sub-points of every survivor voxel."""
        m = np.zeros(len(self.x))
        for lo in range(0, len(self.x), chunk):
            xs = self.x[lo:lo + chunk]
            for off in self.sub:
                m[lo:lo + chunk] += shape.occ(xs + off)
        return m / len(self.sub)


def compositions(surv: Survivors, shape, v_carve: float, hidden_ml: float, n: np.ndarray, d_item: float) -> dict:
    """V_close, V_tight and V_mesh of the placed shape (docs/S3D_FIT.md 0.3 and 0.12 (b)), all mL: X_raw = c x sum over survivors farther than 4 mm from Pall of (1 - m_s), X = clip(X_raw, 0, 0.5 surv);
    V_close = v_carve + hidden_ml - X; V_tight = c x sum m_s; V_mesh = the volume above the item plane.  Read-outs: V_close_unclipped (X_raw), V_tight_shell (V_tight + the pipeline's own shell term
    v_carve + hidden_ml - surv)."""
    m = surv.membership(shape)
    x_raw = float(surv.cell_ml * (1.0 - m)[surv.far].sum())
    x = float(np.clip(x_raw, 0.0, CLIP * surv.surv_ml))
    base = float(v_carve) + float(hidden_ml)
    tight = float(surv.cell_ml * m.sum())
    return {"V_close": base - x, "V_close_unclipped": base - x_raw, "V_tight": tight, "V_tight_shell": tight + (base - surv.surv_ml), "V_mesh": shape.mesh_ml(n, d_item),
            "X_ml": x, "X_raw_ml": x_raw, "surv_ml": surv.surv_ml, "far_ml": surv.far_ml, "inside_ml": tight}


# ------------------------------------------------------------------------------------------------------------------------------ the oracle alignment
class IoU:
    """The volumetric IoU of a placed mesh solid (soft field `F` on a grid with centre-of-index-0 `c0` and `pitch`, local volume `vol_local_m3`) and the true solid (points `pts` = voxel centres of the true solid
    in the true frame, `v_true_m3` = its grid volume): I = V_true x mean over the points of S(F(A^-1 (a - b))), S = the field sharpened about its 0.5 level set (slope SHARP); IoU = I / (V_true + V_mesh - I),
    V_mesh = |det A| x vol_local.  Without the sharpening the blur of the trilinear field would lower the IoU of two identical solids by several per cent (the integral of the field is the volume, its overlap
    with a sharp solid is not); the discretisation of the two voxel solids still leaves a noise floor of the order of (surface area x voxel / 3) / volume."""

    def __init__(self, pts: np.ndarray, v_true_m3: float, F_: np.ndarray, c0, pitch: float, vol_local_m3: float):
        self.pts, self.va = np.asarray(pts, float), float(v_true_m3)
        self.F, self.c0, self.pitch, self.vl = np.asarray(F_, np.float32), np.asarray(c0, float), float(pitch), float(vol_local_m3)
        self._Fp = np.pad(self.F, 1)

    def __call__(self, A, b, pts: np.ndarray | None = None) -> float:
        a = self.pts if pts is None else pts
        g = (((a - b) @ np.linalg.inv(A).T) - self.c0) / self.pitch + 1.0
        f = np.clip((ndimage.map_coordinates(self._Fp, g.T, order=1, mode="constant", cval=0.0) - 0.5) * SHARP + 0.5, 0.0, 1.0)
        inter = self.va * float(f.mean())
        vb = abs(float(np.linalg.det(A))) * self.vl
        return float(inter / (self.va + vb - inter)) if self.va + vb - inter > 0 else 0.0


def sim_icp(Qloc: np.ndarray, Ptrue: np.ndarray, A0: np.ndarray, b0: np.ndarray, iters: int = 40, trim: float = 0.85, scale_lim: tuple = (0.5, 2.0)) -> tuple[np.ndarray, np.ndarray]:
    """Scale-aware trimmed ICP between the two FULL surfaces: mesh samples `Qloc` (local frame) against true samples `Ptrue` (true frame); the current placement is x = A x_l + b.  Per iteration the nearest neighbours
    in both directions, each direction trimmed to its `trim` quantile, then the Umeyama similarity (with scale) fitted from the local samples to the true samples on the union of the pairs; the cumulative scale
    is kept inside `scale_lim` x the start's.  Returns (A, b)."""
    A, b = np.asarray(A0, float).copy(), np.asarray(b0, float).copy()
    s0 = abs(np.linalg.det(A)) ** (1.0 / 3.0)
    tp = cKDTree(Ptrue)
    for _ in range(iters):
        Qw = Qloc @ A.T + b
        d1, j1 = tp.query(Qw)
        k1 = d1 <= np.quantile(d1, trim)
        d2, j2 = cKDTree(Qw).query(Ptrue)
        k2 = d2 <= np.quantile(d2, trim)
        src = np.vstack([Qloc[k1], Qloc[j2[k2]]])
        dst = np.vstack([Ptrue[j1[k1]], Ptrue[k2]])
        s, R, t = umeyama(src, dst, with_scale=True)
        sc = float(np.clip(s, scale_lim[0] * s0, scale_lim[1] * s0))
        if sc != s:
            t = dst.mean(0) - sc * R @ src.mean(0)
        A, b = sc * R, t
    return A, b


def _compose(A0, b0, c, z, sig, vert=None):
    """The placement x = c + K s R (A0 x_l + b0 - c) + t of the parameter vector z (rotation vector, translation, log scale [, log vertical stretch k]) in units `sig`."""
    R = Rotation.from_rotvec(np.asarray(z[0:3]) * sig[0]).as_matrix()
    S = float(np.exp(z[6] * sig[2])) * R
    if vert is not None and len(z) > 7:
        k = float(np.exp(z[7] * sig[3]))
        S = (np.eye(3) + (k - 1.0) * np.outer(vert, vert)) @ S
    return S @ A0, c + S @ (np.asarray(b0) - c) + np.asarray(z[3:6]) * sig[1]


SIG = (0.03, 0.002, 0.02, 0.02)       # scales of the polish: rotation 0.03 rad, translation 2 mm, log scale 0.02, log vertical stretch 0.02


def polish(iou: IoU, A0, b0, c_local, pts=None, vert=None, maxfev: int = 600, sig=SIG) -> tuple[np.ndarray, np.ndarray, float, int, np.ndarray]:
    """Maximise the IoU over the similarity (7 parameters) or, with `vert` = the unit vertical of the true frame, over the 8 parameters (a separate vertical scale), about the placed mesh's centroid, by Powell's method
    in scaled units.  Returns (A, b, IoU, evaluations, z) with z the optimised parameter vector (z[7] x sig[3] = log k, the vertical stretch, in the 8-parameter case)."""
    A0, b0 = np.asarray(A0, float), np.asarray(b0, float)
    c = A0 @ np.asarray(c_local, float) + b0
    nz = 8 if vert is not None else 7
    nev = [0]

    def f(z):
        nev[0] += 1
        A, b = _compose(A0, b0, c, z, sig, vert)
        return -iou(A, b, pts)

    res = optimize.minimize(f, np.zeros(nz), method="Powell", options={"xtol": 1e-2, "ftol": 1e-6, "maxfev": maxfev})
    A, b = _compose(A0, b0, c, res.x, sig, vert)
    return A, b, float(-res.fun), nev[0], np.asarray(res.x)


def chamfer_mm(Qa: np.ndarray, Pt: np.ndarray) -> float:
    """Symmetric Chamfer distance in mm: 0.5 x (mean distance of Qa to Pt + mean distance of Pt to Qa)."""
    d1 = cKDTree(Pt).query(Qa)[0]
    d2 = cKDTree(Qa).query(Pt)[0]
    return float(0.5 * (d1.mean() + d2.mean()) * 1e3)


def align_oracle(solid: dict, true: dict, starts: list, vert=(0.0, 1.0, 0.0), n_icp: int = 40, n_top: int = 3, maxfev: int = 600, with8: bool = True) -> dict:
    """The oracle alignment of one SAM 3D mesh to the true shape (docs/S3D_FIT.md 0.12 (d)).
    solid: {"F", "c0", "pitch", "vol_local_m3", "centroid" (local), "Qloc" (mesh surface samples for the ICP, local), "Qchamfer" (local, the Chamfer set)};
    true:  {"pts_search", "pts_final" (voxel centres of the true solid), "v_true_m3" (its grid volume), "surf_icp", "surf_chamfer" (true surface samples)} in the true frame;
    starts: [(name, A, b)] placements local -> true frame.
    Every start is ICP-aligned and scored; the `n_top` best are polished by maximising the IoU on the search set; the best polished IoU wins; the winner is re-scored on the final point set and optionally
    polished with a separate vertical scale (8 parameters).  Returns the placement (A, b), IoU, Chamfer (mm), V_aligned / V_true, the per-start record, and the 8-parameter read-out."""
    ev = IoU(true["pts_search"], true["v_true_m3"], solid["F"], solid["c0"], solid["pitch"], solid["vol_local_m3"])
    rec, icp_res = [], []
    for name, A0, b0 in starts:
        A, b = sim_icp(solid["Qloc"], true["surf_icp"], A0, b0, iters=n_icp)
        icp_res.append((ev(A, b), name, A, b))
        rec.append({"name": name, "iou_icp": icp_res[-1][0]})
    order = sorted(range(len(icp_res)), key=lambda i: -icp_res[i][0])[:n_top]
    best = None
    for i in order:
        _, name, A, b = icp_res[i]
        Ap, bp, ip, nev, _ = polish(ev, A, b, solid["centroid"], maxfev=maxfev)
        rec[i].update(iou_polished=ip, nfev=nev)
        if best is None or ip > best[0]:
            best = (ip, name, Ap, bp)
    ip, name, A, b = best
    evf = IoU(true["pts_final"], true["v_true_m3"], solid["F"], solid["c0"], solid["pitch"], solid["vol_local_m3"])
    out = {"A": A.tolist(), "b": b.tolist(), "start": name, "iou": evf(A, b), "iou_search": ip, "starts": rec,
           "chamfer_mm": chamfer_mm(solid["Qchamfer"] @ A.T + b, true["surf_chamfer"]), "vol_ratio": abs(float(np.linalg.det(A))) * solid["vol_local_m3"] / true["v_true_m3"]}
    if with8:
        A8, b8, i8, nev8, z8 = polish(ev, A, b, solid["centroid"], vert=np.asarray(vert, float), maxfev=maxfev)
        out["8"] = {"A": A8.tolist(), "b": b8.tolist(), "iou": evf(A8, b8), "iou_search": i8, "nfev": nev8, "chamfer_mm": chamfer_mm(solid["Qchamfer"] @ A8.T + b8, true["surf_chamfer"]),
                    "vol_ratio": abs(float(np.linalg.det(A8))) * solid["vol_local_m3"] / true["v_true_m3"], "k": float(np.exp(z8[7] * SIG[3]))}
    return out


# ------------------------------------------------------------------------------------------------------------------------------ the extent step, per quantity
def az_gap_deg(centres: np.ndarray, centre_xy: np.ndarray, u2: np.ndarray, v2: np.ndarray) -> float:
    """The largest gap (degrees) between consecutive azimuths of the camera centres about `centre_xy` (plan coordinates in the basis u2, v2), circular; 360 for one camera."""
    c = np.asarray(centres, float)
    if len(c) < 2:
        return 360.0
    az = np.sort(np.degrees(np.arctan2(c @ v2 - centre_xy[1], c @ u2 - centre_xy[0])))
    return float(np.max(np.diff(np.concatenate([az, [az[0] + 360.0]]))))


def extent_diag(P: np.ndarray, n: np.ndarray, d_item: float, Qtrue: np.ndarray, Pall: np.ndarray | None = None, cam_centres: np.ndarray | None = None) -> dict:
    """The extent step of the midterm (`eval.s3deasy_fit.extent_scale_rel`, the arithmetic of `baseline_row`) on the observed item points P (plane n, d_item) and on the true surface samples Qtrue in the SAME frame,
    per quantity: height above the plane (observed: 99th percentile; true: range along n), long horizontal extent (observed: 2nd to 98th percentile range along P's long axis / 0.96; true: range along the same
    axis), short horizontal extent (the same two rules along the perpendicular horizontal axis; not used by the midterm's step); the ratios observed / true, s_ext = sqrt(height ratio x long ratio), its cube;
    the fraction of the true samples with a point of Pall within 2 mm; the largest azimuth gap of the camera centres about the centre of P."""
    n = np.asarray(n, float)
    e = F.extent_scale_rel(P, n, d_item, Qtrue)
    u2 = np.cross(n, [1, 0, 0] if abs(n[0]) < .9 else [0, 1, 0])
    u2 /= np.linalg.norm(u2)
    v2 = np.cross(n, u2)
    xy = np.stack([P @ u2, P @ v2], 1)
    vt = np.linalg.svd(xy - xy.mean(0), full_matrices=False)[2]
    ax, ay = vt[0], vt[1]
    wp = float(np.ptp(np.percentile(xy @ ay, [2, 98])) / 0.96)
    wm = float(np.ptp(np.stack([Qtrue @ u2, Qtrue @ v2], 1) @ ay))
    out = {"hP": e["hP"], "hM": e["hM"], "LP": e["LP"], "LM": e["LM"], "WP": wp, "WM": wm, "s_ext": e["s_ext"],
           "r_h": e["hP"] / e["hM"] if e["hM"] > 0 else None, "r_L": e["LP"] / e["LM"] if e["LM"] > 0 else None, "r_W": wp / wm if wm > 0 else None, "s_ext_cubed": e["s_ext"] ** 3}
    if Pall is not None and len(Pall):
        out["cover_2mm"] = float((cKDTree(np.asarray(Pall, float)).query(Qtrue)[0] <= CELL_TOL_M).mean())
    if cam_centres is not None and len(cam_centres):
        out["az_gap_deg"] = az_gap_deg(cam_centres, xy.mean(0), u2, v2)
        out["n_cams"] = int(len(cam_centres))
    return out
