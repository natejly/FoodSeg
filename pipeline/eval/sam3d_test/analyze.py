"""Volumes + metrics for the SAM 3D vs plane-closing test (CPU; thesis env, PYTHONPATH=<repo>/pipeline).
    python analyze.py <views_dir> <sam3d_dir> <assets_dir> <out_dir>
Methods per (object, view): plane (eval.mf3d_views.top_surface_volume on the visible depth points = the repo's plane
closing), sam3d_{pm,mono}_raw (SAM 3D layout scale as predicted; pm = metric pointmap conditioning), *_icp (scaled ICP of
the camera-facing part of the mesh onto the visible depth points), *_oracle (scale s.t. largest oriented-bbox extent
== ground truth's). Volume = s^3 * V_local, V_local from the filled local mesh.
"""
import json, sys
from pathlib import Path
import numpy as np, trimesh
from scipy.spatial import cKDTree
from eval.mf3d_views import top_surface_volume
from pytorch3d_free import quat_to_R, CV2P3D

CONTAINERS = ("bowl", "mug", "ramekin", "pan", "dish", "basket")


def local_volume(V, F):
    m = trimesh.Trimesh(V, F, process=True)
    m.merge_vertices(); m.remove_unreferenced_vertices()
    if m.is_watertight and m.volume > 0:
        return float(m.volume), "watertight", m
    pitch = float(m.extents.max()) / 192
    vox = m.voxelized(pitch).fill()
    return float(vox.volume), "voxfill", m


def umeyama(src, dst):
    ms, md = src.mean(0), dst.mean(0)
    S, D = src - ms, dst - md
    U, sig, Vt = np.linalg.svd(D.T @ S / len(src))
    dd = np.ones(3); dd[-1] = np.sign(np.linalg.det(U) * np.linalg.det(Vt))
    R = U @ np.diag(dd) @ Vt
    s = (sig * dd).sum() / S.var(0).sum()
    return s, R, md - s * R @ ms


def icp_scale(Q, P, normals, iters=40, trim=0.8):
    """Align mesh samples Q (+normals; camera at origin) to visible points P. Returns (s, R, t, resid)."""
    s, R, t = 1.0, np.eye(3), P.mean(0) - Q.mean(0)
    tree = cKDTree(P)
    for _ in range(iters):
        Qt = s * Q @ R.T + t
        nt = normals @ R.T
        vis = (nt * -Qt).sum(1) > 0                      # camera-facing samples only
        if vis.sum() < 50:
            vis[:] = True
        d, j = tree.query(Qt[vis])
        k = d <= np.quantile(d, trim)
        src, dst = Q[vis][k], P[j[k]]
        s, R, t = umeyama(src, dst)
    Qt = s * Q @ R.T + t
    vis = ((normals @ R.T) * -Qt).sum(1) > 0
    d, _ = tree.query(Qt[vis] if vis.sum() > 50 else Qt)
    return s, R, t, float(np.median(d))


def main(views, sam, assets, out):
    views, sam, assets, out = map(Path, (views, sam, assets, out))
    out.mkdir(parents=True, exist_ok=True)
    man = {r["name"]: r for r in json.load(open(assets / "manifest.json"))}
    rows = []
    for f in sorted(views.glob("*.npz")):
        d = np.load(f)
        name, view = f.stem.split("__")
        gt = float(d["gt_ml"]); K, R, eye = d["K"], d["R"], d["eye"]
        h, w = d["depth"].shape
        v, u = np.nonzero(d["mask"])
        z = d["depth"][v, u]
        pc = np.stack([(u + .5 - K[0, 2]) / K[0, 0] * z, (v + .5 - K[1, 2]) / K[1, 1] * z, z], -1)   # OpenCV cam
        pw = pc @ R + eye
        row = dict(name=name, view=view, src=man[name]["src"], gt_ml=gt, n_mask_px=int(len(z)),
                   container=any(c in name.lower() for c in CONTAINERS), plane_ml=top_surface_volume(pw))
        P = pc @ CV2P3D                                    # visible points, PyTorch3D camera frame
        # ground-truth oriented-bbox largest extent (orientation independent), from the asset mesh
        gm = trimesh.load(assets / man[name]["path"], force="mesh", process=False)
        gm = trimesh.Trimesh(gm.vertices, gm.faces, process=True)
        gext = float(gm.bounding_box_oriented.extents.max())
        for mode in ("pm", "mono"):
            sf = sam / f"{f.stem}__{mode}.npz"
            key = f"sam3d_{mode}"
            if not sf.exists():
                row[key + "_status"] = "missing"; continue
            s3 = np.load(sf)
            Vl, Fl = s3["verts"].astype(float), s3["faces"]
            try:
                vol_l, how, m = local_volume(Vl, Fl)
            except Exception as e:                           # noqa: BLE001
                row[key + "_status"] = "fail:" + repr(e)[:80]; continue
            if not np.isfinite(vol_l) or vol_l <= 0:
                row[key + "_status"] = "degenerate"; continue
            row[key + "_status"] = "ok"; row[key + "_fill"] = how
            sc = float(np.mean(s3["scale"])); Rq = quat_to_R(s3["quat"].reshape(-1)); tq = s3["trans"].reshape(3)
            row[key + "_pose_scale"] = sc
            row[key + "_raw_ml"] = sc ** 3 * vol_l * 1e6
            # surface samples (local) with normals, posed by the predicted layout (try both rotation conventions)
            Q, fi = trimesh.sample.sample_surface(m, 6000, seed=0)
            N = m.face_normals[fi]
            best = None
            for conv, Rl in (("R", Rq), ("Rt", Rq.T)):
                Qp = sc * Q @ Rl.T + tq
                dd, _ = cKDTree(P).query(Qp)
                if best is None or np.median(dd) < best[0]:
                    best = (np.median(dd), conv, Rl)
            row[key + "_init_resid_cm"] = float(best[0] * 100); row[key + "_conv"] = best[1]
            Q0 = sc * Q @ best[2].T + tq                       # posed samples in cam frame; run ICP from there
            s_i, R_i, t_i, resid = icp_scale(Q0, P, N @ best[2].T)
            row[key + "_icp_scale"] = float(s_i); row[key + "_icp_resid_cm"] = resid * 100
            row[key + "_icp_ml"] = (s_i * sc) ** 3 * vol_l * 1e6
            lext = float(m.bounding_box_oriented.extents.max())
            row[key + "_oracle_ml"] = (gext / lext) ** 3 * vol_l * 1e6
            row[key + "_oracle_scale_vs_pose"] = float(gext / lext / sc)
        rows.append(row); print(row["name"], view, flush=True)
    import pandas as pd
    df = pd.DataFrame(rows)
    methods = ["plane"] + [f"sam3d_{m}_{k}" for m in ("pm", "mono") for k in ("raw", "icp", "oracle")]
    for m in methods:
        df[m + "_ape"] = (df[m + "_ml"] - df.gt_ml).abs() / df.gt_ml * 100
        df[m + "_bias"] = (df[m + "_ml"] - df.gt_ml) / df.gt_ml * 100
    df.to_csv(out / "per_object.csv", index=False)
    summ = {}
    for sub, sel in (("all", df.gt_ml > 0), ("solid", ~df.container), ("container", df.container)):
        for view, g in df[sel].groupby("view"):
            for m in methods:
                ape = g[m + "_ape"].dropna()
                summ[f"{sub}/{view}/{m}"] = dict(n=int(len(ape)), median_ape=float(ape.median()) if len(ape) else None,
                                                  mean_ape=float(ape.mean()) if len(ape) else None,
                                                  median_bias=float(g[m + "_bias"].median()) if len(ape) else None)
    for mode in ("pm", "mono"):
        st = df[f"sam3d_{mode}_status"].fillna("missing").value_counts().to_dict()
        summ[f"status/{mode}"] = st
        summ[f"degenerate_ape_gt_100/{mode}"] = int((df[f"sam3d_{mode}_icp_ape"] > 100).sum())
    json.dump(summ, open(out / "summary.json", "w"), indent=1)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main(*sys.argv[1:5])
