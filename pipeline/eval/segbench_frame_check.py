"""Frame-alignment check between lifted prediction clouds and the GT point cloud (segbench).

    python -m eval.segbench_frame_check --pred RUNS_DIR --scenes LIST --manifest M.json [--scan-root DIR] [--out report.json]

Per scene (mm): nearest-neighbour distance from every predicted point (the full lifted cloud, incl. container/clutter points) to the GT cloud
(ALL GT labels incl. container 254 and table 252) -> median / p95; and from GT food points (labels < 252) to the predicted cloud -> median / p95.
Also the centroid offset (pred - GT) in mm, a hint at a rigid shift when the frames disagree.
If frames agree these are a few mm; tens of mm or more means a frame / pose / scale mismatch.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from eval.segbench_score import load_gt, load_manifest, load_pred, parse_scenes


def frame_stats(gt: dict, pred: dict) -> dict:
    gx, gl = gt["xyz"], gt["label"]
    px = pred["xyz"]
    d_pg, nn = cKDTree(gx).query(px)
    food = (gl > 0) & (gl < 252)
    d_gp = cKDTree(px).query(gx[food])[0] if food.any() else np.array([np.nan])
    res = px - gx[nn]

    def q(a, p):
        return float(np.nanpercentile(a, p) * 1000)

    return {"n_pred": int(len(px)), "n_gt": int(len(gx)), "n_gt_food": int(food.sum()),
            "pred2gt_med_mm": q(d_pg, 50), "pred2gt_p95_mm": q(d_pg, 95),
            "gtfood2pred_med_mm": q(d_gp, 50), "gtfood2pred_p95_mm": q(d_gp, 95),
            "pred_centroid_minus_gt_mm": [float(v) for v in (px.mean(0) - gx.mean(0)) * 1000],
            "median_residual_mm": [float(v) for v in np.median(res, 0) * 1000],
            "pred_bbox": [px.min(0).tolist(), px.max(0).tolist()], "gt_bbox": [gx.min(0).tolist(), gx.max(0).tolist()]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--pred", required=True)
    ap.add_argument("--scenes", required=True)
    ap.add_argument("--manifest", default=None)
    ap.add_argument("--scan-root", default=None)
    ap.add_argument("--pred-subdir", default=None)
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    man = load_manifest(a.manifest)
    rows = {}
    print("%-9s %7s %7s | pred->GT(all) med p95 | GTfood->pred med p95 (mm) | centroid offset mm" % ("scene", "n_pred", "n_gt"))
    for s in parse_scenes(a.scenes):
        sd = man.get(s, {}).get("scan_dir") or (Path(a.scan_root) / s if a.scan_root else None)
        pred = load_pred(a.pred, s, a.pred_subdir)
        if sd is None or pred is None or not len(pred["xyz"]):
            print("%-9s missing pred or GT" % s)
            continue
        r = frame_stats(load_gt(sd), pred)
        rows[s] = r
        print("%-9s %7d %7d | %8.1f %7.1f        | %8.1f %7.1f             | %s" % (
            s, r["n_pred"], r["n_gt"], r["pred2gt_med_mm"], r["pred2gt_p95_mm"], r["gtfood2pred_med_mm"], r["gtfood2pred_p95_mm"],
            np.round(r["pred_centroid_minus_gt_mm"], 1).tolist()))
    if a.out:
        Path(a.out).write_text(json.dumps(rows, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
