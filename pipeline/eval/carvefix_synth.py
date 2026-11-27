"""Carve fix C (derived shell model) on synth scenes, next to the shipped estimate, via the posecorr_split_run harness
(GT container support, stock lift on GT masks, all frames at stride 1 / conf >= 1, item-centred gate: so A and B are already in effect here).

    python -m eval.carvefix_synth SCENE_DIR [...] --out ROOT

Per item, beyond posecorr_split_run's fields: ship_model_ml (carve + `carve_shell_model_ml`, same gate/margin/views as ship_auto_ml),
ship_raw_ml (carved, no correction), ship_iface_cm2, ship_model_t_mm (area-weighted mean offset removed / area).
"""
from __future__ import annotations

import argparse
import json
import time
import traceback
from pathlib import Path

import numpy as np

from eval import posecorr_split_run as P
from eval import sam3d_synth_prep as prep
from foodscan.loader import Scan
from foodscan.volume import (Plane, carve_item_volume, carve_plan, carve_shell_corrected_ml, carve_shell_model_ml, depth_views,
                             item_volume_result, make_owner)

_orig = P.shipped


def shipped(cl: Path, sd: Path, res: dict) -> None:
    _orig(cl, sd, res)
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
        it["ship_raw_ml"] = float(raw)
        it["ship_iface_cm2"] = ci.get("interface", {}).get("area_m2", 0.0) * 1e4
        it["ship_model_ml"] = item_volume_result(it["volume_envelope_ml"], ip, sup, it["name"], None, carved_ml=model)["volume_ml"]
        it["ship_model_t_mm"] = (raw - model) / max(it["ship_iface_cm2"], 1e-9) * 10 if it["ship_iface_cm2"] else 0.0


P.shipped = shipped


def main() -> None:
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


if __name__ == "__main__":
    main()
