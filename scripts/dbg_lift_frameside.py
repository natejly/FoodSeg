"""Debug: frame-side lift (frame's own back-projected depth labelled by its mask, NN-transferred to the cloud) vs the point-side vote. Cluster."""
import json, sys, numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
from foodscan.loader import Scan
from foodscan import labels as LB
from foodscan.segment import load_masks
P = Path("/nfs/roberts/project/cpsc4900/cpsc4900_njl36"); SD = P/"data/synth/nvpilot"
root = P/"data"/sys.argv[1]; R_ = float(sys.argv[2]) if len(sys.argv) > 2 else 0.004
sp = json.loads((P/"data/sam3d_synth/split.json").read_text())
rows = {"point": [], "frame": []}
for sc in sorted(p.name for p in (root/"scans").iterdir()):
    sd = SD/sp[sc]/"scans"/sc; res = json.loads((root/"scans"/sc/"result.json").read_text()); R, t = np.array(res["reg_R"]), np.array(res["reg_t"])
    z = np.load(sd/"gt/points.npz"); X, L = z["xyz"].astype(float), z["label"]
    xyz = np.load(root/"scans"/sc/"lift.npz")["xyz"]
    d, j = cKDTree((X - t) @ R).query(xyz); gl = np.where(d < 0.004, L[j], 0)
    scan = Scan(root/"scans"/sc, poses="arkit"); masks, meta = load_masks(root/"scans"/sc)
    nrm = LB.estimate_normals(xyz)
    ids = [i["id"] for i in json.loads((sd/"gt.json").read_text())["items"]]
    lab_p = LB.lift_scan(scan, masks, xyz, normals=nrm, meta=meta).lift_label
    tree = cKDTree(xyz); nL = int(max(m.max() for m in masks.values())) + 1
    votes = np.zeros((len(xyz), nL), np.float32)
    for f in scan.frames:
        if f.index not in masks: continue
        mk = masks[f.index]; dep = f.masked_depth(min_conf=1)
        v, u = np.nonzero(dep > 0.05); zz = dep[v, u]; K = f.K_depth
        pc = np.stack([(u + 0.5 - K[0, 2]) * zz / K[0, 0], (v + 0.5 - K[1, 2]) * zz / K[1, 1], zz], 1)
        W = pc @ f.T_cw[:3, :3].T + f.T_cw[:3, 3]
        mh, mw = mk.shape
        lb = mk[np.clip(((v + 0.5) * mh / dep.shape[0]).astype(int), 0, mh-1), np.clip(((u + 0.5) * mw / dep.shape[1]).astype(int), 0, mw-1)]
        dd, jj = tree.query(W, distance_upper_bound=R_)
        ok = np.isfinite(dd)
        np.add.at(votes, (jj[ok], lb[ok]), 1.0)
    lab_f = np.where(votes[:, 1:].sum(1) > 0, votes.argmax(1), 0)
    for key, lab in (("point", lab_p), ("frame", lab_f)):
        for i in ids:
            m = gl == i
            if m.sum() > 50:
                rows[key].append((sc, i, float((lab[m] == i).mean()), float((gl[lab == i] == i).mean()) if (lab == i).any() else 0.0))
for k, rr in rows.items():
    print(f"{k}: n={len(rr)} recall {np.mean([r[2] for r in rr]):.3f} precision {np.mean([r[3] for r in rr]):.3f} recall<0.6: {sum(r[2] < .6 for r in rr)}")
for a, b in zip(rows["point"], rows["frame"]):
    if abs(a[2] - b[2]) > .15: print("  ", a[0], a[1], round(a[2], 2), "->", round(b[2], 2))
