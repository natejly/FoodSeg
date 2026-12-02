"""Why is GT-item coverage by the lifted cloud only ~67% @6mm?  Per item: spacing of the lifted cloud, NN-distance percentiles GT->cloud,
translation-only ICP (GT item -> lifted cloud) shift vector, and coverage@6mm before/after removing that shift.
Run from pipeline/ with PYTHONPATH=.:
  python ../scripts/bouchet/segb_anatomy_diag.py --runs RUNS --scenes LIST --manifest M --out CSV [--gt-full]"""
import argparse
import csv

import numpy as np
from scipy.spatial import cKDTree

from eval import segbench_score as SB
from eval.segbench_anatomy import load_lift_raw

ap = argparse.ArgumentParser()
ap.add_argument("--runs"); ap.add_argument("--scenes"); ap.add_argument("--manifest"); ap.add_argument("--out")
ap.add_argument("--gt-full", action="store_true")
a = ap.parse_args()
man = SB.load_manifest(a.manifest)
rows = []
for s in SB.parse_scenes(a.scenes):
    sd = man[s]["scan_dir"]
    gt = SB.load_gt(sd, not a.gt_full)
    p, kind = SB.find_pred(a.runs, s)
    if p is None:
        continue
    px, raw = load_lift_raw(p)
    tree = cKDTree(px)
    gx, gl = gt["xyz"], gt["label"]
    t = gx[gl == 252]
    c = t.mean(0)
    n = np.linalg.svd(t - c, full_matrices=False)[2][-1]
    if n[2] < 0:
        n = -n
    for it in gt["items"]:
        i = int(it["id"])
        G = gx[gl == i]
        if len(G) < 20:
            continue
        d, _ = tree.query(G)
        near = tree.query_ball_point(G[::10], 0.004)
        idx = np.unique(np.concatenate([np.asarray(x, int) for x in near])) if len(near) else np.zeros(0, int)
        sp = np.nan
        if len(idx) > 10:
            sp = float(np.median(cKDTree(px[idx]).query(px[idx], k=2)[0][:, 1]) * 1000)
        sh = np.zeros(3)
        for _ in range(10):
            dd, nn = tree.query(G + sh)
            m = dd < 0.015
            if m.sum() < 20:
                break
            sh = sh + (px[nn[m]] - (G[m] + sh)).mean(0)
        d2, _ = tree.query(G + sh)
        rows.append(dict(scene=s, item=i, kind=man[s].get("kind"), n_gt=len(G), cloud_spacing_mm=sp, pts_within4mm=len(idx),
                         d_med_mm=np.median(d) * 1000, d_p90_mm=np.percentile(d, 90) * 1000, cov6=float((d <= .006).mean()),
                         shift_mm=np.linalg.norm(sh) * 1000, shift_normal_mm=float(sh @ n) * 1000,
                         shift_lateral_mm=float(np.linalg.norm(sh - (sh @ n) * n)) * 1000,
                         cov6_shifted=float((d2 <= .006).mean()), d_med_shifted_mm=np.median(d2) * 1000,
                         d_p90_shifted_mm=np.percentile(d2) * 1000 if False else np.percentile(d2, 90) * 1000))
        print(s, i, {k: round(v, 2) for k, v in rows[-1].items() if isinstance(v, float)}, flush=True)
with open(a.out, "w", newline="") as fh:
    w = csv.DictWriter(fh, list(rows[0]))
    w.writeheader()
    w.writerows(rows)
print("MEAN", {k: round(float(np.nanmean([r[k] for r in rows])), 3) for k in rows[0] if k not in ("scene", "item", "kind")})
