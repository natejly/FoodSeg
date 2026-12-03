"""madima track step D3 (AMENDMENT A3 of docs/MADIMA23.md section 6): DIAGNOSTIC with ground truth, not deployable.  The ring plane of every item is lowered by the GT height difference between its ring
and the item's lowest mesh point ("oracle support offset"), for the real sensor (fixed adapter gain), the clean GT range and the simulated twins, with the same ENV / PC estimators, to split the volume
error into a support-plane part, a sensing part and a truth / closure-convention part.

    python -I -m eval.madima_support_diag --root DATA --reg REG --depth DEPTH --adapter ADAPTER --out-private DIR [--seeds 2] [--shard i --nshards n]   then   collect()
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

SOURCES = ("real", "clean") + T.PRESETS


def support_offsets(ctx, reg: dict, masks_eff: dict, eff: dict) -> dict:
    """{effective item name: mm}: GT height of the plate surface in the item's ring minus the lowest point of the item's mesh (positive = the ring plane is above the item's base)."""
    gt = ctx.gt
    union = np.any(list(masks_eff.values()), 0)
    ring = V.ring_mask(union, ctx.v["depth"] > 0)
    ring &= gt["src"] == 2
    if ring.sum() < 150:
        ring = V.ring_mask(union, ctx.v["depth"] > 0, lo=6, hi=70) & (gt["src"] == 2)
    h_ring = float(np.median(gt["height_cm"][ring])) * 10.0 if ring.sum() else float("nan")
    out = {}
    items = IO.meal_meshes(ctx.meal["dir"])["items"]
    for lab, name in eff.items():
        zs = []
        for fo in reg["mesh_folders"][lab]:
            zs.append(IO.parse_obj(items[fo])["v"][:, 2].min())
        out[name] = h_ring - float(min(zs)) * 10.0
    return out


def run_view(root, meal, dist, reg, pose, depth_json, adapter, tru, seeds):
    ctx = DR.ViewContext(root, meal, dist, reg, pose).render()
    eff = RG.effective_names(reg, list(IO.meal_meshes(meal["dir"])["items"]))
    masks = {eff[n]: m for n, m in ctx.masks.items()}
    drop = support_offsets(ctx, reg, masks, eff)
    b = adapter.gain[dist]
    z_ref = adapter.h_mm[dist] - adapter.c_ring_mm
    s_q = D.S_QUANT[dist]
    a_ad = 800.0 - b * z_ref
    valid = ctx.v["depth"] > 0
    inputs = T.sim_inputs(ctx)
    rows = []
    for src in SOURCES:
        for sd in (range(seeds) if src not in ("real", "clean") else [0]):
            if src == "real":
                units = ctx.v["depth"]
            elif src == "clean":
                z = ctx.gt["z_mm"]
                units = D.quantise_like_file(z, a_ad, b, s_q)
                units = np.where(np.isfinite(z) & valid & (units > 0), units, 0.0)
            else:
                units = T.to_file_units(T.simulate_twin(ctx, src, sd, inputs), a_ad, b, s_q, valid)
            for mode, kw in (("ring", {}), ("oracle", {"support_drop_mm": drop})):
                est = V.estimate_items(units, masks, dist, adapter, **kw)
                for name, e in est.items():
                    key = (meal["meal"], IO.norm_name(name))
                    rows.append({"meal": meal["meal"], "group": meal["group"], "half": "debug" if meal["meal"] in VR.DEBUG else "confirm", "dist": dist, "item": name, "source": src, "seed": sd, "support": mode,
                                 "drop_mm": drop[name], "ambiguous_truth": int(key in VR.AMBIGUOUS), "truth_ml": tru[key], "env_ml": e["volume_envelope_ml"], "pc_ml": e["volume_pc_ml"], "height_mm": e.get("height_mm"),
                                 "footprint_cm2": e.get("footprint_cm2")})
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, required=True)
    ap.add_argument("--reg", type=Path, required=True)
    ap.add_argument("--depth", type=Path, required=True)
    ap.add_argument("--adapter", type=Path, required=True)
    ap.add_argument("--out-private", type=Path, required=True)
    ap.add_argument("--seeds", type=int, default=2)
    ap.add_argument("--shard", type=int, default=0)
    ap.add_argument("--nshards", type=int, default=1)
    a = ap.parse_args(argv)
    adapter = V.Adapter.load(a.adapter)
    tru = VR.truth_lookup(a.root)
    meals = {m["meal"]: m for m in IO.list_meals(a.root)}
    views = [(m, d) for m in meals for d in IO.DISTANCES]
    a.out_private.mkdir(parents=True, exist_ok=True)
    for mid, d in views[a.shard::a.nshards]:
        f = a.out_private / f"supdiag_{mid}_{d}.json"
        if f.exists():
            continue
        reg = json.loads((a.reg / f"{mid}_{d}.json").read_text())
        pose = json.loads((a.depth / "pose" / f"{mid}_{d}.json").read_text())
        dj = json.loads((a.depth / f"{mid}_{d}.json").read_text())
        f.write_text(json.dumps(run_view(a.root, meals[mid], d, reg, pose, dj, adapter, tru, a.seeds)))
        print(mid, d, flush=True)


def collect(private_dir: Path, public_dir: Path):
    rows = []
    for f in sorted(Path(private_dir).glob("supdiag_*.json")):
        rows += json.loads(f.read_text())
    cols = list(rows[0].keys())
    with open(Path(private_dir) / "items_supdiag_private.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, cols)
        w.writeheader()
        w.writerows(rows)
    pub = [c for c in cols if c != "truth_ml"]
    with open(Path(public_dir) / "items_supdiag.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, pub, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
