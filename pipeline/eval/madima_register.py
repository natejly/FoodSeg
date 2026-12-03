"""madima track step C0: register the ground-truth meshes (cm, z up, table plane z ~ 0) to a single iPhone view.

The dataset ships NO intrinsics and NO camera pose for any view.  This module estimates them from geometry that does not involve the LiDAR depth:
  * item silhouettes: the mesh of every labelled item rendered through a pinhole camera must match the dataset mask of that item (IoU),
  * the plate silhouette (when a whole-meal mesh exists): the mesh surface above the table (z > 0.8 cm, largest component) vs the white-plate region of the RGB,
  * optionally the reference card is NOT used (not part of the meshes).
Parameters: camera centre (x, y, h) in the mesh frame, yaw, two small tilts, focal length f (pixels of the 576-wide image; principal point at the image centre).
The depth map is not used by `register_silhouettes`; `refine_with_depth` (eval.madima_depth) adds a depth term and reports how much it moved the pose.

Needs open3d (RaycastingScene) for rendering; import is lazy so the helpers can be tested without it.
"""
from __future__ import annotations

import re

import numpy as np
from scipy import ndimage


# ----------------------------------------------------------------------------------------------- label <-> mesh matching
def key(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


# mask-label name (details.txt, lower case) -> candidate GT_RECAP folder suffixes (keys); several folders = one label (Meal15 samosas, Meal19 apples)
LABEL_TO_FOLDERS = {
    "chicken fillet": ["filet"], "chicken curry": ["chicken"], "pita": ["bread"], "mashed potato": ["mashedpotato", "potato"], "apple": ["apple", "apples", "apple1", "apple2"],
    "apple (halved)": ["apple"], "samosa": ["samosa1", "samosa5"], "scrambled eggs": ["scrambledegg", "scrambledeggs"], "green beans": ["greenbeans"], "thai chicken": ["thaichicken"],
}


def match_label_to_folders(label_name: str, folder_suffixes: list[str]) -> list[str]:
    """Folder suffixes (as listed, original case) that hold the mesh(es) of a mask label; [] if none matches."""
    by_key = {key(s): s for s in folder_suffixes}
    cands = LABEL_TO_FOLDERS.get(label_name, []) + [key(label_name)]
    if label_name == "apple":                                       # Meal19: two apples under one label
        got = [by_key[c] for c in ("apple1", "apple2") if c in by_key]
        if got:
            return got
    if label_name == "samosa":
        got = [by_key[c] for c in ("samosa1", "samosa5") if c in by_key]
        if got:
            return got
    for c in cands:
        if c in by_key:
            return [by_key[c]]
    for c in cands:                                                 # containment fallback
        hits = [s for k, s in by_key.items() if c and (c in k or k in c)]
        if len(hits) == 1:
            return hits
    return []


# ----------------------------------------------------------------------------------------------- geometry
def rot_axis(ax, a):
    ax = np.asarray(ax, float)
    K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
    return np.eye(3) + np.sin(a) * K + (1 - np.cos(a)) * K @ K


def R_cam_to_world(yaw: float, tx: float = 0.0, ty: float = 0.0) -> np.ndarray:
    """Camera-to-world rotation (OpenCV axes: x right, y down, z forward) of a camera looking straight down (-Z world) with its x axis at azimuth `yaw`, then tilted by tx, ty (rad, about
    the camera's own x and y axes)."""
    c, s = np.cos(yaw), np.sin(yaw)
    xc = np.array([c, s, 0.0])
    zc = np.array([0.0, 0.0, -1.0])
    yc = np.cross(zc, xc)
    return np.stack([xc, yc, zc], 1) @ rot_axis([1, 0, 0], tx) @ rot_axis([0, 1, 0], ty)


def pixel_rays(W: int, H: int, f: float, R: np.ndarray, C: np.ndarray) -> np.ndarray:
    u, v = np.meshgrid(np.arange(W), np.arange(H))
    cx, cy = (W - 1) / 2.0, (H - 1) / 2.0
    d = np.stack([(u - cx) / f, (v - cy) / f, np.ones((H, W))], -1).reshape(-1, 3) @ R.T          # z-component 1 in camera frame: t_hit is the z-depth
    return np.concatenate([np.broadcast_to(C, d.shape), d], 1).astype(np.float32)


class Scene:
    """open3d RaycastingScene over named meshes."""

    def __init__(self, meshes: dict):
        import open3d as o3d
        self.o3d = o3d
        self.sc = o3d.t.geometry.RaycastingScene()
        self.gid = {}
        self.names = {}
        for k, (v, f) in meshes.items():
            g = self.sc.add_triangles(o3d.core.Tensor(np.asarray(v, np.float32)), o3d.core.Tensor(np.asarray(f, np.uint32)))
            self.gid[k] = int(g)
            self.names[int(g)] = k

    def render(self, W, H, f, R, C):
        """(z_depth (H,W) float with nan for no hit, geometry id (H,W), primitive id (H,W), hit normal (H,W,3))."""
        ans = self.sc.cast_rays(self.o3d.core.Tensor(pixel_rays(W, H, f, R, C)))
        t = ans["t_hit"].numpy().reshape(H, W).astype(np.float64)
        t[~np.isfinite(t)] = np.nan
        return t, ans["geometry_ids"].numpy().reshape(H, W), ans["primitive_ids"].numpy().reshape(H, W), ans["primitive_normals"].numpy().reshape(H, W, 3)


def iou(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.logical_and(a, b).sum() / max(np.logical_or(a, b).sum(), 1))


def downscale_mask(m: np.ndarray, hw: tuple[int, int]) -> np.ndarray:
    z = ndimage.zoom(m.astype(float), (hw[0] / m.shape[0], hw[1] / m.shape[1]), order=1)
    return z > 0.5


def plate_silhouette(rgb: np.ndarray, items_union: np.ndarray) -> np.ndarray:
    """White-plate region (plate + food) from the RGB: bright, unsaturated pixels plus the item masks, closed, holes filled, narrow bridges cut by a large opening, the component with the
    most item pixels, then replaced by its least-squares ellipse (the plate is a disc).  Works for the white plate on the black table of every meal; reflections on the table are cut off."""
    import cv2
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV)
    v, s = hsv[..., 2].astype(float), hsv[..., 1].astype(float)
    b = ((v > 150) & (s < 70)) | items_union
    b = ndimage.binary_closing(b, iterations=3)
    b = ndimage.binary_fill_holes(b)
    r = max(12, int(0.045 * rgb.shape[1]))
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    b = ndimage.binary_opening(b, structure=(xx ** 2 + yy ** 2) <= r * r)
    lab, n = ndimage.label(b)
    if n == 0:
        return b
    cnt = ndimage.sum(items_union, lab, index=np.arange(1, n + 1))
    comp = lab == (int(np.argmax(cnt)) + 1)
    cs, _ = cv2.findContours(comp.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)
    if len(c) < 5:
        return comp
    el = cv2.fitEllipse(c)
    out = np.zeros(comp.shape, np.uint8)
    cv2.ellipse(out, el, 1, -1)
    return out.astype(bool)


def filter_scaled_mesh(v: np.ndarray, f: np.ndarray, zlo: float = -1.5, zhi: float = 9.0) -> tuple[np.ndarray, np.ndarray]:
    """Drop faces with any vertex outside [zlo, zhi] cm (stray photogrammetry points: Meal18's whole-meal mesh is 56 cm tall)."""
    ok = ((v[f][:, :, 2] >= zlo) & (v[f][:, :, 2] <= zhi)).all(1)
    return v, f[ok]


def render_plate_region(z_hit_world: np.ndarray, min_height: float = 0.8) -> np.ndarray:
    """Rendered plate + food region: hit points higher than `min_height` cm above the table, largest connected component."""
    m = np.nan_to_num(z_hit_world, nan=-9) > min_height
    m = ndimage.binary_opening(m, iterations=2)
    lab, n = ndimage.label(m)
    if n == 0:
        return m
    sizes = ndimage.sum(m, lab, index=np.arange(1, n + 1))
    return lab == (int(np.argmax(sizes)) + 1)


# ----------------------------------------------------------------------------------------------- registration
PARAM_NAMES = ["dx", "dy", "h", "yaw", "tilt_x", "tilt_y", "f"]


def camera_from_params(p, ctr, W):
    dx, dy, h, yaw, tx, ty, f = p
    return R_cam_to_world(yaw, tx, ty), np.array([ctr[0] + dx, ctr[1] + dy, h]), f * W


class Registration:
    """Silhouette registration of one view.  masks: {name: bool (H,W) at search resolution}; item_scene: Scene with one mesh per name (keys = mask names); plate: (bool plate mask at the
    search resolution, Scene of the filtered whole-meal mesh) or None."""

    def __init__(self, masks, item_scene, plate_mask=None, plate_scene=None, W=192, H=256, plate_weight=1.0):
        self.masks, self.isc, self.pm, self.psc, self.W, self.H, self.pw = masks, item_scene, plate_mask, plate_scene, W, H, plate_weight
        ys, xs = np.nonzero(np.any(list(masks.values()), 0))
        self.mask_centroid = (xs.mean(), ys.mean())

    def score(self, p, ctr, f_rel=None, detail=False):
        """Mean item IoU (+ plate weight x plate IoU)/(1 + plate weight).  Parameters p = [dx, dy, h, yaw, tx, ty, f_rel] with f_rel = focal / image width."""
        R, C, f = camera_from_params(p, ctr, self.W)
        t, gid, _, _ = self.isc.render(self.W, self.H, f, R, C)
        ious = {k: iou(gid == self.isc.gid[k], m) for k, m in self.masks.items()}
        s = float(np.mean(list(ious.values())))
        pl = None
        if self.pm is not None and self.psc is not None and self.pw > 0:
            tz, _, _, _ = self.psc.render(self.W, self.H, f, R, C)
            # world height of the hit point: C_z + t * ray_dir_z ; ray dir z component in world = (R @ [x,y,1])_z
            u, v = np.meshgrid(np.arange(self.W), np.arange(self.H))
            dz = ((np.stack([(u - (self.W - 1) / 2) / f, (v - (self.H - 1) / 2) / f, np.ones_like(u, float)], -1)) @ R.T)[..., 2]
            zh = C[2] + tz * dz
            pl = iou(render_plate_region(zh), self.pm)
            s = (s + self.pw * pl) / (1 + self.pw)
        if detail:
            return s, ious, pl
        return s

    def fit(self, ctr, h0, f0_rel, fit_f=True, yaw_step=20, n_start=3, verbose=False):
        """Multi-start (yaw grid, centroid-aligned) then a deterministic coordinate pattern search with shrinking steps (robust on the flat zero-overlap plateaus of an IoU objective,
        where gradient-free line searches such as Powell jump to the bounds).  Returns [(score, p)] best first."""
        W, H = self.W, self.H
        cx, cy = (W - 1) / 2, (H - 1) / 2
        starts = []
        for yaw in np.deg2rad(np.arange(0, 360, yaw_step)):
            R = R_cam_to_world(yaw)
            f = f0_rel * W
            off = np.array([(self.mask_centroid[0] - cx) / f * h0, (self.mask_centroid[1] - cy) / f * h0, 0.0])
            C0 = np.array([ctr[0], ctr[1], h0]) - R @ off
            p = np.array([C0[0] - ctr[0], C0[1] - ctr[1], h0, yaw, 0.0, 0.0, f0_rel])
            starts.append((-self.score(p, ctr), p))
        starts.sort(key=lambda x: x[0])
        lo = np.array([-60, -60, h0 * 0.6, -10, -0.25, -0.25, f0_rel * 0.8])
        hi = np.array([60, 60, h0 * 1.6, 10, 0.25, 0.25, f0_rel * 1.25])
        free = np.array([1, 1, 1, 1, 1, 1, 1 if fit_f else 0], bool)
        steps0 = np.array([2.0, 2.0, 1.0, 0.087, 0.02, 0.02, 0.01])
        steps_min = np.array([0.04, 0.04, 0.02, 0.0007, 0.0003, 0.0003, 0.0003])
        outs = []
        for s0, p0 in starts[:n_start]:
            p, best = p0.copy(), -s0
            st = steps0.copy()
            n_eval = 0
            while n_eval < 4000:
                improved = False
                for i in np.nonzero(free)[0]:
                    for sgn in (1.0, -1.0):
                        q = p.copy()
                        q[i] = np.clip(q[i] + sgn * st[i], lo[i], hi[i])
                        if q[i] == p[i]:
                            continue
                        sc = self.score(q, ctr)
                        n_eval += 1
                        if sc > best + 1e-9:
                            p, best, improved = q, sc, True
                            break
                if not improved:
                    st = st * 0.5
                    if np.all(st[free] < steps_min[free]):
                        break
            outs.append((best, p))
        outs.sort(key=lambda x: -x[0])
        return outs


def effective_names(reg: dict, folder_suffixes: list[str]) -> dict[str, str]:
    """{label name per details.txt -> name of the item the label's MASK really shows}.  The registration tried every permutation of the item meshes over the labels when the details.txt assignment fitted
    badly (`label_assignment_changed`); `reg["mesh_folders"][label]` is the mesh group that fitted that label's mask.  The true name of the mask is the name whose own folders are that group
    (e.g. Meal18/60: the mask called 'croissant' is the apple).  Identity when the assignment was not changed."""
    names = list(reg["names"])
    if not reg.get("label_assignment_changed"):
        return {n: n for n in names}
    own = {n: sorted(match_label_to_folders(n, folder_suffixes)) for n in names}
    out = {}
    for n in names:
        grp = sorted(reg["mesh_folders"][n])
        hit = [m for m in names if own[m] == grp]
        out[n] = hit[0] if len(hit) == 1 else n
    return out
