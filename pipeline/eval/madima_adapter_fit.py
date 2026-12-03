"""madima track: freeze the format-adapter constants from the DEBUG half's GT geometry (Meal00-04, Meal10-14).  No volume, no xlsx value is read.

    python -I -m eval.madima_adapter_fit --root DATA --reg REG_DIR --depth DEPTH_DIR --out ../results/madima/adapter_constants.json

Constants (docs/MADIMA23.md section 6.1, rule declared before the run):
  f_px          median over the 20 debug views of the silhouette-registered focal length (px of the 576-wide grid)
  h_mm[d]       median over the debug views at distance d of the registered camera height above the table plane
  gain[d]       median over the debug views at distance d that PASS the fit-quality rule (all-region affine fit rms <= 10 mm, b < -1.5, mean item IoU >= 0.8) of the fitted gain b
                (file units per mm of range; real_depth decreases with range)
  c_ring_mm     median over the debug items of the GT height above the table of the plate surface 8-30 px around the items
The adapter turns file units into range as z = (h_d - c_ring) + (real - L_ring) / b_d (eval.madima_volume).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from scipy import ndimage

from eval import madima_depth_run as DR
from eval import madima_io as IO

DEBUG = ["Meal00", "Meal01", "Meal02", "Meal03", "Meal04", "Meal10", "Meal11", "Meal12", "Meal13", "Meal14"]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--reg", type=Path, required=True)
    ap.add_argument("--depth", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    meals = {m["meal"]: m for m in IO.list_meals(a.root)}
    f_all, h = [], {"40": [], "60": []}
    gain, gain_all, rings = {"40": [], "60": []}, {"40": [], "60": []}, []
    used = []
    for mid in DEBUG:
        for d in IO.DISTANCES:
            reg = json.loads((a.reg / f"{mid}_{d}.json").read_text())
            dj = json.loads((a.depth / f"{mid}_{d}.json").read_text())
            pose = json.loads((a.depth / "pose" / f"{mid}_{d}.json").read_text())
            f_all.append(reg["f_px_576"])
            h[d].append(pose["p"][2] * 10.0)
            b = dj["real"]["affine"]["b_units_per_mm"]
            fit = dj["real"]["affine"]["fit_rms_mm"]
            iou = float(np.mean(list(reg["item_iou"].values())))
            gain_all[d].append(b)
            ok = fit <= 10.0 and b < -1.5 and iou >= 0.8
            if ok:
                gain[d].append(b)
            used.append({"meal": mid, "dist": d, "b": b, "fit_rms_mm": fit, "item_iou": iou, "gain_quality_pass": bool(ok)})
            ctx = DR.ViewContext(a.root, meals[mid], d, reg, pose).render()
            gt = ctx.gt
            others = np.any([ctx.masks[k] for k in ctx.names], 0)
            dist = ndimage.distance_transform_edt(~others)
            ring = (dist > 8) & (dist <= 30) & (gt["src"] == 2) & (gt["height_cm"] < 3.0)
            if ring.sum() > 300:
                rings.append(float(np.median(gt["height_cm"][ring])) * 10.0)
    out = {"f_px": float(np.median(f_all)), "h_mm": {d: float(np.median(h[d])) for d in h}, "gain_units_per_mm": {d: float(np.median(gain[d])) for d in gain}, "c_ring_mm": float(np.median(rings)),
           "source": "debug half (Meal00-04, Meal10-14) GT geometry only: silhouette registration + depth-guided pose refinement + per-view affine fit; no volume or xlsx value used",
           "n": {"f_views": len(f_all), "gain_views_passing": {d: len(gain[d]) for d in gain}, "gain_views_total": {d: len(gain_all[d]) for d in gain_all}, "ring_items": len(rings)},
           "spread": {"f_iqr": [float(x) for x in np.percentile(f_all, [25, 75])], "gain_iqr": {d: [float(x) for x in np.percentile(gain[d], [25, 75])] for d in gain},
                      "h_iqr": {d: [float(x) for x in np.percentile(h[d], [25, 75])] for d in h}, "ring_iqr": [float(x) for x in np.percentile(rings, [25, 75])]},
           "views": used}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(out, indent=1))
    print(json.dumps({k: out[k] for k in ("f_px", "h_mm", "gain_units_per_mm", "c_ring_mm", "n", "spread")}, indent=1))


if __name__ == "__main__":
    main()
