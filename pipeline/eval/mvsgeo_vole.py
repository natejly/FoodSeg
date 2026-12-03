"""VolE-style direct volume path (c) on the synthetic dense scans: masked MVS cloud -> closed mesh -> volume per instance.

    python -m eval.mvsgeo_vole --list LIST --sfm SFM --runs RUNS --out OUT [--ref-arm mvs_lsl] [--shard I --nshards N]

Per scan (poses free_lsl, MVS depth of the free model rescaled to the LiDAR scale, GT instance masks standing in for SAM masks):
  1. item points: every MVS pixel (stride 2) inside an instance mask k is back-projected to the world.
  2. mask intersection per instance: the point is projected into every view; `vis` (default) keeps it iff in every view where it is VISIBLE (view's own MVS depth within max(4 mm, 1 %)
     of the point's depth, at least 3 such views) it lands inside mask k; `strict` is the literal VolE rule (every view that sees the pixel inside the image, whether occluded or not).
  3. support: the plane the pipeline fits on the TSDF fused with these poses (eval.posefix_resid.pipeline_plane), raised by the item's `dish_dz_mm` from the pipeline run RUNS/<ref-arm>_<variant>
     (0 if absent): points below it + 1 mm are cut.
  4. closed mesh and volume: foodscan.volume.poisson_volume (surface closed against the support plane with a synthesised base, Poisson, divergence theorem), voxel-thinned to 1.5 mm first.
Output OUT/<rule>_<variant>/tdsim/<scene>.json = the reference run's json with items[*].volume_ml replaced (so eval.tdsim_score applies unchanged); items that lose all points are dropped (missed).
"""
from __future__ import annotations

import argparse
import json
import os
import time
import traceback
from pathlib import Path

import numpy as np
from PIL import Image

from eval import mvsgeo_geom as G


def load_views(sd: Path, sfm: Path, P: np.ndarray, dscale: float):
    rows = [json.loads(ln) for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()]
    r0 = rows[0]
    size = (int(r0["imageWidth"]), int(r0["imageHeight"]))
    K = np.array(r0["intrinsics"], float)
    views = []
    for r, T in zip(rows, P):
        i = int(r["index"])
        d = G.read_depth_f32(sfm / "depth_mvs_free" / f"{i:06d}.f32", size) * np.float32(dscale)
        m = np.array(Image.open(sd / "gt" / "masks" / f"{i:06d}.png"))
        views.append({"i": i, "depth": d, "mask": m, "w2c": np.linalg.inv(np.asarray(T, float) @ G.A2C), "c2w": np.asarray(T, float) @ G.A2C})
    return views, K, size


def item_points(views, K, stride: int = 2):
    pts, lab = [], []
    for v in views:
        m, d = v["mask"], v["depth"]
        sel = np.zeros(m.shape, bool)
        sel[::stride, ::stride] = True
        sel &= (m > 0) & (m < 252) & (d > 0)
        ys, xs = np.nonzero(sel)
        z = d[ys, xs].astype(float)
        X = np.stack([(xs + 0.5 - K[0, 2]) * z / K[0, 0], (ys + 0.5 - K[1, 2]) * z / K[1, 1], z], 1)
        pts.append(X @ v["c2w"][:3, :3].T + v["c2w"][:3, 3])
        lab.append(m[ys, xs])
    return np.concatenate(pts), np.concatenate(lab)


def votes(X, lab, views, K, size, tol_abs=0.004, tol_rel=0.01):
    """-> n_visible, n_visible_in_mask, n_inimage, n_inimage_in_mask per point."""
    nv = np.zeros(len(X), int)
    nvi = np.zeros(len(X), int)
    nim = np.zeros(len(X), int)
    nimi = np.zeros(len(X), int)
    W, H = size
    for v in views:
        Xc = X @ v["w2c"][:3, :3].T + v["w2c"][:3, 3]
        z = Xc[:, 2]
        ok = z > 1e-6
        u = np.floor(K[0, 0] * Xc[:, 0] / np.where(ok, z, 1) + K[0, 2]).astype(int)
        w = np.floor(K[1, 1] * Xc[:, 1] / np.where(ok, z, 1) + K[1, 2]).astype(int)
        ok &= (u >= 0) & (u < W) & (w >= 0) & (w < H)
        uu, ww = np.clip(u, 0, W - 1), np.clip(w, 0, H - 1)
        d = v["depth"][ww, uu]
        inm = v["mask"][ww, uu] == lab
        vis = ok & (d > 0) & (np.abs(z - d) <= np.maximum(tol_abs, tol_rel * z))
        nim += ok
        nimi += ok & inm
        nv += vis
        nvi += vis & inm
    return nv, nvi, nim, nimi


def volumes(sd: Path, sfm: Path, ref: dict | None, rule: str) -> dict:
    import open3d as o3d
    from eval.posefix_resid import pipeline_plane
    from foodscan.volume import Plane, height_map_volume, poisson_volume
    gt = json.loads((sd / "gt.json").read_text())
    P = np.load(sfm / "poses_free_lsl.npy")
    if not np.isfinite(P[:, 0, 0]).all():
        raise RuntimeError("not every frame registered")
    al = json.loads((sfm / "result.json").read_text())["align"]
    dscale = al["free_lidar_ratio"]["scale_to_metric"] / al["free_centres"]["scale"]
    views, K, size = load_views(sd, sfm, P, dscale)
    X, lab = item_points(views, K)
    nv, nvi, nim, nimi = votes(X, lab, views, K, size)
    keep = (nv >= 3) & (nvi == nv) if rule == "vis" else (nim >= 3) & (nimi == nim)
    pp = pipeline_plane(sd, P, gt)
    n, d = np.array(pp["normal"]), float(pp["d"])
    dz = {int(it["id"]): float((it.get("support_local") or {}).get("dish_dz_mm", 0.0)) / 1e3 for it in (ref or {}).get("items", [])}
    out = {"plane_offset_mm": pp["offset_mm"], "gravity_fallback": pp["gravity_fallback"], "items": {}}
    for k in sorted(int(x) for x in np.unique(lab)):
        sel = keep & (lab == k)
        rec = {"n_candidates": int((lab == k).sum()), "n_kept": int(sel.sum()), "dz_mm": 1e3 * dz.get(k, 0.0)}
        if sel.sum() >= 50:
            pl = Plane(n, d - dz.get(k, 0.0))
            pts = X[sel]
            pts = pts[pl.height(pts) > 0.001]
            if len(pts) >= 50:
                pc = o3d.geometry.PointCloud(o3d.utility.Vector3dVector(pts)).voxel_down_sample(0.0015)
                q = np.asarray(pc.points)
                rec["volume_ml"] = float(poisson_volume(q, pl))
                rec["height_map_ml"] = float(height_map_volume(q, pl))
                rec["n_used"] = int(len(q))
        out["items"][str(k)] = rec
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--sfm", type=Path, required=True)
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--ref-arm", default="mvs_lsl")
    ap.add_argument("--rules", default="vis,strict")
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args(argv)
    for sset, d in [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()][a.shard::a.nshards]:
        sd = Path(d)
        var = sd.parent.name
        sfm = a.sfm / var / sd.name
        refp = a.runs / f"{a.ref_arm}_{var}" / sset / f"{sd.name}.json"
        if not (sfm / "depth_mvs_free" / "000000.f32").exists() or not refp.exists():
            continue
        ref = json.loads(refp.read_text())
        for rule in a.rules.split(","):
            f = a.out / f"vole_{rule}_{var}" / sset / f"{sd.name}.json"
            if f.exists():
                continue
            t = time.time()
            try:
                v = volumes(sd, sfm, ref, rule)
                j = json.loads(json.dumps(ref))
                new = []
                for it in j["items"]:
                    r = v["items"].get(str(it["id"]))
                    if r and "volume_ml" in r:
                        it["volume_ml"] = r["volume_ml"]
                        new.append(it)
                j["items"] = new
                j["vole"] = v
                j["variant"] = f"vole_{rule}_{var}"
                f.parent.mkdir(parents=True, exist_ok=True)
                tmp = f.with_suffix(".tmp")
                tmp.write_text(json.dumps(j, default=float))
                os.replace(tmp, f)
                print(var, sd.name, rule, f"ok {time.time() - t:.0f}s", flush=True)
            except Exception as e:                                                              # noqa: BLE001
                print(var, sd.name, rule, "ERROR", repr(e), traceback.format_exc()[-900:], flush=True)


if __name__ == "__main__":
    main()
