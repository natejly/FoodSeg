"""Synth composition run: one scene pass gives every per-item quantity the stack rungs need (no tuning, all settings frozen).

    python -m eval.synthstack_run SCENE_DIR [...] --out ROOT [--refine JSON] --ckpt model.pt

Harness = eval.posecorr_split_run (GT dish support, GT masks, 24 views stride 1, conf >= 1; drifted exported poses; with --refine the poses are replaced by
foodscan.pose_refine's before gt_run). On top of carvefix_synth's fields (ship_auto_ml = constant 0.7 mm shell, ship_model_ml = derived shell model) every item gets:
  amodal_add_ml   frozen amodal U-Net hidden-column add (foodscan.amodal_fill.hidden_added_ml on lift.npz + the run's plane; ungated, the class gate is applied at scoring)
  a_obs_cm2       observed item footprint, 3 mm cells (amodal.features channel 2), for the sauce thin-layer rule V = a_obs x t
  kind            foodscan.density_table.infer_kind(name)
"""
from __future__ import annotations

import argparse
import json
import time
import traceback
from pathlib import Path

import numpy as np

from eval import carvefix_synth as C            # noqa: F401  (patches posecorr_split_run.shipped with the shell-model fields)
from eval import posecorr_split_run as P

_prev = P.shipped
_MODEL = {}
CELL = 0.003


def shipped(cl: Path, sd: Path, res: dict) -> None:
    _prev(cl, sd, res)
    from amodal.features import crop_inputs
    from foodscan.amodal_fill import hidden_added_ml, load_model
    from foodscan.density_table import infer_kind
    from foodscan.volume import Plane
    if "m" not in _MODEL:
        _MODEL["m"] = load_model(_MODEL["ckpt"])
    z = np.load(cl / "lift.npz")
    xyz, lab = z["xyz"].astype(float), z["lift_label"].astype(int)
    plane = Plane(np.array(res["plane_normal"]), float(res["plane_d"]))
    ids = [it["id"] for it in res["items"]]
    add = hidden_added_ml(xyz, lab, plane, ids, _MODEL["m"])
    for it in res["items"]:
        x, _ = crop_inputs(xyz, lab, plane, int(it["id"]))
        it["amodal_add_ml"] = float(add.get(int(it["id"]), 0.0))
        it["a_obs_cm2"] = None if x is None else float((x[2] > 0.5).sum() * CELL ** 2 * 1e4)
        it["kind"] = infer_kind(it["name"])[0]


P.shipped = shipped


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scenes", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--refine", default=None, help="JSON kwargs for foodscan.pose_refine (omit = drifted exported poses)")
    ap.add_argument("--ckpt", type=Path, required=True)
    a = ap.parse_args()
    _MODEL["ckpt"] = a.ckpt
    rk = json.loads(a.refine) if a.refine else None
    for sd in a.scenes:
        t = time.time()
        if (a.out / "scans" / sd.name / "result.json").exists():
            continue
        try:
            P.run_scene(sd, a.out, False, dict(rk) if rk is not None else None)
            print("ok", sd.name, f"{time.time() - t:.0f}s", flush=True)
        except Exception:                                                                 # noqa: BLE001
            print("FAIL", sd.name, flush=True)
            traceback.print_exc()


if __name__ == "__main__":
    main()
