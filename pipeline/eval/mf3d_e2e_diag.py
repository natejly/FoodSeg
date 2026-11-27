"""Diagnostics for the geometry error of the MF3D end-to-end runs (watertight meshes only, so mesh_vol is exact).

    python -m eval.mf3d_e2e_diag TAR XLSX SCANS OUT [--shard K --nshards N]

Per object, volume (mL) from independent rules, each vs mesh_vol:
    gt_topmap   plane closing of the GT mesh itself (ray-cast height map from above, 2 mm cells): the floor for any
                top-surface rule, no TSDF, no noise
    carve_orbit / carve_top1   space carving (2 mm voxels, margin 4 mm) from the scan's saved depth frames
    plane_off_mm   fitted support-plane height error at the table under the object (fuse + fit_support_plane_info)
Also writes OUT/overlay/<key>.npz (GT mesh vs fused mesh vertices, Z-up metres) for the first 3 objects.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import open3d as o3d

from eval.mf3d_to_scan import M, load_mesh, load_sheet, stream_objects
from foodscan.fuse import fuse
from foodscan.loader import Scan
from foodscan.volume import _fill_nan_inside_footprint, carve_survivors, fit_support_plane_info
import tempfile, shutil

M3 = M[:3, :3]


def gt_topmap(mesh, cell=0.002) -> float:
    v = np.asarray(mesh.vertices)
    xs = np.arange(v[:, 0].min() + cell / 2, v[:, 0].max(), cell)
    ys = np.arange(v[:, 1].min() + cell / 2, v[:, 1].max(), cell)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    top = v[:, 2].max() + 0.05
    rays = np.stack([X.ravel(), Y.ravel(), np.full(X.size, top), np.zeros(X.size), np.zeros(X.size), -np.ones(X.size)], 1).astype(np.float32)
    sc = o3d.t.geometry.RaycastingScene()
    sc.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
    t = sc.cast_rays(o3d.core.Tensor(rays))["t_hit"].numpy()
    h = np.where(np.isfinite(t), top - t, np.nan).reshape(X.shape)
    h = _fill_nan_inside_footprint(h)
    return float(np.nansum(h) * cell * cell * 1e6)


def carve(scan: Scan, frames, bounds, vox=0.002, margin=0.004) -> float:
    lo, hi = bounds
    ax = [np.arange(lo[k] + vox / 2, hi[k], vox) for k in range(3)]
    X = np.stack(np.meshgrid(*ax, indexing="ij"), -1).reshape(-1, 3)
    X = X[X[:, 2] > 0]
    keep = carve_survivors(X @ M3.T, [(f.K_depth, f.T_cw, f.depth()) for f in frames], margin=margin)   # Z-up -> ARKit world
    return float(keep.sum() * vox ** 3 * 1e6)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("tar", type=Path); ap.add_argument("xlsx", type=Path); ap.add_argument("scans", type=Path); ap.add_argument("out", type=Path)
    ap.add_argument("--shard", type=int, default=0); ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args()
    (a.out / "overlay").mkdir(parents=True, exist_ok=True)
    sheet = load_sheet(a.xlsx)
    n_over = 0
    for idx, cat, inst, files in stream_objects(a.tar, sheet):
        key = f"{cat}__{inst}"
        gp = a.scans / "orbit" / key / "gt.json"
        dst = a.out / f"{key}.json"
        if not gp.exists() or idx % a.nshards != a.shard or dst.exists():
            continue
        gt = json.loads(gp.read_text())
        if not gt["watertight"]:
            continue
        tmp = tempfile.mkdtemp()
        try:
            for fn, b in files.items():
                (Path(tmp) / fn).write_bytes(b)
            mesh = load_mesh(next(str(Path(tmp) / f) for f in files if f.lower().endswith(".obj")))
            v = np.asarray(mesh.vertices)
            bounds = (np.r_[v[:, :2].min(0) - 0.01, 0.0], np.r_[v[:, :2].max(0) + 0.01, v[:, 2].max() + 0.01])
            rec = {"key": key, "mesh_vol": gt["mesh_vol"], "gt_topmap": gt_topmap(mesh)}
            for var in ("orbit", "top1"):
                sc = Scan(a.scans / var / key, poses="arkit")
                fr = sc.frames if var == "orbit" else sc.frames[:1]
                rec[f"carve_{var}"] = carve(sc, fr, bounds)
                if var == "orbit":
                    mesh_f, pcd = fuse(sc, voxel=0.0015, stride=2)
                    plane, _ = fit_support_plane_info(np.asarray(pcd.points), up_hint=np.array([0, 1.0, 0]))
                    tab = np.array([[0.03, 0, 0.03], [-0.03, 0, -0.03], [0.03, 0, -0.03], [-0.03, 0, 0.03]])
                    rec["plane_off_mm"] = float(1000 * plane.height(tab).mean())
                    if n_over < 3:
                        fv = np.asarray(mesh_f.vertices)
                        fv = fv[np.linalg.norm(fv - np.median(fv, 0), axis=1) < 0.2] @ M3          # ARKit -> Z-up
                        np.savez_compressed(a.out / "overlay" / f"{key}.npz", gt=v[::max(len(v) // 20000, 1)], fused=fv[::max(len(fv) // 40000, 1)])
                        n_over += 1
            dst.write_text(json.dumps(rec))
            print(key, {k: round(x, 1) for k, x in rec.items() if k != "key"}, flush=True)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
