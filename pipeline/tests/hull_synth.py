"""Synthetic scene for the F7 (silhouette-vote carving) tests: analytic shapes on a plane, synthetic cameras at the three capture geometries, ray-cast perfect masks and an ORACLE of the visual hull.
numpy only: no pipeline, no open3d, nothing of eval.voldial_hull is imported here, so a test that compares the production code with this oracle compares two independent computations.

Conventions (the pipeline's, restated here from first principles so that the oracle does not share a line of code with the production projection):
  * world: z up, the plane is z = 0, the shapes rest on it; metres.
  * camera: OpenCV axes (x right, y down, z forward); T_cw = camera-to-world 4x4; RGB 1920 x 1440, f = 1440 px, principal point at the image centre; ARKit pixel convention
    (the centre of pixel (0, 0) is at (0.5, 0.5)).  The depth grid is 256 x 192 with K_depth = diag(256/1920, 192/1440, 1) K with the half-pixel shift of foodscan.loader (centres at integers).
  * a mask of width mw is the RGB mask resampled to mw pixels: pixel (i, j) has its centre at ((i + 0.5) 1920 / mw, (j + 0.5) 1920 / mw) in RGB pixel coordinates.
The oracle of a view: a point P is inside the (perfect) silhouette cone of a camera at c iff the LINE through c and P meets the body (`Shape.hits`).  A sphere seen by a camera that looks at its centre has an exactly
circular image centred on the principal point, so the cone dilated by d pixels of the 1920-wide image is the cone of half angle atan(tan(alpha) + d / f), alpha = asin(r / D) (`Sphere.hits_dilated`): exact, no raster.
"""
from __future__ import annotations

import numpy as np

RGB_W, RGB_H, FX = 1920, 1440, 1440.0
DW, DH = 256, 192
VOX = 0.002


def K_rgb() -> np.ndarray:
    return np.array([[FX, 0, RGB_W / 2], [0, FX, RGB_H / 2], [0, 0, 1.0]])


def K_depth() -> np.ndarray:
    K = np.diag([DW / RGB_W, DH / RGB_H, 1.0]) @ K_rgb()
    K[0, 2] -= 0.5
    K[1, 2] -= 0.5
    return K


def look_at_cv(eye, target) -> np.ndarray:
    """Camera-to-world, OpenCV axes, world z up."""
    eye, target = np.asarray(eye, float), np.asarray(target, float)
    f = target - eye
    f = f / np.linalg.norm(f)
    up = np.array([0.0, 0.0, 1.0]) if abs(f[2]) < 0.999 else np.array([0.0, 1.0, 0.0])
    x = np.cross(f, up)
    x /= np.linalg.norm(x)
    y = np.cross(f, x)
    T = np.eye(4)
    T[:3, :3] = np.stack([x, y, f], 1)
    T[:3, 3] = eye
    return T


# ---------------------------------------------------------------------------------------------------------------------------------------------- capture geometries
def capture_dirs(name: str) -> list[tuple[float, float, float]]:
    """[(azimuth deg, elevation deg, distance scale)] of the synthetic stand-ins of the three captures (docs/VOL_DIAL.md 0.2 and A3 item 4; the real ones carry hand-held jitter, these do not).
    T0: 24 steep frames = 20 on a spiral ring (elevation 52 -> 70 deg over a 330 degree arc) + 4 near overhead (82 deg, 90 degrees apart, distance x 0.95).
    T2: T0 + 8 frames at 20 degrees evenly spaced over the same 330 degree arc.
    T6: 64 frames, rings at 15 / 30 / 50 / 70 degrees (14 / 14 / 14 / 12) and a near-overhead pass (10 at 82 degrees, distance x 0.95), full 360 degrees."""
    def ring(n, el, sweep=360.0, a0=0.0, scale=1.0):
        return [(a0 + sweep * i / (n if sweep >= 360.0 else n - 1), el, scale) for i in range(n)]
    if name in ("T0", "T2"):
        spiral = [(330.0 * i / 19, 52.0 + 18.0 * i / 19, 1.0) for i in range(20)]
        top = [(45.0 + 90.0 * i, 82.0, 0.95) for i in range(4)]
        out = spiral + top
        if name == "T2":
            out += ring(8, 20.0, sweep=330.0)
        return out
    if name == "T6":
        return ring(14, 15.0) + ring(14, 30.0) + ring(14, 50.0) + ring(12, 70.0) + ring(10, 82.0, a0=18.0, scale=0.95)
    if name.startswith("ring"):                                                    # ring<el>x<n>: one full ring (the closed-form checks)
        el, n = name[4:].split("x")
        return ring(int(n), float(el))
    raise ValueError(name)


def cameras(name: str, centre, D: float = 0.35) -> list[np.ndarray]:
    centre = np.asarray(centre, float)
    out = []
    for az, el, s in capture_dirs(name):
        a, e = np.radians(az), np.radians(el)
        eye = centre + D * s * np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
        out.append(look_at_cv(eye, centre))
    return out


# ---------------------------------------------------------------------------------------------------------------------------------------------- shapes
class Shape:
    centre: np.ndarray
    height: float
    radius_xy: float

    def volume_ml(self) -> float:
        return self.volume() * 1e6

    def footprint(self, x, y):
        raise NotImplementedError

    def top(self, x, y):
        raise NotImplementedError

    def hits(self, c, P):
        """bool (N,): the line through c and each row of P meets the body."""
        raise NotImplementedError

    def corners(self) -> np.ndarray:                                              # eight corners of a bounding box (for the mask window)
        r, h = self.radius_xy, self.height
        return np.array([[sx * r, sy * r, z] for sx in (-1, 1) for sy in (-1, 1) for z in (0.0, h)])


class Sphere(Shape):
    def __init__(self, r=0.035):
        self.r, self.radius_xy, self.height = r, r, 2 * r
        self.centre = np.array([0.0, 0.0, r])

    def volume(self):
        return 4.0 / 3.0 * np.pi * self.r ** 3

    def footprint(self, x, y):
        return np.hypot(x, y) <= self.r

    def top(self, x, y):
        return self.r + np.sqrt(np.clip(self.r ** 2 - x ** 2 - y ** 2, 0, None))

    def hits(self, c, P):
        v = P - c
        w = np.cross(self.centre - c, v)
        return np.linalg.norm(w, axis=1) <= self.r * np.linalg.norm(v, axis=1)

    def hits_dilated(self, c, P, d_px: float):
        """Silhouette dilated by d_px pixels of the 1920-wide image (exact for a camera aimed at the centre)."""
        D = np.linalg.norm(self.centre - c)
        tan_a = np.tan(np.arcsin(self.r / D))
        v, o = P - c, self.centre - c
        cos_t = (v @ o) / (np.linalg.norm(v, axis=1) * np.linalg.norm(o))
        tan_t = np.sqrt(np.clip(1.0 / np.clip(cos_t, 1e-12, 1) ** 2 - 1.0, 0, None))
        return (cos_t > 0) & (tan_t <= tan_a + d_px / FX)


class Box(Shape):
    def __init__(self, a=0.06, b=0.05, h=0.04, yaw_deg=25.0):
        self.a, self.b, self.height, self.yaw = a, b, h, np.radians(yaw_deg)
        self.radius_xy = float(np.hypot(a, b) / 2)
        self.centre = np.array([0.0, 0.0, h / 2])
        self._R = np.array([[np.cos(self.yaw), -np.sin(self.yaw), 0], [np.sin(self.yaw), np.cos(self.yaw), 0], [0, 0, 1]])

    def volume(self):
        return self.a * self.b * self.height

    def _loc(self, P):
        return P @ self._R                                                         # world -> box frame (rotation by -yaw)

    def footprint(self, x, y):
        q = self._loc(np.stack([x, y, np.zeros_like(x)], -1))
        return (np.abs(q[..., 0]) <= self.a / 2) & (np.abs(q[..., 1]) <= self.b / 2)

    def top(self, x, y):
        return np.full(np.shape(x), self.height)

    def hits(self, c, P):
        c0, v = self._loc(c[None])[0], self._loc(P) - self._loc(c[None])[0]
        lo = np.array([-self.a / 2, -self.b / 2, 0.0])
        hi = np.array([self.a / 2, self.b / 2, self.height])
        with np.errstate(divide="ignore", invalid="ignore"):
            t1, t2 = (lo - c0) / v, (hi - c0) / v
        tmin = np.nanmax(np.minimum(t1, t2), axis=1)
        tmax = np.nanmin(np.maximum(t1, t2), axis=1)
        return tmax >= tmin


class Cylinder(Shape):
    def __init__(self, r=0.03, h=0.05):
        self.r, self.radius_xy, self.height = r, r, h
        self.centre = np.array([0.0, 0.0, h / 2])

    def volume(self):
        return np.pi * self.r ** 2 * self.height

    def footprint(self, x, y):
        return np.hypot(x, y) <= self.r

    def top(self, x, y):
        return np.full(np.shape(x), self.height)

    def hits(self, c, P):
        v = P - c
        a = v[:, 0] ** 2 + v[:, 1] ** 2
        b = c[0] * v[:, 0] + c[1] * v[:, 1]
        c0 = c[0] ** 2 + c[1] ** 2 - self.r ** 2
        disc = b ** 2 - a * c0
        ok = (disc >= 0) & (a > 1e-18)
        sq = np.sqrt(np.where(ok, disc, 0.0))
        den = np.where(ok, a, 1.0)
        t1, t2 = (-b - sq) / den, (-b + sq) / den
        z1, z2 = c[2] + t1 * v[:, 2], c[2] + t2 * v[:, 2]
        return ok & (np.maximum(z1, z2) >= 0) & (np.minimum(z1, z2) <= self.height)


class Hemisphere(Shape):
    def __init__(self, r=0.04):
        self.r, self.radius_xy, self.height = r, r, r
        self.centre = np.array([0.0, 0.0, r / 2])

    def volume(self):
        return 2.0 / 3.0 * np.pi * self.r ** 3

    def footprint(self, x, y):
        return np.hypot(x, y) <= self.r

    def top(self, x, y):
        return np.sqrt(np.clip(self.r ** 2 - x ** 2 - y ** 2, 0, None))

    def hits(self, c, P):
        v = P - c
        a = (v * v).sum(1)
        b = v @ c
        c0 = c @ c - self.r ** 2
        disc = b ** 2 - a * c0
        ok = disc >= 0
        sq = np.sqrt(np.where(ok, disc, 0.0))
        t1, t2 = (-b - sq) / a, (-b + sq) / a
        return ok & (np.maximum(c[2] + t1 * v[:, 2], c[2] + t2 * v[:, 2]) >= 0)


def make_shape(name: str) -> Shape:
    return {"sphere": Sphere, "box": Box, "cylinder": Cylinder, "hemisphere": Hemisphere}[name]()


# ---------------------------------------------------------------------------------------------------------------------------------------------- candidate voxel sets
def prism_X(shape: Shape, vox: float = VOX, shift=(0.31, 0.57), pad: float = 0.0) -> np.ndarray:
    """The plane-closed solid of the shape on a vox grid (voxel centres at (i + 0.5 + shift) vox in x, y and (k + 0.5) vox in z): the columns whose centre is under the footprint, up to the true top surface.
    This is the candidate set the pipeline's carve builds from a perfect depth map (`cap_to_surface`), laid out on an arbitrary grid.  `pad`: footprint grown by this many metres (depth bleed)."""
    R = shape.radius_xy + pad + 2 * vox
    n = int(np.ceil(R / vox)) + 1
    ax = (np.arange(-n, n + 1) + 0.5 + shift[0]) * vox
    ay = (np.arange(-n, n + 1) + 0.5 + shift[1]) * vox
    gx, gy = np.meshgrid(ax, ay, indexing="ij")
    if pad > 0:
        r0 = shape.radius_xy
        foot = _grown_footprint(shape, gx, gy, pad)
    else:
        foot = shape.footprint(gx, gy)
    top = shape.top(gx, gy)
    if pad > 0:
        top = np.maximum(top, _nearest_top(shape, gx, gy))
    pts = []
    nz = int(np.ceil(shape.height / vox)) + 1
    for k in range(nz):
        z = (k + 0.5) * vox
        m = foot & (z <= top)
        if m.any():
            pts.append(np.stack([gx[m], gy[m], np.full(int(m.sum()), z)], 1))
    return np.concatenate(pts)


def _grown_footprint(shape: Shape, gx, gy, pad):
    """Footprint grown by `pad` (Minkowski sum with a disc), by brute-force distance on a fine boundary sample."""
    from scipy import ndimage
    f0 = shape.footprint(gx, gy)
    dx = abs(gx[1, 0] - gx[0, 0])
    dist = ndimage.distance_transform_edt(~f0) * dx
    return dist <= pad


def _nearest_top(shape: Shape, gx, gy):
    """Top height of the nearest footprint cell (a bleed column carries the height of the object edge next to it)."""
    from scipy import ndimage
    f0 = shape.footprint(gx, gy)
    idx = ndimage.distance_transform_edt(~f0, return_distances=False, return_indices=True)
    t0 = np.where(f0, shape.top(gx, gy), 0.0)
    return t0[idx[0], idx[1]]


def free_X(shape: Shape, vox: float = VOX, margin: float = 0.010, shift=(0.31, 0.57)) -> np.ndarray:
    """A generous box of candidates: footprint bounding square + `margin` on every side, from the plane up to the shape's height + `margin` (the pure visual hull)."""
    R = shape.radius_xy + margin
    n = int(np.ceil(R / vox)) + 1
    ax = (np.arange(-n, n + 1) + 0.5 + shift[0]) * vox
    ay = (np.arange(-n, n + 1) + 0.5 + shift[1]) * vox
    az = (np.arange(int(np.ceil((shape.height + margin) / vox))) + 0.5) * vox
    g = np.stack(np.meshgrid(ax, ay, az, indexing="ij"), -1).reshape(-1, 3)
    return g


# ---------------------------------------------------------------------------------------------------------------------------------------------- perfect masks by ray casting
def render_mask(shape: Shape, T_cw: np.ndarray, mw: int, margin_px: float = 14.0) -> np.ndarray:
    """Bool (mh, mw) mask of the shape: pixel (i, j) is set iff the ray through its centre meets the body (analytic, no projection of the body).  Only a window around the shape is evaluated."""
    mh = int(round(mw * RGB_H / RGB_W))
    s = mw / RGB_W
    Kc = K_rgb()
    R, c = T_cw[:3, :3], T_cw[:3, 3]
    # window: the projection of the bounding-box corners (RGB pixel coordinates -> mask pixels), grown by a margin
    co = shape.corners() - c
    cc = co @ R
    xy = np.stack([FX * cc[:, 0] / cc[:, 2] + Kc[0, 2], FX * cc[:, 1] / cc[:, 2] + Kc[1, 2]], 1) * s
    x0, y0 = np.floor(xy.min(0) - margin_px).astype(int)
    x1, y1 = np.ceil(xy.max(0) + margin_px).astype(int)
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, mw), min(y1, mh)
    out = np.zeros((mh, mw), bool)
    if x1 <= x0 or y1 <= y0:
        return out
    jj, ii = np.mgrid[y0:y1, x0:x1]
    xr, yr = (ii + 0.5) / s, (jj + 0.5) / s                                          # RGB pixel coordinates of the pixel centres
    d_cam = np.stack([(xr - Kc[0, 2]) / FX, (yr - Kc[1, 2]) / FX, np.ones_like(xr)], -1).reshape(-1, 3)
    P = c + d_cam @ R.T
    out[y0:y1, x0:x1] = shape.hits(c, P).reshape(jj.shape)
    return out


# ---------------------------------------------------------------------------------------------------------------------------------------------- the oracle
def oracle_votes(shape: Shape, Ts, X: np.ndarray, d_px: float = 0.0) -> np.ndarray:
    """Number of views (of the camera poses `Ts`) whose silhouette cone, dilated by d_px pixels of the 1920-wide image, does NOT contain each point (all points lie inside every image here).
    d_px > 0 is exact for the sphere only; any other shape raises."""
    votes = np.zeros(len(X), np.int16)
    for T in Ts:
        c = T[:3, 3]
        if d_px > 0:
            if not isinstance(shape, Sphere):
                raise ValueError("the dilated oracle is exact for the sphere only")
            hit = shape.hits_dilated(c, X, d_px)
        else:
            hit = shape.hits(c, X)
        votes += (~hit).astype(np.int16)
    return votes


def oracle_ml(shape: Shape, Ts, X: np.ndarray, d_px: float, m: int, vox: float = VOX) -> float:
    return float((oracle_votes(shape, Ts, X, d_px) < m).sum() * vox ** 3 * 1e6)


# ---------------------------------------------------------------------------------------------------------------------------------------------- closed forms
def unseen_fraction(e_deg: float) -> float:
    """Volume under a sphere that a full ring of orthographic views at elevation e leaves in the plane-closed solid, as a fraction of the sphere (docs/VOL_DIAL.md 0.1: about 1 % at 40, 4 % at 60 degrees).
    The hull boundary under the sphere is the cone tangent to the sphere along the circle at polar angle e from the downward vertical; in spherical coordinates about the centre the excess region is
    0 <= theta <= e, r <= R(theta) = min(r / cos theta, r / cos(e - theta)) (the plane, resp. the tangent cone); V = 2 pi r^3 / 3 * int sin(theta) (R^3 / r^3 - 1) dtheta."""
    e = np.radians(e_deg)
    a = e / 2
    I1 = 1 / (2 * np.cos(a) ** 2) + np.cos(a) - 1.5
    I2 = np.sin(e) * np.tan(a) - np.cos(e) * (1 / (2 * np.cos(a) ** 2) - 0.5) - (np.cos(a) - np.cos(e))
    return float(0.5 * (I1 + I2))


def polygon_ratio(n: int) -> float:
    """Area of the regular n-gon circumscribing a circle over the area of the circle: n tan(pi / n) / pi (n lines: the cross-section of the hull of a vertical cylinder from n orthographic azimuths 360 / n apart)."""
    return n * np.tan(np.pi / n) / np.pi


def pixel_mm(D: float) -> float:
    """Size (mm) of one pixel of the 1920-wide image at distance D (m)."""
    return D / FX * 1e3


# ---------------------------------------------------------------------------------------------------------------------------------------------- the predictions (oracle only; no production code)
SHAPES = ("sphere", "box", "cylinder", "hemisphere")
CAPTURES = ("T0", "T2", "T6")
D_PX = (2.0, 4.0, 8.0)
M_VOTES = (1, 2, 3)


def predictions(vox: float = VOX, D: float = 0.35) -> dict:
    """Expected bias of the H_only volume, in % of the true volume, from the oracle, for every shape x capture x candidate set (prism = the pipeline's plane-closed candidate set; free = the pure visual hull) x setting.
    Dilated settings (d > 0) are exact for the sphere only.  Also the closed forms (unseen fraction under the sphere, polygon ratio, shell) next to the oracle limits."""
    out: dict = {"vox_mm": vox * 1e3, "D_m": D, "pixel_mm_at_D": pixel_mm(D), "rows": []}
    for sname in SHAPES:
        sh = make_shape(sname)
        vt = sh.volume_ml()
        for cap in CAPTURES:
            Ts = cameras(cap, sh.centre, D)
            for cname, X in (("prism", prism_X(sh, vox)), ("free", free_X(sh, vox))):
                row = {"shape": sname, "capture": cap, "candidates": cname, "true_ml": vt, "n_cand": int(len(X)), "cand_bias_pct": 100 * (len(X) * vox ** 3 * 1e6 / vt - 1)}
                for d in ((0.0,) + D_PX if sname == "sphere" else (0.0,)):
                    votes = oracle_votes(sh, Ts, X, d)
                    for m in M_VOTES:
                        row[f"d{d:g}m{m}"] = 100 * ((votes < m).sum() * vox ** 3 * 1e6 / vt - 1)
                out["rows"].append(row)
    return out


if __name__ == "__main__":
    import json
    import sys
    json.dump(predictions(), sys.stdout, indent=1)
