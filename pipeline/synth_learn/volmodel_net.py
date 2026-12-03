"""Small point networks for the per-item learned volume model (M4, docs/VOLUME_MODEL.md): PointNet, PointNet++-lite with a height-above-support embedding, DGCNN (EdgeConv).

Input per item (eval.volmodel_pts): points (N, 8) = x, y (plan, item-centred, mm/50), h_dish, h_table (mm/50), is_item, is_nbr, is_dish, |normal_z|; the neighbour-item and dish points
inside CTX_MM of the item are the 'contact' context.  Global side inputs (scalars): log geometric volume, number of kept items, food-kind one-hot.
Output: three quantiles (q10, q50, q90) of y = log(true / geometric) (residual mode) or of log(true) (direct mode, no geometric scalar), trained with the pinball loss.
Augmentation (train only): random rotation about gravity (the z axis of the frame is height), random point subsets of every part, jitter 0.3 mm.
"""
from __future__ import annotations

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as Fn

QS = (0.1, 0.5, 0.9)
SIDE_DIM_DEFAULT = 10


def pinball(pred, y, qs=QS):
    loss = 0.0
    for k, q in enumerate(qs):
        e = y - pred[:, k]
        loss = loss + torch.maximum(q * e, (q - 1) * e).mean()
    return loss / len(qs)


def mlp(i, hs, last_act=True):
    L = []
    for k, h in enumerate(hs):
        L += [nn.Linear(i, h)]
        if k < len(hs) - 1 or last_act:
            L += [nn.LayerNorm(h), nn.GELU()]
        i = h
    return nn.Sequential(*L)


class Head(nn.Module):
    def __init__(self, gdim, side_dim, hidden=128, drop=0.2):
        super().__init__()
        self.side = nn.Sequential(nn.Linear(side_dim, 32), nn.GELU()) if side_dim else None
        self.net = nn.Sequential(nn.Linear(gdim + (32 if side_dim else 0), hidden), nn.GELU(), nn.Dropout(drop), nn.Linear(hidden, hidden // 2), nn.GELU(), nn.Linear(hidden // 2, len(QS)))

    def forward(self, g, s=None):
        if self.side is not None:
            g = torch.cat([g, self.side(s)], 1)
        o = self.net(g)
        lo, md, hi = o[:, 0], o[:, 1], o[:, 2]                      # monotone quantiles
        return torch.stack([md - Fn.softplus(lo), md, md + Fn.softplus(hi)], 1)


class PointNet(nn.Module):
    def __init__(self, in_dim=8, side_dim=SIDE_DIM_DEFAULT, width=128):
        super().__init__()
        self.f = nn.Sequential(nn.Conv1d(in_dim, 64, 1), nn.BatchNorm1d(64), nn.GELU(), nn.Conv1d(64, width, 1), nn.BatchNorm1d(width), nn.GELU(), nn.Conv1d(width, 256, 1), nn.BatchNorm1d(256), nn.GELU())
        self.head = Head(512, side_dim)

    def forward(self, x, s):                                        # x (B, N, C)
        h = self.f(x.transpose(1, 2))
        return self.head(torch.cat([h.max(2)[0], h.mean(2)], 1), s)


def knn_idx(x, k):                                                  # x (B, C, N) -> (B, N, k)
    inner = -2 * torch.matmul(x.transpose(2, 1), x)
    xx = (x ** 2).sum(1, keepdim=True)
    d = -xx - inner - xx.transpose(2, 1)
    return d.topk(k=k, dim=-1)[1]


def edge_feat(x, k, idx=None):
    B, C, N = x.shape
    if idx is None:
        idx = knn_idx(x, k)
    base = torch.arange(B, device=x.device).view(-1, 1, 1) * N
    flat = (idx + base).view(-1)
    xt = x.transpose(2, 1).contiguous()
    nb = xt.view(B * N, -1)[flat].view(B, N, k, C)
    xc = xt.view(B, N, 1, C).expand(-1, -1, k, -1)
    return torch.cat([nb - xc, xc], 3).permute(0, 3, 1, 2)          # (B, 2C, N, k)


class DGCNN(nn.Module):
    """EdgeConv x3 with a dynamic kNN graph in feature space (Wang et al. 2019), ~0.4 M parameters at the default width."""

    def __init__(self, in_dim=8, side_dim=SIDE_DIM_DEFAULT, k=12, widths=(48, 48, 96), emb=256):
        super().__init__()
        self.k = k
        dims = [in_dim] + list(widths)
        self.convs = nn.ModuleList([nn.Sequential(nn.Conv2d(2 * dims[i], dims[i + 1], 1, bias=False), nn.BatchNorm2d(dims[i + 1]), nn.LeakyReLU(0.2)) for i in range(len(widths))])
        self.emb = nn.Sequential(nn.Conv1d(sum(widths), emb, 1, bias=False), nn.BatchNorm1d(emb), nn.LeakyReLU(0.2))
        self.head = Head(2 * emb, side_dim)

    def forward(self, x, s):
        x = x.transpose(1, 2)
        feats = []
        for c in self.convs:
            e = c(edge_feat(x, self.k))
            x = e.max(-1)[0]
            feats.append(x)
        h = self.emb(torch.cat(feats, 1))
        return self.head(torch.cat([h.max(2)[0], h.mean(2)], 1), s)


class PN2Height(nn.Module):
    """PointNet++-lite (two set-abstraction levels, random-centroid + kNN grouping) with an explicit height-above-support embedding added to every point feature (the
    PointRAFT recipe: a learned embedding of h_dish and h_table, here an MLP on the two heights)."""

    def __init__(self, in_dim=8, side_dim=SIDE_DIM_DEFAULT, n1=128, n2=32, k1=16, k2=16, use_height_embed=True):
        super().__init__()
        self.n1, self.n2, self.k1, self.k2, self.he = n1, n2, k1, k2, use_height_embed
        self.hemb = nn.Sequential(nn.Linear(2, 32), nn.GELU(), nn.Linear(32, 32)) if use_height_embed else None
        d0 = in_dim + (32 if use_height_embed else 0)
        self.sa1 = mlp(d0 + 3, [64, 96])
        self.sa2 = mlp(96 + 3, [128, 192])
        self.glob = mlp(192 + 3, [256])
        self.head = Head(256, side_dim)

    @staticmethod
    def group(xyz, feat, n, k):
        B, N, _ = xyz.shape
        ci = torch.stack([torch.randperm(N)[:n] for _ in range(B)]) if torch.is_grad_enabled() else torch.stack([torch.linspace(0, N - 1, n).long() for _ in range(B)])
        bi = torch.arange(B).view(-1, 1)
        cx = xyz[bi, ci]
        d = torch.cdist(cx, xyz)
        idx = d.topk(k, largest=False)[1]
        gx = xyz[bi.unsqueeze(-1), idx] - cx.unsqueeze(2)
        gf = feat[bi.unsqueeze(-1), idx]
        return cx, torch.cat([gx, gf], -1)

    def forward(self, x, s):
        xyz = x[..., [0, 1, 2]]
        feat = x
        if self.he:
            feat = torch.cat([x, self.hemb(x[..., [2, 3]])], -1)
        c1, g1 = self.group(xyz, feat, self.n1, self.k1)
        f1 = self.sa1(g1).max(2)[0]
        c2, g2 = self.group(c1, f1, self.n2, self.k2)
        f2 = self.sa2(g2).max(2)[0]
        g = self.glob(torch.cat([c2, f2], -1)).max(1)[0]
        return self.head(g, s)


ARCHS = {"pointnet": PointNet, "dgcnn": DGCNN, "pn2h": PN2Height, "pn2": lambda **kw: PN2Height(use_height_embed=False, **kw)}


def n_params(m) -> int:
    return sum(p.numel() for p in m.parameters())


# ------------------------------------------------------------------ data
def subsample(P, rng, n_item=256, n_nbr=128, n_dish=128, train=True, rot=True):
    """P (B, 1024, 8) float -> (B, n_item+n_nbr+n_dish, 8); parts are the fixed blocks of eval.volmodel_pts."""
    from eval.volmodel_pts import N_DISH, N_ITEM, N_NBR
    B = P.shape[0]
    parts = []
    for off, n_full, n in ((0, N_ITEM, n_item), (N_ITEM, N_NBR, n_nbr), (N_ITEM + N_NBR, N_DISH, n_dish)):
        if train:
            idx = np.stack([rng.permutation(n_full)[:n] for _ in range(B)])
        else:
            idx = np.tile(np.linspace(0, n_full - 1, n).astype(int), (B, 1))
        parts.append(np.take_along_axis(P[:, off:off + n_full], idx[:, :, None], 1))
    X = np.concatenate(parts, 1).astype(np.float32)
    if train:
        if rot:
            th = rng.uniform(0, 2 * np.pi, B)
            c, s = np.cos(th)[:, None], np.sin(th)[:, None]
            x0, y0 = X[..., 0].copy(), X[..., 1].copy()
            X[..., 0], X[..., 1] = c * x0 - s * y0, s * x0 + c * y0
        X[..., :4] += rng.normal(0, 0.3 / 50.0, X[..., :4].shape).astype(np.float32)
    return X


def side_features(df, kinds, residual: bool = True):
    """Global scalars: [log v_pipe (if residual), n_kept, kind one-hot]."""
    cols = []
    if residual:
        cols.append(np.log(np.maximum(df["v_pipe"].to_numpy(float), 1.0)))
    cols.append(df["n_kept"].to_numpy(float))
    S = np.stack(cols, 1)
    K = np.stack([(df["kind"].to_numpy() == k).astype(float) for k in kinds], 1)
    return np.concatenate([S, K], 1).astype(np.float32)


def fit_predict(arch: str, Ptr, Str, ytr, Pte_list, Ste_list, seed=0, epochs=40, bs=32, lr=2e-3, wd=1e-4, threads=None, sub=(256, 128, 128), verbose=False, center=False):
    """Train one network on (Ptr, Str, ytr), return the (q10, q50, q90) predictions for every (P, S) pair in the lists."""
    if threads:
        torch.set_num_threads(threads)
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    m = ARCHS[arch](side_dim=Str.shape[1])
    opt = torch.optim.AdamW(m.parameters(), lr=lr, weight_decay=wd)
    n = len(Ptr)
    steps = epochs * int(np.ceil(n / bs))
    sch = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=lr, total_steps=steps)
    ymu = float(np.mean(ytr)) if center else 0.0       # centre the target: a direct log-volume head otherwise starts about 3.5 away from the data
    yt = torch.tensor(ytr - ymu, dtype=torch.float32)
    St = torch.tensor(Str)
    for ep in range(epochs):
        m.train()
        perm = rng.permutation(n)
        tot = 0.0
        for i in range(0, n, bs):
            b = perm[i:i + bs]
            if len(b) < 2:
                continue
            X = torch.tensor(subsample(Ptr[b].astype(np.float32), rng, *sub, train=True))
            loss = pinball(m(X, St[b]), yt[b])
            opt.zero_grad()
            loss.backward()
            nn.utils.clip_grad_norm_(m.parameters(), 2.0)
            opt.step()
            sch.step()
            tot += float(loss) * len(b)
        if verbose:
            print(f"ep {ep} loss {tot / n:.4f}", flush=True)
    m.eval()
    outs = []
    with torch.no_grad():
        for P, S in zip(Pte_list, Ste_list):
            o = []
            for i in range(0, len(P), 64):
                X = torch.tensor(subsample(P[i:i + 64].astype(np.float32), rng, *sub, train=False))
                o.append(m(X, torch.tensor(S[i:i + 64])).numpy())
            outs.append((np.concatenate(o) if o else np.zeros((0, 3))) + ymu)
    return outs, n_params(m)
