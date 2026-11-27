"""Debug: drop votes at depth discontinuities (3x3 depth range > thr) -- recall/precision vs registered GT. Cluster."""
import json, sys, numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
from scipy import ndimage as ndi
from foodscan.loader import Scan
from foodscan import labels as LB
from foodscan.segment import load_masks
P = Path("/nfs/roberts/project/cpsc4900/cpsc4900_njl36"); SD = P/"data/synth/nvpilot"
root = P/"data"/sys.argv[1]; thrs = [float(x) for x in sys.argv[2].split(",")]
sp = json.loads((P/"data/sam3d_synth/split.json").read_text())
orig = LB.visible_indices
state = {"thr": None}
def patched(frame, points, mask_shape, **kw):
    idx, mu, mv, w = orig(frame, points, mask_shape, **kw)
    if state["thr"] is None or len(idx) == 0: return idx, mu, mv, w
    dep = frame.masked_depth(min_conf=1); dep = np.where(dep > 0, dep, np.nan)
    mx = ndi.maximum_filter(np.nan_to_num(dep, nan=0.0), 3); mn = ndi.minimum_filter(np.nan_to_num(dep, nan=9.0), 3)
    edge = (mx - mn) > state["thr"]
    u, v, _ = LB.project(points[idx], frame.K_depth, frame.T_wc)
    e = edge[np.clip(np.floor(v).astype(int), 0, 191), np.clip(np.floor(u).astype(int), 0, 255)]
    k = ~e
    return idx[k], mu[k], mv[k], w[k]
LB.visible_indices = patched
rows = {t: [] for t in [None] + thrs}
for sc in sorted(p.name for p in (root/"scans").iterdir()):
    sd = SD/sp[sc]/"scans"/sc; res = json.loads((root/"scans"/sc/"result.json").read_text()); R, t_ = np.array(res["reg_R"]), np.array(res["reg_t"])
    z = np.load(sd/"gt/points.npz"); X, L = z["xyz"].astype(float), z["label"]
    xyz = np.load(root/"scans"/sc/"lift.npz")["xyz"]
    d, j = cKDTree((X - t_) @ R).query(xyz); gl = np.where(d < 0.004, L[j], 0)
    scan = Scan(root/"scans"/sc, poses="arkit"); masks, meta = load_masks(root/"scans"/sc); nrm = LB.estimate_normals(xyz)
    ids = [i["id"] for i in json.loads((sd/"gt.json").read_text())["items"]]
    for th in rows:
        state["thr"] = th
        lab = LB.lift_scan(scan, masks, xyz, normals=nrm, meta=meta).lift_label
        for i in ids:
            m = gl == i
            if m.sum() > 50: rows[th].append((float((lab[m] == i).mean()), float((gl[lab == i] == i).mean()) if (lab == i).any() else 0.0, float((lab[m] == 0).mean())))
for th, rr in rows.items():
    a = np.array(rr); print(f"thr={th}: n={len(a)} recall {a[:,0].mean():.3f} precision {a[:,1].mean():.3f} -> background {a[:,2].mean():.3f}; recall<0.6: {(a[:,0] < .6).sum()}")
