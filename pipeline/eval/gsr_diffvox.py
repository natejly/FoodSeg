"""gsr_diffvox: clean-room differentiable TSDF / SDF-grid reconstruction with joint pose refinement (the control of the gsrecon study; PyTorch only, no third-party code).

Model.  A dense signed-distance grid phi (metres, truncated at +-trunc, phi > 0 in front of the surface) over an axis-aligned box around the dish, initialised by projective TSDF fusion of the
LiDAR depth with the INITIAL poses, plus one se(3) delta per frame (world-frame left perturbation about the box centre).  Everything is fit by Adam on four terms:

  depth   TSDF-style samples along every LiDAR ray (offsets -2t .. +t about the measured depth d): phi(x) = -clip(o, -t, t), Huber in units of `depth_sigma` (confidence weighted)
  photo   multi-view photometric consistency: pixel (u,v) of view i is lifted to 3 D with the measured depth refined by one Newton step on phi along the ray, projected into the K nearest
          other views and compared in locally normalised gray (coarse-to-fine image pyramid, texture weighted, occlusion test against the measured depth of the target view)
  prior   weak Gaussian prior of the pose deltas (frames that see nothing stay put)
  reg     second-difference smoothness of phi

Gauge.  The data terms do not fix a global rigid motion of poses + map; after the fit the optimised poses are rigidly re-anchored to the initial ones (`anchor='rigid'`: the mean pose and the up
direction of the input stay, as foodscan.pose_refine does), so metric scale (never a free parameter: intrinsics and depth are metric) and ARKit up are those of the input unless `anchor='none'`.
Outputs: refined poses (ARKit c2w) and per-frame dense depth rendered from the SDF by ray marching (256 x 192, hybrid with the raw LiDAR depth where the ray misses the box).
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field, asdict

import numpy as np

try:
    import torch
    import torch.nn.functional as F
except ImportError:                                  # numpy-only environments (the helpers of gsr_common stay importable)
    torch = None


@dataclass
class Cfg:
    vox: float = 0.002              # grid spacing (m)
    trunc: float = 0.006            # TSDF truncation (m)
    half_xz: float = 0.24
    levels: tuple = ((0.125, 250), (0.25, 250), (0.5, 250))   # (image scale, iterations)
    views_per_it: int = 6
    px_depth: int = 6000            # LiDAR pixels per view per iteration
    px_photo: int = 6000            # photometric pixels per view per iteration
    n_nb: int = 2                   # target views per source view per iteration
    nb_pool: int = 4                # neighbour pool per view (nearest by optical axis)
    w_depth: float = 1.0
    w_photo: float = 1.0
    w_prior: float = 0.02
    w_reg: float = 0.05
    depth_sigma: float = 0.003      # m, Huber scale
    photo_eps: float = 0.1
    tex_ref: float = 0.02           # gray std that earns full photometric weight
    occ_tol: float = 0.008          # m, occlusion test against the target depth
    edge_tol: float = 0.008         # m, local depth range above which a pixel is no photometric anchor
    lr_pose_t: float = 3e-4
    lr_pose_r: float = 3e-4
    lr_phi: float = 0.02            # in units of phi_scale
    sigma_t: float = 0.01
    sigma_r: float = 0.03
    min_conf: int = 1
    optimise_pose: bool = True
    optimise_phi: bool = True
    anchor: str = "rigid"           # rigid | none
    render_step: float = 0.0015
    render_max_dev: float = 0.03    # m, rendered depth further than this from the raw depth is not trusted
    seed: int = 0
    nb_min_deg: float = 2.0
    nb_max_deg: float = 60.0
    blur_sigma_px: float = 3.0      # at pyramid level, for the local normalisation


# ------------------------------------------------------------------ se(3)
def skew(w):
    z = torch.zeros_like(w[..., 0])
    return torch.stack([torch.stack([z, -w[..., 2], w[..., 1]], -1), torch.stack([w[..., 2], z, -w[..., 0]], -1), torch.stack([-w[..., 1], w[..., 0], z], -1)], -2)


def so3_exp(w):
    th2 = (w * w).sum(-1, keepdim=True).unsqueeze(-1)
    th = torch.sqrt(th2 + 1e-18)
    K = skew(w)
    A = torch.sin(th) / th
    B = (1 - torch.cos(th)) / (th2 + 1e-18)
    I = torch.eye(3, device=w.device, dtype=w.dtype).expand(w.shape[:-1] + (3, 3))
    return I + A * K + B * (K @ K)


def apply_delta(R0, t0, xi, centre):
    """T' = Exp(xi) T about `centre` (world): R' = E R, t' = E (t - c) + c + v."""
    E = so3_exp(xi[:, :3])
    R = E @ R0
    t = torch.einsum("nij,nj->ni", E, t0 - centre) + centre + xi[:, 3:]
    return R, t


# ------------------------------------------------------------------ image preprocessing
def prep_images(sc, levels, blur_sigma, tex_ref, device):
    """{scale: (gray_norm (n,1,H,W), texture weight (n,1,H,W))}: gray in [0,1], locally normalised (mean-subtracted, divided by local std + eps), weight = min(local std / tex_ref, 1)."""
    import cv2
    from PIL import Image
    out = {s: ([], []) for s, _ in levels}
    for i in sc.index:
        im = np.asarray(Image.open(sc.root / "rgb" / f"{i:06d}.jpg").convert("L"), np.float32) / 255.0
        for s, _ in levels:
            W, H = int(round(im.shape[1] * s)), int(round(im.shape[0] * s))
            g = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA) if s != 1.0 else im
            sg = blur_sigma
            mu = cv2.GaussianBlur(g, (0, 0), sg)
            d = g - mu
            sd = np.sqrt(np.maximum(cv2.GaussianBlur(d * d, (0, 0), sg), 0.0))
            out[s][0].append(d / (sd + 0.02))
            out[s][1].append(np.minimum(sd / tex_ref, 1.0))
    return {s: (torch.from_numpy(np.stack(a))[:, None].to(device), torch.from_numpy(np.stack(b))[:, None].to(device)) for s, (a, b) in out.items()}


# ------------------------------------------------------------------ the model
class Recon:
    def __init__(self, sc, cfg: Cfg, lo, hi, device="cuda", images=None):
        self.sc, self.cfg, self.dev = sc, cfg, device
        self.lo = torch.tensor(lo, dtype=torch.float32, device=device)
        self.hi = torch.tensor(hi, dtype=torch.float32, device=device)
        self.centre = 0.5 * (self.lo + self.hi)
        dims = torch.round((self.hi - self.lo) / cfg.vox).long() + 1                     # (nx, ny, nz)
        self.hi = self.lo + (dims - 1).float() * cfg.vox
        self.dims = [int(x) for x in dims]
        n = len(sc.index)
        f32 = dict(dtype=torch.float32, device=device)
        self.n = n
        self.K = torch.tensor(sc.K, **f32)
        T = torch.tensor(sc.T_cv, **f32)
        self.R0, self.t0 = T[:, :3, :3].contiguous(), T[:, :3, 3].contiguous()
        self.depth = torch.tensor(sc.depth, **f32)
        self.conf = torch.tensor(sc.conf, device=device)
        self.dw, self.dh = sc.depth_size
        self.W, self.H = sc.rgb_size
        self.sx, self.sy = self.dw / self.W, self.dh / self.H
        self.Kd = self.K.clone()
        self.Kd[:, 0] *= self.sx
        self.Kd[:, 1] *= self.sy
        self.xr = torch.zeros(n, 3, requires_grad=True, device=device)
        self.xt = torch.zeros(n, 3, requires_grad=True, device=device)
        self.rng = np.random.default_rng(cfg.seed)
        self.phi_scale = 0.01
        self.u = None
        self.images = images
        # depth validity + edge mask at the depth grid
        d = self.depth
        valid = (d > 0.05) & (d < 1.5) & (self.conf >= cfg.min_conf)
        dm = torch.where(valid, d, torch.full_like(d, float("nan")))
        pad = F.pad(dm[:, None], (1, 1, 1, 1), mode="replicate")
        nb = F.unfold(pad, 3)                                                           # (n, 9, h*w)
        nb = nb.reshape(n, 9, self.dh, self.dw)
        mx = torch.nan_to_num(nb, nan=-1e9).amax(1)
        mn = torch.nan_to_num(nb, nan=1e9).amin(1)
        n_val = (~torch.isnan(nb)).sum(1)
        self.valid = valid
        self.smooth = valid & (n_val == 9) & ((mx - mn) < cfg.edge_tol)
        self.conf_w = torch.where(self.conf >= 2, 1.0, 0.5).to(torch.float32)
        # neighbour pools by optical axis angle
        z = self.R0[:, :, 2]
        cosang = (z @ z.T).clamp(-1, 1)
        ang = torch.rad2deg(torch.acos(cosang))
        self.pool = []
        for i in range(n):
            ok = [(float(ang[i, j]), j) for j in range(n) if j != i and cfg.nb_min_deg <= float(ang[i, j]) <= cfg.nb_max_deg]
            ok.sort()
            self.pool.append([j for _, j in ok[: cfg.nb_pool]] or [j for j in range(n) if j != i][:1] or [i])

    # ---- poses
    @property
    def xi(self):
        return torch.cat([self.xr, self.xt], 1)

    def poses(self):
        return apply_delta(self.R0, self.t0, self.xi, self.centre)

    # ---- SDF access
    @property
    def phi(self):
        return self.u * self.phi_scale

    def sample_phi(self, x):
        """x (...,3) world -> phi (...), and in-box mask.  grid_sample, align_corners=True: voxel centres at the corners."""
        g = (x - self.lo) / (self.hi - self.lo) * 2 - 1
        inb = (g.abs() <= 1.0).all(-1)
        shp = g.shape[:-1]
        out = F.grid_sample(self.phi[None, None], g.reshape(1, 1, 1, -1, 3), mode="bilinear", padding_mode="border", align_corners=True)
        return out.reshape(shp), inb

    # ---- TSDF initialisation (projective fusion, no gradients)
    @torch.no_grad()
    def init_tsdf(self):
        c = self.cfg
        nx, ny, nz = self.dims
        ax = [torch.arange(m, device=self.dev, dtype=torch.float32) * c.vox + l for m, l in zip((nx, ny, nz), self.lo)]
        zz, yy, xx = torch.meshgrid(ax[2], ax[1], ax[0], indexing="ij")
        X = torch.stack([xx, yy, zz], -1).reshape(-1, 3)
        acc = torch.zeros(len(X), device=self.dev)
        wacc = torch.zeros(len(X), device=self.dev)
        R, t = self.R0, self.t0
        for i in range(self.n):
            p = (X - t[i]) @ R[i]                                                       # camera coordinates (R^T (x - t))
            zc = p[:, 2]
            uf = self.Kd[i, 0, 0] * p[:, 0] / zc.clamp(min=1e-6) + self.Kd[i, 0, 2] - 0.5
            vf = self.Kd[i, 1, 1] * p[:, 1] / zc.clamp(min=1e-6) + self.Kd[i, 1, 2] - 0.5
            ui, vi = torch.round(uf).long(), torch.round(vf).long()
            ok = (zc > 0.05) & (ui >= 0) & (ui < self.dw) & (vi >= 0) & (vi < self.dh)
            uic, vic = ui.clamp(0, self.dw - 1), vi.clamp(0, self.dh - 1)
            dm = self.depth[i, vic, uic]
            okd = ok & self.valid[i, vic, uic]
            sdf = dm - zc
            use = okd & (sdf > -c.trunc)
            w = self.conf_w[i, vic, uic] * use
            acc += w * sdf.clamp(max=c.trunc)
            wacc += w
        phi = torch.where(wacc > 0, acc / wacc.clamp(min=1e-9), torch.full_like(acc, c.trunc))
        self.u = (phi.reshape(nz, ny, nx) / self.phi_scale).clone().requires_grad_(True)
        self.weight_map = wacc.reshape(nz, ny, nx)

    # ---- rays
    def rays_cam(self, view, uf, vf):
        """Ray directions with z = 1 in the camera of `view` (OpenCV), pixel coordinates in full-resolution pixels (centres at +0.5)."""
        K = self.K[view]
        x = (uf + 0.5 - K[..., 0, 2]) / K[..., 0, 0]
        y = (vf + 0.5 - K[..., 1, 2]) / K[..., 1, 1]
        return torch.stack([x, y, torch.ones_like(x)], -1)

    def depth_at(self, view, uf, vf, which):
        """Nearest LiDAR sample at full-res pixel coordinates (view: index tensor aligned with uf)."""
        ui = torch.clamp(torch.floor((uf + 0.5) * self.sx).long(), 0, self.dw - 1)
        vi = torch.clamp(torch.floor((vf + 0.5) * self.sy).long(), 0, self.dh - 1)
        return {"d": self.depth, "valid": self.valid, "smooth": self.smooth, "w": self.conf_w}[which][view, vi, ui]

    # ---- loss terms
    def loss_depth(self, views, R, t):
        c = self.cfg
        V = len(views)
        N = c.px_depth
        view = views[:, None].expand(V, N)
        uf = torch.rand(V, N, device=self.dev) * self.W
        vf = torch.rand(V, N, device=self.dev) * self.H
        d = self.depth_at(view, uf, vf, "d")
        ok = self.depth_at(view, uf, vf, "valid")
        w = self.depth_at(view, uf, vf, "w") * ok
        ray = self.rays_cam(view, uf, vf)                                               # (V,N,3)
        Rv, tv = R[views], t[views]
        rw = torch.einsum("vij,vnj->vni", Rv, ray)                                      # world direction for unit z
        offs = torch.tensor([-2.0, -1.0, -0.5, 0.0, 0.5, 1.0], device=self.dev) * c.trunc
        z = d[..., None] + offs                                                         # (V,N,O)
        x = tv[:, None, None, :] + rw[:, :, None, :] * z[..., None]
        phi, inb = self.sample_phi(x)
        target = -torch.clamp(offs, -c.trunc, c.trunc)                                  # phi > 0 in front of the surface (o < 0)
        r = (phi - target) / c.depth_sigma
        hub = torch.where(r.abs() < 1, 0.5 * r * r, r.abs() - 0.5)
        m = (w[..., None] * inb).to(hub.dtype)
        return (hub * m).sum() / m.sum().clamp(min=1.0)

    def loss_photo(self, views, R, t, scale, gen):
        c = self.cfg
        gray, tex = self.images[scale]
        Hl, Wl = gray.shape[-2:]
        V = len(views)
        N = c.px_photo
        tot, cnt = torch.zeros((), device=self.dev), torch.zeros((), device=self.dev)
        eps = 0.002
        for _ in range(c.n_nb):
            tg = torch.tensor([self.pool[int(i)][int(self.rng.integers(len(self.pool[int(i)])))] for i in views.tolist()], device=self.dev)
            # source pixels on the level grid
            ul = torch.randint(0, Wl, (V, N), device=self.dev, generator=gen)
            vl = torch.randint(0, Hl, (V, N), device=self.dev, generator=gen)
            uf, vf = (ul.float() + 0.5) / scale - 0.5, (vl.float() + 0.5) / scale - 0.5
            view = views[:, None].expand(V, N)
            smooth = self.depth_at(view, uf, vf, "smooth")
            d0 = self.depth_at(view, uf, vf, "d")
            ray = self.rays_cam(view, uf, vf)
            rw = torch.einsum("vij,vnj->vni", R[views], ray)
            x0 = t[views][:, None, :] + rw * d0[..., None]
            p0, in0 = self.sample_phi(x0)
            p1, _ = self.sample_phi(x0 + rw * eps)
            slope = (p1 - p0) / eps
            ok = smooth & in0 & (slope < -0.25) & (p0.abs() < c.trunc * 0.99)
            step = (-p0 / slope.clamp(max=-0.25)).clamp(-c.trunc, c.trunc)
            d1 = d0 + step
            x = t[views][:, None, :] + rw * d1[..., None]
            # project into the target view
            Rt, tt = R[tg], t[tg]
            pc = torch.einsum("vji,vnj->vni", Rt, x - tt[:, None, :])                    # R^T (x - t)
            zc = pc[..., 2]
            Kt = self.K[tg]
            uf2 = Kt[:, None, 0, 0] * pc[..., 0] / zc.clamp(min=1e-6) + Kt[:, None, 0, 2] - 0.5
            vf2 = Kt[:, None, 1, 1] * pc[..., 1] / zc.clamp(min=1e-6) + Kt[:, None, 1, 2] - 0.5
            inim = (zc > 0.05) & (uf2 > 2) & (uf2 < self.W - 3) & (vf2 > 2) & (vf2 < self.H - 3)
            dt = self.depth_at(tg[:, None].expand(V, N), uf2.detach(), vf2.detach(), "d")
            vt = self.depth_at(tg[:, None].expand(V, N), uf2.detach(), vf2.detach(), "valid")
            occ_ok = vt & ((zc - dt).abs() < c.occ_tol)
            gx = (uf2 + 0.5) / self.W * 2 - 1
            gy = (vf2 + 0.5) / self.H * 2 - 1
            grid = torch.stack([gx, gy], -1)                                            # (V,N,2)
            src = gray[views[:, None], 0, vl, ul]                                           # (V,N)
            srcw = tex[views[:, None], 0, vl, ul]
            tgt = F.grid_sample(gray[tg], grid[:, :, None, :], mode="bilinear", padding_mode="border", align_corners=False)[:, 0, :, 0]
            m = (ok & inim & occ_ok).float() * srcw
            r = tgt - src
            ch = torch.sqrt(r * r + c.photo_eps ** 2) - c.photo_eps
            tot = tot + (ch * m).sum()
            cnt = cnt + m.sum()
        return tot / cnt.clamp(min=1.0)

    def loss_reg(self):
        p = self.phi / self.cfg.trunc
        d2 = 0.0
        for dim in (0, 1, 2):
            a = p.narrow(dim, 0, p.shape[dim] - 2)
            b = p.narrow(dim, 1, p.shape[dim] - 2)
            cc = p.narrow(dim, 2, p.shape[dim] - 2)
            d2 = d2 + ((a + cc - 2 * b) ** 2).mean()
        return d2

    def loss_prior(self):
        c = self.cfg
        return ((self.xr / c.sigma_r) ** 2).mean() + ((self.xt / c.sigma_t) ** 2).mean()

    # ---- optimisation
    def fit(self, log=None):
        c = self.cfg
        gen = torch.Generator(device=self.dev)
        gen.manual_seed(c.seed)
        torch.manual_seed(c.seed)
        groups = []
        if c.optimise_pose:
            groups += [{"params": [self.xr], "lr": c.lr_pose_r}, {"params": [self.xt], "lr": c.lr_pose_t}]
        if c.optimise_phi:
            groups += [{"params": [self.u], "lr": c.lr_phi}]
        opt = torch.optim.Adam(groups)
        hist = []
        t0 = time.time()
        for scale, iters in c.levels:
            for it in range(iters):
                views = torch.randperm(self.n, device=self.dev, generator=gen)[: min(c.views_per_it, self.n)]
                R, t = self.poses()
                ld = self.loss_depth(views, R, t)
                lp = self.loss_photo(views, R, t, scale, gen) if (c.w_photo > 0 and self.images is not None) else torch.zeros((), device=self.dev)
                loss = c.w_depth * ld + c.w_photo * lp + c.w_prior * self.loss_prior() + c.w_reg * self.loss_reg()
                opt.zero_grad(set_to_none=True)
                loss.backward()
                opt.step()
                if it % 50 == 0 or it == iters - 1:
                    rec = {"scale": scale, "it": it, "loss": float(loss.detach()), "depth": float(ld.detach()), "photo": float(lp.detach()), "t": round(time.time() - t0, 1),
                           "xi_t_mm": float(self.xt.norm(dim=1).mean() * 1e3), "xi_r_deg": float(torch.rad2deg(self.xr.norm(dim=1)).mean())}
                    hist.append(rec)
                    if log:
                        log(rec)
        return hist

    # ---- outputs
    @torch.no_grad()
    def poses_arkit(self):
        R, t = self.poses()
        T = torch.eye(4, device=self.dev).repeat(self.n, 1, 1)
        T[:, :3, :3], T[:, :3, 3] = R, t
        return (T.cpu().double().numpy()) @ np.diag([1.0, -1.0, -1.0, 1.0])

    @torch.no_grad()
    def render_depth(self, R=None, t=None, chunk=16384):
        """Dense depth (n, dh, dw) in metres from the current SDF + poses by ray marching from the box entry (first + -> - crossing); NaN where the ray misses the box / finds no crossing."""
        c = self.cfg
        if R is None:
            R, t = self.poses()
        out = torch.full((self.n, self.dh, self.dw), float("nan"), device=self.dev)
        v, u = torch.meshgrid(torch.arange(self.dh, device=self.dev), torch.arange(self.dw, device=self.dev), indexing="ij")
        for i in range(self.n):
            uf = (u.float() + 0.5) / self.sx - 0.5
            vf = (v.float() + 0.5) / self.sy - 0.5
            ray = self.rays_cam(torch.full_like(u, i), uf, vf).reshape(-1, 3)
            rw = ray @ R[i].T
            o = t[i]
            # ray-box intersection in z-units (direction rw has unit z in the camera)
            inv = 1.0 / torch.where(rw.abs() < 1e-9, torch.full_like(rw, 1e-9), rw)
            t1, t2 = (self.lo - o) * inv, (self.hi - o) * inv
            tn = torch.minimum(t1, t2).amax(-1).clamp(min=0.05)
            tf = torch.maximum(t1, t2).amin(-1)
            hit = tf > tn
            res = torch.full((len(rw),), float("nan"), device=self.dev)
            for s0 in range(0, len(rw), chunk):
                sl = slice(s0, s0 + chunk)
                tn_, tf_, rw_, h_ = tn[sl], tf[sl], rw[sl], hit[sl]
                if not bool(h_.any()):
                    continue
                nst = int(((tf_ - tn_)[h_].max() / c.render_step).item()) + 2
                zs = tn_[:, None] + torch.arange(nst, device=self.dev)[None] * c.render_step
                x = o + rw_[:, None, :] * zs[..., None]
                ph, inb = self.sample_phi(x)
                ph = torch.where(inb & (zs <= tf_[:, None]), ph, torch.full_like(ph, float("nan")))
                a, b = ph[:, :-1], ph[:, 1:]
                cross = (a > 0) & (b <= 0)
                has = cross.any(1)
                k = cross.float().argmax(1)
                ar = torch.arange(len(k), device=self.dev)
                pa, pb = a[ar, k], b[ar, k]
                frac = pa / (pa - pb).clamp(min=1e-9)
                zc = zs[ar, k] + frac * c.render_step
                res[sl] = torch.where(has & h_, zc, torch.full_like(zc, float("nan")))
            out[i] = res.reshape(self.dh, self.dw)
        return out


def hybrid_depth(rendered, raw, max_dev):
    """Rendered depth where it exists and is within max_dev of the raw depth, else the raw depth (numpy, (n,h,w))."""
    ok = np.isfinite(rendered) & (raw > 0) & (np.abs(rendered - raw) < max_dev)
    return np.where(ok, rendered, raw).astype(np.float32), ok


def run(sc, cfg: Cfg, device="cuda", log=print, no_images=False):
    """Fit one scene.  -> dict(poses (n,4,4 ARKit c2w, anchored per cfg), poses_raw, depth (n,h,w hybrid), render_ok, hist, box, seconds, gpu_mb)."""
    from eval import gsr_common as C
    t0 = time.time()
    lo, hi, binfo = C.analysis_box(sc, half_xz=cfg.half_xz)
    images = None if (no_images or cfg.w_photo <= 0) else prep_images(sc, cfg.levels, cfg.blur_sigma_px, cfg.tex_ref, device)
    m = Recon(sc, cfg, lo, hi, device, images)
    m.init_tsdf()
    hist = m.fit(log)
    P_raw = m.poses_arkit()
    P = C.rigid_anchor(P_raw, sc.T_arkit) if cfg.anchor == "rigid" else P_raw
    rend = m.render_depth().cpu().numpy()
    if cfg.anchor == "rigid":
        # rendered depth lives in the un-anchored frame: re-render with the anchored poses (the SDF stays; the anchor is a rigid motion of poses AND map, so depth is invariant): rendering from P_raw
        pass
    depth, ok = hybrid_depth(rend, sc.depth, cfg.render_max_dev)
    gpu = float(torch.cuda.max_memory_allocated() / 2 ** 20) if torch.cuda.is_available() else 0.0
    return {"poses": P, "poses_raw": P_raw, "depth": depth, "render_ok": ok, "hist": hist, "box": {"lo": lo.tolist(), "hi": hi.tolist(), **binfo}, "seconds": time.time() - t0, "gpu_mb": gpu,
            "cfg": asdict(cfg), "model": m}
