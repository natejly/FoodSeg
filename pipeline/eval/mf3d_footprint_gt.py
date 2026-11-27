"""Exact plan-view footprint and height-map volume of the MF3D meshes (what the plane envelope should reproduce).

    python -m eval.mf3d_footprint_gt TAR XLSX KEYS.txt OUT.json [--cell 0.002]

Per object (placed as in eval.mf3d_to_scan.load_mesh: lowest point on the table z = 0): rays straight down on a `cell` grid,
footprint = cells whose ray hits the mesh, top = z of the first hit; footprint_cm2, hmap_ml = sum(top) x cell^2.
"""
from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

import numpy as np
import open3d as o3d

from eval import mf3d_to_scan as S


def footprint(mesh, cell: float = 0.002) -> dict:
    v = np.asarray(mesh.vertices)
    lo, hi = v.min(0), v.max(0)
    xs, ys = np.arange(lo[0] + cell / 2, hi[0], cell), np.arange(lo[1] + cell / 2, hi[1], cell)
    X, Y = np.meshgrid(xs, ys)
    o = np.stack([X.ravel(), Y.ravel(), np.full(X.size, hi[2] + 0.1)], 1).astype(np.float32)
    rays = np.c_[o, np.tile([0, 0, -1.0], (len(o), 1))].astype(np.float32)
    sc = o3d.t.geometry.RaycastingScene()
    sc.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
    t = sc.cast_rays(o3d.core.Tensor(rays))["t_hit"].numpy()
    hit = np.isfinite(t)
    top = hi[2] + 0.1 - t[hit]
    return {"footprint_cm2": float(hit.sum() * cell * cell * 1e4), "hmap_ml": float(top.sum() * cell * cell * 1e6)}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("tar", type=Path); ap.add_argument("xlsx", type=Path); ap.add_argument("keys", type=Path); ap.add_argument("out", type=Path)
    ap.add_argument("--cell", type=float, default=0.002)
    a = ap.parse_args()
    keys = {l.strip() for l in a.keys.read_text().splitlines() if l.strip()}
    sheet, res = S.load_sheet(a.xlsx), {}
    for idx, cat, inst, files in S.stream_objects(a.tar, sheet):
        key = f"{cat}__{inst}"
        if key not in keys:
            continue
        with tempfile.TemporaryDirectory() as tmp:
            for fn, b in files.items():
                (Path(tmp) / fn).write_bytes(b)
            mesh = S.load_mesh(next(str(Path(tmp) / f) for f in files if f.lower().endswith(".obj")))
            res[key] = footprint(mesh, a.cell)
        print(key, res[key], flush=True)
    a.out.write_text(json.dumps(res, indent=0))


if __name__ == "__main__":
    main()
