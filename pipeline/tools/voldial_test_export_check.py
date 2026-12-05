"""voldial_test_export_check: recompute the point estimates of the one TEST scoring from the per-item export and compare them with the scorer's table (track MAIN/voldial, amendment A7).

    PYTHONPATH=pipeline:. python3 -m tools.voldial_test_export_check --dir results/voldial/test --out results/voldial/test/export_check.json

`test_arm_volumes.csv` (one row per scene x capture x sensor x rung x mask source, the volume of every arm, written by `tools.voldial_test_run arm-volumes`) is a different code path from the scorer's `arms.csv`.  For every context
(mask source, rung, capture), population (all items, true volume 20 mL and above), arm and sensor this tool recomputes, with numpy only and no bootstrap, n, the median APE, the signed median, the 90th percentile and the mean APE, and for every
arm the score (the larger of the two sensors' median APE), and compares them with `arms.csv`.  It decides nothing and changes no file of the scoring; exit 1 if a value differs by more than 1e-9.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

T0_ARMS = ("C1", "C2", "C3", "C4", "C5", "R0", "R1")
RO_ARMS = ("R0", "RO_plane", "RO_BL075")
STATS = ("median_ape", "signed_median", "p90_ape", "mean_ape")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", type=Path, default=Path("results/voldial/test"))
    ap.add_argument("--out", type=Path, default=Path("results/voldial/test/export_check.json"))
    a = ap.parse_args(argv)
    A, E = pd.read_csv(a.dir / "arms.csv"), pd.read_csv(a.dir / "test_arm_volumes.csv")
    n, worst, bad, ctxs = 0, 0.0, [], set()
    for (masks, rung, cap), g in E.groupby(["masks", "rung", "capture"]):
        for pop in ("all", "ge20"):
            gg = g if pop == "all" else g[g.true_vol_ml >= 20]
            ctxs.add((masks, rung, cap, pop))
            for arm in (T0_ARMS if cap == "T0" else RO_ARMS):
                meds = []
                for s in ("ip", "v3b"):
                    d = gg[gg.sensor == s]
                    v, t = d[arm].astype(float).to_numpy(), d.true_vol_ml.to_numpy()
                    ape, sg = 100 * np.abs(v - t) / t, 100 * (v - t) / t
                    row = A[(A.masks == masks) & (A.rung == rung) & (A.capture == cap) & (A["pop"] == pop) & (A.arm == arm) & (A.sensor == s)]
                    if len(row) != 1:
                        raise SystemExit(f"{len(row)} rows in arms.csv for {masks}/{rung}/{cap}/{pop}/{arm}/{s}")
                    r = row.iloc[0]
                    mine = {"n": len(d), "median_ape": float(np.median(ape)), "signed_median": float(np.median(sg)), "p90_ape": float(np.percentile(ape, 90)), "mean_ape": float(ape.mean())}
                    for k, x in mine.items():
                        diff = abs(float(r[k]) - x)
                        worst, n = max(worst, diff), n + 1
                        if diff > 1e-9:
                            bad.append({"context": [masks, rung, cap, pop, arm, s], "stat": k, "arms_csv": float(r[k]), "recomputed": x})
                    meds.append(mine["median_ape"])
                r = A[(A.masks == masks) & (A.rung == rung) & (A.capture == cap) & (A["pop"] == pop) & (A.arm == arm)].iloc[0]
                diff = abs(float(r.score) - max(meds))
                worst, n = max(worst, diff), n + 1
                if diff > 1e-9:
                    bad.append({"context": [masks, rung, cap, pop, arm], "stat": "score", "arms_csv": float(r.score), "recomputed": max(meds)})
    res = {"files": ["results/voldial/test/arms.csv", "results/voldial/test/test_arm_volumes.csv"], "contexts": len(ctxs), "values_compared": n, "largest_abs_difference": worst, "tolerance": 1e-9, "mismatches": bad, "pass": not bad,
           "note": "point estimates only (n, median APE, signed median, p90, mean, score); the bootstrap intervals are not recomputed here (the scorer's tests carry a brute-force oracle for them)"}
    a.out.write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({k: res[k] for k in ("contexts", "values_compared", "largest_abs_difference", "pass")}))
    raise SystemExit(0 if res["pass"] else 1)


if __name__ == "__main__":
    main()
