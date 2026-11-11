"""Decompose the orbit carve error of `--volume auto` on MF3D (oracle name + GT masks, run A), per watertight non-bowl object.

    python -m eval.carve_decomp TAR XLSX SCANS SPLIT_JSON OUT [--shard K --nshards N]

Per object (mL, Z-up mesh -> ARKit world via eval.mf3d_to_scan.M), all on the scan's own camera poses (the pipeline's stride-2 views):
    v_gt       mesh volume                              v_in2 / v_in1   voxel count of the mesh at 2 / 1 mm (discretisation of the metric)
    v_topmap   plane closing of the GT mesh             v_cap           pipeline candidate set (fused footprint + top cap), nothing carved
    v1         visual hull of the GT mesh: noise-free rendered depth, bbox grid on the true plane, margin 0, 1 vote
    v1_1mm     same at 1 mm voxels                      v1_all          same, all 26 frames (stride 1)
    v2         carve within the pipeline candidate set, clean depth, margin 0, 1 vote
    v3         carve within the pipeline candidate set, clean depth, pipeline margin (k sigma_hat) and votes
    v4         the pipeline carve (noisy depth)         v4_s1 / v4_1mm   v4 on all frames / at 1 mm voxels
    ex_under / ex_cavity / ex_above   hull-excess voxels (v1 minus mesh interior) below the lowest mesh surface of the column
                                      (underside gap), between lowest and top surface (cavity), above the top / outside the footprint
"""
from __future__ import annotations

import argparse
import json
import shutil
import tempfile
import traceback
from pathlib import Path

import numpy as np
import open3d as o3d

from eval.mf3d_e2e_run import make_view, oracle_name
from eval.mf3d_to_scan import DH, DW, M, Renderer, load_mesh, load_sheet, stream_objects
from foodscan import run_meal as RM
from foodscan import volume as V
from foodscan.loader import Scan

M3 = M[:3, :3]
MINV = np.linalg.inv(M)


def clean_views(scan: Scan, rend: Renderer, stride: int):
    out = []
    for f in scan.good_frames(stride):
        Rz = MINV @ f.T_cw          # T_cw is the OpenCV camera-to-world: M @ [R.T | eye]
        R, eye = Rz[:3, :3].T, Rz[:3, 3]
        t, tp, food, _, _ = rend.cast(R, eye, rend.Kd, DW, DH)
        z = np.where(food, t, tp)
        z[~(np.isfinite(z) & (z > 0.05))] = 0.0
        out.append((f.K_depth, f.T_cw, z.reshape(DH, DW).astype(np.float32)))
    return out


def grid(mesh, vox):
    v = np.asarray(mesh.vertices)
    lo, hi = np.r_[v[:, :2].min(0) - 0.01, 0.0], np.r_[v[:, :2].max(0) + 0.01, v[:, 2].max() + 0.01]
    return [np.arange(lo[k] + vox / 2, hi[k], vox) for k in range(3)]


def slabs(ax, n=2_000_000):
    step = max(1, n // (len(ax[1]) * len(ax[2])))
    for i in range(0, len(ax[0]), step):
        yield np.stack(np.meshgrid(ax[0][i:i + step], ax[1], ax[2], indexing="ij"), -1).reshape(-1, 3)


def hull(mesh, views, vox, scene, want_excess=False):
    ax = grid(mesh, vox)
    n, inside_n, ex = 0, 0, np.zeros(3)
    for X in slabs(ax):
        keep = V.carve_survivors(X @ M3.T, views, margin=0.0, min_votes=1)
        n += int(keep.sum())
        if want_excess:
            Xk = X[keep]
            ins = scene.compute_occupancy(o3d.core.Tensor(Xk.astype(np.float32))).numpy() > 0.5
            inside_n += int(ins.sum())
            Xe = Xk[~ins]
            if len(Xe):
                up = np.c_[Xe[:, :2], np.full(len(Xe), -0.05), np.zeros((len(Xe), 2)), np.ones(len(Xe))].astype(np.float32)
                dn = np.c_[Xe[:, :2], np.full(len(Xe), 0.5), np.zeros((len(Xe), 2)), -np.ones(len(Xe))].astype(np.float32)
                tb = scene.cast_rays(o3d.core.Tensor(up))["t_hit"].numpy()
                bottom = -0.05 + tb
                tt = scene.cast_rays(o3d.core.Tensor(dn))["t_hit"].numpy()
                top = 0.5 - tt
                z = Xe[:, 2]
                nohit = ~np.isfinite(bottom)
                under = np.isfinite(bottom) & (z < bottom)
                above = nohit | (z > top)
                cav = ~under & ~above
                ex += [under.sum(), cav.sum(), above.sum()]
    mL = vox ** 3 * 1e6
    return n * mL, inside_n * mL, ex * mL


def mesh_vox(mesh, vox, scene):
    n = 0
    for X in slabs(grid(mesh, vox)):
        n += int((scene.compute_occupancy(o3d.core.Tensor(X.astype(np.float32))).numpy() > 0.5).sum())
    return n * vox ** 3 * 1e6


def topmap(scene, mesh, cell=0.002):
    v = np.asarray(mesh.vertices)
    xs = np.arange(v[:, 0].min() + cell / 2, v[:, 0].max(), cell)
    ys = np.arange(v[:, 1].min() + cell / 2, v[:, 1].max(), cell)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    top = v[:, 2].max() + 0.05
    rays = np.stack([X.ravel(), Y.ravel(), np.full(X.size, top), np.zeros(X.size), np.zeros(X.size), -np.ones(X.size)], 1).astype(np.float32)
    t = scene.cast_rays(o3d.core.Tensor(rays))["t_hit"].numpy()
    h = np.where(np.isfinite(t), top - t, np.nan).reshape(X.shape)
    fp = np.isfinite(h)
    h = V._fill_nan_inside_footprint(h)
    return float(np.nansum(h) * cell * cell * 1e6), float(fp.sum() * cell * cell * 1e4)


def one(mesh, key, scan_dir, work, gt):
    scene = o3d.t.geometry.RaycastingScene()
    scene.add_triangles(o3d.t.geometry.TriangleMesh.from_legacy(mesh))
    rec = {"key": key, "v_gt": gt["mesh_vol"], "gt_extent_cm": gt["extent_cm"]}
    rec["v_topmap"], rec["fp_gt_cm2"] = topmap(scene, mesh)
    view = make_view(scan_dir, work / key)
    cap = {}
    orig = RM.carve_item_volume

    def wrap(item_pts, plane, views, owner=None, item_id=None, **kw):
        r = orig(item_pts, plane, views, owner, item_id, **kw)
        cap.setdefault("c", (item_pts, plane, views, owner, item_id, kw, r[0]))
        return r
    RM.carve_item_volume = wrap
    try:
        res = RM.run(view, masks_dir=view / "gt/masks", names=[oracle_name(gt)], nutrition=False, poses="arkit", volume="auto", carve_legacy=True)
    finally:
        RM.carve_item_volume = orig
    ip, plane, views2, owner, iid, kw, v4 = cap["c"]
    margin = kw["margin"]
    info = res["support"].get("carve", {})
    rec.update(v4=v4, margin_mm=margin * 1e3, sigma_mm=info.get("sigma_mm"),
               plane_off_mm=float(1000 * plane.height(np.array([[0.03, 0, 0.03], [-0.03, 0, -0.03], [0.03, 0, -0.03], [-0.03, 0, 0.03]])).mean()),
               n_pts=len(ip), fp_pipe_cm2=V.item_geometry(ip, plane)["footprint_cm2"])
    rend = Renderer(mesh, 960, np.random.default_rng(0))
    sc = Scan(view, poses="arkit")
    c2 = clean_views(sc, rend, 2)
    c1 = clean_views(sc, rend, 1)
    cv = lambda views, **k: float(V.carve_item_volume(ip, plane, views, owner, iid, **k)[0])      # noqa: E731
    rec["v_cap"] = cv(c2, min_votes=10 ** 6, vote_frac=0.0)
    rec["v2"] = cv(c2, margin=0.0, min_votes=1, vote_frac=0.0)
    rec["v3"] = cv(c2, margin=margin)
    rec["v4_s1"] = float(V.carve_item_volume(ip, plane, V.depth_views(sc, stride=1), owner, iid, margin=margin)[0])
    rec["v4_1mm"] = float(V.carve_item_volume(ip, plane, views2, owner, iid, margin=margin, vox=0.001)[0])
    rec["v_in2"] = mesh_vox(mesh, 0.002, scene)
    rec["v_in1"] = mesh_vox(mesh, 0.001, scene)
    rec["v1"], _, ex = hull(mesh, c2, 0.002, scene, want_excess=True)
    rec["ex_under"], rec["ex_cavity"], rec["ex_above"] = map(float, ex)
    rec["v1_1mm"], _, _ = hull(mesh, c2, 0.001, scene)
    rec["v1_all"], _, _ = hull(mesh, c1, 0.002, scene)
    shutil.rmtree(work / key, ignore_errors=True)
    return rec


def main():
    ap = argparse.ArgumentParser()
    for x in ("tar", "xlsx", "scans", "split", "out"):
        ap.add_argument(x, type=Path)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    keys = set(json.loads(a.split.read_text()))
    sheet = load_sheet(a.xlsx)
    for idx, cat, inst, files in stream_objects(a.tar, sheet):
        key = f"{cat}__{inst}"
        dst = a.out / f"{key}.json"
        if key not in keys or idx % a.nshards != a.shard or dst.exists():
            continue
        gt = json.loads((a.scans / "orbit" / key / "gt.json").read_text())
        tmp = tempfile.mkdtemp()
        try:
            for fn, b in files.items():
                (Path(tmp) / fn).write_bytes(b)
            m0 = load_mesh(next(str(Path(tmp) / f) for f in files if f.lower().endswith(".obj")))
            mesh = o3d.geometry.TriangleMesh(m0.vertices, m0.triangles)      # geometry only: texture conversion aborts o3d
            rec = one(mesh, key, a.scans / "orbit" / key, a.out / "_views", gt)
            dst.write_text(json.dumps(rec, default=float))
            print(key, {k: round(v, 1) for k, v in rec.items() if isinstance(v, float)}, flush=True)
        except Exception:                                  # noqa: BLE001
            print("ERR", key, traceback.format_exc()[-800:], flush=True)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
