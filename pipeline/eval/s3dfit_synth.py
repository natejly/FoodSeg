"""s3dfit_synth: the synthetic bench of the fit library eval.s3dfit_fit (docs/S3D_FIT_METHODS.md section 3; track MAIN/s3dfit, stage 1b).  Synthetic data only.

A scene = a shape of exactly known volume resting on the plane y = 0 (world up = +y), seen by cameras on a ring (rendered by ray casting), with depth noise, points removed near the outline, and the
voxel carve of the pipeline in spirit.  What a fit gets (`eval.s3dfit_fit.Scan`) is built from the frames only; the truth (volume, true placement) lives in `Scene` and enters nowhere but the evaluation.

    python -m eval.s3dfit_synth sweep --out results/s3dfit/synth [--workers N] [--dev] [--only family,family]
    python -m eval.s3dfit_synth summary --out results/s3dfit/synth
    python -m eval.s3dfit_synth sweep --block A --workers 22 --out DIR      # only the 70 scenes of block A (3.6); finished parts are skipped
    python -m eval.s3dfit_synth assemble --block A --out DIR                # rows_A.csv from the 70 parts of block A (every scene of the block must have its part)
    python -m eval.s3dfit_synth claim --block A --order lpt --out DIR       # ONE worker that claims scenes by lock files (start as many as there are cores; they can be started and stopped at any time)

Render resolution is 480 x 360 (f = 400 px), the half-resolution lattice of the 960 x 720 image of the pipeline (f = 800 px): one rendered pixel = 2 px of 960; the outline band is stated in 960-px units
(0, 2, 4 px = 0, 1, 2 rendered pixels).  Depth noise sigma(z) = sigma_0 z / 0.45 m (sigma_0 = the noise at 0.45 m), independent per pixel.  The carve: pitch 2 mm, margin max(1 mm, sigma), 2 votes, a voxel is
voted out by a frame when it lies in front of the observed depth by more than the margin or projects outside the mask dilated by 2 px (960 units) in front of the plane (foodscan.volume.carve_survivors).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from scipy import ndimage as ndi
from scipy.optimize import brentq
from scipy.spatial.transform import Rotation as Rot

W, H = 480, 360
F_PX = 400.0
CX, CY = 240.0, 180.0
K_R = np.array([[F_PX, 0.0, CX], [0.0, F_PX, CY], [0.0, 0.0, 1.0]])
PI = np.pi

# ----------------------------------------------------------------------------------------------------------------------------------------------------- the design (frozen in docs/S3D_FIT_METHODS.md 3.1 before the full sweep)
FAMILIES = ("sphere", "ellipsoid", "disc", "box", "banana", "torus", "dome")
N_SEEDS = 20
VOL_RANGE_ML = (15.0, 400.0)
CELLS = [(cam, gap, noise, band) for (cam, gap) in (("A", 0), ("A", 80), ("A", 150), ("B", 0)) for noise in (1.0, 3.0) for band in (0, 2, 4)]
FOCUS_CELLS = [("A", g, 1.0, 0) for g in (0, 80, 150)] + [("A", g, 1.0, 2) for g in (0, 80, 150)] + [("A", g, 3.0, 4) for g in (0, 80, 150)] + [("B", 0, 1.0, 2), ("B", 0, 3.0, 4)]   # cells of the costly fits (E0i, R3, R3f)
OTHER_INPUT_CELLS = [("A", 80, 1.0, 2), ("A", 80, 3.0, 4)]            # cells of the wrong-proportion and wrong-shape inputs and of the extent-step start
TILT_CELLS = [("A", 80, 1.0, 2), ("A", 80, 3.0, 4), ("A", 150, 1.0, 2), ("B", 0, 1.0, 2)]     # cells of the start-tilt levels t0 / t15 / r30 and of the pose-error levels
POSE_LEVELS = (1.0, 3.0)                                                                     # per-frame camera pose error, outline shift in px of 960 (rms): about 0.5 mm and 1.5 mm at the item
FITS_POSE = ("orc", "E0o", "R1", "R1s", "R3f", "R2", "R2s")
INPUTS = ("true", "ax0.85", "ax1.15", "h0.85", "h1.15", "wrong")
WRONG_OF = {"sphere": "ellipsoid2", "ellipsoid": "box_long", "disc": "sphere", "box": "ellipsoid_box", "banana": "ellipsoid", "torus": "disc_t", "dome": "sphere"}
START_SCALE = (0.7, 1.35)
START_YAW_DEG = 30.0
START_SHIFT_M = 0.02
START_KINDS = {"t5": 5.0, "t0": 0.0, "t15": 15.0, "r30": None}     # start-tilt error in degrees (random horizontal axis; yaw error uniform in +-30 degrees); r30 = rotation up to 30 degrees about a random axis
MAIN_START = "t5"
GUARD_WIDE = (0.5, 2.0)
GUARD_TIGHT = (0.9, 1.3)


# ----------------------------------------------------------------------------------------------------------------------------------------------------- shapes with exactly known volume
def _norm(x):
    return np.sqrt((x * x).sum(-1))


class SynthShape:
    """A shape of exactly known volume in its natural frame (y up, the lowest point at y = 0 in the resting pose).  `volume_ml` is the analytic volume; `sdf` is zero on the surface, negative inside
    (a distance bound for sphere tracing); `intersect` gives the first ray hit (analytic for ellipsoids and the dome, sphere tracing otherwise)."""

    def __init__(self, family: str, volume_ml: float, rest: int = 0, ratio=None):
        self.family, self.rest = family, int(rest)
        self.volume_ml = float(volume_ml)
        V = volume_ml * 1e-6
        self.kind = "march"
        if family in ("sphere", "ellipsoid", "ellipsoid2", "ellipsoid_box"):
            if family == "sphere":
                ax = np.full(3, (3 * V / (4 * PI)) ** (1 / 3))
            elif family == "ellipsoid":
                b = (3 * V / (4 * PI * 3.5)) ** (1 / 3)
                ax = np.array([3.5 * b, b, b])
            elif family == "ellipsoid2":
                b = (3 * V / (4 * PI * 2.0)) ** (1 / 3)
                ax = np.array([2.0 * b, b, b])
            else:                                                                              # an ellipsoid with the proportions of the box of the same volume and rest pose
                d = np.array(box_dims_ratio(rest), float) / 2
                ax = d * (3 * V / (4 * PI * d.prod())) ** (1 / 3)
            self.ax, self.c0 = ax, np.array([0.0, ax[1], 0.0])
            self.kind = "ell"
            self.lo, self.hi = self.c0 - ax, self.c0 + ax
            self.exact_volume = 4 / 3 * PI * ax.prod()
        elif family in ("disc", "disc_t"):
            Hh = (0.010 if volume_ml < 40 else 0.015 if volume_ml < 150 else 0.020) if family == "disc" else None
            if family == "disc_t":                                                             # a disc of the height of the torus of the same volume
                r = (V / (2 * PI ** 2 * 2.3)) ** (1 / 3)
                Hh = 2 * r
            rho = 0.4 * Hh

            def vol(R, Hh=Hh, rho=rho):
                a, Hc = R - rho, Hh - 2 * rho
                return PI * a * a * Hc + rho * (2 * PI * a * a + 2 * PI * a * Hc) + rho * rho * (PI * PI * a + PI * Hc) + 4 / 3 * PI * rho ** 3
            R = brentq(lambda R: vol(R) - V, rho + 1e-6, 1.0)
            self.p = dict(R=R, H=Hh, rho=rho)
            self.c0 = np.array([0.0, Hh / 2, 0.0])
            self.lo, self.hi = np.array([-R, 0.0, -R]), np.array([R, Hh, R])
            self.exact_volume = vol(R)
        elif family in ("box", "box_long"):
            ratio = np.array(box_dims_ratio(rest) if family == "box" else (3.5, 1.0, 1.0), float)
            rho_f = 0.12 * ratio.min()

            def vol(k):
                dims = k * ratio
                rho = k * rho_f
                cl, cw, ch = dims - 2 * rho
                return cl * cw * ch + rho * 2 * (cl * cw + cl * ch + cw * ch) + rho * rho * PI * (cl + cw + ch) + 4 / 3 * PI * rho ** 3
            k = brentq(lambda k: vol(k) - V, 1e-4, 2.0)
            self.p = dict(dims=k * ratio, rho=k * rho_f)
            self.c0 = np.array([0.0, k * ratio[1] / 2, 0.0])
            self.lo, self.hi = self.c0 - k * ratio / 2, self.c0 + k * ratio / 2
            self.exact_volume = vol(k)
        elif family == "banana":
            theta = np.radians(110.0)

            def vol(rt):
                Rc = 6 * rt / theta
                return PI * rt * rt * (Rc * theta) + 4 / 3 * PI * rt ** 3
            rt = brentq(lambda r: vol(r) - V, 1e-4, 0.5)
            Rc = 6 * rt / theta
            self.p = dict(rt=rt, Rc=Rc, theta=theta)
            self.c0 = np.array([Rc * 0.9, rt, 0.0])
            self.lo = np.array([Rc * np.cos(theta / 2) - rt, 0.0, -Rc * np.sin(theta / 2) - rt])
            self.hi = np.array([Rc + rt, 2 * rt, Rc * np.sin(theta / 2) + rt])
            self.exact_volume = vol(rt)
        elif family == "torus":
            r = (V / (2 * PI ** 2 * 2.3)) ** (1 / 3)
            self.p = dict(R=2.3 * r, r=r)
            self.c0 = np.array([0.0, r, 0.0])
            self.lo, self.hi = np.array([-3.3 * r, 0.0, -3.3 * r]), np.array([3.3 * r, 2 * r, 3.3 * r])
            self.exact_volume = 2 * PI ** 2 * 2.3 * r ** 3
        elif family == "dome":
            Rs = (V / (0.288 * PI)) ** (1 / 3)
            h = 0.6 * Rs
            a = np.sqrt(h * (2 * Rs - h))
            self.p = dict(Rs=Rs, h=h, a=a)
            self.c0 = np.array([0.0, h - Rs, 0.0])
            self.kind = "dome"
            self.lo, self.hi = np.array([-a, 0.0, -a]), np.array([a, h, a])
            self.exact_volume = PI * h * h * (3 * Rs - h) / 3
        else:
            raise ValueError(family)
        if abs(self.exact_volume / V - 1) > 1e-9:
            raise AssertionError(f"{family}: analytic volume {self.exact_volume} != {V}")
        self.bound_c = (self.lo + self.hi) / 2
        self.bound_r = float(_norm(self.hi - self.lo) / 2) + 0.004

    # signed distance (bound) ------------------------------------------------------------------------------------------------------------------------
    def sdf(self, X: np.ndarray) -> np.ndarray:
        f = self.family
        if f in ("sphere", "ellipsoid", "ellipsoid2", "ellipsoid_box"):
            q = (X - self.c0) / self.ax
            return (_norm(q) - 1.0) * self.ax.min()
        if f in ("disc", "disc_t"):
            R, Hh, rho = self.p["R"], self.p["H"], self.p["rho"]
            q = X - self.c0
            d1 = np.hypot(q[:, 0], q[:, 2]) - (R - rho)
            d2 = np.abs(q[:, 1]) - (Hh / 2 - rho)
            return np.minimum(np.maximum(d1, d2), 0.0) + np.hypot(np.maximum(d1, 0.0), np.maximum(d2, 0.0)) - rho
        if f in ("box", "box_long"):
            q = np.abs(X - self.c0) - (self.p["dims"] / 2 - self.p["rho"])
            return _norm(np.maximum(q, 0.0)) + np.minimum(q.max(1), 0.0) - self.p["rho"]
        if f == "banana":
            rt, Rc, th = self.p["rt"], self.p["Rc"], self.p["theta"]
            rho_xz = np.hypot(X[:, 0], X[:, 2])
            phi = np.arctan2(X[:, 2], X[:, 0])
            dc = np.hypot(rho_xz - Rc, X[:, 1] - rt)
            e1 = np.array([Rc * np.cos(th / 2), rt, Rc * np.sin(th / 2)])
            e2 = np.array([Rc * np.cos(th / 2), rt, -Rc * np.sin(th / 2)])
            de = np.minimum(_norm(X - e1), _norm(X - e2))
            return np.where(np.abs(phi) <= th / 2, dc, de) - rt
        if f == "torus":
            R, r = self.p["R"], self.p["r"]
            q = X - self.c0
            return np.hypot(np.hypot(q[:, 0], q[:, 2]) - R, q[:, 1]) - r
        if f == "dome":
            return np.maximum(_norm(X - self.c0) - self.p["Rs"], -X[:, 1])
        raise ValueError(f)

    # rays ------------------------------------------------------------------------------------------------------------------------------------------
    def intersect(self, o: np.ndarray, D: np.ndarray) -> np.ndarray:
        """First hit parameter along unit rays o + t D (natural frame); inf for a miss."""
        if self.kind == "ell":
            oo = (o - self.c0) / self.ax
            DD = D / self.ax
            a = (DD * DD).sum(1)
            b = DD @ oo
            c = oo @ oo - 1.0
            disc = b * b - a * c
            ok = disc >= 0
            t = (-b - np.sqrt(np.where(ok, disc, 0.0))) / a
            return np.where(ok & (t > 0), t, np.inf)
        if self.kind == "dome":
            oc = o - self.c0
            b = D @ oc
            c = oc @ oc - self.p["Rs"] ** 2
            disc = b * b - c
            ok = disc >= 0
            t1 = -b - np.sqrt(np.where(ok, disc, 0.0))
            y1 = o[1] + t1 * D[:, 1]
            return np.where(ok & (t1 > 0) & (y1 >= 0), t1, np.inf)
        oc = o - self.bound_c
        b = D @ oc
        c = oc @ oc - self.bound_r ** 2
        disc = b * b - c
        ok = disc >= 0
        sq = np.sqrt(np.where(ok, disc, 0.0))
        t0 = np.where(ok, np.maximum(-b - sq, 0.0), np.inf)
        t1 = np.where(ok, -b + sq, -np.inf)
        return _sphere_trace(self.sdf, o, D, t0, t1)

    # mesh ------------------------------------------------------------------------------------------------------------------------------------------
    def mesh(self, pitch_div: float = 150.0) -> tuple[np.ndarray, np.ndarray]:
        """Watertight outward-oriented triangle mesh of the zero level set (marching cubes on the SDF), natural frame, metres."""
        from skimage.measure import marching_cubes
        ext = self.hi - self.lo
        p = min(ext.max() / pitch_div, ext.min() / 14.0)
        lo = self.lo - 3 * p
        n = np.ceil((ext + 6 * p) / p).astype(int) + 1
        g = [lo[k] + p * np.arange(n[k]) for k in range(3)]
        X = np.stack(np.meshgrid(*g, indexing="ij"), -1).reshape(-1, 3)
        vol = self.sdf(X).reshape(n)
        V, F, _, _ = marching_cubes(vol, level=0.0, spacing=(p, p, p))
        V = V + lo
        d = np.einsum("ij,ij->i", V[F[:, 0]], np.cross(V[F[:, 1]], V[F[:, 2]])).sum() / 6.0
        if d < 0:
            F = F[:, ::-1]
        return V, np.ascontiguousarray(F)


def box_dims_ratio(rest: int) -> tuple[float, float, float]:
    """Rest-frame (x, y = height, z) proportions of the rounded box for the three resting faces (rest 0: the largest face down)."""
    return [(1.0, 0.45, 0.7), (1.0, 0.7, 0.45), (0.7, 1.0, 0.45)][int(rest) % 3]


def _sphere_trace(sdf, o, D, t0, t1, eps: float = 2e-5, max_iter: int = 100, safety: float = 0.95) -> np.ndarray:
    t = t0.copy()
    hit = np.zeros(len(D), bool)
    act = np.nonzero(np.isfinite(t0))[0]
    for _ in range(max_iter):
        if len(act) == 0:
            break
        dd = sdf(o + t[act, None] * D[act])
        h = dd < eps
        hit[act[h]] = True
        act = act[~h]
        t[act] += safety * dd[~h]
        act = act[t[act] < t1[act]]
    return np.where(hit, t, np.inf)


# ----------------------------------------------------------------------------------------------------------------------------------------------------- cameras and rendering
def lookat_cv(pos, target) -> np.ndarray:
    """OpenCV camera-to-world (x right, y down, z forward) of a camera at `pos` looking at `target`, world up = +y (as tests/s3deasy_synth.lookat_cv)."""
    pos, target = np.asarray(pos, float), np.asarray(target, float)
    fwd = (target - pos) / np.linalg.norm(target - pos)
    right = np.cross(fwd, [0.0, 1.0, 0.0])
    right /= np.linalg.norm(right)
    down = np.cross(fwd, right)
    T = np.eye(4)
    T[:3, 0], T[:3, 1], T[:3, 2], T[:3, 3] = right, down, fwd, pos
    return T


def make_cameras(cam: str, gap_deg: float, centre, rng: np.random.RandomState, dist: float = 0.45) -> list[np.ndarray]:
    """Camera-to-world poses.  A: the standard capture, 24 frames on a ring with ONE azimuth gap of `gap_deg` (0 = a full ring), elevations 50 to 70 degrees (a smooth wobble), distance 0.45 +- 0.04 m.
    B: a full ring of 36 frames, elevations 50 to 80 degrees (the complete-coverage capture).  The azimuth of the gap, the phases of the wobbles and the aim (1 cm) are drawn from `rng`."""
    n = 24 if cam == "A" else 36
    az0 = rng.uniform(0, 2 * PI)
    ph1, ph2 = rng.uniform(0, 2 * PI, 2)
    if cam == "A" and gap_deg > 0:
        az = az0 + np.radians(360.0 - gap_deg) * np.arange(n) / (n - 1)
    else:
        az = az0 + 2 * PI * np.arange(n) / n
    k = np.arange(n)
    el = np.radians((60.0 + 10.0 * np.sin(2 * PI * 1.5 * k / n + ph1)) if cam == "A" else (65.0 + 15.0 * np.sin(2 * PI * 1.5 * k / n + ph1)))
    dd = dist + 0.04 * np.sin(2 * PI * k / n + ph2)
    out = []
    for i in range(n):
        tgt = np.asarray(centre, float) + rng.normal(0.0, 0.01, 3)
        tgt[1] = max(tgt[1], 0.0)
        pos = np.asarray(centre, float) + dd[i] * np.array([np.cos(el[i]) * np.cos(az[i]), np.sin(el[i]), np.cos(el[i]) * np.sin(az[i])])
        out.append(lookat_cv(pos, tgt))
    return out


@dataclass
class FrameRender:
    T: np.ndarray                      # camera-to-world (OpenCV)
    crop: tuple                        # (u0, u1, v0, v1) rendered pixel rectangle
    hit: np.ndarray                    # bool (v1 - v0, u1 - u0), the silhouette inside the crop
    z: np.ndarray                      # float32 clean z-depth of the shape inside the crop (nan where no hit)


def render(shape_world, cams: list[np.ndarray]) -> list[FrameRender]:
    """Ray cast the shape of `shape_world` = (SynthShape, R_nw, t_nw) from every camera; only the crop around the shape's bounding sphere is rendered (everything else is background)."""
    shape, R_nw, t_nw = shape_world
    cb = R_nw @ shape.bound_c + t_nw
    out = []
    for T in cams:
        pos, Rcw = T[:3, 3], T[:3, :3]
        cc = (cb - pos) @ Rcw
        rp = F_PX * shape.bound_r / max(cc[2], 1e-3) * 1.15 + 8
        u0, u1 = int(max(np.floor(CX + F_PX * cc[0] / cc[2] - rp), 0)), int(min(np.ceil(CX + F_PX * cc[0] / cc[2] + rp), W))
        v0, v1 = int(max(np.floor(CY + F_PX * cc[1] / cc[2] - rp), 0)), int(min(np.ceil(CY + F_PX * cc[1] / cc[2] + rp), H))
        uu, vv = np.meshgrid(np.arange(u0, u1), np.arange(v0, v1))
        dc = np.stack([(uu - CX) / F_PX, (vv - CY) / F_PX, np.ones(uu.shape)], -1).reshape(-1, 3)
        nrm = _norm(dc)
        Dw = (dc / nrm[:, None]) @ Rcw.T
        t = shape.intersect(R_nw.T @ (pos - t_nw), Dw @ R_nw)
        hit = np.isfinite(t)
        z = np.where(hit, t / nrm, np.nan).astype(np.float32)
        out.append(FrameRender(T, (u0, u1, v0, v1), hit.reshape(uu.shape), z.reshape(uu.shape)))
    return out


def _plane_depth(T: np.ndarray) -> np.ndarray:
    """Clean z-depth of the plane y = 0 at every rendered pixel (inf where the ray does not go down)."""
    uu, vv = np.meshgrid(np.arange(W), np.arange(H))
    dc = np.stack([(uu - CX) / F_PX, (vv - CY) / F_PX, np.ones(uu.shape)], -1)
    slope = dc @ T[:3, :3].T[:, 1]                                    # world y of the ray direction per unit z
    return np.where(slope < -1e-6, -T[1, 3] / np.where(slope < -1e-6, slope, -1.0), np.inf)


@dataclass
class Observation:
    P: np.ndarray                      # observed item points (world), above the plane by more than 2 mm, within 15 cm of their median
    C: np.ndarray                      # carve survivors (bool grid)
    C_affine: np.ndarray
    sigma_m: float                     # depth noise at 0.45 m
    n_points_raw: int = 0
    outline_px: np.ndarray = None      # per point of P: distance of its pixel to the mask outline, in px of 960
    F: np.ndarray = None               # hull x height-map occupancy (the midterm's rule) on the grid of C
    poses: list = None                 # the camera poses the pipeline was given (true poses plus the per-frame pose error)


def pose_error(T: np.ndarray, pose_px: float, rng: np.random.RandomState) -> np.ndarray:
    """The pose the pipeline is given for a camera whose true pose is T: a small random rotation (per-axis sigma pose_px / 1600 rad) and translation (per-axis sigma 0.28 mm x pose_px) in the camera frame.
    At 960 px width (f = 800 px) and 0.45 m these shift the outline of the item by about `pose_px` px (rms, radial), i.e. 0.56 mm per px."""
    from scipy.spatial.transform import Rotation as Rot_
    Te = np.eye(4)
    Te[:3, :3] = T[:3, :3] @ Rot_.from_rotvec(rng.normal(0.0, pose_px / 1600.0, 3)).as_matrix()
    Te[:3, 3] = T[:3, 3] + T[:3, :3] @ rng.normal(0.0, pose_px * 0.28e-3, 3)
    return Te


def observe(frames: list[FrameRender], domain_lo, domain_hi, noise_mm: float, band_px: int, seed: int, vox: float = 0.002, min_votes: int = 2, pose_px: float = 0.0) -> Observation:
    """Depth noise, the outline band, the fused points P, the carve survivors C and the hull x height-map occupancy F of a set of frames.  The images are rendered with the true poses; with pose_px > 0 the
    pipeline interprets them with poses that carry a per-frame error (`pose_error`): P, C, F and the silhouette rays inherit it."""
    rng = np.random.RandomState(seed)
    rng_pose = np.random.RandomState(seed + 99991)
    sigma0 = noise_mm * 1e-3
    margin = max(0.001, sigma0)
    band_r = band_px / 2.0                                              # rendered pixels
    lo = np.asarray(domain_lo, float)
    hi = np.asarray(domain_hi, float)
    n = np.ceil((hi - lo) / vox).astype(int)
    while n.prod() > 4_000_000:
        vox *= 1.25
        n = np.ceil((hi - lo) / vox).astype(int)
    org = lo + 0.5 * vox
    ii = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing="ij"), -1).reshape(-1, 3)
    X = ii * vox + org
    votes = np.zeros(len(X), np.int8)
    alive = np.ones(len(X), bool)
    n_seen = np.zeros(len(X), np.int16)
    n_viol = np.zeros(len(X), np.int16)
    pts, ols, poses = [], [], []
    for fr in frames:
        T = pose_error(fr.T, pose_px, rng_pose) if pose_px > 0 else fr.T
        poses.append(T)
        pos, Rcw = T[:3, 3], T[:3, :3]
        u0, u1, v0, v1 = fr.crop
        hit_full = np.zeros((H, W), bool)
        hit_full[v0:v1, u0:u1] = fr.hit
        z_full = np.full((H, W), np.nan, np.float32)
        z_full[v0:v1, u0:u1] = fr.z
        zn = z_full + (sigma0 * z_full / 0.45 * rng.standard_normal(z_full.shape)).astype(np.float32)
        edt_in = ndi.distance_transform_edt(hit_full)
        valid = hit_full & (edt_in > band_r)
        vv, uu = np.nonzero(valid)
        z = zn[vv, uu].astype(float)
        pts.append(np.stack([(uu - CX) / F_PX * z, (vv - CY) / F_PX * z, z], 1) @ Rcw.T + pos)
        ols.append(2.0 * edt_in[vv, uu])
        plane = _plane_depth(fr.T)                                       # an image property: the true camera sees the plane at this depth
        d_obs = np.where(hit_full, np.where(valid, zn, np.nan), plane)
        out2 = ndi.distance_transform_edt(~hit_full) > 1.0                # outside the mask dilated by 2 px of 960 (1 rendered px)
        c = (X - pos) @ Rcw
        zc = c[:, 2]
        zs = np.where(zc > 1e-6, zc, 1.0)
        u = np.floor(F_PX * c[:, 0] / zs + CX + 0.5).astype(int)
        v = np.floor(F_PX * c[:, 1] / zs + CY + 0.5).astype(int)
        ins = (zc > 1e-6) & (u >= 0) & (u < W) & (v >= 0) & (v < H)
        uc, vc = np.clip(u, 0, W - 1), np.clip(v, 0, H - 1)
        n_seen += ins
        n_viol += ins & out2[vc, uc]
        ids = np.nonzero(alive)[0]
        vote = ins[ids] & ((zc[ids] < d_obs[vc[ids], uc[ids]] - margin) | (out2[vc[ids], uc[ids]] & (zc[ids] <= plane[vc[ids], uc[ids]] + margin)))
        votes[ids[vote]] += 1
        alive[ids[votes[ids] >= min_votes]] = False
    P = np.concatenate(pts)
    ol = np.concatenate(ols)
    n_raw = len(P)
    keep = P[:, 1] > 0.002
    P, ol = P[keep], ol[keep]
    if len(P) >= 50:
        keep = _norm(P - np.median(P, 0)) < 0.15
        P, ol = P[keep], ol[keep]
    from eval.s3dfit_fit import grid_affine
    shp = tuple(n)
    # hull x height map (docs/S3D_EASY.md 0.9.7): a voxel is carved when its projection is more than 2 px outside the mask in at least 2 views and in more than 10 % of the views that see it; largest
    # component; intersected with the extrusion of the LiDAR height map (fill radius 1 cm, up to the local top + half a voxel, unconstrained where there is no top within 1 cm)
    hull = (~((n_viol >= 2) & (n_viol > 0.10 * n_seen))).reshape(shp)
    lab, nl = ndi.label(hull)
    if nl > 1:
        hull = lab == (1 + np.bincount(lab.ravel())[1:].argmax())
    iP = np.floor((P - org) / vox + 0.5).astype(int)
    ok = ((iP >= 0) & (iP < np.array(shp))).all(1)
    top = np.full((shp[0], shp[2]), -np.inf)
    np.maximum.at(top, (iP[ok, 0], iP[ok, 2]), P[ok, 1])
    r = int(round(0.01 / vox))
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    filled = ndi.maximum_filter(top, footprint=(xx ** 2 + yy ** 2 <= r * r), mode="constant", cval=-np.inf)
    top_f = np.where(np.isfinite(top), top, filled)
    yc = org[1] + vox * np.arange(shp[1])
    E = (yc[None, :, None] <= top_f[:, None, :] + 0.5 * vox) | ~np.isfinite(top_f)[:, None, :]
    return Observation(P, alive.reshape(shp), grid_affine(org, vox), sigma0, n_raw, ol, hull & E, poses)


def silhouette_of(frames: list[FrameRender], poses=None, seed: int = 0):
    """The outline rays and reduced masks of the frames (what a pipeline would pass: mask, intrinsics, pose per frame); `poses` = the poses the pipeline was given (default: the true ones)."""
    from eval.s3dfit_fit import make_silhouette
    masks = []
    for fr in frames:
        u0, u1, v0, v1 = fr.crop
        m = np.zeros((H, W), bool)
        m[v0:v1, u0:u1] = fr.hit
        masks.append(m)
    return make_silhouette(masks, [K_R] * len(frames), poses if poses is not None else [fr.T for fr in frames], seed=seed)


# ----------------------------------------------------------------------------------------------------------------------------------------------------- a scene: shape, pose, own frames, inputs
@dataclass
class Scene:
    family: str
    volume_ml: float
    seed: int
    shape: SynthShape
    R_nw: np.ndarray                   # natural frame -> world: rotation about the vertical
    t_nw: np.ndarray
    mesh: tuple = None                 # natural-frame mesh of the true shape
    key: int = 0

    @property
    def centre_world(self) -> np.ndarray:
        return self.R_nw @ self.shape.bound_c + self.t_nw

    def domain(self) -> tuple[np.ndarray, np.ndarray]:
        cs = np.array([[x, y, z] for x in (self.shape.lo[0], self.shape.hi[0]) for y in (self.shape.lo[1], self.shape.hi[1]) for z in (self.shape.lo[2], self.shape.hi[2])])
        w = cs @ self.R_nw.T + self.t_nw
        lo = np.array([w[:, 0].min() - 0.03, 0.0, w[:, 2].min() - 0.03])
        hi = np.array([w[:, 0].max() + 0.03, w[:, 1].max() + 0.025, w[:, 2].max() + 0.03])
        return lo, hi


def family_index(family: str) -> int:
    return FAMILIES.index(family) if family in FAMILIES else 99


def volume_of_seed(family: str, seed: int, n_seeds: int = N_SEEDS) -> float:
    """Stratified log-uniform sizes: each shape family sees every size class once over its seeds, in a seeded order."""
    perm = np.random.RandomState(777 + family_index(family)).permutation(n_seeds)
    return float(VOL_RANGE_ML[0] * (VOL_RANGE_ML[1] / VOL_RANGE_ML[0]) ** ((perm[seed % n_seeds] + 0.5) / n_seeds))


def build_scene(family: str, seed: int, n_seeds: int = N_SEEDS, volume_ml: float | None = None) -> Scene:
    rs = np.random.RandomState(1000003 * family_index(family) + 7919 * seed + 17)
    vol = volume_of_seed(family, seed, n_seeds) if volume_ml is None else volume_ml
    rest = seed % 3 if family == "box" else 0
    shape = SynthShape(family, vol, rest=rest)
    psi = rs.uniform(0, 2 * PI)
    R = Rot.from_rotvec([0.0, psi, 0.0]).as_matrix()
    t = np.array([rs.uniform(-0.02, 0.02), 0.0, rs.uniform(-0.02, 0.02)])
    return Scene(family, vol, seed, shape, R, t, mesh=shape.mesh(), key=int(rs.randint(1, 2 ** 30)))


def _centroid_h(mesh) -> np.ndarray:
    import trimesh
    m = trimesh.Trimesh(mesh[0], mesh[1], process=False)
    c = np.array(m.center_mass)
    return np.array([c[0], 0.0, c[2]])


def shape_input(scene: Scene, kind: str, seed: int):
    """(verts, faces, T_true, volume_input_ml): the shape input of kind `kind` in a random own frame (random rotation, unit and offset), and the placement T_true (own frame -> world) that puts it on the scene's
    object (same orientation, same horizontal volume centroid, resting on the plane, scale 1 in the natural unit).  kinds: 'true', 'ax0.85' / 'ax1.15' (the natural x axis stretched), 'h0.85' / 'h1.15' (the
    height stretched), 'wrong' (another family of the same volume, WRONG_OF)."""
    from eval.s3dfit_fit import Placement
    rs = np.random.RandomState((scene.key * 7 + sum(map(ord, kind)) * 131 + seed) % (2 ** 31 - 1))
    V, F = scene.mesh
    shift = np.zeros(3)
    if kind == "true":
        pass
    elif kind.startswith("ax") or kind.startswith("h"):
        f = float(kind[2:] if kind.startswith("ax") else kind[1:])
        V = V * (np.array([f, 1.0, 1.0]) if kind.startswith("ax") else np.array([1.0, f, 1.0]))
    elif kind == "wrong":
        ws = SynthShape(WRONG_OF[scene.family], scene.volume_ml, rest=scene.shape.rest)
        V, F = ws.mesh()
        shift = _centroid_h(scene.mesh) - _centroid_h((V, F))
        V = V + shift
    else:
        raise ValueError(kind)
    R_o = Rot.random(random_state=rs).as_matrix()
    s_o = float(np.exp(rs.uniform(np.log(0.2), np.log(5.0))))
    t_o = rs.normal(0.0, 0.1 * s_o, 3)
    Vloc = s_o * (V @ R_o.T) + t_o                                       # x_local = s_o R_o x_nat + t_o
    A = scene.R_nw @ R_o.T / s_o
    T_true = Placement(A, scene.t_nw - A @ t_o)
    return Vloc, F, T_true


def perturb_start(T_true, centre_world: np.ndarray, seed: int, kind: str = MAIN_START):
    """The true transform perturbed about the true centroid: scale x 0.7 to 1.35 (log-uniform), shift up to 2 cm, and a rotation error: for kind 't<deg>' a yaw error uniform in +-30 degrees and a tilt error of
    exactly <deg> degrees about a random horizontal axis; for 'r30' a rotation of up to 30 degrees about a random axis.  The draws are made in a fixed order so that the kinds of one scene share scale, shift and yaw."""
    from eval.s3dfit_fit import Placement
    rs = np.random.RandomState(seed)
    s = float(np.exp(rs.uniform(np.log(START_SCALE[0]), np.log(START_SCALE[1]))))
    sh = rs.normal(size=3)
    sh *= rs.uniform(0.0, START_SHIFT_M) / np.linalg.norm(sh)
    yaw = np.radians(rs.uniform(-START_YAW_DEG, START_YAW_DEG))
    ax_h = rs.normal(size=3)
    ax_h[1] = 0.0
    ax_h /= np.linalg.norm(ax_h)
    ax30 = rs.normal(size=3)
    ax30 /= np.linalg.norm(ax30)
    ang30 = np.radians(rs.uniform(0.0, 30.0))
    deg = START_KINDS[kind]
    Rp = Rot.from_rotvec(ax30 * ang30).as_matrix() if deg is None else Rot.from_rotvec(ax_h * np.radians(deg)).as_matrix() @ Rot.from_rotvec([0.0, yaw, 0.0]).as_matrix()
    A = s * Rp @ T_true.A
    return Placement(A, centre_world + s * Rp @ (T_true.t - centre_world) + sh)


# ----------------------------------------------------------------------------------------------------------------------------------------------------- one task = one scene, all cells
def placed_extents(verts, pl, n=(0.0, 1.0, 0.0)) -> tuple[float, float]:
    """(height, footprint diameter) in m of a mesh placed by `pl`: the extent of its vertices along the plane normal n, and the longest chord of its footprint (the 2D convex hull of the vertices projected on the plane).
    Read-out columns `h_m` / `L_m` of the rows (and `h_true_m` / `L_true_m` of the scene's true object): the bias of a fitted height is `h_m / h_true_m`.  Added after the sweep of the 140 scenes was started: the rows of
    that sweep do not have them; the height read-out run (pipeline/tools/s3dfit_height_run.py) does."""
    from scipy.spatial import ConvexHull
    from scipy.spatial.distance import pdist
    from eval.s3dfit_fit import plane_basis
    n = np.asarray(n, float)
    n = n / np.linalg.norm(n)
    X = pl.apply(verts)
    e1, e2 = plane_basis(n)
    P2 = np.c_[X @ e1, X @ e2]
    try:
        L = float(pdist(P2[ConvexHull(P2).vertices]).max())
    except Exception:                                                                                      # noqa: BLE001  (a degenerate footprint)
        L = float("nan")
    return float(np.ptp(X @ n)), L


HEIGHT_COLUMNS = False        # True only in the height read-out run (pipeline/tools/s3dfit_height_run.py): adds the columns h_m, L_m, h_true_m, L_true_m; the sweep's rows keep exactly the columns of the frozen design


def _vol_row(base: dict, fit: str, pl, shape, scan, v_base: float, extra: dict, f_grid=None) -> dict:
    from eval import s3dfit_fit as FIT
    vols = FIT.volumes(shape, pl, scan, v_base, f_grid=f_grid)
    row = {**base, "fit": fit, **{k: vols[k] for k in ("v_mesh_ml", "v_close_ml", "v_close_unclipped_ml", "v_tight_ml", "x_ml", "x_unclipped_ml", "v_shape_ml", "v_surv_ml", "v_sil_ml", "v_f_ml") if k in vols},
           "frac_out_vol": vols["frac_out"], "s_sil": FIT.silhouette_iou(shape, pl, scan.sil)}
    if HEIGHT_COLUMNS:
        row["h_m"], row["L_m"] = placed_extents(shape.verts, pl, scan.n)
    row.update(extra)
    return row


def _res_extra(res, t0: float) -> dict:
    return {"res_med_mm": res.res_med_mm, "res_p90_mm": res.res_p90_mm, "objective": res.objective, "j_seen": res.j_seen, "j_free": res.j_free, "j_sil": res.j_sil, "j_prior": res.j_prior,
            "start": res.start, "kappa": res.kappa, "failed": int(res.failed), "nfev": res.nfev, "time_s": time.time() - t0}


def run_fits(rows: list, base: dict, fits, sh, T_start, T_true, scan, v_base: float, sigma: float, kind: str, f_grid=None) -> None:
    """Run the named fits on one (scan, shape input, start) and append their rows (and the ablation rows of R1 / R2 / R3 on the true input).  Truth (`T_true`) is used only by 'orc' and 'E0o'."""
    from eval import s3dfit_fit as FIT
    r1 = r3f = None
    for fit in fits:
        t0 = time.time()
        try:
            if fit.startswith("E0o+"):                                                                  # the extent step at the true placement with the item plane raised by that many mm (a support offset error)
                eps = float(fit[4:]) * 1e-3
                sc_e = FIT.Scan(scan.P[scan.P[:, 1] > 0.002 + eps], scan.n, -eps, scan.C, np.block([[scan.Av, scan.bv[:, None]], [np.zeros((1, 3)), np.ones((1, 1))]]), sigma=scan.sigma)
                res = FIT.fit_e0(sh, T_true, sc_e, with_midterm_volume=(kind == "true"))
                rows.append({**base, "fit": fit, "s_ext": res.info["s_ext"], "hP": res.info["hP"], "LP": res.info["LP"], "hM": res.info["hM"], "LM": res.info["LM"], "v_ext_ml": res.info.get("v_ext_ml", float("nan")), "time_s": time.time() - t0})
                continue
            if fit == "orc":
                rows.append(_vol_row(base, fit, T_true, sh, scan, v_base, {"res_med_mm": float("nan"), "time_s": 0.0}, f_grid))
                continue
            if fit in ("E0", "E0o"):
                res = FIT.fit_e0(sh, T_start if fit == "E0" else T_true, scan, with_midterm_volume=(kind == "true"))
            elif fit == "E0i":
                res = FIT.fit_e0i(sh, T_start, scan)
            elif fit == "R1":
                res = r1 = FIT.fit_r(sh, T_start, scan, mode="r1", sigma=sigma)
            elif fit == "R2":
                res = FIT.fit_r(sh, T_start, scan, mode="r2", sigma=sigma, extra_starts=[r1.placement] if r1 is not None else (), scale_starts=(1.0,), turn_starts_deg=(0,))
            elif fit in ("R3", "R3o", "R3gw", "R3gt"):
                res = FIT.fit_r(sh, T_start, scan, mode="r3", sigma=sigma, use_outline=(fit == "R3o"), guard={"R3gw": GUARD_WIDE, "R3gt": GUARD_TIGHT}.get(fit))
            elif fit == "R3f":
                res = r3f = FIT.fit_r(sh, T_start, scan, mode="r1", sil=True, prior=True, guard=FIT.GUARD, sigma=sigma)
            elif fit == "R2s":                                                                           # R2 with R3's terms (R8 with the silhouette term): nests R3f when it was run
                res = FIT.fit_r(sh, T_start, scan, mode="r2", sil=True, prior=True, guard=FIT.GUARD, sigma=sigma, scale_starts=(1.0,), turn_starts_deg=(0,),
                                extra_starts=[r3f.placement] if r3f is not None else ([r1.placement] if r1 is not None else ()))
            elif fit == "R1s":
                res = FIT.fit_r(sh, T_start, scan, mode="r1", sil=True, prior=False, sigma=sigma)
            else:
                raise ValueError(fit)
            extra = {**_res_extra(res, t0), "s_sil_fit": res.s_sil}
            if fit in ("E0", "E0o"):
                extra.update({"s_ext": res.info["s_ext"], "hP": res.info["hP"], "LP": res.info["LP"], "hM": res.info["hM"], "LM": res.info["LM"]})
                if "v_ext_ml" in res.info:
                    extra["v_ext_ml"] = res.info["v_ext_ml"]
            if fit == "E0i":
                extra["res_med_mm"] = res.info.get("resid_mm", float("nan"))
            main_row = _vol_row(base, fit, res.placement, sh, scan, v_base, extra, f_grid)
            rows.append(main_row)
            if fit == "R1" and kind == "true" and base["start_kind"] == MAIN_START:
                by_label = {res.start: main_row}
                for an, ar in res.alts.items():
                    if ar.start not in by_label:
                        by_label[ar.start] = _vol_row(base, f"{fit}.{an}", ar.placement, sh, scan, v_base, {**_res_extra(ar, t0), "time_s": 0.0}, f_grid)
                    rows.append({**by_label[ar.start], "fit": f"{fit}.{an}"})
        except Exception as e:                                                                       # noqa: BLE001
            rows.append({**base, "fit": fit, "failed": 1, "error": repr(e)[:160], "time_s": time.time() - t0})


E0O_PLANE_MM = (1, 2, 4)                                                                     # rows `E0o+<mm>`: the extent step at the true placement with the item plane raised by that many mm


def plan(cell, kind: str) -> dict:
    """{start kind: fits} of one cell and shape input (docs/S3D_FIT_METHODS.md 3.1).  Every cell, input `true`, start t5: orc, E0, E0o, E0o+1/+2/+4, R1, R2.  The 11 focus cells add E0i, R3f, R2s at t5 (R3f before R2s: R2s
    nests it).  The 4 tilt cells add the start kinds t0 / t15 / r30 (E0, R1, R2, R3, R3f, R2s) and R3 at t5.  The 2 cells of the other inputs run all five other inputs (orc, E0, E0o, R1, R2, E0i, R3f, R2s) and the
    extent-step start `e0` (R1, R2, R3, R3f, R2s)."""
    if kind != "true":
        return {MAIN_START: ["orc", "E0", "E0o", "R1", "R2", "E0i", "R3f", "R2s"]} if cell in OTHER_INPUT_CELLS else {}
    out: dict = {MAIN_START: ["orc", "E0", "E0o"] + [f"E0o+{m}" for m in E0O_PLANE_MM] + ["R1", "R2"]}
    if cell in FOCUS_CELLS:
        out[MAIN_START] += ["E0i", "R3f", "R2s"]
    if cell in TILT_CELLS:
        out[MAIN_START] += ["R3"]
        for sk in ("t0", "t15", "r30"):
            out[sk] = ["E0", "R1", "R2", "R3", "R3f", "R2s"]
    if cell in OTHER_INPUT_CELLS:
        out["e0"] = ["R1", "R2", "R3", "R3f", "R2s"]
    return out


def run_task(family: str, seed: int, dev: bool = False, cells=None, plan_fn=None, pose_cells=None) -> list[dict]:
    """Every row of one scene: the cells of the design x the inputs x the starts x the fits (`plan`).  Truth enters only through `T_true` ('orc', 'E0o') and the evaluation, never the other fits."""
    from eval import s3dfit_fit as FIT
    t_task = time.time()
    scene = build_scene(family, seed)
    truth_h: dict = {}
    if HEIGHT_COLUMNS:                                                                                        # the true object's height and footprint diameter (evaluation only; height read-out run)
        truth_h["h_true_m"], truth_h["L_true_m"] = placed_extents(scene.mesh[0], FIT.Placement(scene.R_nw, scene.t_nw), (0.0, 1.0, 0.0))
    cells = CELLS if cells is None else cells
    plan_fn = plan if plan_fn is None else plan_fn
    POSE_CELLS_RUN = TILT_CELLS if pose_cells is None else pose_cells
    lo, hi = scene.domain()
    frames_cache: dict = {}
    shapes: dict = {}
    rows: list[dict] = []
    for kind in INPUTS:
        V, F, T_true = shape_input(scene, kind, seed)
        sh = FIT.Shape(V, F)
        sseed = (scene.key + sum(map(ord, kind)) * 17) % (2 ** 31 - 1)
        shapes[kind] = (sh, T_true, {sk: perturb_start(T_true, scene.centre_world, sseed, sk) for sk in START_KINDS})
    for cell in cells:
        cam, gap, noise, band = cell
        kinds = [k for k in INPUTS if plan_fn(cell, k)]
        if not kinds:
            continue
        ckey = (cam, gap)
        if ckey not in frames_cache:
            fr = render((scene.shape, scene.R_nw, scene.t_nw), make_cameras(cam, gap, scene.centre_world, np.random.RandomState(scene.key % 99991 + 13)))
            frames_cache[ckey] = (fr, silhouette_of(fr))
        frames, sil = frames_cache[ckey]
        obs = observe(frames, lo, hi, noise, band, seed=(scene.key + int(noise * 10) * 101 + band * 7 + gap) % (2 ** 31 - 1))
        scan = FIT.Scan(obs.P, np.array([0.0, 1.0, 0.0]), 0.0, obs.C, obs.C_affine, sigma=obs.sigma_m, sil=sil, outline_px=obs.outline_px)
        v_base = float(obs.C.sum() * scan.vox ** 3 * 1e6)
        for kind in kinds:
            sh, T_true, starts = shapes[kind]
            base = {"family": family, "seed": seed, "volume_ml": scene.volume_ml, "cam": cam, "gap": gap, "noise_mm": noise, "band_px": band, "input": kind, "v_true_ml": scene.volume_ml,
                    "v_base_ml": v_base, "n_points": len(obs.P), "n_points_raw": obs.n_points_raw, "dev": int(dev), "pose_px": 0.0, **truth_h}
            for sk, fits in plan_fn(cell, kind).items():
                if sk == "e0":
                    T_start = FIT.fit_e0(sh, starts[MAIN_START], scan, with_midterm_volume=False).placement
                else:
                    T_start = starts[sk]
                run_fits(rows, {**base, "start_kind": sk, "start_scale": T_start.scale / T_true.scale}, fits, sh, T_start, T_true, scan, v_base, obs.sigma_m, kind, f_grid=(obs.F, obs.C_affine))
        if cell in POSE_CELLS_RUN and "true" in kinds:                                          # per-frame pose error: the same images interpreted with erroneous poses
            sh, T_true, starts = shapes["true"]
            for L in POSE_LEVELS:
                obsL = observe(frames, lo, hi, noise, band, seed=(scene.key + int(noise * 10) * 101 + band * 7 + gap) % (2 ** 31 - 1), pose_px=L)
                scanL = FIT.Scan(obsL.P, np.array([0.0, 1.0, 0.0]), 0.0, obsL.C, obsL.C_affine, sigma=obsL.sigma_m, sil=silhouette_of(frames, obsL.poses), outline_px=obsL.outline_px)
                vbL = float(obsL.C.sum() * scanL.vox ** 3 * 1e6)
                baseL = {"family": family, "seed": seed, "volume_ml": scene.volume_ml, "cam": cam, "gap": gap, "noise_mm": noise, "band_px": band, "input": "true", "v_true_ml": scene.volume_ml,
                         "v_base_ml": vbL, "n_points": len(obsL.P), "n_points_raw": obsL.n_points_raw, "dev": int(dev), "pose_px": L, **truth_h, "start_kind": MAIN_START, "start_scale": starts[MAIN_START].scale / T_true.scale}
                run_fits(rows, baseL, FITS_POSE, sh, starts[MAIN_START], T_true, scanL, vbL, obsL.sigma_m, "true", f_grid=(obsL.F, obsL.C_affine))
    for r in rows:
        r["task_s"] = time.time() - t_task
    return rows


def _task_star(a):
    fam, seed, dev, cells, part = a
    try:
        rows = run_task(fam, seed, dev, cells)
    except Exception as e:                                                                                 # noqa: BLE001  (a failed scene is recorded, never fatal for the sweep)
        rows = [{"family": fam, "seed": seed, "fit": "task", "failed": 1, "error": repr(e)[:200], "dev": int(dev)}]
    import pandas as pd
    pd.DataFrame(rows).to_csv(part, index=False)
    return len(rows), fam, seed


BLOCKS = ("A", "B", "AB")


def volume_rank(family: str, seed: int, n_seeds: int = N_SEEDS) -> int:
    """The size class of the scene (family, seed): the rank (0 = the smallest) of its true volume among the family's n_seeds scenes = the entry of the seeded permutation that `volume_of_seed` uses."""
    return int(np.random.RandomState(777 + family_index(family)).permutation(n_seeds)[seed % n_seeds])


def block_of(family: str, seed: int) -> str:
    """The block of a scene (docs/S3D_FIT_METHODS.md 3.6): A = even volume rank (0, 2, ..., 18), B = odd rank; 10 seeds of each per family, 70 scenes each.  A function of the plan only (family, seed, volume)."""
    return "A" if volume_rank(family, seed) % 2 == 0 else "B"


def half_of(family: str, seed: int) -> str:
    """The two halves of the do-no-harm split (3.6 item 5): 'cal' = volume rank 0 or 1 mod 4 (block A: ranks 0, 4, 8, 12, 16; block B: 1, 5, 9, 13, 17), 'test' = rank 2 or 3 mod 4 (A: 2, 6, 10, 14, 18; B: 3, 7, 11, 15, 19)."""
    return "cal" if volume_rank(family, seed) % 4 in (0, 1) else "test"


def plan_scenes(families=FAMILIES, seeds=None, block: str = "AB") -> list[tuple[str, int]]:
    """The scenes (family, seed) of the plan in the order sweep() runs them: every family x the seeds 0 to N_SEEDS - 1 (3.1: 7 x 20 = 140 scenes), restricted to a block ('A', 'B' or 'AB' = all, 3.6)."""
    if block not in BLOCKS:
        raise ValueError(block)
    seeds = list(range(N_SEEDS)) if seeds is None else list(seeds)
    return [(f, s) for f in families for s in seeds if block == "AB" or block_of(f, s) == block]


def assemble(out: Path, dev: bool = False, families=FAMILIES, seeds=None, block: str = "AB", require_all: bool = False) -> Path:
    """rows.csv (rows_dev.csv with dev; rows_A.csv / rows_B.csv for one block) = the parts out/parts/<family>_<seed>.csv of the scenes of the plan (and block) that exist, in the order of their names; a part of another block is never
    read.  With require_all every scene of the block must have its part."""
    import pandas as pd
    files = [out / "parts" / f"{f}_{s}.csv" for (f, s) in plan_scenes(families, seeds, block)]
    if require_all:
        missing = [f.name for f in files if not f.exists()]
        if missing:
            raise RuntimeError(f"{len(missing)} scenes of the plan have no part, e.g. {missing[:5]}")
    df = pd.concat([pd.read_csv(f, dtype={"input": str, "start_kind": str, "fit": str, "family": str, "cam": str}) for f in sorted(f for f in files if f.exists())], ignore_index=True)
    path = out / ("rows_dev.csv" if dev else ("rows.csv" if block == "AB" else f"rows_{block}.csv"))
    df.to_csv(path, index=False)
    return path


def ordered_scenes(scenes: list[tuple[str, int]], order: str = "plan") -> list[tuple[str, int]]:
    """The order in which the pool takes the scenes: 'plan' = the plan's order (family-major); 'lpt' = the largest volume first (volume rank descending, then family order), so that the costly scenes start first and the last
    ones to finish are small (a part is a function of (family, seed) alone: the order changes no number)."""
    if order == "plan":
        return list(scenes)
    if order == "lpt":
        return sorted(scenes, key=lambda fs: (-volume_rank(*fs), family_index(fs[0]), fs[1]))
    raise ValueError(order)


def claim_loop(out: Path, block: str = "A", order: str = "lpt", dev: bool = False, cells=None) -> int:
    """One worker of a claim-based run (`python -m eval.s3dfit_synth claim --block A --order lpt --out DIR`): go through the scenes of the block in `order`; claim a scene whose part and lock file do not exist by creating
    the lock atomically (O_EXCL), run it (the call that the pool of sweep() makes: `_task_star`), write the part through a temporary file and rename it, remove the lock; stop when no scene is left.  Any number of such
    workers can run at the same time and can be started or stopped at any time (the cores can be given back); a scene that a stopped worker had claimed keeps its lock file in out/locks/ (remove it by hand to let it be run).
    Returns the number of scenes this worker ran."""
    parts, locks = out / "parts", out / "locks"
    parts.mkdir(parents=True, exist_ok=True)
    locks.mkdir(exist_ok=True)
    n = 0
    for f, s in ordered_scenes(plan_scenes(block=block), order):
        part, lock = parts / f"{f}_{s}.csv", locks / f"{f}_{s}.lock"
        if part.exists():
            continue
        try:
            fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            continue
        os.write(fd, f"{os.getpid()} {time.strftime('%F %T')}\n".encode())
        os.close(fd)
        tmp = part.with_name(f".{part.name}.tmp{os.getpid()}")
        t0 = time.time()
        _task_star((f, s, dev, cells, tmp))
        os.replace(tmp, part)
        os.unlink(lock)
        n += 1
        print(f"{time.strftime('%F %T')} {f} seed {s}: done in {time.time() - t0:.0f}s (block {block})", flush=True)
    return n


def sweep(out: Path, workers: int, families=FAMILIES, seeds=None, dev: bool = False, cells=None, block: str = "AB", order: str = "plan") -> Path:
    """Run every scene (family, seed) of the block in a pool; each scene's rows are written to out/parts/ as soon as it is done (an interrupted sweep resumes: finished parts are skipped, whatever their block); then
    `assemble` writes rows.csv (rows_A.csv / rows_B.csv for one block)."""
    import multiprocessing as mp
    out.mkdir(parents=True, exist_ok=True)
    (out / "parts").mkdir(exist_ok=True)
    tasks = [(f, s, dev, cells, out / "parts" / f"{f}_{s}.csv") for (f, s) in ordered_scenes(plan_scenes(families, seeds, block), order) if not (out / "parts" / f"{f}_{s}.csv").exists()]
    t0 = time.time()
    print(f"{len(tasks)} scenes to run (block {block}), {workers} workers", flush=True)
    with mp.get_context("fork").Pool(workers) as pool:
        for i, (n, fam, seed) in enumerate(pool.imap_unordered(_task_star, tasks, chunksize=1)):
            print(f"[{i + 1}/{len(tasks)}] {fam} seed {seed}: {n} rows  {time.time() - t0:.0f}s", flush=True)
    return assemble(out, dev, families, seeds, block)


def add_errors(df):
    for k in ("v_mesh", "v_close", "v_close_unclipped", "v_tight"):
        df[f"e_{k}"] = (df[f"{k}_ml"] / df["v_true_ml"] - 1.0) * 100.0
    if "v_ext_ml" in df:
        df["e_v_ext"] = (df["v_ext_ml"] / df["v_true_ml"] - 1.0) * 100.0
    return df


def summarize(path: Path, out_md: Path, out_csv: Path) -> None:
    import pandas as pd
    df = add_errors(pd.read_csv(path))
    g = ["family", "cam", "gap", "noise_mm", "band_px", "input", "fit"]
    cols = ["e_v_mesh", "e_v_close", "e_v_tight"]
    rows = []
    for key, d in df.groupby(g):
        r = dict(zip(g, key))
        r["n"] = int(len(d))
        for c in cols + (["e_v_ext"] if d["e_v_ext"].notna().any() else []):
            r[c + "_med"] = float(d[c].median())
            r[c + "_absmed"] = float(d[c].abs().median())
        r["failed"] = int(d["failed"].fillna(0).sum())
        rows.append(r)
    pd.DataFrame(rows).to_csv(out_csv, index=False)


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["sweep", "summary", "assemble", "claim"])
    ap.add_argument("--out", type=Path, default=Path("results/s3dfit/synth"))
    ap.add_argument("--workers", type=int, default=16)
    ap.add_argument("--dev", action="store_true")
    ap.add_argument("--only", default="")
    ap.add_argument("--seeds", default="")
    ap.add_argument("--block", default="AB", choices=list(BLOCKS), help="the scenes of block A (even volume rank), B (odd rank) or all (3.6); default all")
    ap.add_argument("--order", default="plan", choices=["plan", "lpt"], help="the order of the scenes in the pool: the plan's (family-major) or the largest volume first")
    a = ap.parse_args(argv)
    fam = tuple(a.only.split(",")) if a.only else FAMILIES
    seeds = [int(x) for x in a.seeds.split(",")] if a.seeds else None
    if a.cmd == "sweep":
        print(sweep(a.out, a.workers, fam, seeds, a.dev, block=a.block, order=a.order))
    elif a.cmd == "assemble":
        print(assemble(a.out, a.dev, fam, seeds, a.block, require_all=True))
    elif a.cmd == "claim":
        print(f"{claim_loop(a.out, a.block, a.order, a.dev)} scenes run by this worker", flush=True)
    else:
        summarize(a.out / "rows.csv", a.out / "summary.md", a.out / "summary.csv")


if __name__ == "__main__":
    os.environ.setdefault("OMP_NUM_THREADS", "1")
    main()
