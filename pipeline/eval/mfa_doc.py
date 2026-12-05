"""MF3D arms: the tables of docs/MF3D_SINGLE.md section 3, reformatted from the committed result files (track MAIN/mf3d-arms).  No statistic is computed here: every number is read from a file and only laid out.

    python -m eval.mfa_doc blocks --src results/mf3d/arms --out /tmp/mfa_doc_blocks.md
    python -m eval.mfa_doc check  --src results/mf3d/arms                                  independent numpy recomputation of the point values of both summary.json files (-> check_point_values.json)

Sources: cat/summary.json (the scorer's statistics, the food category as the cluster), summary.json (the same statistics, the scene as the cluster), cat/kcal_scenes.csv (the kcal population: size and categories),
cat/by_category.csv (per category x arm, point values), cat/strata.json, pop2/mass_two_populations.json.  Blocks are separated by `<!-- block: name -->` lines.
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from eval import frozen_score as FS
from eval import mfa_cat as MC

AUTO = ("BASE", "CAP", "SEG", "FROZEN1", "NAM8")
DIAG = ("GTM_T0", "GTM_T2", "ORN_T0", "ORN_T2")


def _ci(t, nd: int = 1, pct: bool = False) -> str:
    if t is None or any(x != x for x in t):
        return "n/a"
    k = 100.0 if pct else 1.0
    return f"{k * t[0]:.{nd}f} [{k * t[1]:.{nd}f}, {k * t[2]:.{nd}f}]"


def vol_names_md(S: dict, arms: tuple[str, ...], title: str) -> str:
    L = [f"{title}", "", "| arm | clusters | items | median volume APE % | median signed % (found) | items with APE <= 10 % | p90 APE % | name right on the right item, exact % | price level % | extras / scene |", "|---|---|---|---|---|---|---|---|---|---|"]
    for a in arms:
        x = S["absolute"][a]
        L.append(f"| {a} | {x['n_scenes']} | {x['n_items']} | {_ci(x['median_ape'])} | {_ci(x['median_signed_found'])} | {100 * x['share_ape_le_10']:.0f} % | {x['p90_ape']:.1f} | {_ci(x['rnri_exact'], 1, True)} | {_ci(x['rnri_price'], 1, True)} | {x['extras_per_scene']:.2f} |")
    return "\n".join(L) + "\n"


def kcal_md(S: dict, arms: tuple[str, ...], n_plates: int, n_cat: int, title: str) -> str:
    L = [title, "", f"Kcal population: {n_plates} plates (the single item of a scene with a complete truth, not mass-suspect), {n_cat} categories.", "",
         "| arm | per-plate kcal APE % | per-plate kcal signed % |", "|---|---|---|"]
    for a in arms:
        x = S["absolute"][a]
        L.append(f"| {a} | {_ci(x['per_plate_kcal_ape'])} | {_ci(x['per_plate_kcal_signed'])} |")
    return "\n".join(L) + "\n"


def kcal_population(path) -> tuple[int, int]:
    rows = [r for r in csv.DictReader(open(path)) if r["arm"] == "BASE" and r["label"] == "auto" and r["kcal_pop"] == "1"]
    return len(rows), len({r["scene"] for r in rows})


def cat_table(rows: list[dict], arms: tuple[str, ...], key: str, title: str, nd: int = 1, count: str | None = None) -> str:
    """One row per category, one column per arm; the cell is `key` of the (category, arm) row (blank when absent); `count` adds the arm-independent n of the category from the first arm."""
    cats = sorted({r["category"] for r in rows})
    by = {(r["category"], r["arm"]): r for r in rows}
    L = [title, "", "| category (scenes) | " + " | ".join(arms) + " |", "|---|" + "---|" * len(arms)]
    for c in cats:
        cells = []
        for a in arms:
            v = by[(c, a)][key]
            cells.append("" if v in ("", None) else f"{float(v):.{nd}f}" + (f" ({by[(c, a)][count]})" if count and by[(c, a)][count] not in ("", None) else ""))
        L.append(f"| {c} ({by[(c, arms[0])]['n_scenes']}) | " + " | ".join(cells) + " |")
    return "\n".join(L) + "\n"


def strata_restricted(res: dict, arms: tuple[str, ...]) -> str:
    r = {**res, "strata": {k: {**e, "arms": {a: v for a, v in e["arms"].items() if a in arms}} for k, e in res["strata"].items()}}
    return MC.strata_md(r)


def blocks(src: Path) -> str:
    S_cat = json.loads((src / "cat" / "summary.json").read_text())
    S_scene = json.loads((src / "summary.json").read_text())
    n_pl, n_cat = kcal_population(src / "cat" / "kcal_scenes.csv")
    rows = list(csv.DictReader(open(src / "cat" / "by_category.csv")))
    strata = json.loads((src / "cat" / "strata.json").read_text())
    out = {
        "volume_names_auto": vol_names_md(S_cat, AUTO, "Volume and names, the five automatic arms (category-clustered)."),
        "volume_names_diag": vol_names_md(S_cat, DIAG, "Volume and names, the diagnostic rows (category-clustered)."),
        "kcal_auto": kcal_md(S_cat, AUTO, n_pl, n_cat, "Per-plate calories, the five automatic arms (category-clustered)."),
        "kcal_diag": kcal_md(S_cat, DIAG, n_pl, n_cat, "Per-plate calories, the diagnostic rows (category-clustered)."),
        "scene_clustered_auto": vol_names_md(S_scene, AUTO, "Comparison: the same statistics with the SCENE as the cluster (`summary.json`)."),
        "by_category_volume": cat_table(rows, AUTO + DIAG, "median_vol_ape", "Median volume APE % per category (point values; the number of scenes of the category in brackets)."),
        "by_category_exact": cat_table(rows, AUTO, "exact_share", "Share of the category's items named right at the exact level.", 2),
        "by_category_price": cat_table(rows, AUTO, "price_share", "Share of the category's items named right at the price level.", 2),
        "by_category_kcal": cat_table(rows, AUTO + DIAG, "median_plate_kcal_ape", "Median per-plate kcal APE % per category (kcal population; the plates of the category in brackets; blank = no plate of the category in the population).", 1, "n_kcal_pop"),
        "strata_auto": strata_restricted(strata, AUTO),
    }
    return "\n".join(f"<!-- block: {k} -->\n{v}" for k, v in out.items())


def _same(x, y, tol: float = 1e-9) -> bool:
    return (x != x and y != y) or abs(float(x) - float(y)) <= tol * max(1.0, abs(float(y)))


def check(src: Path) -> dict:
    """The scorer's point values (summary.json: scene as the cluster; cat/summary.json: category as the cluster) recomputed with numpy from rows_items.csv and rows_scenes.csv; the clustering changes only the intervals."""
    items, scenes = FS.read_csv(src / "rows_items.csv"), FS.read_csv(src / "rows_scenes.csv")
    sums = {"scene": json.loads((src / "summary.json").read_text())}
    if (src / "cat" / "summary.json").exists():
        sums["category"] = json.loads((src / "cat" / "summary.json").read_text())
    nan = float("nan")
    bad, n = [], 0
    for arm in sorted({r["arm"] for r in items}):
        it, sc = [r for r in items if r["arm"] == arm], [r for r in scenes if r["arm"] == arm]
        ape, sg = np.array([float(r["ape"]) for r in it]), np.array([float(r["signed"]) for r in it])
        fm = np.array([float(r["found"]) for r in it]) > 0
        ex, pr = np.array([float(r["exact"]) for r in it]), np.array([float(r["price"]) for r in it])
        kc = [r for r in sc if r["kcal_pop"] == "1" and r["tot_k_ape"] not in ("", None)]
        exp = {"median_ape": np.median(ape), "median_signed_found": np.median(sg[fm]) if fm.any() else nan, "rnri_exact": ex.mean(), "rnri_price": pr.mean(), "share_ape_le_10": (ape <= 10).mean(),
               "p90_ape": np.percentile(ape, 90), "per_scan_volume_ape": np.median([float(r["tot_v_ape"]) for r in sc]), "extras_per_scene": np.mean([float(r["extras"]) for r in sc]),
               "per_plate_kcal_ape": np.median([float(r["tot_k_ape"]) for r in kc]) if kc else nan, "per_plate_kcal_signed": np.median([float(r["tot_k_sgn"]) for r in kc]) if kc else nan}
        for clus, S in sums.items():
            got = S["absolute"][arm]
            for k, v in exp.items():
                g = got[k][0] if isinstance(got[k], (list, tuple)) else got[k]
                n += 1
                if not _same(v, g):
                    bad.append(f"{clus} {arm} {k}: independent {float(v)} vs scorer {g}")
    return {"point_values_compared": n, "mismatches": bad, "ok": not bad}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["blocks", "check"])
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args(argv)
    if a.cmd == "blocks":
        a.out.write_text(blocks(a.src))
        print(f"blocks -> {a.out}")
    else:
        res = check(a.src)
        (a.src / "check_point_values.json").write_text(json.dumps(res, indent=1))
        print(json.dumps(res)[:1500])
        if not res["ok"]:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
