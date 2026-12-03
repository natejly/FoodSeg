"""splatfuse stage D sanity characterisation: the exported splat point set vs the existing fused LiDAR cloud, against the GT surface (synthetic scenes; numpy / scipy only, CPU).

    python -m eval.splat_export_eval --list LIST --export DIR --cloud-dir DIR --out DIR [--boot 2000]

Per scene: both clouds are cut to the ROI box of the splat fit and to points more than 3 mm above their own fitted table plane (`<scene>.cloud.npz` of eval.heat_field holds the fused cloud and its plane;
the splat cloud uses the same plane), each is registered to the GT food + dish samples with the rigid trimmed ICP of `eval.dishfit_gt.register` (separately: the two clouds come from slightly different pose
refinements), and then
  surface error      nearest GT sample (food + dish + clutter, not the table) of every cloud point, mm: median / mean / p95, share within 2 mm
  coverage           share of GT samples with a cloud point within 2 / 4 mm: all, food items, dish, hidden underside (`gt/underside.npz` hidden_* samples)
  density            cloud points per cm2 of GT surface (GT area = occupied 2 mm voxels of the GT samples x 4 mm2), and the median nearest-neighbour spacing inside the cloud
  colour             share of points with a colour (trivially 100 % for both here: every point has a colour from the frames; the colour of the LiDAR cloud is the TSDF colour)
Paired splat - LiDAR per scene, scene-clustered bootstrap CI (2000, seed 0).  GT is used for evaluation only.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree


class _Plane:
    def __init__(self, n, d):
        self.normal, self.d = np.asarray(n, float), float(d)

    def height(self, P):
        return np.asarray(P) @ self.normal + self.d


def boot_ci(vals, n: int = 2000, seed: int = 0):
    v = np.asarray(vals, float)
    v = v[np.isfinite(v)]
    if len(v) == 0:
        return (float("nan"),) * 3
    rng = np.random.default_rng(seed)
    est = np.array([np.median(v[rng.integers(0, len(v), len(v))]) for _ in range(n)])
    return float(np.median(v)), float(np.percentile(est, 2.5)), float(np.percentile(est, 97.5))


def evaluate_cloud(P: np.ndarray, rgb: np.ndarray | None, plane: _Plane, lo, hi, sd: Path) -> dict:
    from eval import dishfit_gt as G
    inb = ((P >= lo) & (P <= hi)).all(1) & (plane.height(P) > 0.003)
    P = P[inb]
    rgb = None if rgb is None else rgb[inb]
    R, t, resid = G.register(P, plane, sd)
    Pg = P @ R.T + t
    z = np.load(sd / "gt/points.npz")
    lab = z["label"]
    gt = z["xyz"][lab != 252].astype(float)
    glab = lab[lab != 252]
    und = np.load(sd / "gt/underside.npz")
    dish = z["xyz"][lab == 254].astype(float)
    c0 = dish.mean(0)
    rad = float(np.percentile(np.linalg.norm((dish - c0)[:, [0, 2]], axis=1), 99)) + 0.04
    keep = np.linalg.norm((gt - c0)[:, [0, 2]], axis=1) < rad
    gt, glab = gt[keep], glab[keep]
    near = np.linalg.norm((Pg - c0)[:, [0, 2]], axis=1) < rad
    Pg = Pg[near]
    rgb = None if rgb is None else rgb[near]
    tg, tc = cKDTree(gt), cKDTree(Pg)
    d_pg, _ = tg.query(Pg)
    d_gp, _ = tc.query(gt)
    hid = np.concatenate([und[k] for k in und.files if k.startswith("hidden_")]) if any(k.startswith("hidden_") for k in und.files) else np.zeros((0, 3))
    d_h = tc.query(hid)[0] if len(hid) else np.zeros(0)
    food = (glab > 0) & (glab < 252)
    occ = len(np.unique(np.floor(gt / 0.002).astype(np.int64), axis=0))
    area_cm2 = occ * 0.04                                                                      # an occupied 2 mm voxel ~ one 2 mm x 2 mm face = 0.04 cm2 (approximate: tilted surfaces occupy more voxels per area)
    nn_sp = tc.query(Pg[:: max(len(Pg) // 20000, 1)], k=2)[0][:, 1]
    return {"n_points": int(len(Pg)), "reg_resid_mm": resid, "err_med_mm": float(1e3 * np.median(d_pg)), "err_mean_mm": float(1e3 * d_pg.mean()), "err_p95_mm": float(1e3 * np.percentile(d_pg, 95)),
            "within2_mm": float((d_pg <= 0.002).mean()), "cov2_all": float((d_gp <= 0.002).mean()), "cov4_all": float((d_gp <= 0.004).mean()), "cov2_food": float((d_gp[food] <= 0.002).mean()),
            "cov2_dish": float((d_gp[glab == 254] <= 0.002).mean()), "cov4_hidden": float((d_h <= 0.004).mean()) if len(d_h) else float("nan"),
            "cov2_hidden": float((d_h <= 0.002).mean()) if len(d_h) else float("nan"), "n_hidden_samples": int(len(hid)),
            "points_per_cm2": float(len(Pg) / max(area_cm2 * 1.0, 1e-9)), "gt_area_cm2": float(area_cm2), "nn_spacing_med_mm": float(1e3 * np.median(nn_sp)),
            "colour_share": 1.0 if rgb is None else float(np.isfinite(rgb.astype(float)).all(1).mean())}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--list", type=Path, required=True)
    ap.add_argument("--export", type=Path, required=True)
    ap.add_argument("--cloud-dir", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--boot", type=int, default=2000)
    ap.add_argument("--only", default="")
    a = ap.parse_args(argv)
    lines = [ln.split("\t") for ln in a.list.read_text().splitlines() if ln.strip()]
    if a.only:
        keep = set(a.only.split(","))
        lines = [x for x in lines if Path(x[1]).name in keep]
    a.out.mkdir(parents=True, exist_ok=True)
    res = {}
    for sset, d in lines:
        sd = Path(d)
        fe, fc = a.export / f"{sd.name}.npz", a.cloud_dir / f"{sd.name}.cloud.npz"
        if not fe.exists() or not fc.exists():
            continue
        e = np.load(fe)
        meta = json.loads(str(e["meta"]))
        lo, hi = np.array(meta["box_lo"]), np.array(meta["box_hi"])
        c = np.load(fc, allow_pickle=True)
        plane = _Plane(c["plane_n"], c["plane_d"])
        res[sd.name] = {"splat": evaluate_cloud(e["xyz"].astype(float), e["rgb"], plane, lo, hi, sd), "lidar": evaluate_cloud(c["pts"].astype(float), c["rgb"], plane, lo, hi, sd)}
        print(sd.name, {k: {x: round(y, 3) for x, y in v.items() if x in ("n_points", "err_med_mm", "cov2_all", "cov4_hidden", "points_per_cm2")} for k, v in res[sd.name].items()}, flush=True)
    (a.out / "D_export_eval.json").write_text(json.dumps(res, indent=1))
    keys = ["n_points", "points_per_cm2", "nn_spacing_med_mm", "err_med_mm", "err_mean_mm", "err_p95_mm", "within2_mm", "cov2_all", "cov4_all", "cov2_food", "cov2_dish", "cov2_hidden", "cov4_hidden", "colour_share"]
    L = [f"Stage D sanity: splat export vs fused LiDAR cloud, {len(res)} scenes (median over scenes [scene bootstrap CI]; paired difference splat - LiDAR)", "",
         "| metric | splat | LiDAR | paired splat - LiDAR |", "|---|---|---|---|"]
    for k in keys:
        s = np.array([r["splat"][k] for r in res.values()], float)
        l = np.array([r["lidar"][k] for r in res.values()], float)
        f = lambda t: f"{t[0]:.3f} [{t[1]:.3f}, {t[2]:.3f}]"                                   # noqa: E731
        L.append(f"| {k} | {f(boot_ci(s, a.boot))} | {f(boot_ci(l, a.boot))} | {f(boot_ci(s - l, a.boot))} |")
    (a.out / "D_export_eval.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
