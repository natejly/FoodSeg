"""Carved volume of one scan's first item as a function of the carve margin (everything else frozen: same fusion, plane, labels, views).

    python -m eval.carve_sweep SCANS_ROOT OUT_DIR [--shard i --nshards n] [--keys a,b]      # SCANS_ROOT/orbit/<key>, e.g. nv3d_e2e/scans_dd
Writes OUT_DIR/<key>.json: sigma_mm / margin_mm / plane tilt of the default run, the plane-closed envelope, and per margin (mm) the raw carved mL and the
shell-corrected mL (volume.carve_shell_corrected_ml at that margin, default shell). Used to locate hard steps in volume(margin).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

GRID = sorted(set(np.round(np.r_[np.arange(1.0, 13.01, 0.1), np.arange(4.30, 4.701, 0.02)], 3)))


def sweep(scan: Path, out: Path) -> dict:
    from eval.mf3d_e2e_run import make_view, oracle_name
    from foodscan import run_meal as rm, volume as V
    view = make_view(scan, out.parent / "_views" / scan.name)
    gt = json.loads((scan / "gt.json").read_text())
    rec: dict = {"key": scan.name, "grid_mm": [float(g) for g in GRID]}
    c0, c1 = rm.carve_plan, rm.carve_item_volume

    def plan(*a, **k):
        r = c0(*a, **k)
        rec.update(sigma_mm=r[2]["sigma_mm"], margin_mm=r[1] * 1e3, carve_used=bool(r[0]), why=r[2]["why"])
        return r

    def civ(item_pts, plane, views, owner=None, item_id=None, **k):
        if "carved_ml" not in rec:
            rec["carved_ml"] = []
            for g in GRID:
                kk = dict(k); kk["margin"] = g / 1e3
                rec["carved_ml"].append(float(c1(item_pts, plane, views, owner, item_id, **kk)[0]))
            rec["shell_ml"] = [V.carve_shell_corrected_ml(v, g) for v, g in zip(rec["carved_ml"], GRID)]
            rec["n_points"] = int(len(item_pts))
        return c1(item_pts, plane, views, owner, item_id, **k)

    rm.carve_plan, rm.carve_item_volume = plan, civ
    try:
        res = rm.run(view, masks_dir=view / "gt/masks", names=[oracle_name(gt)], nutrition=False, poses="arkit", volume="auto", carve_legacy=True)
    finally:
        rm.carve_plan, rm.carve_item_volume = c0, c1
    rec["envelope_ml"] = res["items"][0]["volume_envelope_ml"]; rec["volume_ml"] = res["totals"]["volume_ml"]
    return rec


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    ap = argparse.ArgumentParser()
    ap.add_argument("scans", type=Path); ap.add_argument("out", type=Path)
    ap.add_argument("--shard", type=int, default=0); ap.add_argument("--nshards", type=int, default=1); ap.add_argument("--keys", default="")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    keys = sorted(p.parent.name for p in (a.scans / "orbit").glob("*/gt.json"))
    if a.keys:
        keys = [k for k in keys if k in a.keys.split(",")]
    for i, k in enumerate(keys):
        dst = a.out / f"{k}.json"
        if i % a.nshards == a.shard and not dst.exists():
            dst.write_text(json.dumps(sweep(a.scans / "orbit" / k, dst)))
