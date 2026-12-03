"""Step 1 diagnosis: stock support surface vs the TRUE dish surface under every food item, and how much volume error that height error explains.

    python -m eval.dishfit_diag --runs ROOT --masks gt --rung B --lists LIST --out OUT.json [--arm stock] [--nproc 8]

Inputs: ROOT/dump/<masks>/<rung>/<scene>.npz (written by eval.dishfit_run --arm stock: fused cloud, lift labels, table plane, GT registration) and the stock run JSON
ROOT/<masks>_stock/<rung>/<set>/<scene>.json.  For every scene and every kept item (id = GT id for masks=gt; the owner GT id for SAM) it records

  frame     tilt_deg (fitted plane normal vs the true up of the GT registration), dz_centre_mm (fitted plane height minus the registered true table plane at the dish centre)
  support   the support surface run_meal integrates against under the item (`effective_support`) minus the true inner dish surface, over the item's plan footprint (mm):
            mean (signed, est - true; > 0 = support too high = volume too low), mean abs, p90 abs; footprint cm^2; GT dish zone shares of the footprint (base / wall / rim);
            dish cover (share of the dish interior hidden under food footprints = how much of the dish is NOT visible)
  volume    dV_dish_ml = -footprint x mean support error (the volume change the support error alone causes), est / gt volume (raw), E = est - gt
The share explained is computed in score_diag (here only the rows).  GT is used for evaluation only.
"""
from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from eval import dishfit_gt as G


def scene_rows(args) -> dict:
    root, masks, rung, arm, sset, sd = args
    sd = Path(sd)
    sc = sd.name
    out = {"scene": sc, "set": sset, "rows": []}
    try:
        z = np.load(root / "dump" / masks / rung / f"{sc}.npz")
        run = json.loads((root / f"{masks}_{arm}" / rung / sset / f"{sc}.json").read_text())
        if "error" in run:
            out["error"] = run["error"]
            return out
        from foodscan.volume import Plane
        import foodscan.dish_surface as DSU
        pts, lab = z["pts"].astype(float), z["labels"].astype(int)
        plane = Plane(z["normal"], float(z["d"]))
        reg = (z["R"], z["t"])
        gt = G.GtDish(sd, plane, reg)
        f, info = DSU.dish_surface(pts, lab, plane)
        curved = bool(f is not None and info.get("curved"))
        f_none = f is None                                           # then run_meal uses the per-item ring support (flat, dz in the item's support_local) or the table plane
        gtj = json.loads((sd / "gt.json").read_text())
        # frame: GT up in the pipeline frame, table plane height at the dish centre
        z254 = np.load(sd / "gt/points.npz")
        tab = G.to_pipe(z254["xyz"][z254["label"] == 252].astype(float), reg)
        # true up in the pipeline frame: the registered GT table's normal (SVD of the registered table points)
        c = tab.mean(0)
        nt = np.linalg.svd(tab[:: max(len(tab) // 20000, 1)] - c, full_matrices=False)[2][-1]
        nt = nt if nt @ plane.normal > 0 else -nt
        def vs_true(pl):
            """(tilt deg between the plane and the true table, fitted-plane height minus the true table height at the dish centre, mm; negative = fitted plane BELOW the truth)."""
            tl = float(np.degrees(np.arccos(np.clip(nt @ pl.normal, -1, 1))))
            u, v = pl.basis()
            d0 = gt.centre - pl.project_2d(c[None])[0]
            p = c + d0[0] * u + d0[1] * v                                       # a point of the (registered) true table plane, plan-above the dish centre
            p = p - (nt @ (p - c)) * nt                                         # onto the true plane
            return tl, float(-1e3 * pl.height(p[None])[0])
        from foodscan.volume import fit_support_plane_info
        up = np.array([0.0, 1.0, 0.0])
        pl_g, ig = fit_support_plane_info(pts, up_hint=up)                      # = the plane run_meal used (gate 2 deg -> gravity fallback)
        pl_u, iu = fit_support_plane_info(pts, up_hint=up, max_tilt_deg=90.0)   # the same fit without the gravity gate
        tilt, dz_c = vs_true(plane)
        tilt_u, dz_u = vs_true(pl_u)
        grav_err = float(np.degrees(np.arccos(np.clip(nt @ up, -1, 1))))        # error of the frame's up direction (ARKit +Y) vs the true up in this frame
        out["frame"] = {"tilt_deg": tilt, "dz_centre_mm": dz_c, "tilt_ungated_deg": tilt_u, "dz_centre_ungated_mm": dz_u, "grav_err_deg": grav_err,
                        "fit_vs_grav_deg": ig.get("tilt_deg"), "gravity_fallback": bool(ig.get("gravity_fallback")), "plane_diff_ok": bool(abs(float(np.dot(pl_g.normal, plane.normal)) - 1) < 1e-6), "reg_resid_mm": float(z["resid_mm"]), "gt_container": {k: gtj["container"].get(k) for k in ("kind", "R", "H", "floor", "q", "well_r", "square")},
                        "gt_rim_mm": 1e3 * gt.rim_h, "gt_floor_mm": 1e3 * gt.floor_h(), "gt_radius_mm": 1e3 * gt.radius, "gt_r_base_mm": 1e3 * gt.r_base, "gt_r_rim_mm": 1e3 * gt.r_rim}
        out["stock"] = {"curved": curved, "status": info.get("status"), "model": info.get("model"), "q": info.get("q"), "rim_h_mm": info.get("rim_h_mm"), "n_wall": info.get("n_wall"),
                        "floor_mm": info.get("floor_mm"), "deg": info.get("deg")}
        # dish cover: share of the dish interior (plan disc of the GT well) under any food footprint
        food_ids = [i for i in np.unique(lab) if 0 < i < 252]
        uv_all = plane.project_2d(pts)
        fp_all = {}
        for i in food_ids:
            m = lab == i
            if m.sum() < 50:
                continue
            fp_all[i] = G.footprint(uv_all[m][plane.height(pts[m]) > 0.001])
        cells = np.concatenate([v[0] for v in fp_all.values()]) if fp_all else np.zeros((0, 2))
        disc = gt.uv[np.linalg.norm(gt.uv - gt.centre, axis=1) < 0.9 * gt.r_rim]
        cover = None
        if len(cells) and len(disc):
            from scipy.spatial import cKDTree
            cover = float(np.mean(cKDTree(cells).query(disc)[0] < 0.004))
        out["cover"] = cover
        gm = run["gt_match"]
        gts = {int(g["id"]): g for g in gm["gt_items"] if g["scored"]}
        for it in run["items"]:
            i = int(it["id"])
            if i not in fp_all:
                continue
            q, area = fp_all[i]
            if f_none:
                es = np.full(len(q), 1e-3 * ((it.get("support_local") or {}).get("dz_mm") or 0.0))
            else:
                es = G.effective_support(f, curved, q)
            gh = gt(q)
            e = 1e3 * (es - gh)
            zone = gt.zone(q)
            own = [g for g in gm["items"].get(str(i), {}).get("gt_ids", []) if g in gts]
            gid = max(own, key=lambda g: gts[g]["volume_ml"]) if own else None
            est = it.get("volume_pipeline_ml") if it.get("volume_pipeline_ml") is not None else it.get("volume_ml")
            row = {"id": i, "name": it.get("name"), "gid": gid, "gt_ml": None if gid is None else float(gts[gid]["volume_ml"]), "est_ml": est,
                   "area_cm2": 1e4 * area * len(q), "n_cells": int(len(q)), "err_mean_mm": float(e.mean()), "err_abs_mm": float(np.abs(e).mean()), "err_p90_mm": float(np.percentile(np.abs(e), 90)),
                   "gt_support_mean_mm": float(1e3 * gh.mean()), "est_support_mean_mm": float(1e3 * es.mean()),
                   "zone_base": float((zone == 0).mean()), "zone_wall": float((zone == 1).mean()), "zone_rim": float((zone == 2).mean()),
                   "dV_dish_ml": float(-1e6 * area * (es - gh).sum()), "item_height_mm": it.get("height_mm"), "footprint_cm2": it.get("footprint_cm2")}
            out["rows"].append(row)
    except Exception as ex:                                                              # noqa: BLE001
        import traceback
        out["error"] = repr(ex) + traceback.format_exc()[-800:]
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=Path, required=True)
    ap.add_argument("--masks", default="gt")
    ap.add_argument("--rung", default="B")
    ap.add_argument("--arm", default="stock")
    ap.add_argument("--lists", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--nproc", type=int, default=6)
    ap.add_argument("--scan-root", type=Path, default=None, help="rewrite scan dirs of the list to this root (local copy)")
    a = ap.parse_args(argv)
    L = [ln.split("\t") for ln in a.lists.read_text().splitlines() if ln.strip()]
    jobs = [(a.runs, a.masks, a.rung, a.arm, s, str((a.scan_root / Path(d).name) if a.scan_root else d)) for s, d in L]
    with ProcessPoolExecutor(a.nproc) as ex:
        res = list(ex.map(scene_rows, jobs))
    a.out.write_text(json.dumps(res, default=float))
    bad = [r for r in res if "error" in r]
    print(f"{len(res) - len(bad)} scenes ok, {len(bad)} errors", [(r['scene'], r['error'][:120]) for r in bad][:5])


if __name__ == "__main__":
    main()
