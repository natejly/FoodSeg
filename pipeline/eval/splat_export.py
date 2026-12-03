"""splatfuse stage D: export a fitted splat as a point set for the classical / point-transformer session (CLS).  Format: docs/SPLAT_EXPORT.md.

    python -m eval.splat_export --list LIST --splats DIR --refit-dir DIR --out EXPORT_DIR [--limit N] [--only a,b]

Per scene EXPORT_DIR/<scene>.npz:
  xyz      (N,3) float32  metres, pipeline world frame (ARKit frame of the shipped refined poses, y up)
  rgb      (N,3) uint8    DC colour of the Gaussian (view independent)
  normal   (N,3) float32  unit surfel normal (2D surfels: the third axis; 3DGS: the thinnest axis), oriented towards the camera ring
  opacity  (N,)  float16  Gaussian opacity (>= 0.5 by construction)
  scale    (N,)  float16  mean of the two largest axis standard deviations (m): the local surface sampling scale
  nviews   (N,)  uint8    number of the scan's frames in which the point is visible (inside the image, rendered alpha > 0.5, rendered depth within 4 mm of the point's depth)
  meta     JSON string    format version, source splat, ROI box, camera count, thresholds
Points = Gaussians with opacity >= 0.5 whose centre lies inside the ROI box (the box of the fit).  GT-free.
"""
from __future__ import annotations

import argparse
import json
import time
import traceback
from pathlib import Path

import numpy as np

from eval import splat_core as S
from eval import splat_views as V

C0 = S.C0
TOL = 0.004


def quat_to_R(q: np.ndarray) -> np.ndarray:
    q = q / np.linalg.norm(q, axis=1, keepdims=True)
    w, x, y, z = q.T
    R = np.empty((len(q), 3, 3))
    R[:, 0, 0], R[:, 0, 1], R[:, 0, 2] = 1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)
    R[:, 1, 0], R[:, 1, 1], R[:, 1, 2] = 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)
    R[:, 2, 0], R[:, 2, 1], R[:, 2, 2] = 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)
    return R


def export_scene(sd: Path, spl: S.Splat, meta: dict, poses: np.ndarray, size_vis: tuple = (960, 720)) -> dict:
    box = meta["box"]
    lo, hi = np.array(box["lo"]), np.array(box["hi"])
    mu = spl.means.detach().cpu().numpy().astype(np.float64)
    op = spl.opacities().detach().cpu().numpy()
    sel = (op >= 0.5) & ((mu >= lo) & (mu <= hi)).all(1)
    ids = np.nonzero(sel)[0]
    P = mu[ids]
    q = spl.quats.detach().cpu().numpy().astype(np.float64)[ids]
    ls = spl.log_scales.detach().cpu().numpy().astype(np.float64)[ids]
    R = quat_to_R(q)
    sc = np.exp(ls)
    if spl.kind == "2dgs":
        nrm = R[:, :, 2]
        two = np.sort(sc[:, :2], axis=1)
        scale = two.mean(1)
    else:
        k = sc.argmin(1)
        nrm = R[np.arange(len(R)), :, k]
        scale = np.sort(sc, axis=1)[:, 1:].mean(1)
    rows = [json.loads(ln) for ln in (sd / "frames.jsonl").read_text().splitlines() if ln.strip()]
    T, K, size = V.scene_cameras(sd, poses, list(range(len(rows))))
    cam = T[:, :3, 3]
    # orient the normals to the camera ring: towards the nearest camera centre
    from scipy.spatial import cKDTree
    _, nn = cKDTree(cam).query(P)
    flip = ((cam[nn] - P) * nrm).sum(1) < 0
    nrm = np.where(flip[:, None], -nrm, nrm)
    sh0 = spl.sh0.detach().cpu().numpy()[ids][:, 0, :]
    rgb = np.clip((sh0 * C0 + 0.5) * 255 + 0.5, 0, 255).astype(np.uint8)
    # visibility count at reduced resolution
    Kv = S.scaled_K(K, size, size_vis)
    nviews = np.zeros(len(P), np.int32)
    for i in range(len(T)):
        r = spl.render(T[i:i + 1], Kv[i:i + 1], size_vis, mode="RGB+ED")
        d = r["depth"][0].cpu().numpy()
        a = r["alpha"][0].cpu().numpy()
        Pc = (P - T[i, :3, 3]) @ T[i, :3, :3]
        z = Pc[:, 2]
        u = Pc[:, 0] / np.maximum(z, 1e-6) * Kv[i, 0, 0] + Kv[i, 0, 2]
        v = Pc[:, 1] / np.maximum(z, 1e-6) * Kv[i, 1, 1] + Kv[i, 1, 2]
        ui, vi = np.floor(u).astype(int), np.floor(v).astype(int)
        ok = (z > 0.05) & (ui >= 0) & (ui < size_vis[0]) & (vi >= 0) & (vi < size_vis[1])
        uu, vv = np.clip(ui, 0, size_vis[0] - 1), np.clip(vi, 0, size_vis[1] - 1)
        ok &= (a[vv, uu] > 0.5) & (np.abs(d[vv, uu] - z) < TOL)
        nviews += ok
    return {"xyz": P.astype(np.float32), "rgb": rgb, "normal": nrm.astype(np.float32), "opacity": op[ids].astype(np.float16), "scale": scale.astype(np.float16), "nviews": nviews.astype(np.uint8),
            "meta": json.dumps({"format": "splatfuse-export-v1", "scene": sd.name, "source": f"{sd.name}.splat.npz", "kind": spl.kind, "box_lo": lo.tolist(), "box_hi": hi.tolist(), "n_cameras": len(T),
                                "opacity_min": 0.5, "visibility_tol_m": TOL, "visibility_res": list(size_vis), "frame": "ARKit world of the shipped refined poses, y up, metres"})}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--splats", type=Path, required=True)
    ap.add_argument("--refit-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--limit", type=int, default=None)
    ap.add_argument("--only", default="")
    a = ap.parse_args(argv)
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()]
    if a.only:
        keep = set(a.only.split(","))
        lines = [x for x in lines if Path(x[1]).name in keep]
    a.out.mkdir(parents=True, exist_ok=True)
    for sset, d in lines[:a.limit]:
        sd = Path(d)
        f = a.out / f"{sd.name}.npz"
        if f.exists() or not (a.splats / f"{sd.name}.splat.npz").exists():
            continue
        try:
            t = time.time()
            spl, meta = V.load_production(a.splats, sd.name)
            poses = S.shipped_poses(sd, a.refit_dir)
            out = export_scene(sd, spl, meta, poses)
            np.savez_compressed(f.with_suffix(".tmp.npz"), **out)
            f.with_suffix(".tmp.npz").replace(f)
            print("ok", sd.name, len(out["xyz"]), "points", f"{time.time() - t:.0f}s", flush=True)
        except Exception:                                                                  # noqa: BLE001
            print("FAIL", sd.name, flush=True)
            traceback.print_exc()


if __name__ == "__main__":
    main()
