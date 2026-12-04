"""eval.valdev_kcal_family (docs/VAL_DEV_TABLE.md section 2.3): where the per-plate calorie error sits, by food family.

DESCRIPTIVE, from kcal_inputs.csv only (no scorer, no intervals: the validation split has five food families, so a family-clustered interval would say nothing).
Population = the scorer's kcal population (scenes with a complete truth and no mass-suspect item), role `scored`, label `auto`, so every arm sees the same items.
Per family: the share of the true calories, the median true kcal per gram, and per arm the median kcal per gram USED and the ratio sum(predicted kcal) / sum(true kcal)
(an item the arm missed counts 0 predicted kcal).  The ratio is energy-weighted: a family with many kcal per gram dominates it.

  python -m eval.valdev_kcal_family --kcal results/frozen/val/kcal_inputs.csv --out results/frozen/val      -> kcal_by_family.{md,json}
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

ARMS = ["BASE", "CAP", "NAM8", "SEG", "FROZEN1", "ORN_T2"]


def _f(x) -> float:
    try:
        return float(x)
    except (TypeError, ValueError):
        return float("nan")


def load(kcal_csv: Path) -> list[dict]:
    with open(kcal_csv, newline="") as fh:
        return [r for r in csv.DictReader(fh) if r["label"] == "auto" and r["role"] == "scored" and _f(r["kcal_pop"]) == 1.0]


def _ratio(rows: list[dict]) -> float:
    t = sum(_f(r["true_kcal"]) for r in rows)
    p = sum(0.0 if np.isnan(_f(r["pred_kcal"])) else _f(r["pred_kcal"]) for r in rows)
    return p / t if t > 0 else float("nan")


def _median(vals) -> float:
    v = [x for x in (_f(y) for y in vals) if not np.isnan(x)]
    return float(np.median(v)) if v else float("nan")


def by_family(rows: list[dict], arms: list[str] | None = None) -> dict:
    arms = [a for a in (arms or ARMS) if any(r["arm"] == a for r in rows)]
    ref = [r for r in rows if r["arm"] == arms[0]]                       # the truth columns are the same in every arm
    total_true = sum(_f(r["true_kcal"]) for r in ref)
    fams = sorted({r["family"] for r in ref})
    out = {"population": {"scenes": len({r["scene"] for r in ref}), "items_per_arm": len(ref), "true_kcal_total": total_true, "arms": arms},
           "overall": {a: _ratio([r for r in rows if r["arm"] == a]) for a in arms}, "families": {}}
    for fam in fams:
        fr = [r for r in ref if r["family"] == fam]
        out["families"][fam] = {
            "items_per_arm": len(fr),
            "true_kcal_share": sum(_f(r["true_kcal"]) for r in fr) / total_true,
            "true_kcal_per_g_median": _median(r["true_kcal_per_g"] for r in fr),
            "arms": {a: {"kcal_per_g_used_median": _median(r["kcal_per_g_used"] for r in rows if r["arm"] == a and r["family"] == fam),
                         "pred_over_true_kcal": _ratio([r for r in rows if r["arm"] == a and r["family"] == fam])} for a in arms}}
    return out


def to_md(res: dict) -> str:
    arms, pop = res["population"]["arms"], res["population"]
    L = [f"### Where the per-plate calorie error sits: by food family (kcal population: {pop['scenes']} scenes, {pop['items_per_arm']} items per arm; descriptive, no intervals)", "",
         "Median kcal per gram USED by the arm (first block) and sum(predicted kcal) / sum(true kcal) (second block; 1.00 = unbiased, an item the arm missed counts 0).", "",
         "| family | items per arm | share of the true kcal | true kcal/g (median) | " + " | ".join(f"{a} kcal/g used" for a in arms) + " |", "|---|---|---|---|" + "---|" * len(arms)]
    for fam, d in res["families"].items():
        L.append(f"| {fam} | {d['items_per_arm']} | {100 * d['true_kcal_share']:.1f} % | {d['true_kcal_per_g_median']:.2f} | " + " | ".join(f"{d['arms'][a]['kcal_per_g_used_median']:.2f}" for a in arms) + " |")
    L += ["", "| family | share of the true kcal | " + " | ".join(f"{a}" for a in arms) + " |", "|---|---|" + "---|" * len(arms)]
    for fam, d in res["families"].items():
        L.append(f"| {fam} | {100 * d['true_kcal_share']:.1f} % | " + " | ".join(f"{d['arms'][a]['pred_over_true_kcal']:.2f}" for a in arms) + " |")
    L.append("| all families | 100 % | " + " | ".join(f"{res['overall'][a]:.2f}" for a in arms) + " |")
    return "\n".join(L) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--kcal", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--arms", default=",".join(ARMS))
    a = ap.parse_args(argv)
    res = by_family(load(a.kcal), a.arms.split(","))
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "kcal_by_family.json").write_text(json.dumps(res, indent=1))
    (a.out / "kcal_by_family.md").write_text(to_md(res))
    print("kcal_by_family:", res["population"]["scenes"], "scenes,", res["population"]["items_per_arm"], "items per arm, families", list(res["families"]))


if __name__ == "__main__":
    main()
