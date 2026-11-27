"""diag9 (footprint-loss buckets) per pose condition, plus coverage: python -m eval.sam3d_synth_drift_diag ROOT/COND  -> ROOT/COND/diag.json.
Same logic as $PROJ/diag_synth/diag9.py (GT height-map cells, 2 mm, not covered by a fused point labelled as the item); adds the total GT
height-map volume so coverage = 1 - lost / total, and the covered-cell fraction."""
import json, os, sys
from pathlib import Path

import numpy as np

from foodscan.labels import project
from foodscan.loader import Scan
from foodscan.volume import Plane
from eval.sam3d_synth_prep import gt_support

P = Path("/nfs/roberts/project/cpsc4900/cpsc4900_njl36"); SD = Path(os.environ.get("SYNTH_GT", P / "data/synth/nvpilot"))
root = Path(sys.argv[1]); sp = json.loads((P / "data/sam3d_synth/split.json").read_text()); cell = 0.002
tfs = None
B = ("clean_vis_never_returned", "never_visible", "returned_label_not_item", "returned_but_no_fused_pt_in_cell")
tot = dict(gt_hm_vol=0.0, cells=0, cells_covered=0, **{k: 0.0 for k in ("lost_vol", "gap_nbr_vol", "gap_cells", "gap_nbr_cells")+ B}); per = {}
for sc in sorted(p.name for p in (root / "scans").iterdir()):
    if not (root / "scans" / sc / "lift.npz").exists():
        continue
    sd = SD / sp[sc] / "scans" / sc; res = json.loads((root / "scans" / sc / "result.json").read_text()); lz = np.load(root / "scans" / sc / "lift.npz")
    scan = Scan(root / "scans" / sc, poses="arkit")
    pl = Plane(np.array(res["plane_normal"]), res["plane_d"]); R, t = np.array(res["reg_R"]), np.array(res["reg_t"])
    sup = gt_support(sd, pl, (R, t)); z = np.load(sd / "gt/points.npz"); X, L = z["xyz"].astype(float), z["label"]; ub, vb = pl.basis()
    xyz, lab = lz["xyz"], lz["lift_label"]
    cl = [np.fromfile(sd / "gt/depth_clean" / f"{f.index:06d}.f32", dtype="<f4").reshape(192, 256) for f in scan.frames]
    ob = [f.masked_depth(min_conf=1) for f in scan.frames]
    s = {k: 0.0 for k in tot}
    def cellkey(Pt):
        uv = np.c_[Pt @ ub, Pt @ vb]; return [tuple(k) for k in np.floor(uv / cell).astype(int)]
    allpts = xyz[(pl.height(xyz) - sup.height_at(xyz)) > 0.001]; ha = pl.height(allpts) - sup.height_at(allpts); af = {}
    for k_, h_ in zip(cellkey(allpts), ha): af.setdefault(k_, []).append(h_)
    for it in res["items"]:
        i = it["id"]; G = (X[L == i] - t) @ R
        hG = pl.height(G) - sup.height_at(G); kG = cellkey(G)
        topG = {}
        for k, h, idx in zip(kG, hG, range(len(G))):
            if k not in topG or h > topG[k][0]: topG[k] = (h, idx)
        topG = {k: v for k, v in topG.items() if v[0] > 0.001}
        F = sup.points_above(xyz[lab == i], 0.001); tf = set(cellkey(F))
        s["gt_hm_vol"] += sum(v[0] for v in topG.values()) * cell * cell * 1e6
        s["cells"] += len(topG); s["cells_covered"] += sum(k in tf for k in topG)
        for k, (h, idx) in ((k, v) for k, v in topG.items() if k not in tf):
            v = h * cell * cell * 1e6; s["lost_vol"] += v
            p = G[idx]; seen_clean = seen_obs = False
            for fr, c, o in zip(scan.frames, cl, ob):
                u, vv, zc = project(p[None], fr.K_depth, fr.T_wc)
                ui, vi = int(np.floor(u[0] + 0.5)), int(np.floor(vv[0] + 0.5))
                if zc[0] > 0.05 and 0 <= ui < 256 and 0 <= vi < 192:
                    if abs(c[vi, ui] - zc[0]) < 0.012: seen_clean = True
                    if seen_clean and o[vi, ui] > 0 and abs(o[vi, ui] - zc[0]) < 0.012: seen_obs = True
            near = k in af and np.min(np.abs(np.array(af[k]) - h)) < 0.01
            if not seen_clean: s["never_visible"] += v
            elif not seen_obs: s["clean_vis_never_returned"] += v
            elif near: s["returned_label_not_item"] += v
            else:
                s["returned_but_no_fused_pt_in_cell"] += v
                s["gap_cells"] += 1                                   # sampling gap? an item point within +-2 cells (4 mm) of the empty cell
                if any((k[0] + a, k[1] + b) in tf for a in range(-2, 3) for b in range(-2, 3)):
                    s["gap_nbr_vol"] += v; s["gap_nbr_cells"] += 1
    per[sc] = s
    for k in tot: tot[k] += s[k]
    print(sc, {k: round(v) for k, v in s.items()}, flush=True)
tot["coverage_vol"] = 1 - tot["lost_vol"] / tot["gt_hm_vol"]; tot["coverage_cells"] = tot["cells_covered"] / tot["cells"]
(root / "diag.json").write_text(json.dumps(dict(total=tot, per_scene=per), indent=1))
print({k: round(v, 3) for k, v in tot.items()})
