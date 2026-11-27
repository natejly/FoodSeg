"""Real iPad scans with known weight / volume: run_meal geometry before and after the plane fix and carving.

    python -m eval.real_geom_regress SCANS_ROOT MASKS_ROOT OUT.json [--old] [--carve-sweep]

SCANS_ROOT/<scan>/ (iPad capture), MASKS_ROOT/<scan>/masks (SAM 3 masks of the demo meal, results/demo_meal), ground truth
from data/demo_truth.json (kiwi 90.5 mL / 95 g, sweet potato 252 mL / 270 g, both scans). Prints one row per item.
--margins/--votes  sweep grids
--old     code without the --volume parameter (git HEAD copy): plain run_meal.run
default   run_meal.run(volume="plane") and run(volume="carve") -> envelope (with the fuse fix), carved volume, masses
--carve-sweep  carving sensitivity (margin, min_votes) on the fused scan; reported only, the defaults are not changed
"""
from __future__ import annotations

import argparse
import functools
import json
from pathlib import Path

TRUTH = {"20261017_212836_scan": {"kiwi": (90.5, 95.0), "sweet potato": (252.0, 270.0)},
         "20261017_213105_scan": {"kiwi": (90.5, 95.0), "sweet potato": (252.0, 270.0)}}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("scans", type=Path)
    ap.add_argument("masks", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--old", action="store_true")
    ap.add_argument("--carve-sweep", action="store_true")
    ap.add_argument("--margins", default="0.002,0.003,0.004", help="carve-sweep margins in m")
    ap.add_argument("--votes", default="1,2", help="carve-sweep min_votes")
    a = ap.parse_args()
    from foodscan import run_meal as RM
    out = []
    cfgs = [("old", {})] if a.old else [("plane", {"volume": "plane"}), ("carve", {"volume": "carve"})]
    if a.carve_sweep and not a.old:
        orig = RM.carve_item_volume
        for margin in map(float, a.margins.split(",")):
            for votes in map(int, a.votes.split(",")):
                cfgs.append((f"carve m={margin * 1000:.0f}mm k={votes}", {"volume": "carve", "_p": dict(margin=margin, min_votes=votes)}))
    for scan in sorted(TRUTH):
        for name, kw in cfgs:
            kw = dict(kw)
            p = kw.pop("_p", None)
            if p:
                RM.carve_item_volume = functools.partial(orig, **p)
            res = RM.run(a.scans / scan, masks_dir=a.masks / scan / "masks", nutrition=False, carve_legacy=True, **kw)
            if p:
                RM.carve_item_volume = orig
            for it in res["items"]:
                gv, gm = TRUTH[scan].get(it["name"], (None, None))
                row = {"scan": scan, "config": name, "item": it["name"], "gt_ml": gv, "gt_g": gm,
                       "envelope_ml": it["volume_envelope_ml"], "carved_ml": it.get("volume_carved_ml"),
                       "solid_est_ml": it["volume_solid_est_ml"], "mass_g": it.get("mass_g"), "kind": it["kind"],
                       "plane_tilt": res["support"]["plane"].get("tilt_deg")}
                out.append(row)
                f = lambda v: "      -" if v is None else f"{v:7.1f}"  # noqa: E731
                print(f"{scan[-13:]} {name:22s} {it['name']:13s} env {f(row['envelope_ml'])} carved {f(row['carved_ml'])} "
                      f"solid {f(row['solid_est_ml'])} mass {f(row['mass_g'])} | gt {f(gv)} mL {f(gm)} g", flush=True)
    a.out.write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
