"""Table of the VolE v2 Foodkit run (eval.mvsgeo_vole2): mesh volume vs the paper's water-displacement volume, all 21 items and the 16 without the implausible-density ones.

    python -m eval.mvsgeo_foodkit2_report --work $S/mvsgeo/foodkit2 --gt results/mvsgeo/foodkit_gt.csv --out results/mvsgeo/foodkit [--boot 10000]
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

IMPLAUSIBLE = {"lemon", "banana", "pear", "aguacate", "falafel"}


def boot(x, fn, B, seed=0):
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    v = [fn(x[rng.integers(0, len(x), len(x))]) for _ in range(B)]
    return float(fn(x)), float(np.percentile(v, 2.5)), float(np.percentile(v, 97.5))


def stats(rows, B):
    if not rows:
        return "none"
    ae = [abs(r["err_pct"]) for r in rows]
    se = [r["err_pct"] for r in rows]
    a, b, c = boot(ae, np.mean, B), boot(ae, np.median, B), boot(se, np.median, B)
    return f"N={len(rows)}: MAPE {a[0]:.1f} % [{a[1]:.1f}, {a[2]:.1f}], median APE {b[0]:.1f} [{b[1]:.1f}, {b[2]:.1f}], median signed error {c[0]:+.1f} [{c[1]:+.1f}, {c[2]:+.1f}] %"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--gt", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--boot", type=int, default=10000)
    a = ap.parse_args()
    rows = []
    for g in csv.DictReader(a.gt.open()):
        f = a.work / g["scene_dir"] / "result.json"
        r = json.loads(f.read_text()) if f.exists() else {"error": "no result"}
        r.update(scene=g["scene_dir"], gt_ml=float(g["gt_ml"]), paper_err=float(g["paper_abs_err_pct"]))
        if "volume_ml" in r:
            r["err_pct"] = 100 * (r["volume_ml"] / r["gt_ml"] - 1)
        rows.append(r)
    ok = [r for r in rows if "err_pct" in r]
    full_reg = [r for r in ok if r["n_registered"] >= 0.8 * r["n_images"]]
    L = ["# VolE v2 on Foodkit (sequential matching, ~250 frames, masked undistortion, scale fitted to locations.txt)", "",
         f"all items with a mesh: {stats(ok, a.boot)}", f"without the 5 implausible-density items: {stats([r for r in ok if r['scene'] not in IMPLAUSIBLE], a.boot)}",
         f"items where the largest SfM model holds >= 80 % of the frames: {stats(full_reg, a.boot)}; without implausible: {stats([r for r in full_reg if r['scene'] not in IMPLAUSIBLE], a.boot)}",
         f"paper (Table 4, 21 items): MAPE {np.mean([r['paper_err'] for r in rows]):.2f} %", "",
         "| scene | GT mL | ours mL | err % | paper err % | registered / frames used | models | scale (SfM->loc) | unit | centre rms (loc units) | closed | s total |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['scene']}{' *' if r['scene'] in IMPLAUSIBLE else ''} | {r['gt_ml']:.0f} | {r.get('volume_ml', float('nan')):.1f} | {r.get('err_pct', float('nan')):+.1f} | {r['paper_err']:.2f} | "
                 f"{r.get('n_registered')} / {r.get('n_images')} | {r.get('n_models')} | {r.get('scale_to_loc', float('nan')):.4g} | {r.get('location_unit')} | {r.get('centre_rms_loc_units', float('nan')):.3g} | {r.get('closed')} | "
                 f"{r.get('wall_s', float('nan')):.0f}{' ' + r['error'][:40] if 'error' in r else ''} |")
    L.append("\n(* = implausible measured density)")
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "report_v2.md").write_text("\n".join(L) + "\n")
    (a.out / "per_scene_v2.json").write_text(json.dumps(rows, default=float))
    print("\n".join(L))


if __name__ == "__main__":
    main()
