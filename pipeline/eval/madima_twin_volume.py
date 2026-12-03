"""madima track step D2 (AMENDMENT A1 of docs/MADIMA23.md section 6, declared after the real GT-mask volumes had been computed and read): the same ENV / PC estimators on the CLEAN ground-truth range
and on the simulated sensors (iphone_v2, lidar_v3b low / nominal / high) of the SAME views, through the same adapter, so that the part of the volume error that is the estimator + the hidden volume
(clean GT), the part the simulated sensors add, and the part only the real sensor adds can be told apart item by item.

    python -I -m eval.madima_twin_volume --root DATA --reg REG --depth DEPTH --adapter results/madima/adapter_constants.json --out-private DIR --out-public DIR [--seeds 2] [--shard i --nshards n]

Encoding of the twins: file units = L0 + b_d (z - z_ref_d) with the ADAPTER's own gain b_d and the ring depth z_ref_d, then the PNG level grid: the adapter is exact for them, so the twins carry no gain
error (the real views do).  Twin depth = the simulator's 256 x 192 output, 3x bilinear up-sampled (as eval.madima_twin).  Masks = the dataset masks (effective names), as in the real run.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from eval import madima_depth as D
from eval import madima_depth_run as DR
from eval import madima_io as IO
from eval import madima_register as RG
from eval import madima_twin as T
from eval import madima_volume as V
from eval import madima_volume_run as VR

PRESETS = ("clean",) + T.PRESETS


def run_view(root, meal, dist, reg, pose, adapter, tru, seeds):
    ctx = DR.ViewContext(root, meal, dist, reg, pose).render()
    eff = RG.effective_names(reg, list(IO.meal_meshes(meal["dir"])["items"]))
    masks = {eff[n]: m for n, m in ctx.masks.items()}
    b = adapter.gain[dist]
    z_ref = adapter.h_mm[dist] - adapter.c_ring_mm
    s = D.S_QUANT[dist]
    a = 800.0 - b * z_ref
    valid = ctx.v["depth"] > 0
    zc = ctx.v.get("card")
    inputs = T.sim_inputs(ctx)
    rows = []
    for preset in PRESETS:
        for sd in (range(seeds) if preset != "clean" else [0]):
            if preset == "clean":
                z = ctx.gt["z_mm"]
                units = D.quantise_like_file(z, a, b, s)
                units = np.where(np.isfinite(z) & valid & (units > 0), units, 0.0)
            else:
                d_m = T.simulate_twin(ctx, preset, sd, inputs)
                units = T.to_file_units(d_m, a, b, s, valid)
            est = V.estimate_items(units, masks, dist, adapter)
            for name, e in est.items():
                t = tru[(meal["meal"], IO.norm_name(name))]
                rows.append({"meal": meal["meal"], "group": meal["group"], "half": "debug" if meal["meal"] in VR.DEBUG else "confirm", "dist": dist, "item": name, "preset": preset, "seed": sd,
                             "ambiguous_truth": int((meal["meal"], IO.norm_name(name)) in VR.AMBIGUOUS), "truth_ml": t, "env_ml": e["volume_envelope_ml"], "pc_ml": e["volume_pc_ml"], "kind": e.get("kind"),
                             "height_mm": e.get("height_mm"), "footprint_cm2": e.get("footprint_cm2"), "why": e.get("why", "")})
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--reg", type=Path, required=True)
    ap.add_argument("--depth", type=Path, required=True)
    ap.add_argument("--adapter", type=Path, required=True)
    ap.add_argument("--out-private", type=Path, required=True)
    ap.add_argument("--out-public", type=Path, required=True)
    ap.add_argument("--seeds", type=int, default=2)
    ap.add_argument("--views", nargs="*", default=None)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args(argv)
    adapter = V.Adapter.load(a.adapter)
    tru = VR.truth_lookup(a.root)
    meals = {m["meal"]: m for m in IO.list_meals(a.root)}
    views = [tuple(x.split(":")) for x in a.views] if a.views else [(m, d) for m in meals for d in IO.DISTANCES]
    a.out_private.mkdir(parents=True, exist_ok=True)
    a.out_public.mkdir(parents=True, exist_ok=True)
    for mid, d in views[a.shard::a.nshards]:
        f = a.out_private / f"twinvol_{mid}_{d}.json"
        if f.exists():
            continue
        reg = json.loads((a.reg / f"{mid}_{d}.json").read_text())
        pose = json.loads((a.depth / "pose" / f"{mid}_{d}.json").read_text())
        rows = run_view(a.root, meals[mid], d, reg, pose, adapter, tru, a.seeds)
        f.write_text(json.dumps(rows))
        print(mid, d, len(rows), flush=True)


def collect(private_dir: Path, public_dir: Path):
    rows = []
    for f in sorted(Path(private_dir).glob("twinvol_*.json")):
        rows += json.loads(f.read_text())
    cols = list(rows[0].keys())
    with open(Path(private_dir) / "items_twin_private.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, cols)
        w.writeheader()
        w.writerows(rows)
    pub = [c for c in cols if c != "truth_ml"]
    with open(Path(public_dir) / "items_twin.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, pub, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
