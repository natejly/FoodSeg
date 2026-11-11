"""Synth v4 (multi-item) check that the hull-excess estimators are inert or harmless: eval.carvefix_synth plus, per item, the hidden-model estimates on top
of the derived-shell volume (stride-1 views, as that harness already uses all frames).

    python -m eval.hull_synth SCENE_DIR [...] --out ROOT

Adds to every item: ship_model_ml (as carvefix_synth), ship_hid_{geom,frac,reg}_ml (volume after the estimator, all-views constants).
"""
from __future__ import annotations

import argparse
import time
import traceback
from pathlib import Path

import numpy as np

from eval import carvefix_synth as CS
from eval import posecorr_split_run as P
from eval import sam3d_synth_prep as prep
from foodscan import hull_excess as H
from foodscan.loader import Scan
from foodscan.volume import (Plane, carve_item_volume, carve_plan, carve_shell_model_ml, depth_views, make_owner)

_prev = CS.shipped


def shipped(cl: Path, sd: Path, res: dict) -> None:
    _prev(cl, sd, res)
    plane = Plane(np.array(res["plane_normal"]), float(res["plane_d"]))
    reg = (np.array(res["reg_R"]), np.array(res["reg_t"])) if res.get("reg_R") else None
    sup = prep.gt_support(sd, plane, reg)
    lift = np.load(cl / "lift.npz")
    pts, lab = lift["xyz"].astype(float), lift["lift_label"]
    food = np.where(lab >= 252, 0, lab)
    views = depth_views(Scan(cl, poses="arkit"), stride=1, min_conf=1)
    owner = make_owner(pts, food)
    for it in res["items"]:
        ip = sup.points_above(pts[food == it["id"]], min_height=0.001)
        pi = Plane(plane.normal, plane.d - float(np.median(sup.height_at(ip))))
        ipi = pi.height(ip) > 0.001
        use, margin, info = carve_plan("auto", views, plane, ip.mean(0))
        if not use:
            continue
        raw, ci = carve_item_volume(ip[ipi], pi, views, owner, it["id"], margin=margin, interface=True)
        model = carve_shell_model_ml(raw, ci.get("interface"), views, info["sigma_mm"] / 1000, margin, ci["min_votes"])
        hf = H.hull_features(ci["grid"], pi, views, ci["min_votes"]) if "grid" in ci else {"ok": 0}
        for kind in ("geom", "frac", "reg"):
            it[f"ship_hid_{kind}_ml"] = float(model - H.excess_ml(kind, hf, model, True))
        it["ship_hull_feat"] = hf


CS.shipped = shipped
P.shipped = shipped

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("scenes", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    for sd in a.scenes:
        t = time.time()
        if (a.out / "scans" / sd.name / "result.json").exists():
            continue
        try:
            P.run_scene(sd, a.out, False)
            print("ok", sd.name, f"{time.time() - t:.0f}s", flush=True)
        except Exception:                                                                 # noqa: BLE001
            print("FAIL", sd.name, flush=True)
            traceback.print_exc()
