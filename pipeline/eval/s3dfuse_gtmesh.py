"""GT meshes in the SCAN WORLD (ARKit, y-up, metres) for MF3D and NV-3D objects.

    python -m eval.s3dfuse_gtmesh mf3d|nv3d OUT_DIR [--tar T --xlsx X --keys K | --assets assets_nv.jsonl --scans orbit_dir]
    python -m eval.s3dfuse_gtmesh index OUT_DIR      # merge sidecars -> <set>_index.json

Per key OUT_DIR/<set>/<key>.npz (verts f32, faces i32) + <set>/<key>.json sidecar.
Placement identical to the renderer: eval.mf3d_to_scan.load_mesh (xy-centred, min z = 0; NV: yup=True, to_m) then world = table @ M[:3,:3].T.
Restartable: existing npz are skipped.
"""
from __future__ import annotations

import argparse
import json
import tempfile
from pathlib import Path

import numpy as np
import trimesh

from eval import mf3d_to_scan as S


def save(out: Path, key: str, mesh, gt: dict) -> None:
    V = np.asarray(mesh.vertices) @ S.M[:3, :3].T
    t = trimesh.Trimesh(V, np.asarray(mesh.triangles), process=False)
    t.merge_vertices()                       # weld UV-seam duplicates (geometry unchanged)
    wt = bool(t.is_watertight and t.volume > 0)
    np.savez_compressed(out / f"{key}.npz", verts=t.vertices.astype(np.float32), faces=t.faces.astype(np.int32))
    row = {"watertight": wt, "trimesh_volume_ml": float(abs(t.volume) * 1e6), "extent": t.extents.tolist(),
           "vol_gt": gt.get("vol_gt"), "mesh_vol": gt.get("mesh_vol"), "ymin": float(t.vertices[:, 1].min())}
    (out / f"{key}.json").write_text(json.dumps(row, default=float))
    print(key, row["watertight"], round(row["trimesh_volume_ml"], 1), flush=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("kind", choices=["mf3d", "nv3d", "index"])
    ap.add_argument("out", type=Path)
    ap.add_argument("--tar", type=Path)
    ap.add_argument("--xlsx", type=Path)
    ap.add_argument("--keys", type=Path)
    ap.add_argument("--assets", type=Path)
    ap.add_argument("--scans", type=Path, help="nv3d: scans/orbit dir (gt.json per key)")
    ap.add_argument("--gtdir", type=Path, help="mf3d: scans dir with <key>/gt.json (for vol_gt)")
    a = ap.parse_args()
    if a.kind == "index":
        for s in ("mf3d", "nv3d"):
            if (a.out / s).is_dir():
                idx = {p.stem: json.loads(p.read_text()) for p in sorted((a.out / s).glob("*.json"))}
                (a.out / f"{s}_index.json").write_text(json.dumps(idx, indent=0))
                print(s, len(idx), "watertight", sum(v["watertight"] for v in idx.values()))
        return
    out = a.out / a.kind
    out.mkdir(parents=True, exist_ok=True)

    def gtj(key):
        p = (a.gtdir if a.kind == "mf3d" else a.scans) / key / "gt.json"
        return json.loads(p.read_text()) if p.exists() else {}

    if a.kind == "mf3d":
        keys = {l.strip() for l in a.keys.read_text().splitlines() if l.strip()}
        todo = {k for k in keys if not (out / f"{k}.npz").exists()}
        sheet = S.load_sheet(a.xlsx)
        for idx, cat, inst, files in S.stream_objects(a.tar, sheet, per_cat=10 ** 9):
            key = f"{cat}__{inst}"
            if key not in todo:
                continue
            with tempfile.TemporaryDirectory() as tmp:
                for fn, b in files.items():
                    (Path(tmp) / fn).write_bytes(b)
                mesh = S.load_mesh(next(str(Path(tmp) / f) for f in files if f.lower().endswith(".obj")))
            save(out, key, mesh, gtj(key))
            todo.discard(key)
        print("MISSING", sorted(todo), flush=True)
    else:
        recs = [r for r in (json.loads(l) for l in a.assets.read_text().splitlines() if l.strip()) if r["source"] == "nv3d"]
        for r in recs:
            key = Path(r["path"]).parent.name
            if (out / f"{key}.npz").exists() or not (a.scans / key / "gt.json").exists():
                continue
            save(out, key, S.load_mesh(r["path"], to_m=r["to_m"], yup=True), gtj(key))


if __name__ == "__main__":
    main()
