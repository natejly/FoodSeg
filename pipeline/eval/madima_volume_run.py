"""madima track step D runner: ENV / PC volumes of every item of every LiDAR view, GT-mask condition (and SAM condition when a SAM dump is given).

    python -I -m eval.madima_volume_run --root DATA --adapter results/madima/adapter_constants.json --depth DEPTH_DIR --reg REG_DIR \
        --out-private DIR_OUTSIDE_GIT --out-public ../results/madima/volume [--masks gt] [--sam-dump DIR --masks sam]

Per item one row with ENV / PC (estimators of eval.madima_volume), the oracle-gain variant (gain = the view's own GT-fitted gain, only for views that pass the declared fit-quality rule: it separates
the estimators from the undocumented depth encoding and is NOT deployable), the truth volume (xlsx) and the signed / absolute percentage errors.  The private CSV holds the truth volumes (outside git);
the public CSV has the same rows without them.  The gate statistic of every view is written to gate.csv.
Debug half = Meal00-04 and Meal10-14, confirmation half = the other 10 meals; the adapter constants come from the debug half's GT geometry only.
"""
from __future__ import annotations

import argparse
import csv
import json
import time
from pathlib import Path

import numpy as np
from PIL import Image

from eval import madima_io as IO
from eval import madima_register as RG
from eval import madima_volume as V

DEBUG = {"Meal00", "Meal01", "Meal02", "Meal03", "Meal04", "Meal10", "Meal11", "Meal12", "Meal13", "Meal14"}
AMBIGUOUS = {("Meal15", "samosa"), ("Meal19", "apple")}        # the mask covers two meshes while the xlsx has one row: truth ambiguity (inventory)


def truth_lookup(root) -> dict:
    pub = IO.published_dir(root)
    rows = IO.read_volume_gt(next(pub.glob("Volume GT*.xlsx")))
    return {(r["meal"], IO.norm_name(r["food"])): r["volume_ml"] for r in rows}


def gain_quality(depth_json: dict, reg_json: dict) -> float | None:
    """The view's own GT-fitted gain if its fit passes the pre-declared rule (rms <= 10 mm, b < -1.5, mean item IoU >= 0.8), else None."""
    a = depth_json["real"]["affine"]
    iou = float(np.mean(list(reg_json["item_iou"].values())))
    return a["b_units_per_mm"] if (a["fit_rms_mm"] <= 10.0 and a["b_units_per_mm"] < -1.5 and iou >= 0.8) else None


def pct(est, tru):
    return 100.0 * (est / tru - 1.0)


def run(a):
    adapter = V.Adapter.load(a.adapter)
    tru = truth_lookup(a.root)
    meals = {m["meal"]: m for m in IO.list_meals(a.root)}
    rows, gates = [], []
    views = [tuple(x.split(":")) for x in a.views] if a.views else [(m, d) for m in meals for d in IO.DISTANCES]
    for mid, dist in views:
        dj, rj = a.depth / f"{mid}_{dist}.json", a.reg / f"{mid}_{dist}.json"
        if not dj.exists() or not rj.exists():
            continue
        depth_json, reg_json = json.loads(dj.read_text()), json.loads(rj.read_text())
        if "error" in depth_json or "error" in reg_json:
            continue
        v = IO.load_lidar(meals[mid]["dir"], dist)
        masks = IO.item_masks(v)
        eff = RG.effective_names(reg_json, list(IO.meal_meshes(meals[mid]["dir"])["items"]))      # details.txt label order is wrong in some views: the registered mesh assignment names the masks
        masks = {eff[n]: m for n, m in masks.items()}
        if a.masks == "sam":
            masks = load_sam_masks(a.sam_dump, mid, dist, masks)
        zc = IO._find_ci(IO.zoe_dir(meals[mid]["dir"], dist), "mask.png")
        card = None
        if zc:
            zm = np.asarray(Image.open(zc))
            card = IO._resize_label((zm[..., 0] if zm.ndim == 3 else zm).astype(np.uint8), v["depth"].shape) == 255
        real = v["depth"]
        est = V.estimate_items(real, masks["items"] if a.masks == "sam" else masks, dist, adapter, exclude=card)
        g_view = gain_quality(depth_json, reg_json)
        est_og = V.estimate_items(real, masks["items"] if a.masks == "sam" else masks, dist, adapter, gain=g_view, exclude=card) if g_view is not None else None
        union = np.any(list((masks["items"] if a.masks == "sam" else masks).values()), 0)
        gate = V.gate_statistic(real, v["rgb"], union, dist, adapter, card)
        gate.update(meal=mid, dist=dist, group=meals[mid]["group"], half="debug" if mid in DEBUG else "confirm")
        gates.append(gate)
        for name in (masks["items"] if a.masks == "sam" else masks):
            key = (mid, IO.norm_name(name))
            t = tru.get(key)
            if t is None:
                raise KeyError(f"no xlsx row for {key}")
            e = est[name]
            r = {"meal": mid, "group": meals[mid]["group"], "half": "debug" if mid in DEBUG else "confirm", "dist": dist, "item": name, "mask_cond": a.masks,
                 "ambiguous_truth": int(key in AMBIGUOUS), "truth_ml": t, "env_ml": e["volume_envelope_ml"], "pc_ml": e["volume_pc_ml"], "kind": e.get("kind"), "footprint_cm2": e.get("footprint_cm2"),
                 "height_mm": e.get("height_mm"), "ring_px": e.get("ring_px"), "ring_tilt_deg": e.get("ring_tilt_deg"), "n_pts": e.get("n_pts"), "underside_ml": e.get("underside_ml"), "why": e.get("why", ""),
                 "gain_oracle": g_view}
            r["env_err_pct"] = pct(r["env_ml"], t)
            r["pc_err_pct"] = pct(r["pc_ml"], t)
            if est_og is not None and name in est_og:
                r["env_og_ml"], r["pc_og_ml"] = est_og[name]["volume_envelope_ml"], est_og[name]["volume_pc_ml"]
                r["env_og_err_pct"], r["pc_og_err_pct"] = pct(r["env_og_ml"], t), pct(r["pc_og_ml"], t)
            else:
                r["env_og_ml"] = r["pc_og_ml"] = r["env_og_err_pct"] = r["pc_og_err_pct"] = float("nan")
            rows.append(r)
        print(mid, dist, a.masks, {n: (round(e["volume_envelope_ml"], 1), round(e["volume_pc_ml"], 1)) for n, e in est.items()}, "sigma", gate.get("sigma_mm"), flush=True)
    a.out_private.mkdir(parents=True, exist_ok=True)
    a.out_public.mkdir(parents=True, exist_ok=True)
    cols = list(rows[0].keys())
    tag = a.masks
    with open(a.out_private / f"items_{tag}_private.csv", "w", newline="") as f:
        w = csv.DictWriter(f, cols)
        w.writeheader()
        w.writerows(rows)
    pub = [c for c in cols if c != "truth_ml"]
    with open(a.out_public / f"items_{tag}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, pub, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    gcols = ["meal", "group", "half", "dist", "sigma_mm", "carve_gate_open", "gate_why", "plane_tilt_deg"]
    with open(a.out_public / f"gate_{tag}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, gcols, extrasaction="ignore")
        w.writeheader()
        w.writerows(gates)


def load_sam_masks(dump: Path, meal: str, dist: str, gt_masks: dict) -> dict:
    """SAM 3 instances of a view matched one-to-one to the GT items by IoU (min 0.3); returns {"items": {gt name: bool mask}, "orphans": [...], "misses": [...]} (see eval.madima_sam)."""
    f = Path(dump) / f"{meal}_{dist}.npz"
    z = np.load(f, allow_pickle=False)
    inst = {int(k): z[k] for k in z.files if k.startswith("inst_")}
    raise NotImplementedError("SAM masks are matched in eval.madima_sam.match_instances")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--adapter", type=Path, required=True)
    ap.add_argument("--depth", type=Path, required=True)
    ap.add_argument("--reg", type=Path, required=True)
    ap.add_argument("--out-private", type=Path, required=True)
    ap.add_argument("--out-public", type=Path, required=True)
    ap.add_argument("--masks", choices=["gt", "sam"], default="gt")
    ap.add_argument("--sam-dump", type=Path, default=None)
    ap.add_argument("--views", nargs="*", default=None)
    a = ap.parse_args(argv)
    t0 = time.time()
    run(a)
    print("done", round(time.time() - t0, 1), "s")


if __name__ == "__main__":
    main()
