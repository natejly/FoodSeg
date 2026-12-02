"""Frame-alignment check between lifted prediction clouds and the GT point cloud (segbench).

    python -m eval.segbench_frame_check --pred RUNS_DIR --scenes LIST --manifest M.json [--scan-root DIR] [--out report.json]

Per scene (mm):
  all pred->GT       nearest-neighbour distance from EVERY lifted point to the GT cloud (all GT labels incl. container 254 and table 252).
                     The lift also holds background (table beyond the GT patch, floor, walls) that the GT cloud does not cover, so this is
                     dominated by out-of-support points and is NOT a frame test on its own.
  inst pred->GT      same, but only lifted points the pipeline assigned to an instance (foodscan lift_label > 0: food, clutter 253, container 254).
  GTfood->pred       GT food points (labels < 252) to the whole lifted cloud: coverage-independent frame test for the items.
and the median residual vector (pred - NN GT) of the instance points, which exposes a rigid shift.
Agreeing frames give a few mm; tens of mm or more means a frame / pose / scale mismatch.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from eval.segbench_score import find_pred, load_gt, load_manifest, load_pred, parse_scenes


def frame_stats(gt: dict, pred: dict, raw_label=None) -> dict:
    """raw_label: per-point lift label incl. 252-254 (foodscan lift_label); enables the 'inst' stats."""
    gx, gl = gt["xyz"], gt["label"]
    px = pred["xyz"]
    tree = cKDTree(gx)
    d_pg, nn = tree.query(px)
    food = (gl > 0) & (gl < 252)
    d_gp = cKDTree(px).query(gx[food])[0] if food.any() else np.array([np.nan])

    def q(a, p):
        return float(np.nanpercentile(a, p) * 1000)

    out = {"n_pred": int(len(px)), "n_gt": int(len(gx)), "n_gt_food": int(food.sum()),
           "pred2gt_med_mm": q(d_pg, 50), "pred2gt_p95_mm": q(d_pg, 95),
           "gtfood2pred_med_mm": q(d_gp, 50), "gtfood2pred_p95_mm": q(d_gp, 95),
           "pred_bbox": [px.min(0).tolist(), px.max(0).tolist()], "gt_bbox": [gx.min(0).tolist(), gx.max(0).tolist()]}
    if raw_label is not None and (raw_label > 0).any():
        m = raw_label > 0
        out.update(n_pred_inst=int(m.sum()), inst2gt_med_mm=q(d_pg[m], 50), inst2gt_p95_mm=q(d_pg[m], 95),
                   inst_median_residual_mm=[float(v) for v in np.median(px[m] - gx[nn[m]], 0) * 1000])
    return out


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
    print("%-9s %7s %7s | all pred->GT med p95 | inst pred->GT med p95 | GTfood->pred med p95 (mm) | inst median residual xyz mm" % ("scene", "n_pred", "n_gt"))
    for s in parse_scenes(a.scenes):
        sd = man.get(s, {}).get("scan_dir") or (Path(a.scan_root) / s if a.scan_root else None)
        pred = load_pred(a.pred, s, a.pred_subdir)
        if sd is None or pred is None or not len(pred["xyz"]):
            print("%-9s missing pred or GT" % s)
            continue
        pth, kind = find_pred(a.pred, s, a.pred_subdir)
        raw = np.asarray(np.load(pth)["lift_label"]) if kind == "lift" else None
        r = frame_stats(load_gt(sd), pred, raw)
        rows[s] = r
        print("%-9s %7d %7d | %8.1f %7.1f | %8.1f %7.1f | %8.1f %7.1f | %s" % (
            s, r["n_pred"], r["n_gt"], r["pred2gt_med_mm"], r["pred2gt_p95_mm"], r.get("inst2gt_med_mm", np.nan), r.get("inst2gt_p95_mm", np.nan),
            r["gtfood2pred_med_mm"], r["gtfood2pred_p95_mm"], np.round(r.get("inst_median_residual_mm", [np.nan] * 3), 1).tolist()))
    if a.out:
        Path(a.out).write_text(json.dumps(rows, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
