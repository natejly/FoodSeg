"""Small U-Net on the plane height-map crops (amodal.features): predicts the item's amodal footprint + top + bottom height.

    python -m amodal.train --data $A --out $A/run1 [--epochs 80 --seed 0]     reads feat_{train,val,test,novel,mf3d}.npz from --data

Volume (mL) of an item, cell = 3 mm, kcal = one train-fit scalar (median GT volume / GT column volume; the column model of per-cell max/min
GT heights over-counts):
  model   A  kcal * sum over (predicted footprint | observed item cells) of relu(top - bottom)   [top = observed item top where the item is seen, else predicted]
  hybrid  B  B2 auto carve volume + kcal * sum over (predicted footprint & not observed & within 1 cell of another food item's observed cells) of
             relu(top_pred - bottom_pred)      (adds hidden columns under / next to neighbours only: no neighbour in the crop => adds exactly 0)
  ablation   same without the neighbour gate ('ungated': also adds edge cells of isolated items)
Ensemble of --seeds (logit average). Model selection on val only (epoch per seed, hidden-cell threshold by median APE of B); test / novel / MF3D are scored once.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

CELL, HS = 0.003, 0.05
THRS = (0.3, 0.4, 0.5, 0.6, 0.7)
dev = "cuda" if torch.cuda.is_available() else "cpu"


def block(i, o):
    return nn.Sequential(nn.Conv2d(i, o, 3, padding=1), nn.GroupNorm(4, o), nn.GELU(), nn.Conv2d(o, o, 3, padding=1), nn.GroupNorm(4, o), nn.GELU())


class UNet(nn.Module):
    def __init__(self, cin=7, c=24):
        super().__init__()
        ch = [c, 2 * c, 4 * c, 8 * c]
        self.enc = nn.ModuleList([block(cin, ch[0])] + [block(ch[k], ch[k + 1]) for k in range(3)])
        self.dec = nn.ModuleList([block(ch[k + 1] + ch[k], ch[k]) for k in range(3)])
        self.out = nn.Conv2d(c, 3, 1)

    def forward(self, x):
        s = []
        for k, e in enumerate(self.enc):
            x = e(x if k == 0 else F.max_pool2d(x, 2)); s.append(x)
        for k in (2, 1, 0):
            x = self.dec[k](torch.cat([F.interpolate(x, scale_factor=2, mode="bilinear", align_corners=False), s[k]], 1))
        return self.out(x)


def load(d, name):
    f = Path(d) / f"feat_{name}.npz"
    return {k: v for k, v in np.load(f, allow_pickle=True).items()} if f.exists() else None


def tens(D):
    return dict(x=torch.tensor(D["x"].astype(np.float32)), fp=torch.tensor(D["fp"].astype(np.float32)),
                top=torch.tensor(D["top"].astype(np.float32)) / HS, bot=torch.tensor(D["bot"].astype(np.float32)) / HS)


def volumes(out, x, kcal, thr):
    """per-item (V_A_ml, added_ml) for sigmoid threshold thr; out (B,3,H,W), x (B,7,H,W) inputs."""
    p = torch.sigmoid(out[:, 0]); obs = x[:, 2] > 0.5
    top_p, bot_p = out[:, 1], out[:, 2]
    top_eff = torch.where(obs, x[:, 3], top_p)
    m = (p > thr) | obs
    va = kcal * (m * F.relu(top_eff - bot_p)).sum((1, 2)) * HS * CELL ** 2 * 1e6
    hid = (p > thr) & ~obs
    col = F.relu(top_p - bot_p) * HS * CELL ** 2 * 1e6 * kcal
    nb = F.max_pool2d((x[:, 4] > 0.5).float()[:, None], 3, 1, 1)[:, 0] > 0.5
    occ = (hid & (x[:, 4] > 0.5) & (x[:, 5] > top_p))                       # observed neighbour surface above the predicted item top: truly occluded
    return va, (hid & nb) * col, hid * col, occ * col


@torch.no_grad()
def predict(models, T, kcal, bs=32):
    """{thr: (V_A, added_gated, added_ungated, added_occluded)} per item, logits averaged over the models."""
    res = {thr: ([], [], [], []) for thr in THRS}
    for m in models:
        m.eval()
    for i in range(0, len(T["x"]), bs):
        x = T["x"][i:i + bs].to(dev); o = torch.stack([m(x) for m in models]).mean(0)
        for thr in THRS:
            va, g, u, oc = volumes(o, x, kcal, thr)
            for l, v in zip(res[thr], (va, g.sum((1, 2)), u.sum((1, 2)), oc.sum((1, 2)))):
                l.append(v.cpu())
    return {thr: tuple(torch.cat(l).numpy() for l in ls) for thr, ls in res.items()}


def ape_stats(est, gt):
    s = 100 * (est / gt - 1)
    return float(np.median(abs(s))), float(np.mean(abs(s))), float(np.median(s))


def val_score(P, D, thr):
    ok = np.isfinite(D["auto_ml"]); va, ad = P[thr][:2]
    return ape_stats((D["auto_ml"] + ad)[ok], D["gt_ml"][ok])[0]


def aug(t):
    k = np.random.randint(4); f = np.random.rand() < 0.5
    t = {n: torch.rot90(v, k, (-2, -1)) for n, v in t.items()}
    return {n: (torch.flip(v, (-1,)) if f else v) for n, v in t.items()}


def train_one(a, T, S, kcal, gt_ml, seed):
    torch.manual_seed(seed); np.random.seed(seed)
    model = UNet(c=a.c).to(dev)
    opt = torch.optim.AdamW(model.parameters(), 2e-3, weight_decay=1e-4)
    N, bs = len(T["train"]["x"]), 16; sched = torch.optim.lr_scheduler.OneCycleLR(opt, 2e-3, total_steps=a.epochs * ((N + bs - 1) // bs))
    best = (1e9, None)
    for ep in range(a.epochs):
        model.train(); perm = torch.randperm(N); tl = 0
        for i in range(0, N, bs):
            idx = perm[i:i + bs]
            b = aug({n: v[idx] for n, v in T["train"].items()}); b = {n: v.to(dev) for n, v in b.items()}
            o = model(b["x"]); p = torch.sigmoid(o[:, 0]); fp = b["fp"]
            nbh = (F.max_pool2d(b["x"][:, 4:5], 3, 1, 1)[:, 0] > 0.5) & (b["x"][:, 2] < 0.5)           # neighbour-covered, unobserved cells
            w = 1 + (a.wnb - 1) * nbh.float()
            bce = F.binary_cross_entropy_with_logits(o[:, 0], fp, weight=w)
            dice = 1 - (2 * (p * fp).sum((1, 2)) + 1) / (p.sum((1, 2)) + fp.sum((1, 2)) + 1)
            reg = ((o[:, 1] - b["top"]).abs() + (o[:, 2] - b["bot"]).abs()) * fp * w
            reg = reg.sum() / (fp * w).sum().clamp(min=1) * HS * 1000 / 5
            obs = (b["x"][:, 2] > 0.5).float(); te = obs * b["x"][:, 3] + (1 - obs) * o[:, 1]; m = torch.maximum(p, obs)
            V = kcal * (m * F.relu(te - o[:, 2])).sum((1, 2)) * HS * CELL ** 2 * 1e6
            vl = ((V / gt_ml[idx].to(dev).clamp(min=1)) - 1).abs().mean()
            loss = bce + dice.mean() + reg + a.wvol * vl
            opt.zero_grad(); loss.backward(); opt.step(); sched.step(); tl += loss.item() * len(idx)
        if ep % 2 == 1 or ep == a.epochs - 1:
            P = predict([model], T["val"], kcal); sc = float(np.mean([val_score(P, S["val"], thr) for thr in THRS]))   # smoother than one thr
            print(f"seed {seed} ep {ep} loss {tl / N:.3f} val median APE (gated hybrid, mean over thr) {sc:.2f}", flush=True)
            if ep >= a.epochs // 3 and sc < best[0]:
                best = (sc, {k: v.detach().cpu().clone() for k, v in model.state_dict().items()})
    model.load_state_dict(best[1]); return model, best[0]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--data", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--epochs", type=int, default=80); ap.add_argument("--seeds", default="0,1,2"); ap.add_argument("--c", type=int, default=24)
    ap.add_argument("--wvol", type=float, default=1.0); ap.add_argument("--load", default="", help="run dir: skip training, re-score its model.pt (new gates)"); ap.add_argument("--wnb", type=float, default=1.0, help="BCE / height-loss weight of neighbour-covered unobserved cells")
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    S = {n: load(a.data, n) for n in ("train", "val", "test", "novel", "mf3d")}
    tr = S["train"]; col = ((tr["top"].astype(np.float64) - tr["bot"]) * tr["fp"]).sum((1, 2)) * CELL ** 2 * 1e6
    kcal = float(np.median(tr["gt_ml"] / col)); print("train items", len(col), "kcal", kcal, flush=True)
    T = {n: (tens(D) if D is not None else None) for n, D in S.items()}
    gt_ml = torch.tensor(tr["gt_ml"], dtype=torch.float32)
    models = []
    if a.load:
        ck = torch.load(Path(a.load) / "model.pt", map_location=dev); kcal = ck["kcal"]
        for sdict in ck["sds"]:
            m = UNet(c=ck["c"]).to(dev); m.load_state_dict(sdict); models.append(m)
    else:
        for sd in [int(x) for x in a.seeds.split(",")]:
            m, sc = train_one(a, T, S, kcal, gt_ml, sd); models.append(m); print(f"seed {sd}: best val score {sc:.2f}; params {sum(p.numel() for p in m.parameters())}", flush=True)
    P = predict(models, T["val"], kcal); sc = {thr: val_score(P, S["val"], thr) for thr in THRS}; thr = min(sc, key=sc.get)
    print("ensemble val median APE per thr", {k: round(v, 2) for k, v in sc.items()}, "-> thr", thr, flush=True)
    json.dump(dict(thr=thr, kcal=kcal, val_by_thr=sc, args=vars(a)), open(out / "selection.json", "w"))
    torch.save(dict(sds=[m.state_dict() for m in models], thr=thr, kcal=kcal, c=a.c), out / "model.pt")
    for n in ("train", "val", "test", "novel", "mf3d"):
        if S[n] is None:
            continue
        P = predict(models, T[n], kcal); D = S[n]; va, ad, au, ao = P[thr]
        rows = [dict(scene=str(D["scene"][k]), id=int(D["id"][k]), name=str(D["name"][k]), source=str(D["source"][k]), gt_ml=float(D["gt_ml"][k]),
                     auto_ml=float(D["auto_ml"][k]), stk=float(D["stk"][k]), model_ml=float(va[k]), added_ml=float(ad[k]),
                     hybrid_ml=float(D["auto_ml"][k] + ad[k]), hybrid_ungated_ml=float(D["auto_ml"][k] + au[k]), hybrid_occl_ml=float(D["auto_ml"][k] + ao[k])) for k in range(len(va))]
        json.dump(rows, open(out / f"rows_{n}.json", "w"))
    print("done")


if __name__ == "__main__":
    main()
