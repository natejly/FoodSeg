"""Placement check of the GT meshes against the fused observed points of the harness (diagnostic)."""
import sys
from pathlib import Path

sys.path[:] = [str(Path(__file__).resolve().parents[1])] + [p for p in sys.path if p not in ("", str(Path(__file__).resolve().parent))]
import numpy as np
import trimesh
from scipy.spatial import cKDTree

from amodal_scene import shapes as SH
from amodal_scene.scene import Scene

ds, scene = sys.argv[1], sys.argv[2]
sc = Scene(ds, scene)
for it in sc.items:
    iid = int(it["id"])
    mesh, info = SH.gt_mesh(sc, iid, it.get("gt_ml"))
    if mesh is None:
        continue
    obs = sc.item_points(iid)
    S = np.asarray(trimesh.sample.sample_surface(mesh, 20000, seed=0)[0])
    d, j = cKDTree(S).query(obs)
    off = (obs - S[j]).mean(0) * 1e3
    n = sc.plane.normal
    print(iid, it["name"], "nn med/p90 mm", np.median(d) * 1e3, np.percentile(d, 90) * 1e3, "mean offset mm", off.round(1), "along n", off @ n,
          "mesh min height mm", sc.plane.height(mesh.vertices).min() * 1e3, "support med", np.median(sc.sup.height_at(obs)) * 1e3)
