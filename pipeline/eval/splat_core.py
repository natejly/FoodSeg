"""splatfuse core (docs/SPLAT_FUSION.md): a LiDAR-depth-supervised Gaussian splat of one scan with the camera poses FIXED.

The splat is a second representation of the SAME captured views (RGB 1920 x 1440, LiDAR depth 256 x 192 + confidence, poses).  Nothing here optimises poses or the metric scale: the poses are the shipped
refined poses, the geometry is pulled to the LiDAR depth by a confidence-weighted Huber loss, the photometry by L1 + SSIM on the RGB frames.

  Splat    parameters (means, quats, log scales, logit opacities, SH) + render() (gsplat 1.5.3 `rasterization_2dgs` surfels, or `rasterization` 3DGS) + npz save / load.
  Views    frames of a scan (train / held-out split), depth + conf + K + poses, RGB at the training resolution, ROI masks.
  fit()    initialisation from the fused LiDAR cloud of the TRAIN frames (held-out frames are never read), Adam + gsplat DefaultStrategy densification.
  evaluate_heldout()  PSNR / SSIM / LPIPS (ROI pixels) and depth error against the raw LiDAR and (synthetic) the clean GT depth, overall / food / food edge / plate.

Camera conventions: ARKit c2w poses (y up); OpenCV camera-to-world is `T_arkit @ diag(1, -1, -1, 1)`; gsplat wants the world-to-camera view matrix of the OpenCV camera.
"""
from __future__ import annotations

import json
import time
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from eval import gsr_common as C

C0 = 0.28209479177387814


# ----------------------------------------------------------------------------------------------- configuration
@dataclass
class Cfg:
    kind: str = "2dgs"             # "2dgs" (surfels, gsplat rasterization_2dgs) | "3dgs"
    vox: float = 0.002             # initialisation voxel (m) of the fused LiDAR cloud
    half_xz: float = 0.24          # ROI box half side about the dish centre (m); y from the table - below to the table + above
    below: float = 0.03
    above: float = 0.12
    iters: int = 3000
    train_scale: float = 0.5       # RGB training resolution relative to the 1920 x 1440 frame
    views_per_it: int = 2
    sh_degree: int = 0
    w_l1: float = 0.8
    w_ssim: float = 0.2
    w_depth: float = 4.0           # weight of the Huber loss on (rendered - LiDAR depth) / depth_sigma
    depth_sigma: float = 0.003     # m
    min_conf: int = 1              # LiDAR pixels below this confidence get no depth loss; conf 1 counts 0.5, conf 2 counts 1
    edge_tol: float = 0.008        # 3 x 3 depth range above which a LiDAR pixel is treated as a depth edge (no depth loss)
    w_normal: float = 0.05         # 2DGS: rendered normal vs normal of the rendered depth
    w_dist: float = 0.01           # 2DGS: depth distortion
    normal_start: int = 500
    dist_start: int = 500
    lr_means: float = 2e-4
    lr_means_final: float = 2e-6
    lr_scales: float = 5e-3
    lr_quats: float = 1e-3
    lr_opac: float = 5e-2
    lr_sh0: float = 2.5e-3
    lr_shn: float = 2.5e-3 / 20
    init_scale_vox: float = 0.7    # initial surfel std in voxels
    init_opacity: float = 0.7
    scene_scale: float = 0.3       # normaliser of the strategy's scale thresholds (m)
    grow_grad2d: float = 2e-4
    grow_scale3d: float = 0.01
    prune_opa: float = 0.005
    prune_scale3d: float = 0.04    # strategy prunes Gaussians larger than this x scene_scale (12 mm)
    w_scale: float = 0.1           # hinge penalty on the largest surfel scale above scale_max (stops streaks at the ROI border, where no pixel constrains them)
    scale_max: float = 0.006       # m
    crop_margin: float = 0.01      # after the fit: drop Gaussians whose centre is outside the ROI box + margin, or whose largest scale > final_scale_max, or opacity < final_opacity_min
    final_scale_max: float = 0.015
    final_opacity_min: float = 0.02
    refine_start: int = 300
    refine_stop: int = 2400
    refine_every: int = 100
    max_gaussians: int = 1_500_000
    seed: int = 0
    holdout: tuple = (3, 9, 15, 21)   # held-out frame POSITIONS of a 24-frame scan
    n_train_real: int = 24


def cfg_from(over: dict | None) -> Cfg:
    c = Cfg()
    for k, v in (over or {}).items():
        if not hasattr(c, k):
            raise KeyError(k)
        setattr(c, k, tuple(v) if k == "holdout" else v)
    return c


# ----------------------------------------------------------------------------------------------- poses / frames
def shipped_poses(scan_dir, refit_dir) -> np.ndarray:
    """ARKit c2w poses (frames.jsonl order) the shipped pipeline fuses: the stored pose_refine output when its gate accepted, else the exported poses."""
    sd = Path(scan_dir)
    rows = [json.loads(ln) for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()]
    E = np.array([r["transform"] for r in rows], float)
    f = Path(refit_dir) / f"{sd.name}.npz"
    if not f.exists():
        raise FileNotFoundError(f)
    z = np.load(f, allow_pickle=False)
    info = json.loads(str(z["info"]))
    if info.get("mode") == "refine" and len(z["refined"]) == len(E):
        return np.asarray(z["refined"], float)
    return E


def split_positions(n_all: int, cfg: Cfg) -> tuple[list[int], list[int]]:
    """(train positions, held-out positions) in frames.jsonl order.  A 24-frame scan: the held-out positions cfg.holdout, the rest train.  A longer (real) scan: 24 evenly spaced frames train, the
    frame midway between train frames 3, 9, 15, 21 held out (never a train frame)."""
    if n_all <= 24:
        ho = [p for p in cfg.holdout if p < n_all]
        return [p for p in range(n_all) if p not in ho], ho
    pos = C.subset_indices(n_all, cfg.n_train_real)
    ho = [(pos[k] + pos[k + 1]) // 2 for k in cfg.holdout if k + 1 < len(pos)]
    return [p for p in pos if p not in ho], ho


@dataclass
class Views:
    root: Path
    positions: list           # positions in frames.jsonl
    index: list               # frame indices
    K: np.ndarray             # (n,3,3) intrinsics of the full-resolution RGB
    T_cv: np.ndarray          # (n,4,4) OpenCV camera-to-world
    depth: np.ndarray         # (n,dh,dw) m, 0 = none
    conf: np.ndarray          # (n,dh,dw)
    rgb_size: tuple
    depth_size: tuple


def load_views(scan_dir, poses: np.ndarray, positions: list[int]) -> Views:
    sd = Path(scan_dir)
    rows = [json.loads(ln) for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()]
    K, T, dep, cf, idx = [], [], [], [], []
    for p in positions:
        r = rows[p]
        i, h, w = int(r["index"]), int(r["depthHeight"]), int(r["depthWidth"])
        K.append(np.array(r["intrinsics"], float))
        T.append(np.array(poses[p], float) @ C.CV)
        z = np.fromfile(sd / "depth" / f"{i:06d}.f32", dtype="<f4").reshape(h, w)
        dep.append(np.where(np.isfinite(z), z, 0.0).astype(np.float32))
        q = sd / "conf" / f"{i:06d}.u8"
        cf.append(np.fromfile(q, dtype=np.uint8).reshape(h, w) if q.exists() else np.full((h, w), 2, np.uint8))
        idx.append(i)
    return Views(sd, list(positions), idx, np.array(K), np.array(T), np.array(dep), np.array(cf), (int(rows[0]["imageWidth"]), int(rows[0]["imageHeight"])), (int(rows[0]["depthWidth"]), int(rows[0]["depthHeight"])))


def read_rgb(root: Path, index: int, size: tuple | None = None) -> np.ndarray:
    """RGB frame as float32 (h,w,3) in [0,1], resized (area) to size = (w, h)."""
    import cv2
    from PIL import Image
    im = np.asarray(Image.open(Path(root) / "rgb" / f"{index:06d}.jpg").convert("RGB"))
    if size is not None and (im.shape[1], im.shape[0]) != tuple(size):
        im = cv2.resize(im, tuple(size), interpolation=cv2.INTER_AREA)
    return im.astype(np.float32) / 255.0


def scaled_K(K: np.ndarray, full_size: tuple, size: tuple) -> np.ndarray:
    """Intrinsics of the full-resolution image rescaled to `size` = (w, h) (rows scaled; pixel centres at +0.5)."""
    K = np.array(K, float).copy()
    K[..., 0, :] *= size[0] / full_size[0]
    K[..., 1, :] *= size[1] / full_size[1]
    return K


def roi_masks(v: Views, lo: np.ndarray, hi: np.ndarray, min_conf: int = 1, grow: int = 2) -> np.ndarray:
    """(n,dh,dw) bool: LiDAR pixels whose point lies inside the ROI box (valid, conf >= min_conf), dilated by `grow` depth pixels.  RGB loss / metrics use it (nearest-neighbour upsampled)."""
    from scipy.ndimage import binary_dilation
    out = np.zeros(v.depth.shape, bool)
    for k in range(len(v.index)):
        Kd = C.depth_intrinsics(v.K[k], v.rgb_size, v.depth_size)
        h, w = v.depth[k].shape
        vv, uu = np.mgrid[0:h, 0:w]
        z = v.depth[k].astype(np.float64)
        ok = (z > 0.05) & (z < 1.5) & (v.conf[k] >= min_conf)
        x = (uu + 0.5 - Kd[0, 2]) * z / Kd[0, 0]
        y = (vv + 0.5 - Kd[1, 2]) * z / Kd[1, 1]
        P = np.stack([x, y, z], -1) @ v.T_cv[k][:3, :3].T + v.T_cv[k][:3, 3]
        ins = ok & (P >= lo).all(-1) & (P <= hi).all(-1)
        out[k] = binary_dilation(ins, iterations=grow) if grow else ins
    return out


def upsample_mask(m: np.ndarray, size: tuple) -> np.ndarray:
    import cv2
    return np.stack([cv2.resize(x.astype(np.uint8), tuple(size), interpolation=cv2.INTER_NEAREST) > 0 for x in m])


# ----------------------------------------------------------------------------------------------- the splat
def quat_from_normal(n):
    """wxyz quaternions rotating +z onto the unit normals n (N,3) (torch)."""
    import torch
    z = torch.zeros_like(n)
    z[:, 2] = 1.0
    c = (z * n).sum(1, keepdim=True)
    ax = torch.cross(z, n, dim=1)
    q = torch.cat([1.0 + c, ax], 1)
    flip = q[:, 0] < 1e-6
    q[flip] = torch.tensor([0.0, 1.0, 0.0, 0.0], device=n.device, dtype=n.dtype)
    return q / q.norm(dim=1, keepdim=True)


def viewmats(T_cv, device):
    """(n,4,4) world-to-camera view matrices of OpenCV c2w poses."""
    import torch
    T = torch.as_tensor(np.asarray(T_cv, np.float32), device=device)
    R, t = T[:, :3, :3], T[:, :3, 3]
    V = torch.eye(4, device=device).repeat(len(T), 1, 1)
    V[:, :3, :3] = R.transpose(1, 2)
    V[:, :3, 3] = -torch.einsum("vji,vj->vi", R, t)
    return V


class Splat:
    """Gaussians + renderer.  Parameters are torch tensors on `device`: means (N,3), quats (N,4) wxyz (not normalised), log_scales (N,3), logit_opac (N,), sh0 (N,1,3), shn (N,K-1,3) or None."""

    def __init__(self, means, quats, log_scales, logit_opac, sh0, shn, kind: str, sh_degree: int, device: str = "cuda"):
        import torch
        self.kind, self.sh_degree, self.device = kind, int(sh_degree), device
        f = lambda x: None if x is None else torch.as_tensor(np.asarray(x) if not hasattr(x, "to") else x, dtype=torch.float32, device=device)       # noqa: E731
        self.means, self.quats, self.log_scales, self.logit_opac, self.sh0, self.shn = f(means), f(quats), f(log_scales), f(logit_opac), f(sh0), f(shn)

    def __len__(self):
        return int(self.means.shape[0])

    # ---- io
    def save(self, path, meta: dict | None = None):
        d = {"means": self.means, "quats": self.quats, "log_scales": self.log_scales, "logit_opac": self.logit_opac, "sh0": self.sh0}
        if self.shn is not None:
            d["shn"] = self.shn
        arr = {k: v.detach().cpu().numpy().astype(np.float32) for k, v in d.items()}
        np.savez_compressed(path, kind=np.array(self.kind), sh_degree=np.array(self.sh_degree), meta=np.array(json.dumps(meta or {}, default=float)), **arr)

    @classmethod
    def load(cls, path, device: str = "cuda") -> "Splat":
        z = np.load(path, allow_pickle=False)
        return cls(z["means"], z["quats"], z["log_scales"], z["logit_opac"], z["sh0"], z["shn"] if "shn" in z.files else None, str(z["kind"]), int(z["sh_degree"]), device)

    def meta(self, path) -> dict:
        return json.loads(str(np.load(path, allow_pickle=False)["meta"]))

    def subset(self, mask) -> "Splat":
        import torch
        m = mask.to(self.device) if hasattr(mask, "to") else torch.as_tensor(np.asarray(mask), device=self.device)
        return Splat(self.means[m], self.quats[m], self.log_scales[m], self.logit_opac[m], self.sh0[m], None if self.shn is None else self.shn[m], self.kind, self.sh_degree, self.device)

    # ---- rendering
    def colours(self):
        import torch
        return self.sh0 if self.shn is None else torch.cat([self.sh0, self.shn], 1)

    def opacities(self):
        import torch
        return torch.sigmoid(self.logit_opac)

    def render(self, T_cv, K, size, mode: str = "RGB+ED", grad: bool = False, params: dict | None = None, absgrad: bool = False, distloss: bool = False, near: float = 0.03, far: float = 3.0):
        """Render cameras T_cv (n,4,4 OpenCV c2w) with intrinsics K (n,3,3 for `size` = (w,h)).  -> dict rgb (n,h,w,3) [clamped 0..1, no background], alpha (n,h,w), depth (n,h,w) expected depth
        (0 where alpha ~ 0; RGB+ED), normal (n,h,w,3) and surf_normal / dist (2dgs), median depth (2dgs), meta."""
        import torch
        from gsplat.rendering import rasterization, rasterization_2dgs
        p = params if params is not None else {"means": self.means, "quats": self.quats, "scales": self.log_scales, "opacities": self.logit_opac, "sh0": self.sh0, "shn": self.shn}
        cols = p["sh0"] if p.get("shn") is None else torch.cat([p["sh0"], p["shn"]], 1)
        V = viewmats(T_cv, self.device)
        Kt = torch.as_tensor(np.asarray(K, np.float32), device=self.device)
        w, h = int(size[0]), int(size[1])
        with torch.set_grad_enabled(grad):
            q = torch.nn.functional.normalize(p["quats"], dim=1)
            sc = torch.exp(p["scales"])
            op = torch.sigmoid(p["opacities"])
            if self.kind == "2dgs":
                cols = cols[None].expand(V.shape[0], *cols.shape)                          # gsplat 1.5.3 2DGS wants per-camera colours [C, N, ...]
                rc, alpha, rn, sn, dist, med, meta = rasterization_2dgs(p["means"], q, sc, op, cols, V, Kt, w, h, near_plane=near, far_plane=far, sh_degree=self.sh_degree, render_mode=mode, absgrad=absgrad, distloss=distloss)
                out = {"normal": rn, "surf_normal": sn, "dist": dist, "median": med}
            else:
                rc, alpha, meta = rasterization(p["means"], q, sc, op, cols, V, Kt, w, h, near_plane=near, far_plane=far, sh_degree=self.sh_degree, render_mode=mode, absgrad=absgrad, rasterize_mode="classic")
                out = {}
        out.update(rgb=rc[..., :3].clamp(0, 1), alpha=alpha[..., 0], meta=meta)
        if "ED" in mode:
            out["depth"] = rc[..., 3]
        return out


# ----------------------------------------------------------------------------------------------- initialisation
def init_cloud(v: Views, rgb: list, lo, hi, cfg: Cfg):
    """Voxel-averaged LiDAR points (world), camera-facing normals (smoothed depth), colours (from the training-resolution RGB), inside the ROI box.  Frames: the views given (TRAIN only)."""
    import cv2
    pts, nrm, col = [], [], []
    for k in range(len(v.index)):
        Kd = C.depth_intrinsics(v.K[k], v.rgb_size, v.depth_size)
        h, w = v.depth[k].shape
        z = v.depth[k].astype(np.float64)
        ok = (z > 0.05) & (z < 1.5) & (v.conf[k] >= cfg.min_conf)
        zs = np.where(ok, z, np.nan)
        # smooth the depth only for the normal (3 x 3 median of valid neighbours)
        zf = cv2.GaussianBlur(np.where(ok, z, 0.0), (0, 0), 1.0) / np.maximum(cv2.GaussianBlur(ok.astype(np.float64), (0, 0), 1.0), 1e-6)
        vv, uu = np.mgrid[0:h, 0:w]
        x = (uu + 0.5 - Kd[0, 2]) * zf / Kd[0, 0]
        y = (vv + 0.5 - Kd[1, 2]) * zf / Kd[1, 1]
        Pc = np.stack([x, y, zf], -1)
        dx = Pc[1:-1, 2:] - Pc[1:-1, :-2]
        dy = Pc[2:, 1:-1] - Pc[:-2, 1:-1]
        n = np.cross(dx, dy)
        n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)
        n = np.where(n[..., 2:3] > 0, -n, n)                                            # face the camera (-z in camera coordinates)
        edge = np.zeros((h, w), bool)
        zz = np.where(ok, z, np.nan)
        pad = np.pad(zz, 1, mode="edge")
        nb = np.stack([pad[a:a + h, b:b + w] for a in range(3) for b in range(3)])
        with np.errstate(invalid="ignore"):
            rng = np.nanmax(nb, 0) - np.nanmin(nb, 0)
        edge = ~np.isfinite(rng) | (rng > cfg.edge_tol)
        keep = ok[1:-1, 1:-1] & ~edge[1:-1, 1:-1]
        R, t = v.T_cv[k][:3, :3], v.T_cv[k][:3, 3]
        Pw = (np.stack([(uu + 0.5 - Kd[0, 2]) * z / Kd[0, 0], (vv + 0.5 - Kd[1, 2]) * z / Kd[1, 1], z], -1))[1:-1, 1:-1] @ R.T + t
        Nw = n @ R.T
        keep &= (Pw >= lo).all(-1) & (Pw <= hi).all(-1)
        img = rgb[k]
        rh, rw = img.shape[:2]
        ui = np.clip(((uu[1:-1, 1:-1] + 0.5) / w * rw).astype(int), 0, rw - 1)
        vi = np.clip(((vv[1:-1, 1:-1] + 0.5) / h * rh).astype(int), 0, rh - 1)
        pts.append(Pw[keep]), nrm.append(Nw[keep]), col.append(img[vi, ui][keep])
    P, N, Cc = np.concatenate(pts), np.concatenate(nrm), np.concatenate(col)
    key = np.floor((P - lo) / cfg.vox).astype(np.int64)
    dims = key.max(0) + 1
    lin = (key[:, 0] * dims[1] + key[:, 1]) * dims[2] + key[:, 2]
    uniq, inv = np.unique(lin, return_inverse=True)
    cnt = np.bincount(inv).astype(np.float64)
    mean = np.stack([np.bincount(inv, P[:, i]) for i in range(3)], 1) / cnt[:, None]
    nm = np.stack([np.bincount(inv, N[:, i]) for i in range(3)], 1)
    nm /= np.maximum(np.linalg.norm(nm, axis=1, keepdims=True), 1e-12)
    cm = np.stack([np.bincount(inv, Cc[:, i]) for i in range(3)], 1) / cnt[:, None]
    return mean.astype(np.float32), nm.astype(np.float32), cm.astype(np.float32)


# ----------------------------------------------------------------------------------------------- losses
def ssim(a, b, win=11, sigma=1.5):
    """Mean SSIM of (N,3,H,W) images."""
    import torch
    import torch.nn.functional as F
    g = torch.arange(win, device=a.device, dtype=a.dtype) - win // 2
    g = torch.exp(-g ** 2 / (2 * sigma ** 2))
    g = g / g.sum()
    k = (g[:, None] * g[None, :])[None, None].repeat(3, 1, 1, 1)
    cv = lambda x: F.conv2d(x, k, padding=win // 2, groups=3)                           # noqa: E731
    mu_a, mu_b = cv(a), cv(b)
    va, vb, cab = cv(a * a) - mu_a ** 2, cv(b * b) - mu_b ** 2, cv(a * b) - mu_a * mu_b
    c1, c2 = 0.01 ** 2, 0.03 ** 2
    return (((2 * mu_a * mu_b + c1) * (2 * cab + c2)) / ((mu_a ** 2 + mu_b ** 2 + c1) * (va + vb + c2)))


def depth_edge_free(depth: np.ndarray, conf: np.ndarray, cfg: Cfg) -> tuple[np.ndarray, np.ndarray]:
    """(valid, weight) at the depth grid: valid = depth in range and conf >= min_conf and not a depth edge; weight 1 for conf 2, 0.5 for conf 1."""
    n, h, w = depth.shape
    ok = (depth > 0.05) & (depth < 1.5) & (conf >= cfg.min_conf)
    zz = np.where(ok, depth, np.nan)
    pad = np.pad(zz, ((0, 0), (1, 1), (1, 1)), mode="edge")
    nb = np.stack([pad[:, a:a + h, b:b + w] for a in range(3) for b in range(3)])
    with np.errstate(invalid="ignore"):
        rng = np.nanmax(nb, 0) - np.nanmin(nb, 0)
    valid = ok & np.isfinite(rng) & (rng < cfg.edge_tol)
    wt = np.where(conf >= 2, 1.0, 0.5) * valid
    return valid, wt.astype(np.float32)


# ----------------------------------------------------------------------------------------------- fit
def fit(scan_dir, poses: np.ndarray, cfg: Cfg, device: str = "cuda", log=print, with_state: bool = False):
    """Fit a splat to the TRAIN frames of a scan.  -> (Splat, info dict).  info: n_train, n_heldout, positions, box, hist, seconds, n_gaussians, gpu_mb."""
    import torch
    import torch.nn.functional as F
    from gsplat.strategy import DefaultStrategy

    t0 = time.time()
    torch.manual_seed(cfg.seed)
    rng = np.random.default_rng(cfg.seed)
    sd = Path(scan_dir)
    n_all = len(poses)
    tr, ho = split_positions(n_all, cfg)
    vt = load_views(sd, poses, tr)
    W, H = vt.rgb_size
    rw, rh = int(round(W * cfg.train_scale)), int(round(H * cfg.train_scale))
    sc_like = C.SceneData(sd, vt.index, vt.K, vt.T_cv @ C.CV, vt.depth, vt.conf, vt.rgb_size, vt.depth_size)
    lo, hi, binfo = C.analysis_box(sc_like, half_xz=cfg.half_xz, below=cfg.below, above=cfg.above)
    rgb = [read_rgb(sd, i, (rw, rh)) for i in vt.index]
    P0, N0, C0c = init_cloud(vt, rgb, lo, hi, cfg)
    m = len(P0)
    log(f"init {m} surfels from {len(tr)} train frames; box y_table {binfo['y_table']:.3f}")
    dev = device
    f32 = dict(dtype=torch.float32, device=dev)
    q0 = quat_from_normal(torch.tensor(N0, **f32))
    s0 = float(np.log(cfg.init_scale_vox * cfg.vox))
    ls = torch.full((m, 3), s0, **f32)
    ls[:, 2] = float(np.log(1e-4)) if cfg.kind == "2dgs" else float(np.log(0.35 * cfg.init_scale_vox * cfg.vox))
    params = torch.nn.ParameterDict({
        "means": torch.nn.Parameter(torch.tensor(P0, **f32)),
        "quats": torch.nn.Parameter(q0),
        "scales": torch.nn.Parameter(ls),
        "opacities": torch.nn.Parameter(torch.full((m,), float(np.log(cfg.init_opacity / (1 - cfg.init_opacity))), **f32)),
        "sh0": torch.nn.Parameter(((torch.tensor(C0c, **f32).clamp(0.02, 0.98) - 0.5) / C0)[:, None, :]),
    })
    nk = (cfg.sh_degree + 1) ** 2 - 1
    if nk > 0:
        params["shn"] = torch.nn.Parameter(torch.zeros(m, nk, 3, **f32))
    lrs = {"means": cfg.lr_means, "quats": cfg.lr_quats, "scales": cfg.lr_scales, "opacities": cfg.lr_opac, "sh0": cfg.lr_sh0, "shn": cfg.lr_shn}
    opts = {k: torch.optim.Adam([{"params": params[k], "lr": lrs[k], "name": k}], eps=1e-15) for k in params.keys()}
    strat = DefaultStrategy(prune_opa=cfg.prune_opa, grow_grad2d=cfg.grow_grad2d, grow_scale3d=cfg.grow_scale3d, prune_scale3d=cfg.prune_scale3d, refine_start_iter=cfg.refine_start, refine_stop_iter=cfg.refine_stop,
                            refine_every=cfg.refine_every, reset_every=10 ** 9, key_for_gradient="gradient_2dgs" if cfg.kind == "2dgs" else "means2d", verbose=False)
    strat.check_sanity(params, opts)
    state = strat.initialize_state(scene_scale=cfg.scene_scale)

    spl = Splat(params["means"], params["quats"], params["scales"], params["opacities"], params["sh0"], params.get("shn"), cfg.kind, cfg.sh_degree, dev)
    Kr = torch.as_tensor(scaled_K(vt.K, vt.rgb_size, (rw, rh)).astype(np.float32), device=dev)
    Kd = torch.as_tensor(scaled_K(vt.K, vt.rgb_size, vt.depth_size).astype(np.float32), device=dev)
    roi = torch.as_tensor(upsample_mask(roi_masks(vt, lo, hi, cfg.min_conf), (rw, rh)), device=dev)
    valid, wt = depth_edge_free(vt.depth, vt.conf, cfg)
    depth_t = torch.as_tensor(vt.depth, device=dev)
    wt_t = torch.as_tensor(wt, device=dev)
    rgb_t = torch.as_tensor(np.stack(rgb), device=dev)
    V_all = viewmats(vt.T_cv, dev)
    n = len(tr)
    torch.cuda.reset_peak_memory_stats()
    hist = []
    for it in range(cfg.iters):
        lr_m = cfg.lr_means * (cfg.lr_means_final / cfg.lr_means) ** (it / max(cfg.iters - 1, 1))
        opts["means"].param_groups[0]["lr"] = lr_m
        sel = torch.as_tensor(rng.choice(n, size=min(cfg.views_per_it, n), replace=False), device=dev)
        p = {k: params[k] for k in params.keys()}
        p.setdefault("shn", None)
        from gsplat.rendering import rasterization, rasterization_2dgs
        cols = p["sh0"] if p["shn"] is None else torch.cat([p["sh0"], p["shn"]], 1)
        q = F.normalize(p["quats"], dim=1)
        sc = torch.exp(p["scales"])
        op = torch.sigmoid(p["opacities"])
        if cfg.kind == "2dgs":
            cols = cols[None].expand(len(sel), *cols.shape)
            rc, alpha, rn, sn, dist, med, info = rasterization_2dgs(p["means"], q, sc, op, cols, V_all[sel], Kr[sel], rw, rh, near_plane=0.03, far_plane=3.0, sh_degree=cfg.sh_degree, render_mode="RGB",
                                                                    distloss=False)
        else:
            rc, alpha, info = rasterization(p["means"], q, sc, op, cols, V_all[sel], Kr[sel], rw, rh, near_plane=0.03, far_plane=3.0, sh_degree=cfg.sh_degree, render_mode="RGB", rasterize_mode="classic", packed=False)
        if it < cfg.refine_stop:
            strat.step_pre_backward(params, opts, state, it, info)
        img = rc.clamp(0, 1)
        gt = rgb_t[sel]
        mk = roi[sel][..., None].float()
        denom = mk.sum().clamp(min=1.0) * 3.0
        l1 = ((img - gt).abs() * mk).sum() / denom
        ss = ssim((img * mk).permute(0, 3, 1, 2), (gt * mk).permute(0, 3, 1, 2))
        l_ssim = 1.0 - (ss.mean(1, keepdim=True) * mk.permute(0, 3, 1, 2)).sum() / mk.sum().clamp(min=1.0)
        loss = cfg.w_l1 * l1 + cfg.w_ssim * l_ssim
        rec = {"it": it, "l1": float(l1.detach()), "ssim": float(1 - l_ssim.detach())}
        if cfg.w_depth > 0 or (cfg.kind == "2dgs" and (cfg.w_normal > 0 or cfg.w_dist > 0)):
            if cfg.kind == "2dgs":
                od = rasterization_2dgs(p["means"], q, sc, op, cols, V_all[sel], Kd[sel], vt.depth_size[0], vt.depth_size[1], near_plane=0.03, far_plane=3.0, sh_degree=cfg.sh_degree, render_mode="RGB+ED",
                                        distloss=True)
                col_d, alpha_d, rnorm, snorm, dist, _, _ = od
            else:
                col_d, alpha_d, _ = rasterization(p["means"], q, sc, op, cols, V_all[sel], Kd[sel], vt.depth_size[0], vt.depth_size[1], near_plane=0.03, far_plane=3.0, sh_degree=cfg.sh_degree,
                                                  render_mode="RGB+ED", rasterize_mode="classic", packed=False)
            dep = col_d[..., 3]
            a = (alpha_d[..., 0] > 0.3).float()
            r = (dep - depth_t[sel]) / cfg.depth_sigma
            hub = torch.where(r.abs() < 1, 0.5 * r * r, r.abs() - 0.5)
            w = wt_t[sel] * a
            ldep = (hub * w).sum() / wt_t[sel].sum().clamp(min=1.0)
            loss = loss + cfg.w_depth * ldep
            rec["depth_huber"] = float(ldep.detach())
            if cfg.kind == "2dgs":
                if it >= cfg.normal_start and cfg.w_normal > 0:
                    ln = ((1.0 - (rnorm * snorm).sum(-1)) * a).sum() / a.sum().clamp(min=1.0)
                    loss = loss + cfg.w_normal * ln
                if it >= cfg.dist_start and cfg.w_dist > 0:
                    loss = loss + cfg.w_dist * dist.mean()
        if cfg.w_scale > 0:
            mx = params["scales"][:, :2].max(1).values if cfg.kind == "2dgs" else params["scales"].max(1).values
            loss = loss + cfg.w_scale * torch.relu(mx - float(np.log(cfg.scale_max))).mean()
        for o in opts.values():
            o.zero_grad(set_to_none=True)
        loss.backward()
        if it < cfg.refine_stop:
            if len(params["means"]) > cfg.max_gaussians:
                strat.refine_stop_iter = it                                             # stop growing, keep optimising
            strat.step_post_backward(params, opts, state, it, info)
        for o in opts.values():
            o.step()
        if it % 250 == 0 or it == cfg.iters - 1:
            rec.update(loss=float(loss.detach()), n=len(params["means"]), t=round(time.time() - t0, 1))
            hist.append(rec)
            log(rec)
    spl = Splat(params["means"].detach(), params["quats"].detach(), params["scales"].detach(), params["opacities"].detach(), params["sh0"].detach(),
                params["shn"].detach() if "shn" in params.keys() else None, cfg.kind, cfg.sh_degree, dev)
    n_before = len(spl)
    lo_t, hi_t = torch.tensor(lo - cfg.crop_margin, **f32), torch.tensor(hi + cfg.crop_margin, **f32)
    smax = (spl.log_scales[:, :2] if cfg.kind == "2dgs" else spl.log_scales).max(1).values
    keep = ((spl.means >= lo_t) & (spl.means <= hi_t)).all(1) & (smax <= float(np.log(cfg.final_scale_max))) & (spl.opacities() >= cfg.final_opacity_min)
    spl = spl.subset(keep)
    info = {"n_train": len(tr), "n_heldout": len(ho), "train_positions": tr, "heldout_positions": ho, "box": {"lo": lo.tolist(), "hi": hi.tolist(), **binfo}, "hist": hist, "seconds": time.time() - t0,
            "n_gaussians": len(spl), "n_before_crop": n_before, "n_init": m, "gpu_mb": float(torch.cuda.max_memory_allocated() / 2 ** 20), "cfg": asdict(cfg), "train_size": [rw, rh]}
    return spl, info


# ----------------------------------------------------------------------------------------------- evaluation
_LPIPS = {}


def lpips_fn(device):
    if "m" not in _LPIPS:
        try:
            import lpips
            _LPIPS["m"] = lpips.LPIPS(net="alex", verbose=False).to(device).eval()
        except Exception as e:                                                               # noqa: BLE001
            _LPIPS["m"] = None
            _LPIPS["err"] = repr(e)[:200]
    return _LPIPS["m"]


def psnr_masked(a: np.ndarray, b: np.ndarray, m: np.ndarray) -> float:
    d = ((a - b) ** 2)[m].mean()
    return float(-10 * np.log10(max(d, 1e-12)))


def region_masks(src: Path, index: int, dsize: tuple) -> dict:
    """Food / food edge / plate-interior / all masks at the depth grid from the GT masks of the source scan (synthetic scans only)."""
    from PIL import Image
    from scipy.ndimage import binary_dilation, binary_erosion
    w, h = dsize

    def rd(sub):
        p = Path(src) / "gt" / sub / f"{index:06d}.png"
        return np.asarray(Image.open(p).resize((w, h), Image.NEAREST)) if p.exists() else None
    food, cont = rd("masks"), rd("container")
    food = (food > 0) if food is not None else np.zeros((h, w), bool)
    cont = (cont > 0) if cont is not None else np.zeros((h, w), bool)
    edge = binary_dilation(food, iterations=2) & ~binary_erosion(food, iterations=2)
    plate = binary_erosion(cont & ~binary_dilation(food, iterations=3), iterations=2)
    return {"food": food, "edge": edge, "plate": plate, "dish": cont, "all": np.ones((h, w), bool)}


@np.errstate(invalid="ignore")
def _stats(e: np.ndarray) -> dict:
    return {"med_abs_mm": float(np.median(np.abs(e))) if len(e) else float("nan"), "mean_abs_mm": float(np.mean(np.abs(e))) if len(e) else float("nan"), "bias_mm": float(np.median(e)) if len(e) else float("nan"),
            "p90_abs_mm": float(np.percentile(np.abs(e), 90)) if len(e) else float("nan"), "n": int(len(e))}


def src_of(sd: Path) -> Path:
    """The unperturbed source scan of a (possibly nested) variant: its gt/ holds the GT masks and the clean depth (DEV scans are their own source)."""
    d = Path(sd)
    for _ in range(8):
        m = d / "variant_meta.json"
        if not m.exists():
            return d
        d = Path(json.loads(m.read_text())["source"])
    return d


def evaluate_heldout(spl: Splat, scan_dir, poses: np.ndarray, cfg: Cfg, box: dict, synthetic: bool, full_res: bool = True, device: str = "cuda") -> dict:
    """Held-out frames: PSNR / SSIM / LPIPS at the training resolution (ROI pixels) and PSNR at full resolution; depth error of the rendered depth vs the raw LiDAR and (synthetic) the clean GT depth,
    and the same for the raw LiDAR vs the clean GT (the comparator), by region; rendered / LiDAR depth ratio (metric-scale check)."""
    import torch
    sd = Path(scan_dir)
    _, ho = split_positions(len(poses), cfg)
    v = load_views(sd, poses, ho)
    W, H = v.rgb_size
    rw, rh = int(round(W * cfg.train_scale)), int(round(H * cfg.train_scale))
    lo, hi = np.array(box["lo"]), np.array(box["hi"])
    roi_d = roi_masks(v, lo, hi, cfg.min_conf)
    roi = upsample_mask(roi_d, (rw, rh))
    lp = lpips_fn(device)
    out = {"frames": [], "n": len(ho)}
    acc = {"psnr": [], "ssim": [], "lpips": [], "psnr_full": [], "psnr_obj": [], "psnr_food": []}
    for k, idx in enumerate(v.index):
        Kr = scaled_K(v.K[k:k + 1], v.rgb_size, (rw, rh))
        r = spl.render(v.T_cv[k:k + 1], Kr, (rw, rh), mode="RGB")
        img = r["rgb"][0].cpu().numpy()
        gt = read_rgb(sd, idx, (rw, rh))
        m = roi[k]
        rec = {"index": idx, "psnr": psnr_masked(img, gt, m), "roi_frac": float(m.mean())}
        if synthetic:       # object-only quality: food + dish pixels of the GT masks (the table of some scenes is glass / reflective and dominates the ROI error)
            reg = region_masks(src_of(sd), idx, (rw, rh))
            mo, mf = m & (reg["food"] | reg["dish"]), m & reg["food"]
            if mo.sum() > 100:
                rec["psnr_obj"] = psnr_masked(img, gt, mo)
            if mf.sum() > 100:
                rec["psnr_food"] = psnr_masked(img, gt, mf)
        mk = torch.as_tensor(m, device=device)[None, None].float()
        a = torch.as_tensor(img, device=device).permute(2, 0, 1)[None]
        b = torch.as_tensor(gt, device=device).permute(2, 0, 1)[None]
        rec["ssim"] = float(((ssim(a * mk, b * mk).mean(1, keepdim=True)) * mk).sum() / mk.sum().clamp(min=1))
        if lp is not None:
            with torch.no_grad():
                bg = a * mk + (1 - mk) * b                                            # outside the ROI the render is replaced by the GT: no penalty there
                rec["lpips"] = float(lp(bg * 2 - 1, b * 2 - 1).mean())
        if full_res:
            Kf = scaled_K(v.K[k:k + 1], v.rgb_size, (W, H))
            rf = spl.render(v.T_cv[k:k + 1], Kf, (W, H), mode="RGB")["rgb"][0].cpu().numpy()
            gtf = read_rgb(sd, idx, None)
            mf = upsample_mask(roi_d[k:k + 1], (W, H))[0]
            rec["psnr_full"] = psnr_masked(rf, gtf, mf)
        for key in acc:
            if key in rec:
                acc[key].append(rec[key])
        out["frames"].append(rec)
    out.update({k: float(np.mean(x)) for k, x in acc.items() if x})
    out["lpips_available"] = lp is not None
    # ---- depth
    Kd = scaled_K(v.K, v.rgb_size, v.depth_size)
    src = None
    if synthetic:
        from eval import posefix_harness as Hh
        src = Hh.source_of(sd)
    rd = {"vs_lidar": {}, "vs_clean": {}, "lidar_vs_clean": {}}
    ratio, covg = [], []
    accum: dict = {}
    for k, idx in enumerate(v.index):
        r = spl.render(v.T_cv[k:k + 1], Kd[k:k + 1], v.depth_size, mode="RGB+ED")
        d = r["depth"][0].cpu().numpy()
        al = r["alpha"][0].cpu().numpy()
        z = v.depth[k]
        ok_l = (z > 0.05) & (v.conf[k] >= cfg.min_conf) & (al > 0.5) & (d > 0.05) & roi_d[k]
        e = (d[ok_l] - z[ok_l]) * 1e3
        accum.setdefault("vs_lidar:all", []).append(e)
        ratio.append(float(np.median(d[ok_l] / z[ok_l])) if ok_l.sum() > 50 else float("nan"))
        covg.append(float((al[(z > 0.05) & (v.conf[k] >= cfg.min_conf) & roi_d[k]] > 0.5).mean()))
        if synthetic:
            clean = np.fromfile(Path(src) / "gt/depth_clean" / f"{idx:06d}.f32", dtype="<f4").reshape(z.shape)
            reg = region_masks(src, idx, (z.shape[1], z.shape[0]))
            okc = (clean > 0) & np.isfinite(clean) & roi_d[k]
            for name, mm in reg.items():
                a1 = okc & mm & (al > 0.5) & (d > 0.05)
                accum.setdefault(f"vs_clean:{name}", []).append((d[a1] - clean[a1]) * 1e3)
                a2 = okc & mm & (z > 0.05) & (v.conf[k] >= cfg.min_conf)
                accum.setdefault(f"lidar_vs_clean:{name}", []).append((z[a2] - clean[a2]) * 1e3)
                # paired comparison on the pixels where BOTH have a value
                a3 = a1 & (z > 0.05) & (v.conf[k] >= cfg.min_conf)
                accum.setdefault(f"paired_splat:{name}", []).append((d[a3] - clean[a3]) * 1e3)
                accum.setdefault(f"paired_lidar:{name}", []).append((z[a3] - clean[a3]) * 1e3)
    for key, lst in accum.items():
        e = np.concatenate(lst) if lst else np.zeros(0)
        grp, name = key.split(":")
        out.setdefault("depth", {}).setdefault(grp, {})[name] = _stats(e)
    out["depth_ratio_median"] = float(np.nanmedian(ratio)) if ratio else float("nan")
    out["depth_ratio_per_frame"] = ratio
    out["alpha_coverage_of_lidar_pixels"] = float(np.mean(covg)) if covg else float("nan")
    return out


def scale_check(spl: Splat, v: Views, box: dict, cfg: Cfg, max_pts: int = 60000) -> dict:
    """Metric scale of the splat against the fused LiDAR cloud of the same frames: Umeyama Sim(3) scale between the splat's opaque Gaussian centres and their nearest fused LiDAR points (and the reverse),
    plus the mean nearest distances.  A scale of 0 % means the splat has the LiDAR metric scale."""
    from scipy.spatial import cKDTree
    lo, hi = np.array(box["lo"]), np.array(box["hi"])
    L = []
    for k in range(len(v.index)):
        Kd = C.depth_intrinsics(v.K[k], v.rgb_size, v.depth_size)
        P = C.backproject(v.depth[k], Kd, v.T_cv[k], v.conf[k] >= cfg.min_conf)
        L.append(P[((P >= lo) & (P <= hi)).all(1)][::2])
    L = np.concatenate(L)
    mu = spl.means.detach().cpu().numpy().astype(np.float64)
    op = spl.opacities().detach().cpu().numpy()
    G = mu[(op > 0.5) & ((mu >= lo) & (mu <= hi)).all(1)]
    rng = np.random.default_rng(0)
    G = G[rng.permutation(len(G))[:max_pts]]
    tL = cKDTree(L)
    d, j = tL.query(G)
    k = d < 0.01
    s, R, t = C.umeyama_sim3(G[k], L[j[k]])
    return {"scale_pct": (s - 1.0) * 100.0, "rot_deg": C.rotation_angle_deg(R), "trans_mm": float(np.linalg.norm(t) * 1e3), "mean_nn_mm": float(d[k].mean() * 1e3), "median_nn_mm": float(np.median(d[k]) * 1e3),
            "n_pairs": int(k.sum()), "n_lidar": int(len(L)), "n_gaussians_used": int(len(G))}
