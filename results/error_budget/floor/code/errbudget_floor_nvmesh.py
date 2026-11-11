"""Floor audit B2: mesh-quality audit of the 105 NV-3D assets as the benchmark loads them (to_m, Y-up -> Z-up, UV-seam weld).

    python -m eval.errbudget_floor_nvmesh ASSETS_NV.jsonl OUT.csv
Reuses errbudget_floor_mesh.audit; adds ref_volume_ml / to_m / truth_src, the orientation determinant, hull / voxel-fill / trimesh-repaired volumes
relative to ref (the mass-derived GT), and for the open meshes the origin-dependence of the open-surface 'volume' (shift the mesh 10 cm).
"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import open3d as o3d

from eval.errbudget_floor_mesh import audit
from eval.mf3d_to_scan import load_mesh, mesh_volume


def main() -> None:
    recs = [json.loads(line) for line in open(sys.argv[1])]
    recs = [r for r in recs if r["source"] == "nv3d"]
    rows = []
    for r in recs:
        try:
            mesh = load_mesh(r["path"], to_m=r["to_m"], yup=True)
            wt, mv = mesh_volume(mesh)
            row = {"id": r["id"], "name": r["name"], "to_m": r["to_m"], "ref_ml": r["ref_volume_ml"], "mass_g": r["mass_g"], "density_g_ml": r["density_g_ml"],
                   "volume_source": r["volume_source"], "watertight_pipeline": wt, "mesh_vol_ml": mv}
            row.update(audit(mesh))
            # origin dependence of the signed tetra sum for an open surface
            v, f = np.asarray(mesh.vertices), np.asarray(mesh.triangles)
            for tag, off in (("shift10cm", np.array([0.1, 0.0, 0.05])),):
                t = (v + off)[f]
                row[f"signed_{tag}_ml"] = float(np.einsum("ij,ij->i", t[:, 0], np.cross(t[:, 1], t[:, 2])).sum() / 6 * 1e6)
            row["det_yup"] = float(np.linalg.det(np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])))
            rows.append(row)
            print(r["id"], wt, f"vol {mv:.2f} ref {r['ref_volume_ml']:.2f}", flush=True)
        except Exception as e:                            # noqa: BLE001
            rows.append({"id": r["id"], "error": repr(e)[:200]})
            print(r["id"], "ERROR", e, flush=True)
    cols = sorted({k for x in rows for k in x}, key=lambda k: (k not in ("id", "name"), k))
    with open(sys.argv[2], "w", newline="") as fh:
        w = csv.DictWriter(fh, cols)
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
