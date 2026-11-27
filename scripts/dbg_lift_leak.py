"""Debug (no repo use): for one synth scene+item, why do fused points of GT item `i` get another label? Run from pipeline/ on the cluster."""
import json, sys, numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
from foodscan.loader import Scan
from foodscan import labels as LB
from foodscan.segment import load_masks
P = Path("/nfs/roberts/project/cpsc4900/cpsc4900_njl36"); SD = P/"data/synth/nvpilot"
root = P/"data"/sys.argv[1]; sc = sys.argv[2]; item = int(sys.argv[3]); win = sys.argv[4] if len(sys.argv) > 4 else None
sp = json.loads((P/"data/sam3d_synth/split.json").read_text()); sd = SD/sp[sc]/"scans"/sc
res = json.loads((root/"scans"/sc/"result.json").read_text()); R, t = np.array(res["reg_R"]), np.array(res["reg_t"])
z = np.load(sd/"gt/points.npz"); X, L = z["xyz"].astype(float), z["label"]
lz = np.load(root/"scans"/sc/"lift.npz"); xyz, lab = lz["xyz"], lz["lift_label"]
d, j = cKDTree((X - t) @ R).query(xyz); gl = np.where(d < 0.004, L[j], 0)
scan = Scan(root/"scans"/sc, poses="arkit")
masks, meta = load_masks(root/"scans"/sc)
print("mask ids per frame (first 4):", [sorted(np.unique(m).tolist()) for m in list(masks.values())[:4]], "meta", {k: v.get("name") for k, v in meta.items()})
sel = np.nonzero(gl == item)[0]
fvs = LB.collect_votes(scan, masks, xyz, None, 0.01, 1, 75.0)
tab = {}
for fv in fvs:
    s = np.isin(fv.idx, sel)
    for l in np.unique(fv.lab[s]): tab[int(l)] = tab.get(int(l), 0) + int((fv.lab[s] == l).sum())
print("votes over GT-item points by label:", tab, "points", len(sel))
# per-point: share of votes for the right id; relation to distance to the other item's GT surface
oth = L != item
do = cKDTree((X[oth] - t) @ R).query(xyz[sel])[0]
right = np.zeros(len(xyz)); tot = np.zeros(len(xyz))
for fv in fvs:
    np.add.at(tot, fv.idx, 1); np.add.at(right, fv.idx[fv.lab == item], 1)
r = right[sel] / np.maximum(tot[sel], 1)
for lo, hi in ((0, .003), (.003, .006), (.006, .012), (.012, .03), (.03, 1)):
    m = (do >= lo) & (do < hi)
    if m.any(): print(f"dist to other GT item {lo*1000:.0f}-{hi*1000:.0f} mm: n={m.sum()} mean right-vote share {r[m].mean():.2f}, label==item {(lab[sel][m] == item).mean():.2f}")

# signed depth gap (z_P - observed depth) of votes for the right vs a wrong label, for the item's points
sel_set = np.zeros(len(xyz), bool); sel_set[sel] = True
gaps_r, gaps_w = [], []
for fr, (fi, mk) in zip([f for f in scan.frames if f.index in masks], [(k, masks[k]) for k in sorted(masks) if k in {f.index for f in scan.frames}]):
    idx, mu, mv, w = LB.visible_indices(fr, xyz, mk.shape, depth_tol=0.015, min_conf=1)
    keep = sel_set[idx]; idx, mu, mv = idx[keep], mu[keep], mv[keep]
    u, v, zc = LB.project(xyz[idx], fr.K_depth, fr.T_wc)
    dep = fr.masked_depth(min_conf=1)[np.clip(np.floor(v).astype(int), 0, 191), np.clip(np.floor(u).astype(int), 0, 255)]
    lb = mk[mv, mu]
    gaps_r += (zc - dep)[lb == item].tolist(); gaps_w += (zc - dep)[(lb != item) & (lb > 0)].tolist()
for n, g in (("right-label votes", gaps_r), ("wrong-item votes", gaps_w)):
    g = np.array(g) * 1000
    if len(g): print(f"{n}: n={len(g)} gap mm (z_P - depth) pctl 10/50/90 = {np.percentile(g,10):.1f}/{np.percentile(g,50):.1f}/{np.percentile(g,90):.1f}; frac within +-3mm {np.mean(np.abs(g)<3):.2f}")
