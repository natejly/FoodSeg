"""Pose-correction check on v3 synthetic scenes with the COMBINED code (foodscan.pose_correct + run_meal's carve_plan / carve_shell_corrected_ml /
item_volume_result). Per scene and condition (D = exported drifted poses, PC = foodscan.pose_correct), gt_run (GT-mask lift, oracle support)
then the `--volume auto` volume of every item exactly as run_meal computes it.

    python -m eval.posecorr_synth OUT.json SCENE_DIR [SCENE_DIR ...] --work ROOT
"""
from __future__ import annotations

import argparse
import json
import traceback
from pathlib import Path

import numpy as np

from eval.sam3d_synth_drift import load_rows, setup, write_frames
from eval.sam3d_synth_prep import gt_run, gt_support
from foodscan.loader import Scan
from foodscan.pose_correct import pose_correct
from foodscan.volume import (Plane, carve_item_volume, carve_plan, carve_shell_corrected_ml, depth_views, item_volume_result, make_owner)

FLIP = np.diag([1.0, -1.0, -1.0, 1.0])


def scene_rows(cond: str, sd: Path, work: Path) -> list[dict]:
    cl = work / cond / "scans" / sd.name
    setup(sd, cl, work / "_masks")
    rows = load_rows(sd)
    write_frames(cl, rows, [np.array(r["transform"]) for r in rows])
    pinfo = {"mode": "off"}
    if cond == "PC":
        sc = Scan(cl, poses="arkit")
        P, pinfo = pose_correct(sc)
        write_frames(cl, rows, [P[r["index"]] @ FLIP for r in rows])
    res = gt_run(cl, sd, 1, 1, False, 0.004, "stock", True)
    gt = json.loads((sd / "gt.json").read_text())
    plane = Plane(np.array(res["plane_normal"]), float(res["plane_d"]))
    reg = (np.array(res["reg_R"]), np.array(res["reg_t"])) if res.get("reg_R") else None
    sup = gt_support(sd, plane, reg)
    lift = np.load(cl / "lift.npz")
    pts, lab = lift["xyz"].astype(float), lift["lift_label"]
    food = np.where(lab >= 252, 0, lab)
    views = depth_views(Scan(cl, poses="arkit"), stride=1, min_conf=1)
    owner = make_owner(pts, food)
    gti = {int(i["id"]): i for i in gt["items"]}
    out = []
    for it in res["items"]:
        g = gti.get(it["id"])
        if g is None:
            continue
        ip = sup.points_above(pts[food == it["id"]], min_height=0.001)
        pi = Plane(plane.normal, plane.d - float(np.median(sup.height_at(ip))))
        ipi = pi.height(ip) > 0.001
        use, margin, info = carve_plan("auto", views, plane, ip.mean(0))
        carved = None
        if use:
            carved = carve_shell_corrected_ml(float(carve_item_volume(ip[ipi], pi, views, owner, it["id"], margin=margin)[0]), margin * 1e3)
        r = item_volume_result(it["volume_envelope_ml"], ip, sup, g["name"], None, carved_ml=carved)
        out.append(dict(scene=sd.name, cond=cond, item=it["id"], name=g["name"], kind=r["kind"], gt_ml=g["volume_ml"], off_container=bool(g["off_container"]),
                        vol_ml=r["volume_ml"], carved=use, why=info["why"], sigma_mm=info["sigma_mm"], pose_mode=pinfo["mode"],
                        n_matches=pinfo.get("n_matches"), pose_s=pinfo.get("plane_s", 0) + pinfo.get("feature_s", 0)))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("out", type=Path); ap.add_argument("scenes", nargs="+", type=Path); ap.add_argument("--work", type=Path, required=True)
    a = ap.parse_args()
    rows = []
    for sd in a.scenes:
        for cond in ("D", "PC"):
            try:
                rows += scene_rows(cond, sd, a.work)
                print("ok", cond, sd.name, flush=True)
            except Exception:                                            # noqa: BLE001
                print("FAIL", cond, sd.name, flush=True); traceback.print_exc()
    a.out.write_text(json.dumps(rows, default=float))


if __name__ == "__main__":
    main()
