"""Check saved scan-world GT meshes: support plane (min y ~ 0) and median NN distance lift points (label 1) -> mesh surface.

    python -m eval.s3dfuse_gtcheck GTMESH_DIR SET KEY... --lift-tpl '/path/{key}/lift.npz'
"""
import argparse
import json

import numpy as np
import trimesh
from scipy.spatial import cKDTree

ap = argparse.ArgumentParser()
ap.add_argument("root")
ap.add_argument("kind")
ap.add_argument("keys", nargs="+")
ap.add_argument("--lift-tpl", required=True)
a = ap.parse_args()
for k in a.keys:
    d = np.load(f"{a.root}/{a.kind}/{k}.npz")
    t = trimesh.Trimesh(d["verts"], d["faces"], process=False)
    L = np.load(a.lift_tpl.format(key=k))
    P = L["xyz"][L["lift_label"] == 1]
    S = t.sample(100000)
    dist = cKDTree(S).query(P)[0]
    meta = json.load(open(f"{a.root}/{a.kind}/{k}.json"))
    print(f"{k}: wt={meta['watertight']} ymin={t.vertices[:,1].min()*1e3:.2f}mm n_lift={len(P)} "
          f"median_nn={np.median(dist)*1e3:.2f}mm p90={np.percentile(dist,90)*1e3:.2f}mm", flush=True)
