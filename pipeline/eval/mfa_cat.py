"""MF3D arms: the tables of docs/MF3D_SINGLE.md 0.8 with the FOOD CATEGORY as the unit of independence (track MAIN/mf3d-arms; DEVELOPMENT assets, nothing is tuned or selected).  CPU, local, after the fetch.

    python -m eval.mfa_cat relabel --src D --split SPLIT --out D/cat [--boot 10000]       the scorer's `stats` and valdev_table's `tables` on copies of the rows whose `scene` column is the category
    python -m eval.mfa_cat table   --src D --split SPLIT --out D/cat                      per category x arm: point values (n of 1 to 3 items: no interval is meaningful)
    python -m eval.mfa_cat strata  --src D --split SPLIT --objects OBJ --out D/cat [--boot 10000]   MetaFood3D vs open-licence, exposed vs never-used meshes, volume below / above 20 mL: category-clustered intervals

D holds the fetched files (rows_items.csv, rows_scenes.csv, kcal_inputs.csv, kcal_scenes.csv, summary.json).  The statistics are the frozen scorer's and valdev_table's own, IMPORTED (FS.boot1 / boot2: percentile bootstrap, B = 10 000,
np.random.default_rng(0) afresh per statistic, clusters drawn with replacement with all their rows; paired differences are arm minus BASE on the same rows); the only change is the cluster label (docs notes 4.5, option B: copies of
the rows with the scene replaced by the category, the unchanged statistics code).  After `relabel` the words `scene` and `n_scenes` of summary.md and tables.md count CATEGORIES and the H1..H5 labels are meaningless here.
`scene_id` keeps the real scene in the copies.  Only DEV scenes of the split are accepted: a scene of a TEST category in the input is an error.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np

from eval import frozen_score as FS
from eval import mfa_prep as MP
from eval import valdev_table as VT

SIZE_CUT_ML = 20.0
ARM_ORDER = ["BASE", "CAP", "SEG", "FROZEN1", "NAM8", "GTM_T0", "GTM_T2", "ORN_T0", "ORN_T2"]


def category_map(split_rows: list[dict]) -> dict[str, str]:
    return {r["scene_id"]: r["category"] for r in MP.dev_rows(split_rows)}


def _read(p: Path) -> tuple[list[str], list[dict]]:
    with open(p, newline="") as f:
        rd = csv.DictReader(f)
        return list(rd.fieldnames or []), list(rd)


def relabelled(rows: list[dict], cmap: dict[str, str]) -> list[dict]:
    out = []
    for r in rows:
        if r["scene"] not in cmap:
            raise SystemExit(f"REFUSED: scene {r['scene']} is not a DEV scene of the split (a scene of a TEST category, or unknown)")
        out.append({**r, "scene": cmap[r["scene"]], "scene_id": r["scene"]})
    return out


def _write(p: Path, header: list[str], rows: list[dict]) -> None:
    with open(p, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=[*header, "scene_id"])
        w.writeheader()
        w.writerows(rows)


def relabel_dir(src, cmap: dict[str, str], out, B: int = FS.B_DEFAULT, title: str = "EASY-single DEV, clustered by food category (development set, not a test result)") -> dict:
    """Copies of the four row tables with scene := category in `out`, plus summary.json / summary.md (eval.frozen_score.stats_from_rows / to_md) and tables.json / tables.md (eval.valdev_table.build)."""
    src, out = Path(src), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    got = {}
    for name in ("rows_items.csv", "rows_scenes.csv", "kcal_inputs.csv", "kcal_scenes.csv"):
        if (src / name).exists():
            h, rows = _read(src / name)
            got[name] = relabelled(rows, cmap)
            _write(out / name, h, got[name])
    S = FS.stats_from_rows(got["rows_items.csv"], got["rows_scenes.csv"], B)
    (out / "summary.json").write_text(json.dumps(S, indent=1, default=float))
    (out / "summary.md").write_text(FS.to_md(S, title))
    kc = out / "kcal_inputs.csv" if "kcal_inputs.csv" in got else None
    res, md = VT.build(out, kc, None, None, B)
    res.pop("kcal_inputs_vs_scorer_rows", None)                    # that check keys rows by (arm, scene, item): meaningless once several scenes share a category label (run it on the original rows)
    md = "\n".join(ln for ln in md.splitlines() if not ln.startswith("Consistency check:"))
    if "shortlist_recall" in res:
        res["shortlist_recall"] = {"EASY-single DEV (category-clustered)": v for v in res["shortlist_recall"].values()}
        md = md.replace("VAL (95 scenes)", "EASY-single DEV (category-clustered)")
    (out / "tables.json").write_text(json.dumps(res, indent=1, default=float))
    (out / "tables.md").write_text(md + "\n")
    return {"categories": len({r["scene"] for r in got["rows_items.csv"]}), "item_rows": len(got["rows_items.csv"]), "B": B}


# ------------------------------------------------------------------------------------------------------------------------------ per category, point values
def _med(v) -> float | None:
    v = [float(x) for x in v if x not in ("", None)]
    return float(np.median(v)) if v else None


def _mean(v) -> float | None:
    v = [float(x) for x in v if x not in ("", None)]
    return float(np.mean(v)) if v else None


def by_category(src, cmap: dict[str, str]) -> list[dict]:
    """One row per (category, arm): scored items, found, median volume APE and signed error (found items), the share with the exact / price name right, and (when the files exist) the median mass APE on the mass population
    (truth complete, not mass_suspect) and the median per-plate kcal APE on the kcal population."""
    src = Path(src)
    _, items = _read(src / "rows_items.csv")
    _, scenes = _read(src / "rows_scenes.csv")
    kc = [r for r in _read(src / "kcal_inputs.csv")[1] if r["role"] == "scored"] if (src / "kcal_inputs.csv").exists() else []
    out = []
    for cat in sorted(set(cmap.values())):
        for arm in sorted({r["arm"] for r in items}, key=lambda a: ARM_ORDER.index(a) if a in ARM_ORDER else 99):
            it = [r for r in items if r["arm"] == arm and cmap.get(r["scene"]) == cat]
            sc = [r for r in scenes if r["arm"] == arm and cmap.get(r["scene"]) == cat]
            mk = [r for r in kc if r["arm"] == arm and cmap.get(r["scene"]) == cat and r["kcal_ok"] == "1" and r["mass_suspect"] == "0" and r.get("mass_ape") not in ("", None)]
            pk = [r for r in sc if r["kcal_pop"] == "1" and r["tot_k_ape"] not in ("", None)]
            out.append({"category": cat, "arm": arm, "n_items": len(it), "n_scenes": len({r["scene"] for r in it}), "n_found": sum(int(float(r["found"])) for r in it),
                        "median_vol_ape": _med(r["ape"] for r in it), "median_vol_signed_found": _med(r["signed"] for r in it if float(r["found"]) > 0),
                        "exact_share": _mean(r["exact"] for r in it), "price_share": _mean(r["price"] for r in it),
                        "n_mass_pop": len(mk), "median_mass_ape": _med(r["mass_ape"] for r in mk), "n_kcal_pop": len(pk), "median_plate_kcal_ape": _med(r["tot_k_ape"] for r in pk)})
    return out


# ------------------------------------------------------------------------------------------------------------------------------ strata
def strata_of_scene(split_rows: list[dict], objects: dict[str, dict], items: list[dict]) -> dict[str, dict[str, str]]:
    """{stratum name: {scene: value}}: source (MetaFood3D | open-licence), exposure (exposed: the mesh was an item of an earlier scene set | never used), size (true volume below / at or above 20 mL, from V_g)."""
    dev = {r["scene_id"] for r in MP.dev_rows(split_rows)}
    vg = {r["scene"]: float(r["V_g"]) for r in items if r["gid"] == "1"}
    out: dict[str, dict[str, str]] = {"source": {}, "exposure": {}, "size": {}}
    for s in dev:
        im = MP.item_meta(objects[s])
        out["source"][s] = "open-licence" if im["open_licence"] else "MetaFood3D"
        out["exposure"][s] = "exposed (used in an earlier set)" if im["mesh_in_old_pool"] else "never used"
        out["size"][s] = f"below {SIZE_CUT_ML:g} mL" if vg[s] < SIZE_CUT_ML else f"{SIZE_CUT_ML:g} mL and above"
    return out


def strata_tables(src, cmap: dict[str, str], strata: dict[str, dict[str, str]], B: int) -> dict:
    """For every stratum value and arm: item-level statistics (valdev_table.item_stats) and, on the mass population, the median mass APE (valdev_table.mass_stats), all clustered by CATEGORY; the subset is the same for every arm."""
    src = Path(src)
    _, items = _read(src / "rows_items.csv")
    kc = [r for r in _read(src / "kcal_inputs.csv")[1] if r["role"] == "scored" and r["label"] == "auto"] if (src / "kcal_inputs.csv").exists() else []
    res: dict = {"B": B, "unit": "category", "strata": {}}
    for name, m in strata.items():
        for val in sorted(set(m.values())):
            sel = {s for s, v in m.items() if v == val}
            it = relabelled([r for r in items if r["scene"] in sel], cmap)
            ib = VT.by_arm(it)
            entry = {"n_scenes": len(sel), "n_categories": len({cmap[s] for s in sel}), "arms": {a: VT.item_stats(v, B) for a, v in ib.items()}}
            ks = relabelled([r for r in kc if r["scene"] in sel], cmap)
            if ks:
                entry["mass"] = VT.mass_stats(VT.by_arm(ks), B, True)
            res["strata"][f"{name}: {val}"] = entry
    return res


def _ci(x, d: int = 1) -> str:
    return "n/a" if x is None or any(v != v for v in x) else f"{x[0]:.{d}f} [{x[1]:.{d}f}, {x[2]:.{d}f}]"


def strata_md(res: dict) -> str:
    L = [f"Category-clustered percentile bootstrap (B = {res['B']}, seed 0 per statistic); descriptive strata, nothing selected.  Median volume APE (%), signed error of found items (%), name right (exact / price level, share), median mass APE (%) on the mass population.", "",
         "| stratum | scenes | categories | arm | median volume APE | signed (found) | exact | price | median mass APE (n items) |", "|---|---|---|---|---|---|---|---|---|"]
    for name, e in res["strata"].items():
        for a, s in e["arms"].items():
            ms = ((e.get("mass") or {}).get("arms") or {}).get(a)
            L.append(f"| {name} | {e['n_scenes']} | {e['n_categories']} | {a} | {_ci(s.get('median_ape'))} | {_ci(s.get('median_signed_found'))} | {_ci(s.get('rnri_exact'), 2)} | {_ci(s.get('rnri_price'), 2)} | "
                     f"{_ci(ms['median_mass_ape']) + ' (' + str(ms['n_items']) + ')' if ms else 'n/a'} |")
    return "\n".join(L) + "\n"


def table_md(rows: list[dict]) -> str:
    def f(x, d=1):
        return "" if x is None else f"{x:.{d}f}"
    L = ["| category | arm | items | found | median volume APE | signed (found) | exact | price | mass APE (n) | plate kcal APE (n) |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append(f"| {r['category']} | {r['arm']} | {r['n_items']} | {r['n_found']} | {f(r['median_vol_ape'])} | {f(r['median_vol_signed_found'])} | {f(r['exact_share'], 2)} | {f(r['price_share'], 2)} | "
                 f"{f(r['median_mass_ape'])} ({r['n_mass_pop']}) | {f(r['median_plate_kcal_ape'])} ({r['n_kcal_pop']}) |")
    return "\n".join(L) + "\n"


def main(argv=None) -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["relabel", "table", "strata"])
    ap.add_argument("--src", type=Path, required=True)
    ap.add_argument("--split", type=Path, required=True)
    ap.add_argument("--objects", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--boot", type=int, default=FS.B_DEFAULT)
    a = ap.parse_args(argv)
    split = MP.read_split(a.split)
    cmap = category_map(split)
    a.out.mkdir(parents=True, exist_ok=True)
    if a.cmd == "relabel":
        print(json.dumps(relabel_dir(a.src, cmap, a.out, a.boot)))
    elif a.cmd == "table":
        rows = by_category(a.src, cmap)
        with open(a.out / "by_category.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
        (a.out / "by_category.md").write_text(table_md(rows))
        print(f"by_category: {len(rows)} rows ({len(set(cmap.values()))} categories) -> {a.out}")
    else:
        _, items = _read(a.src / "rows_items.csv")
        res = strata_tables(a.src, cmap, strata_of_scene(split, MP.read_objects(a.objects), items), a.boot)
        (a.out / "strata.json").write_text(json.dumps(res, indent=1, default=float))
        (a.out / "strata.md").write_text(strata_md(res))
        print(f"strata: {len(res['strata'])} stratum values -> {a.out}")


if __name__ == "__main__":
    main()
