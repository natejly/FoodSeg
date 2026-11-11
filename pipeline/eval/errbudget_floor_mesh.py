"""Floor audit A: MF3D mesh-quality audit of the 299 selected objects (cluster; streams the tar).

    python -m eval.errbudget_floor_mesh TAR XLSX OUT.csv [--shard K --nshards N]

Per object: sheet volume, watertight (mf3d_to_scan.mesh_volume definition), signed/abs volume, boundary / non-manifold
edge counts, inconsistent winding, duplicate / degenerate faces, connected components with signed volumes (inner shells =
negative-volume components), convex-hull ratio, voxel-filled volume (bias is calibrated on the watertight objects), repaired
volume (trimesh merge + fill_holes + fix_normals), z-slice area profile (base plate), implied density.
"""
from __future__ import annotations

import argparse
import csv
import shutil
import tempfile
from pathlib import Path

import numpy as np
import open3d as o3d
import trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

from eval.mf3d_to_scan import load_mesh, load_sheet, mesh_volume, stream_objects


def audit(mesh) -> dict:
    v = np.asarray(mesh.vertices)
    f0 = np.asarray(mesh.triangles)
    out = {"n_verts": len(v), "n_faces_raw": len(f0)}
    _, inv = np.unique(np.round(v * 1e6).astype(np.int64), axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    f = inv[f0]
    nu = int(inv.max()) + 1
    deg = (f[:, 0] == f[:, 1]) | (f[:, 1] == f[:, 2]) | (f[:, 0] == f[:, 2])
    out["n_degenerate_idx"] = int(deg.sum())
    f = f[~deg]
    vw = np.zeros((nu, 3))
    vw[inv] = v
    out["n_faces"] = len(f)
    tri = vw[f]
    cr = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = 0.5 * np.linalg.norm(cr, axis=1)
    out["n_zero_area"] = int((area < 1e-12).sum())
    out["area_cm2"] = float(area.sum() * 1e4)
    sv = np.einsum("ij,ij->i", tri[:, 0], np.cross(tri[:, 1], tri[:, 2])) / 6 * 1e6        # mL per face
    out["signed_vol_ml"] = float(sv.sum())
    out["abs_vol_ml"] = abs(out["signed_vol_ml"])
    out["n_duplicate_faces"] = int(len(f) - len(np.unique(np.sort(f, axis=1), axis=0)))
    de = np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]])
    ue = np.sort(de, axis=1)
    key = ue[:, 0].astype(np.int64) * nu + ue[:, 1]
    uk, ix, cnt = np.unique(key, return_inverse=True, return_counts=True)
    out["n_edges"] = len(uk)
    out["n_boundary_edges"] = int((cnt == 1).sum())
    out["n_nonmanifold_edges"] = int((cnt > 2).sum())
    out["boundary_frac"] = float((cnt == 1).mean())
    dirsign = np.where(de[:, 0] < de[:, 1], 1, -1)
    ssum = np.bincount(ix.reshape(-1), weights=dirsign, minlength=len(uk))
    out["n_wind_inconsistent_edges"] = int(((cnt == 2) & (ssum != 0)).sum())
    out["watertight_def"] = bool((cnt == 2).all())
    A = coo_matrix((np.ones(len(f) * 3), (np.repeat(np.arange(len(f)), 3), f.reshape(-1))), shape=(len(f), nu)).tocsr()
    ncomp, lab = connected_components((A @ A.T), directed=False)
    cv = np.bincount(lab, weights=sv, minlength=ncomp)
    out["n_components"] = int(ncomp)
    out["comp_vols_ml"] = ";".join(f"{x:.2f}" for x in sorted(cv, key=abs, reverse=True)[:6])
    pos, neg = cv[cv > 0].sum(), -cv[cv < 0].sum()
    out["comp_pos_ml"], out["comp_neg_ml"] = float(pos), float(neg)      # negative = inner shells / inside-out components
    out["sign_flip_frac"] = float(min(pos, neg) / max(pos + neg, 1e-9))
    t = trimesh.Trimesh(vw, f, process=False)
    out["tm_watertight"], out["tm_winding"], out["tm_is_volume"] = bool(t.is_watertight), bool(t.is_winding_consistent), bool(t.is_volume)
    out["euler"] = int(t.euler_number)
    ext = np.ptp(vw, 0)
    out["ext_x_cm"], out["ext_y_cm"], out["ext_z_cm"] = (100 * ext).round(2)
    try:
        out["hull_vol_ml"] = float(t.convex_hull.volume * 1e6)
    except Exception:                                     # noqa: BLE001
        out["hull_vol_ml"] = float("nan")
    out["obb_vol_ml"] = float(np.prod(ext) * 1e6)
    pitch = float(ext.max() / 120)
    try:
        vx = t.voxelized(pitch).fill()
        out["vox_fill_ml"] = float(vx.volume * 1e6)
        m = vx.matrix
        zax = int(np.argmax(m.shape)) if False else 2           # mesh is on z = 0, Z up
        area_z = m.sum(axis=(0, 1)) * pitch ** 2 * 1e4
        k = max(1, int(round(0.003 / pitch)))
        k2, k3 = int(round(0.005 / pitch)), int(round(0.015 / pitch))
        nxt = area_z[k2:k3].mean() if (k3 > k2 and len(area_z) >= k3) else float("nan")
        out["slice_bottom_over_next"] = float(area_z[:k].mean() / nxt) if nxt and nxt > 0 else float("nan")
    except Exception as e:                                # noqa: BLE001
        out["vox_fill_ml"] = float("nan")
        out["vox_err"] = repr(e)[:80]
    try:
        r = trimesh.Trimesh(v, f0, process=False)
        try:
            r.merge_vertices(digits_vertex=4)
        except TypeError:
            r.merge_vertices()
        r.update_faces(r.nondegenerate_faces())
        trimesh.repair.fill_holes(r)
        trimesh.repair.fix_normals(r)
        out["repair_watertight"] = bool(r.is_watertight)
        out["repair_vol_ml"] = abs(float(r.volume)) * 1e6 if r.is_watertight else float("nan")
    except Exception:                                     # noqa: BLE001
        out["repair_watertight"] = False
        out["repair_vol_ml"] = float("nan")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("tar", type=Path)
    ap.add_argument("xlsx", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args()
    sheet = load_sheet(a.xlsx)
    rows = []
    for idx, cat, inst, files in stream_objects(a.tar, sheet):
        if idx % a.nshards != a.shard:
            continue
        s = sheet[(cat, inst.lower())]
        tmp = tempfile.mkdtemp()
        try:
            for fn, b in files.items():
                (Path(tmp) / fn).write_bytes(b)
            obj = next(str(Path(tmp) / x) for x in files if x.lower().endswith(".obj"))
            m0 = o3d.io.read_triangle_mesh(obj, enable_post_processing=False)
            raw_ptp = float(np.ptp(np.asarray(m0.vertices), 0).max()) if len(m0.vertices) else None
            mesh = load_mesh(obj)
            wt, mv = mesh_volume(mesh)
            r = {"idx": idx, "key": f"{cat}__{inst}", "category": cat, "inst": inst, "bowl": "(bowl)" in cat.lower(),
                 "sheet_vol_ml": s["vol_gt"], "weight_g": s["weight_g"], "watertight": wt, "mesh_vol_ml": mv,
                 "raw_ptp": raw_ptp, "density_implied": s["weight_g"] / s["vol_gt"]}
            r.update(audit(mesh))
        except Exception as e:                            # noqa: BLE001
            r = {"idx": idx, "key": f"{cat}__{inst}", "error": repr(e)[:200]}
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        rows.append(r)
        print(idx, r.get("key"), r.get("watertight"), r.get("error", ""), flush=True)
    cols = sorted({k for r in rows for k in r}, key=lambda k: (k not in ("idx", "key"), k))
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with open(a.out, "w", newline="") as fh:
        w = csv.DictWriter(fh, cols)
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
