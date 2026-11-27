"""Synth v3/v4 through the real run_meal (GT masks, or existing SAM 3 masks), one result per (scene, rung); no tuning, frozen settings.

    python -m eval.final_synth_run SCENE_DIR [...] --out ROOT [--rungs R0,R1,R1b,R2,R3] [--ckpt model.pt] [--sam-masks OUT/sam_v4/scans]
Rungs (run_meal kwargs): R0 = previous default (--no-pose-refine --no-support-local --dish-surface off --fuse-stride 2 --fuse-min-conf 2);
R1 = R0 with the default view policy; R1b = --dish-surface off (refine + ring S on); R2 = final default (no flags); R3 = R2 + --amodal-fill CKPT; R2n = R2 + --partition nearest (opt-in scene partition of touching items, results/error_budget/PARTITION.md).
With --sam-masks (existing SAM 3 output, read-only; masks_sam/ is copied into the run dir) only rung R2 runs, named R2sam, and items are matched to GT items by the
fused points' nearest GT surface label (as eval.synthstack_gap).  Output ROOT/<rung>/<scene>.json = {scene, seconds, refine, dish_surface, items: [{id, gt_id, name,
volume_ml, volume_envelope_ml, n_points, support_local}]}; id = lift label = GT instance id with GT masks.  Scene working dirs: ROOT/scans/<scene>.
"""
from __future__ import annotations

import argparse
import json
import shutil
import time
import traceback
from pathlib import Path

import numpy as np

from eval.errbudget_synth_runmeal import setup

P_KW = {"pose_refine": False, "support_local": False, "dish_surface": "off", "fuse_stride": 2, "fuse_min_conf": 2}
RUNGS = {"R0": P_KW, "R1": {k: v for k, v in P_KW.items() if not k.startswith("fuse")}, "R1b": {"dish_surface": "off"}, "R2": {}, "R3": {"amodal_fill": None}, "R2s": {"sauce_layer_mm": 8.189}, "R2n": {"partition": "nearest"},
         "R2m": {"merge": "instance"}, "R2m15": {"merge": "instance", "merge_co_min": 0.15}, "R2m20": {"merge": "instance", "merge_co_min": 0.2}, "R2m0": {"merge": "instance", "merge_co_min": 0.0}}   # R2m = instance-aware merge (labels.pair_evidence); R2m0 = same with the rule off (evidence log only)
# R2s = R2 + the opt-in sauce thin layer (t = 8.189 mm: synth_hidden/sauce_layer.json)


def gt_ids(cl: Path, sd: Path, res: dict) -> dict:
    """{item id: GT id} from the run's lift.npz (merge map applied) against gt/points.npz: majority GT label within 4 mm."""
    from scipy.spatial import cKDTree
    z = np.load(cl / "lift.npz")
    xyz, lab = z["xyz"].astype(float), z["lift_label"].astype(int)
    mp = {int(k): int(v) for k, v in ((res.get("support") or {}).get("merge") or {}).get("merged", {}).items()}
    lab = np.array([mp.get(int(x), int(x)) for x in lab])
    g = np.load(sd / "gt/points.npz")
    tree, lg = cKDTree(g["xyz"]), g["label"]
    out = {}
    for it in res["items"]:
        p = xyz[lab == it["id"]]
        if len(p) == 0:
            continue
        dd, jj = tree.query(p[:: max(len(p) // 400, 1)])
        gl = lg[jj][(dd < 0.004) & (lg[jj] > 0) & (lg[jj] < 252)]
        out[it["id"]] = int(np.bincount(gl).argmax()) if len(gl) else -1
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scenes", nargs="+", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--rungs", default="R0,R1,R1b,R2,R3")
    ap.add_argument("--ckpt", type=Path, default=None, help="frozen amodal U-Net (R3)")
    ap.add_argument("--sam-rungs", default="R2", help="with --sam-masks: the rungs to run on the SAM 3 masks (named <rung>sam)")
    ap.add_argument("--sam-masks", type=Path, default=None, help="dir holding <scene>/masks_sam from synthstack_sam (read-only); runs R2sam only")
    a = ap.parse_args(argv)
    from foodscan.run_meal import run
    rungs = [r + "sam" for r in a.sam_rungs.split(",")] if a.sam_masks else a.rungs.split(",")
    if "R3" in rungs and a.ckpt is None:
        ap.error("R3 needs --ckpt")
    for sd in a.scenes:
        cl = a.out / "scans" / sd.name
        setup(sd, cl)
        if a.sam_masks:
            if not (cl / "masks_sam").exists():
                shutil.copytree(a.sam_masks / sd.name / "masks_sam", cl / "masks_sam")
        for rg in rungs:
            f = a.out / rg / f"{sd.name}.json"
            if f.exists() and "error" not in json.loads(f.read_text()):
                continue
            f.parent.mkdir(parents=True, exist_ok=True)
            t = time.time()
            try:
                kw = dict(RUNGS[rg[:-3] if rg.endswith("sam") else rg])
                if rg == "R3":
                    kw["amodal_fill"] = str(a.ckpt)
                md = cl / "masks_sam" if a.sam_masks else cl / "masks"
                r = run(cl, masks_dir=md, nutrition=False, poses="arkit", volume="auto", **kw)
                gid = gt_ids(cl, sd, r) if a.sam_masks else {}
                items = [{"id": it["id"], "gt_id": gid.get(it["id"], it["id"]) if a.sam_masks else it["id"], "name": it["name"], "volume_ml": it.get("volume_ml"),
                          "volume_envelope_ml": it.get("volume_envelope_ml"), "n_points": it.get("n_points"), "support_local": it.get("support_local"),
                          "volume_columns_ml": it.get("volume_columns_ml"), "partition": it.get("partition")} for it in r.get("items", [])]
                sup = r.get("support") or {}
                res = {"scene": sd.name, "seconds": round(time.time() - t, 1), "refine": (sup.get("pose_correct") or {}).get("refine"), "dish_surface": sup.get("dish_surface"), "partition": sup.get("partition"), "merge": sup.get("merge"), "items": items}
            except Exception as e:                                                         # noqa: BLE001
                res = {"scene": sd.name, "error": repr(e), "tb": traceback.format_exc()[-800:]}
            f.write_text(json.dumps(res, default=float))
            print(sd.name, rg, "ERROR" if "error" in res else f"ok {res['seconds']}s", flush=True)
        shutil.rmtree(cl / "masks" / "raw", ignore_errors=True)


if __name__ == "__main__":
    main()
