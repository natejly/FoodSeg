"""gsr_gs2d: 2D Gaussian surfel reconstruction (gsplat `rasterization_2dgs`, Apache-2.0, third-party CUDA op) with LiDAR depth supervision and joint pose refinement.

Surfels are initialised from the LiDAR cloud of the initial poses (3 mm voxel grid, normals from the depth map), colours from the RGB frames.  Optimised: positions, orientations, scales, opacities, colours
and one se(3) delta per frame (same parametrisation / gauge handling as gsr_diffvox: world-frame left perturbation about the box centre, rigid re-anchor to the input poses at the end).
Losses: RGB (L1 + SSIM) at a reduced resolution, LiDAR depth (Huber, confidence weighted, at the depth grid), 2DGS normal consistency (rendered normal vs normal from depth) and depth distortion,
weak pose prior.  Output: refined poses and per-frame depth rendered at the LiDAR grid (hybrid with the raw depth where alpha is low or the render disagrees by more than `render_max_dev`).
No densification (the LiDAR cloud is already dense); opacity pruning only at the end.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, asdict

import numpy as np
import torch
import torch.nn.functional as F

from eval import gsr_common as C
from eval import gsr_diffvox as D


@dataclass
class Cfg2:
    vox: float = 0.003
    half_xz: float = 0.24
    iters: int = 3000
    rgb_scale: float = 0.25          # RGB render resolution relative to 1920x1440
    views_per_it: int = 4
    w_rgb: float = 1.0
    w_ssim: float = 0.2
    w_depth: float = 4.0             # on Huber of residual / depth_sigma
    depth_sigma: float = 0.003
    w_normal: float = 0.05
    w_dist: float = 100.0
    w_prior: float = 0.02
    sigma_t: float = 0.01
    sigma_r: float = 0.03
    lr_mean: float = 2e-4
    lr_scale: float = 5e-3
    lr_quat: float = 1e-3
    lr_opac: float = 5e-2
    lr_color: float = 2e-3
    lr_pose_t: float = 3e-4
    lr_pose_r: float = 3e-4
    pose_start: int = 200            # poses frozen for the first iterations (geometry settles first)
    optimise_pose: bool = True
    min_conf: int = 1
    edge_tol: float = 0.008
    anchor: str = "rigid"
    render_max_dev: float = 0.03
    alpha_min: float = 0.5
    init_opacity: float = 0.7
    seed: int = 0


def ssim(a, b, win=11, sigma=1.5):
    """Mean SSIM of (N,3,H,W) images."""
    g = torch.arange(win, device=a.device, dtype=a.dtype) - win // 2
    g = torch.exp(-g ** 2 / (2 * sigma ** 2))
    g = g / g.sum()
    k = (g[:, None] * g[None, :])[None, None].repeat(3, 1, 1, 1)
    cv = lambda x: F.conv2d(x, k, padding=win // 2, groups=3)
    mu_a, mu_b = cv(a), cv(b)
    va, vb, cab = cv(a * a) - mu_a ** 2, cv(b * b) - mu_b ** 2, cv(a * b) - mu_a * mu_b
    c1, c2 = 0.01 ** 2, 0.03 ** 2
    s = ((2 * mu_a * mu_b + c1) * (2 * cab + c2)) / ((mu_a ** 2 + mu_b ** 2 + c1) * (va + vb + c2))
    return s.mean()


def quat_from_normal(n):
    """wxyz quaternions rotating +z onto the unit normals n (N,3)."""
    z = torch.zeros_like(n)
    z[:, 2] = 1.0
    c = (z * n).sum(1, keepdim=True)
    ax = torch.cross(z, n, dim=1)
    w = 1.0 + c
    q = torch.cat([w, ax], 1)
    flip = (w[:, 0] < 1e-6)
    q[flip] = torch.tensor([0.0, 1.0, 0.0, 0.0], device=n.device)
    return q / q.norm(dim=1, keepdim=True)


class GS2D:
    def __init__(self, sc, cfg: Cfg2, lo, hi, device="cuda"):
        self.sc, self.cfg, self.dev = sc, cfg, device
        n = len(sc.index)
        self.n = n
        f32 = dict(dtype=torch.float32, device=device)
        self.lo, self.hi = torch.tensor(lo, **f32), torch.tensor(hi, **f32)
        self.centre = 0.5 * (self.lo + self.hi)
        T = torch.tensor(sc.T_cv, **f32)
        self.R0, self.t0 = T[:, :3, :3].contiguous(), T[:, :3, 3].contiguous()
        self.K = torch.tensor(sc.K, **f32)
        self.W, self.H = sc.rgb_size
        self.dw, self.dh = sc.depth_size
        s = cfg.rgb_scale
        self.rw, self.rh = int(round(self.W * s)), int(round(self.H * s))
        self.Kr = self.K.clone()
        self.Kr[:, 0] *= self.rw / self.W
        self.Kr[:, 1] *= self.rh / self.H
        self.Kd = self.K.clone()
        self.Kd[:, 0] *= self.dw / self.W
        self.Kd[:, 1] *= self.dh / self.H
        self.depth = torch.tensor(sc.depth, **f32)
        self.conf = torch.tensor(sc.conf, device=device)
        self.xr = torch.zeros(n, 3, requires_grad=True, device=device)
        self.xt = torch.zeros(n, 3, requires_grad=True, device=device)
        self._load_images()
        self._valid_masks()
        self._init_surfels()

    # ---- data
    def _load_images(self):
        from PIL import Image
        import cv2
        ims = []
        for i in self.sc.index:
            im = np.asarray(Image.open(self.sc.root / "rgb" / f"{i:06d}.jpg").convert("RGB"))
            ims.append(cv2.resize(im, (self.rw, self.rh), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0)
        self.rgb = torch.from_numpy(np.stack(ims)).to(self.dev)                          # (n,h,w,3)

    def _valid_masks(self):
        c = self.cfg
        d = self.depth
        valid = (d > 0.05) & (d < 1.5) & (self.conf >= c.min_conf)
        dm = torch.where(valid, d, torch.full_like(d, float("nan")))
        pad = F.pad(dm[:, None], (1, 1, 1, 1), mode="replicate")
        nb = F.unfold(pad, 3).reshape(self.n, 9, self.dh, self.dw)
        mx = torch.nan_to_num(nb, nan=-1e9).amax(1)
        mn = torch.nan_to_num(nb, nan=1e9).amin(1)
        self.valid = valid
        self.smooth = valid & ((~torch.isnan(nb)).sum(1) == 9) & ((mx - mn) < c.edge_tol)
        self.wconf = torch.where(self.conf >= 2, 1.0, 0.5).float() * valid.float()

    # ---- initialisation from the LiDAR cloud
    @torch.no_grad()
    def _init_surfels(self):
        c = self.cfg
        pts, nrm, col = [], [], []
        v, u = torch.meshgrid(torch.arange(self.dh, device=self.dev), torch.arange(self.dw, device=self.dev), indexing="ij")
        for i in range(self.n):
            z = self.depth[i]
            Kd = self.Kd[i]
            x = (u + 0.5 - Kd[0, 2]) / Kd[0, 0] * z
            y = (v + 0.5 - Kd[1, 2]) / Kd[1, 1] * z
            P = torch.stack([x, y, z], -1)                                              # camera coords (h,w,3)
            dx = P[:, 2:, :] - P[:, :-2, :]
            dy = P[2:, :, :] - P[:-2, :, :]
            nn_ = torch.cross(dx[1:-1], dy[:, 1:-1], dim=-1)
            nn_ = F.normalize(nn_, dim=-1)
            nn_ = torch.where((nn_[..., 2:3] > 0), -nn_, nn_)                           # face the camera (-z in camera coords)
            ok = self.smooth[i][1:-1, 1:-1]
            Pw = P[1:-1, 1:-1] @ self.R0[i].T + self.t0[i]
            Nw = nn_ @ self.R0[i].T
            inb = ((Pw >= self.lo) & (Pw <= self.hi)).all(-1)
            ok = ok & inb
            # colour: nearest of the RGB render grid
            uu = ((u[1:-1, 1:-1].float() + 0.5) / self.dw * self.rw).long().clamp(0, self.rw - 1)
            vv = ((v[1:-1, 1:-1].float() + 0.5) / self.dh * self.rh).long().clamp(0, self.rh - 1)
            cc = self.rgb[i][vv, uu]
            pts.append(Pw[ok]), nrm.append(Nw[ok]), col.append(cc[ok])
        P, N, Cc = torch.cat(pts), torch.cat(nrm), torch.cat(col)
        key = torch.floor((P - self.lo) / c.vox).long()
        dims = (key.max(0).values + 1)
        lin = (key[:, 0] * dims[1] + key[:, 1]) * dims[2] + key[:, 2]
        uniq, inv = torch.unique(lin, return_inverse=True)
        m = len(uniq)
        cnt = torch.zeros(m, device=self.dev).index_add_(0, inv, torch.ones_like(inv, dtype=torch.float32))
        mean = torch.zeros(m, 3, device=self.dev).index_add_(0, inv, P) / cnt[:, None]
        nmean = F.normalize(torch.zeros(m, 3, device=self.dev).index_add_(0, inv, N), dim=1)
        cmean = torch.zeros(m, 3, device=self.dev).index_add_(0, inv, Cc) / cnt[:, None]
        self.means = mean.clone().requires_grad_(True)
        self.quats = quat_from_normal(nmean).clone().requires_grad_(True)
        self.log_scales = torch.full((m, 2), float(np.log(c.vox * 0.8)), device=self.dev).requires_grad_(True)
        self.opac = torch.full((m,), float(np.log(c.init_opacity / (1 - c.init_opacity))), device=self.dev).requires_grad_(True)
        self.colors = cmean.clamp(0.02, 0.98).clone().requires_grad_(True)
        self.n_surfels = m

    # ---- rendering
    def poses(self):
        return D.apply_delta(self.R0, self.t0, torch.cat([self.xr, self.xt], 1), self.centre)

    def viewmats(self, views, R, t):
        Rv, tv = R[views], t[views]
        V = torch.eye(4, device=self.dev).repeat(len(views), 1, 1)
        V[:, :3, :3] = Rv.transpose(1, 2)
        V[:, :3, 3] = -torch.einsum("vji,vj->vi", Rv, tv)
        return V

    def render(self, views, R, t, rgb: bool, mode: str):
        from gsplat.rendering import rasterization_2dgs
        V = self.viewmats(views, R, t)
        K = (self.Kr if rgb else self.Kd)[views]
        w, h = (self.rw, self.rh) if rgb else (self.dw, self.dh)
        scales = torch.cat([self.log_scales.exp(), torch.full_like(self.log_scales[:, :1], 1e-4)], 1)
        cols = self.colors[None].expand(len(views), -1, -1)                              # gsplat 1.5.3 wants per-camera colours [C, N, D]
        return rasterization_2dgs(self.means, F.normalize(self.quats, dim=1), scales, torch.sigmoid(self.opac), cols, V, K, w, h, near_plane=0.05, far_plane=2.0,
                                  render_mode=mode, distloss=(mode != "RGB"))

    # ---- optimisation
    def fit(self, log=None):
        c = self.cfg
        gen = torch.Generator(device="cpu")
        gen.manual_seed(c.seed)
        opt = torch.optim.Adam([{"params": [self.means], "lr": c.lr_mean}, {"params": [self.quats], "lr": c.lr_quat}, {"params": [self.log_scales], "lr": c.lr_scale},
                                {"params": [self.opac], "lr": c.lr_opac}, {"params": [self.colors], "lr": c.lr_color}])
        popt = torch.optim.Adam([{"params": [self.xr], "lr": c.lr_pose_r}, {"params": [self.xt], "lr": c.lr_pose_t}]) if c.optimise_pose else None
        t0 = time.time()
        hist = []
        for it in range(c.iters):
            views = torch.randperm(self.n, generator=gen)[: min(c.views_per_it, self.n)].to(self.dev)
            R, t = self.poses()
            out = self.render(views, R, t, rgb=True, mode="RGB")
            img = out[0].clamp(0, 1)                                                     # (V,h,w,3)
            gt = self.rgb[views]
            l1 = (img - gt).abs().mean()
            ss = 1.0 - ssim(img.permute(0, 3, 1, 2), gt.permute(0, 3, 1, 2))
            lrgb = (1 - c.w_ssim) * l1 + c.w_ssim * ss
            od = self.render(views, R, t, rgb=False, mode="RGB+ED")
            col_d, alpha, rnorm, snorm, dist, med, _ = od
            dep = col_d[..., 3]                                                          # (V,dh,dw) expected depth (normalised by alpha)
            tgt = self.depth[views]
            w = self.wconf[views]
            r = (dep - tgt) / c.depth_sigma
            hub = torch.where(r.abs() < 1, 0.5 * r * r, r.abs() - 0.5)
            ldep = (hub * w * (alpha[..., 0] > 0.3)).sum() / w.sum().clamp(min=1.0)
            lnorm = (1.0 - (rnorm * snorm).sum(-1)).mean()
            ldist = dist.mean()
            lprior = ((self.xr / c.sigma_r) ** 2).mean() + ((self.xt / c.sigma_t) ** 2).mean()
            loss = c.w_rgb * lrgb + c.w_depth * ldep + c.w_normal * lnorm + c.w_dist * ldist + c.w_prior * lprior
            opt.zero_grad(set_to_none=True)
            if popt:
                popt.zero_grad(set_to_none=True)
            loss.backward()
            opt.step()
            if popt and it >= c.pose_start:
                popt.step()
            if it % 250 == 0 or it == c.iters - 1:
                rec = {"it": it, "loss": float(loss.detach()), "rgb": float(lrgb.detach()), "depth": float(ldep.detach()), "normal": float(lnorm.detach()), "dist": float(ldist.detach()),
                       "t": round(time.time() - t0, 1), "xi_t_mm": float(self.xt.detach().norm(dim=1).mean() * 1e3), "xi_r_deg": float(torch.rad2deg(self.xr.detach().norm(dim=1)).mean())}
                hist.append(rec)
                if log:
                    log(rec)
        return hist

    @torch.no_grad()
    def poses_arkit(self):
        R, t = self.poses()
        T = torch.eye(4, device=self.dev).repeat(self.n, 1, 1)
        T[:, :3, :3], T[:, :3, 3] = R, t
        return T.cpu().double().numpy() @ np.diag([1.0, -1.0, -1.0, 1.0])

    @torch.no_grad()
    def render_depth(self):
        """Per-frame depth at the LiDAR grid: median depth where alpha is high enough (NaN elsewhere)."""
        R, t = self.poses()
        out = np.full((self.n, self.dh, self.dw), np.nan, np.float32)
        for i in range(self.n):
            views = torch.tensor([i], device=self.dev)
            col_d, alpha, _, _, _, med, _ = self.render(views, R, t, rgb=False, mode="RGB+ED")
            d = med[0, ..., 0]
            ok = (alpha[0, ..., 0] > self.cfg.alpha_min) & (d > 0.05)
            out[i] = torch.where(ok, d, torch.full_like(d, float("nan"))).cpu().numpy()
        return out


def run(sc, cfg: Cfg2, device="cuda", log=print):
    t0 = time.time()
    lo, hi, binfo = C.analysis_box(sc, half_xz=cfg.half_xz)
    torch.cuda.reset_peak_memory_stats()
    m = GS2D(sc, cfg, lo, hi, device)
    hist = m.fit(log)
    P_raw = m.poses_arkit()
    P = C.rigid_anchor(P_raw, sc.T_arkit) if cfg.anchor == "rigid" else P_raw
    rend = m.render_depth()
    depth, ok = D.hybrid_depth(rend, sc.depth, cfg.render_max_dev)
    return {"poses": P, "poses_raw": P_raw, "depth": depth, "render_ok": ok, "hist": hist, "box": {"lo": lo.tolist(), "hi": hi.tolist(), **binfo}, "seconds": time.time() - t0,
            "gpu_mb": float(torch.cuda.max_memory_allocated() / 2 ** 20), "n_surfels": m.n_surfels, "cfg": asdict(cfg)}
