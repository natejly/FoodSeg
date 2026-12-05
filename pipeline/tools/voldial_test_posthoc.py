"""voldial_test_posthoc: the descriptive POST HOC tables of section 5.9 of docs/VOL_DIAL.md (track MAIN/voldial, the TEST event of amendment A7).

    PYTHONPATH=pipeline:. python3 -m tools.voldial_test_posthoc --out-dir results/voldial/test

Reads only committed outputs of the one TEST scoring: `per_item.csv` (the scorer's per-item table: APE and signed error of every arm, per context and sensor), `arms.csv` (cross-check only) and
`test_arm_volumes.csv` (the mesh id `object` of a scene).  Population: GT masks, rung B, capture T0, all items (28 items in 11 categories, both sensors), the population of the TEST table of A7.
Nothing here is an estimate with an interval, a test or a choice: it is a description of the 28 errors that the one scoring produced, written after the scoring and labelled POST HOC in the document.

Outputs (small CSV):
* `posthoc_category_medians.csv`: one row per category (11): the number of items, and for C1, C2 and R0 and for each sensor the median APE and the signed median over the category's items (a category has one to three items).
* `posthoc_c1_largest_errors.csv`: the five items with the largest error of C1, under two readings of "largest absolute error" (the column `ranking`): `ape` = by the larger of the two sensors' APE of C1 (the unit of the whole analysis), `ml` = by the larger of the two sensors' absolute error in mL.  Per item: scene, object, category,
  true volume, the C1 volume, absolute error in mL, APE and signed error per sensor, and for the same item the APE of C2 and of R0 per sensor.

The tool stops if its median APE of C1, C2 or R0 over all 28 items differs from `arms.csv` in any sensor (the same population as the scorer's).
"""
from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ARMS = ("C1", "C2", "R0")
SENSORS = ("ip", "v3b")
POP = dict(masks="gt", rung="B", capture="T0", pop="all")


def population(per_item: pd.DataFrame) -> pd.DataFrame:
    d = per_item
    for k, v in POP.items():
        d = d[d[k] == v]
    return d


def category_medians(d: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for cat, g in sorted(d.groupby("category")):
        row: dict = {"category": cat, "n_items": int(g[g.sensor == "ip"].scene.nunique())}
        for arm in ARMS:
            for s in SENSORS:
                gs = g[g.sensor == s]
                row[f"{arm.lower()}_median_ape_{s}"] = float(np.median(gs[f"ape_{arm}"]))
        for arm in ARMS:
            for s in SENSORS:
                gs = g[g.sensor == s]
                row[f"{arm.lower()}_signed_median_{s}"] = float(np.median(gs[f"sg_{arm}"]))
        rows.append(row)
    return pd.DataFrame(rows)


def item_table(d: pd.DataFrame, objects: dict[str, str]) -> pd.DataFrame:
    parts = []
    for s in SENSORS:
        g = d[d.sensor == s].set_index(["scene", "gt_id"])
        cols = {"v_C1": f"v_c1_{s}", "ape_C1": f"c1_ape_{s}", "sg_C1": f"c1_signed_{s}", "ape_C2": f"c2_ape_{s}", "ape_R0": f"r0_ape_{s}"}
        parts.append(g[["category", "true_vol_ml"] + list(cols)].rename(columns=cols))
    t = parts[0].join(parts[1].drop(columns=["category", "true_vol_ml"]))
    for s in SENSORS:
        t[f"c1_abs_error_ml_{s}"] = (t[f"v_c1_{s}"] - t["true_vol_ml"]).abs()
    t["c1_worse_ape"] = t[[f"c1_ape_{s}" for s in SENSORS]].max(axis=1)
    t["c1_worse_abs_error_ml"] = t[[f"c1_abs_error_ml_{s}" for s in SENSORS]].max(axis=1)
    t = t.reset_index()
    t["object"] = t["scene"].map(objects)
    return t


def largest(t: pd.DataFrame, k: int = 5) -> pd.DataFrame:
    out = []
    for ranking, col in (("ape", "c1_worse_ape"), ("ml", "c1_worse_abs_error_ml")):
        top = t.sort_values(col, ascending=False).head(k).copy()
        top.insert(0, "rank", range(1, len(top) + 1))
        top.insert(0, "ranking", ranking)
        out.append(top)
    cols = ["ranking", "rank", "scene", "object", "category", "true_vol_ml"] + [f"v_c1_{s}" for s in SENSORS] + [f"c1_abs_error_ml_{s}" for s in SENSORS] \
        + [f"c1_ape_{s}" for s in SENSORS] + [f"c1_signed_{s}" for s in SENSORS] + ["c1_worse_ape", "c1_worse_abs_error_ml"] \
        + [f"c2_ape_{s}" for s in SENSORS] + [f"r0_ape_{s}" for s in SENSORS]
    return pd.concat(out)[cols]


def cross_check(d: pd.DataFrame, arms: pd.DataFrame) -> dict:
    """Median APE of C1, C2 and R0 over the 28 items per sensor against arms.csv (same context)."""
    a = arms
    for k, v in POP.items():
        a = a[a[k] == v]
    res = {}
    for arm in ARMS:
        for s in SENSORS:
            mine = float(np.median(d[d.sensor == s][f"ape_{arm}"]))
            theirs = float(a[(a.arm == arm) & (a.sensor == s)].median_ape.iloc[0])
            res[f"{arm}_{s}"] = {"posthoc": mine, "arms_csv": theirs, "abs_diff": abs(mine - theirs)}
            if abs(mine - theirs) > 1e-9:
                raise SystemExit(f"cross-check failed for {arm} {s}: {mine} against {theirs}")
    return res


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out-dir", type=Path, default=Path("results/voldial/test"))
    a = ap.parse_args(argv)
    od = a.out_dir
    per_item = pd.read_csv(od / "per_item.csv")
    arms = pd.read_csv(od / "arms.csv")
    vols = pd.read_csv(od / "test_arm_volumes.csv", usecols=["scene", "object"]).drop_duplicates()
    if vols.scene.duplicated().any():
        raise SystemExit("a scene has more than one object in test_arm_volumes.csv")
    objects = dict(zip(vols.scene, vols.object))
    d = population(per_item)
    chk = cross_check(d, arms)
    cm = category_medians(d)
    t = item_table(d, objects)
    top = largest(t)
    cm.to_csv(od / "posthoc_category_medians.csv", index=False)
    top.to_csv(od / "posthoc_c1_largest_errors.csv", index=False)
    print({"categories": len(cm), "items": int(cm.n_items.sum()), "cross_check_max_abs_diff": max(v["abs_diff"] for v in chk.values()), "rows_largest": len(top)})


if __name__ == "__main__":
    main()
