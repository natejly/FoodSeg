"""GT mesh geometry of MF3D scan objects for the SAM 3D shape metrics (open3d, thesis env; streams the tar like mf3d_footprint_gt).

    python -m eval.mf3d_sam3d_gt TAR XLSX KEYS.txt SCANS_ORBIT OUT_DIR

Per key OUT_DIR/<key>.npz: surf (N,3) surface samples in the scan (ARKit) world, hidden (N,) bool = not seen from any orbit camera
(vertical ray test is not used: the actual 24+2 camera centres are, 1 mm tolerance), vol_ml (mesh volume if watertight).
Mesh placement = eval.mf3d_to_scan.load_mesh then table (x, y, z) -> ARKit (x, z, -y), so no registration to the fused cloud is needed.
"""
from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

import numpy as np
import open3d as o3d

from eval import mf3d_to_scan as S


def one(mesh, frames_jsonl: Path, n: int = 40000) -> dict:
    pc = mesh.sample_points_uniformly(n)
    X = np.asarray(pc.points)
    sc = o3d.t.geometry.RaycastingScene()
    sc.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
    seen = np.zeros(len(X), bool)
    for line in frames_jsonl.read_text().splitlines():
        T = np.array(json.loads(line)["transform"])          # ARKit cam->world
        # back to table frame: M is orthogonal, table = M^T world
        eye = S.M[:3, :3].T @ T[:3, 3]
        d = X - eye
        dist = np.linalg.norm(d, axis=1)
        rays = np.c_[np.tile(eye, (len(X), 1)), d / dist[:, None]].astype(np.float32)
        t = sc.cast_rays(o3d.core.Tensor(rays))["t_hit"].numpy()
        seen |= np.abs(t - dist) < 0.001
    W = X @ S.M[:3, :3].T                                      # table -> ARKit world
    return {"surf": W.astype(np.float32), "hidden": ~seen}


def main() -> None:
    ap = argparse.ArgumentParser()
    for k in ("tar", "xlsx", "keys", "scans", "out"):
        ap.add_argument(k, type=Path)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    keys = {l.strip() for l in a.keys.read_text().splitlines() if l.strip()}
    sheet = S.load_sheet(a.xlsx)
    for idx, cat, inst, files in S.stream_objects(a.tar, sheet):
        key = f"{cat}__{inst}"
        if key not in keys or (a.out / f"{key}.npz").exists():
            continue
        with tempfile.TemporaryDirectory() as tmp:
            for fn, b in files.items():
                (Path(tmp) / fn).write_bytes(b)
            mesh = S.load_mesh(next(str(Path(tmp) / f) for f in files if f.lower().endswith(".obj")))
            r = one(mesh, a.scans / key / "frames.jsonl")
        np.savez_compressed(a.out / f"{key}.npz", **r)
        print(key, int(r["hidden"].sum()), "hidden of", len(r["hidden"]), flush=True)


if __name__ == "__main__":
    main()
