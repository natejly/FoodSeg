"""Adapter: synthetic scene -> the inputs of the SAM 3D real-scan eval (CPU, thesis env).

    cd pipeline; python -m eval.sam3d_synth_prep SCENE_DIR [SCENE_DIR ...] --out ROOT [--views 12]

SCENE_DIR = .../nvpilot/<split>/scans/<scene>. Per scene it writes ROOT/scans/<scene>/ (symlinks to rgb/depth/conf/gt,
GT instance masks downscaled to 960x720 as masks/, like SAM 3 masks of a real scan), runs foodscan.run_meal on it with
those GT masks (TSDF fuse + lift.npz + per-item envelope in result.json), then eval/sam3d_real/build_views.py writes
ROOT/views/<scene>__i<id>__f<frame>.npz (the SAM 3D input views of the real eval). Splits are recorded in ROOT/split.json.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import traceback
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
CARVE_MARGINS = (1, 2, 3, 4, 6)     # mm, fixed-margin sweep
AUTO_K = (0.5, 0.75, 1.0, 1.5)      # margin = max(1 mm, k sigma_hat), --volume auto


def reg_icp(src, dst, iters=30, trim=0.8):
    """Rigid trimmed ICP src -> dst, (R, t) with x' = x R^T + t (same as sam3d_synth_eval.reg_icp)."""
    import numpy as np
    from scipy.spatial import cKDTree
    R, t, tree = np.eye(3), np.zeros(3), cKDTree(dst)
    for _ in range(iters):
        s = src @ R.T + t
        d, j = tree.query(s)
        k = d <= np.quantile(d, trim)
        a, b = s[k], dst[j[k]]
        ma, mb = a.mean(0), b.mean(0)
        u, _, vt = np.linalg.svd((a - ma).T @ (b - mb))
        Ri = vt.T @ np.diag([1, 1, np.sign(np.linalg.det(vt.T @ u.T))]) @ u.T
        R, t = Ri @ R, Ri @ t + (mb - Ri @ ma)
    return R, t


def gt_support(sd: Path, plane, reg=None):
    """Oracle container support: GT container surface (label 254 of gt/points.npz, ARKit frame), reduced to its top envelope
    (within 1.5 mm of the highest point per 2 mm cell, what a scan of the empty dish sees), as foodscan.container.Support.
    Removes the container-registration error so the envelope isolates the TSDF; plates and bowls are both handled."""
    import numpy as np

    from foodscan.container import Support
    z = np.load(sd / "gt/points.npz")
    c = z["xyz"][z["label"] == 254].astype(float)
    if reg is not None:                      # v2: GT world -> the pipeline's (pose-drifted) world, (x - t) R; the fused cloud is up to ~1-2 cm off GT
        c = (c - reg[1]) @ reg[0]
    uv, h = plane.project_2d(c), plane.height(c)
    ij = np.floor((uv - uv.min(0)) / 0.002).astype(np.int64)
    _, inv = np.unique(ij, axis=0, return_inverse=True)
    inv = inv.ravel()
    hm = np.full(inv.max() + 1, -np.inf)
    np.maximum.at(hm, inv, h)
    return Support.from_points(c[h >= hm[inv] - 0.0015], plane)


def gt_run(cl: Path, sd: Path, stride: int, min_conf: int, carve: bool = False, radius: float = 0.004, lift: str = "stock", register: bool = True) -> dict:
    """run_meal's geometry with GT point labels. The pipeline's own mask lift (labels.lift_for_meal) labels only 1-5 % of an item's
    fused points on these 12-view, pose-noisy scans (the depth-consistency gate rejects them), so the envelope would measure the
    lift, not the reconstruction. Here every fused point takes the label of its nearest GT surface point (<= 4 mm, like
    synth_volume 'gt' source); fuse, support plane, label-cropped mesh prism and item filters are run_meal's. run_meal fuses every
    2nd frame at confidence >= 2 (tuned for 100+ frame scans; ~15 % of an item left in 12 views), so all views at min_conf are used."""
    import numpy as np
    from scipy.spatial import cKDTree

    from foodscan.fuse import fuse
    from foodscan.loader import Scan
    from foodscan.volume import (crop_mesh_by_label, fit_support_plane_info, label_mesh_vertices, mesh_prism_volume,
                                 points_above_plane)
    scan = Scan(cl, poses="arkit")
    mesh, pcd = fuse(scan, voxel=0.0015, stride=stride, min_conf=min_conf)
    pts = np.asarray(pcd.points)
    plane, info = fit_support_plane_info(pts, up_hint=np.array([0.0, 1.0, 0.0]))
    z = np.load(sd / "gt/points.npz")
    reg = None
    if register:        # v2: fused cloud (drifting exported poses) -> GT frame; the oracle support is then moved into the pipeline frame
        above = pts[plane.height(pts) > 0.002]
        reg = reg_icp(above[::3], z["xyz"].astype(float)[::3])
    sup = gt_support(sd, plane, reg)
    tG = cKDTree(z["xyz"])

    def label(q, scan_):
        """lift='stock': foodscan.labels.lift_for_meal on the GT masks (run_meal's call); 'gt': nearest GT point within `radius` (v1 oracle)."""
        if lift == "stock":
            from foodscan.labels import estimate_normals, lift_for_meal
            from foodscan.segment import load_masks
            masks, meta = load_masks(cl)
            return np.asarray(lift_for_meal(scan_, masks, q, normals=estimate_normals(q), meta=meta, repair=True, weighting="cos").lift_label, np.int32)
        d_, j_ = tG.query(q)
        return np.where(d_ < radius, z["label"][j_], 0).astype(np.int32)
    lab = label(pts, scan)
    np.savez_compressed(cl / "lift.npz", xyz=pts, lift_label=lab)
    food = np.where((lab >= 252), 0, lab)
    gtp = json.loads((sd / "gt.json").read_text())["table_plane_arkit"]      # exact table plane: offset of the fitted plane below it
    plane_off_mm = float(1e3 * plane.height(np.array(gtp["point"], float)[None])[0])
    plane_tilt = float(np.degrees(np.arccos(np.clip(plane.normal @ np.array(gtp["normal"]), -1, 1))))
    ds, dc = [], []
    for fr in scan.frames:                                                  # true per-ray depth noise vs the clean render (conf >= min_conf pixels)
        dd = np.fromfile(sd / "depth" / f"{fr.index:06d}.f32", dtype="<f4")
        cl_ = np.fromfile(sd / "gt/depth_clean" / f"{fr.index:06d}.f32", dtype="<f4")
        cf = np.fromfile(sd / "conf" / f"{fr.index:06d}.u8", dtype=np.uint8)
        ok = (cl_ > 0) & (cf >= min_conf) & (np.abs(dd - cl_) < 0.05)
        ds.append((dd - cl_)[ok])
    ds = np.concatenate(ds)
    sigma_true_mm, sigma_bias_mm = float(1e3 * 1.4826 * np.median(np.abs(ds - np.median(ds)))), float(1e3 * np.median(ds))
    views = owner = None
    if carve:                                                              # foodscan.volume space carving (working-tree variant only)
        from foodscan.volume import auto_carve, carve_item_volume, carve_margin, depth_noise_sigma, depth_views, make_owner
        views = depth_views(scan, stride=1, min_conf=min_conf)
        owner = make_owner(pts, food)
        sigma = depth_noise_sigma(views, plane)
    vl = label_mesh_vertices(mesh, pts, food, radius=0.003)
    names = {int(k): v["name"] for k, v in json.loads((cl / "masks/instances.json").read_text()).items()}
    items, dropped = [], []
    for i in sorted(set(food[food > 0].tolist())):
        ip = sup.points_above(pts[food == i], min_height=0.001)
        if len(ip) < 50:
            dropped.append({"id": i, "n_points": int(len(ip))})
            continue
        sub, crop = crop_mesh_by_label(mesh, vl, i, ip)
        it = {"id": i, "name": names.get(i, f"item_{i}"), "n_points": int(len(ip)), "crop": crop["crop"],
              "volume_envelope_ml": float(sup.mesh_prism_volume(sub))}
        if carve:    # their carving assumes a flat support: use the plane at the support level under this item
            from foodscan.volume import Plane
            pi = Plane(plane.normal, plane.d - float(np.median(sup.height_at(ip))))
            ipi = pi.height(ip) > 0.001
            it["carve_ml_by_margin_mm"] = {str(m): float(carve_item_volume(ip[ipi], pi, views, owner, i, margin=m / 1000)[0])
                                            for m in CARVE_MARGINS}
            it["carve_sigma_mm"] = None if sigma is None else float(sigma * 1e3)
            use, why = auto_carve(views, sigma, ip.mean(0), pi)             # the --volume auto gate (item centre, azimuth gap of the 12 views)
            it["auto"] = {str(k): {"used": bool(use), "why": why, "margin_mm": carve_margin(sigma, k, 1.0) * 1e3,
                                   "ml": float(carve_item_volume(ip[ipi], pi, views, owner, i, margin=carve_margin(sigma, k, 1.0))[0]) if use else it["volume_envelope_ml"]}
                          for k in AUTO_K}
        items.append(it)
    # envelope vs number of views: the single highest (most top-down) view, 4 evenly spaced, all (above)
    allf = list(scan.frames)
    top1 = int(np.argmin([f.T_cw[1, 2] for f in allf]))                      # forward ray pointing most downward (world y up)
    by_n = {str(len(allf)): {str(it["id"]): it["volume_envelope_ml"] for it in items}}
    for tag, sel in (("1", [top1]), ("4", list(range(0, len(allf), max(len(allf) // 4, 1)))[:4])):
        scan.frames = [allf[k] for k in sel]
        m2, p2 = fuse(scan, voxel=0.0015, stride=1, min_conf=min_conf)
        q = np.asarray(p2.points)
        l2 = label(q, scan)
        l2 = np.where(l2 >= 252, 0, l2)
        v2 = label_mesh_vertices(m2, q, l2, radius=0.003)
        by_n[tag] = {}
        for it in items:
            ip = sup.points_above(q[l2 == it["id"]], min_height=0.001)
            if len(ip) >= 20:
                sub, _ = crop_mesh_by_label(m2, v2, it["id"], ip, min_faces=20)
                by_n[tag][str(it["id"])] = float(sup.mesh_prism_volume(sub))
    return {"scan": cl.name, "env_by_nviews": by_n, "support": {"plane": {k: (float(v) if isinstance(v, (float, int, np.floating)) else v) for k, v in info.items() if k != "n_inliers"}},
            "sigma_true_mm": sigma_true_mm, "sigma_bias_mm": sigma_bias_mm, "plane_off_mm": plane_off_mm, "plane_tilt_deg": plane_tilt, "plane_normal": plane.normal.tolist(), "plane_d": float(plane.d), "lift": lift, "reg_R": None if reg is None else reg[0].tolist(), "reg_t": None if reg is None else reg[1].tolist(), "dropped_items": dropped, "items": items}


def prep(sd: Path, root: Path, n_views: int, stride: int, min_conf: int, views: bool = True, carve: bool = False, radius: float = 0.004, lift: str = "stock", register: bool = True) -> None:
    scene, split = sd.name, sd.parent.parent.name
    cl = root / "scans" / scene
    if (root / "views" / f"{scene}.done").exists():
        return
    (cl / "masks").mkdir(parents=True, exist_ok=True)
    for sub in ("rgb", "depth", "conf", "smooth_depth", "gt"):
        if not (cl / sub).exists():
            (cl / sub).symlink_to(sd / sub)
    for f in ("frames.jsonl", "meta.json", "gt.json"):
        (cl / f).write_bytes((sd / f).read_bytes())
    for p in (sd / "gt/masks").glob("*.png"):
        Image.open(p).resize((960, 720), Image.NEAREST).save(cl / "masks" / p.name)
    (cl / "masks/instances.json").write_bytes((sd / "gt/masks/instances.json").read_bytes())
    res = gt_run(cl, sd, stride, min_conf, carve, radius, lift, register)
    (cl / "result.json").write_text(json.dumps(res, indent=1))
    (root / "views").mkdir(exist_ok=True)
    if views:
      subprocess.run([sys.executable, str(HERE / "sam3d_real/build_views.py"), str(cl), str(cl / "result.json"), str(root / "views"),
                    "--n", str(n_views), "--even", "--elev", "15", "85", "--min-area", "2500", "--nbr-px", "150", "--key-by-id"],
                   check=True)
    (root / "views" / f"{scene}.done").write_text("")
    sp = root / "split.json"
    d = json.loads(sp.read_text()) if sp.exists() else {}
    d[scene] = split
    sp.write_text(json.dumps(d))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scenes", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--views", type=int, default=12)
    ap.add_argument("--stride", type=int, default=1)
    ap.add_argument("--min-conf", type=int, default=1)
    ap.add_argument("--no-views", action="store_true", help="envelope/carving only (variant roots; SAM 3D views live in one shared root)")
    ap.add_argument("--carve", action="store_true")
    ap.add_argument("--lift", default="stock", choices=["stock", "gt"], help="v2 default stock foodscan lift; gt = v1 nearest-GT-point oracle")
    ap.add_argument("--no-register", action="store_true", help="v1: GT container support in the GT frame, not registered to the pipeline frame")
    ap.add_argument("--radius", type=float, default=0.004, help="fused point -> GT label distance (m)")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    for sd in a.scenes:
        try:
            prep(sd, a.out, a.views, a.stride, a.min_conf, not a.no_views, a.carve, a.radius, a.lift, not a.no_register)
            print("ok", sd.name, flush=True)
        except Exception:                                                # noqa: BLE001
            print("FAIL", sd.name, flush=True)
            traceback.print_exc()


if __name__ == "__main__":
    main()
