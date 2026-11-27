"""Density-error decomposition + before/after score for the MF3D benchmark (numpy only, CPU, re-scores saved raw outputs).

    python3 -m eval.mf3d_density_v2 --label after [--out results/metafood3d/e2e/runs/density_v2] [--check]

Split: categories (bowl pooled, base name lower-case) sorted alphabetically, even index = dev, odd = held-out (as
eval.mf3d_geom_select). Everything that is fitted or chosen uses dev only.

Oracle-volume density APE = |mass(true mesh volume, name) / weight - 1|: with the exact volume the mass error is the density
error. 'single' items (solid rule) get volume x ENVELOPE_RATIO['single'] like volume.carved_mass_volume. The per-category
floor is the APE of the median d_true of the *other* objects of the category (leave-one-object-out, n >= 2), i.e. what a
per-category oracle density achieves on an unseen object.

Pipeline re-score (no pipeline re-run): A = oracle names + GT masks, carved volumes (integrated_v1/auto/raw/A/orbit);
B = predicted names (naming_v2/raw_q8_crop_vote/B/orbit, `--volume auto`). Item names and volumes come from the saved
JSONs; mass is recomputed with the CURRENT foodscan.density_table.estimate_mass.
--check: recompute with the current code and compare to the saved mass_g (only meaningful before the table is edited).
Writes <out>/<label>.json and <out>/<label>.md.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

import numpy as np

from foodscan import density_table as dt

E2E = Path(__file__).resolve().parents[2] / "results" / "metafood3d" / "e2e"
RUNS = E2E / "runs"
A_RAW = RUNS / "integrated_v1" / "auto" / "raw" / "A" / "orbit"
B_RAW = RUNS / "naming_v2" / "raw_q8_crop_vote" / "B" / "orbit"
SINGLE_RATIO = dt.ENVELOPE_RATIO["single"]

# Dev categories whose matched table row is a different food / state or a generic proxy (hand-judged from the dev category
# list printed by --decompose; fixed BEFORE the table edit, so "lookup miss" is not redefined by the fix): the name hit a
# kind-median fallback, a proxy row of another food (cornbread for pancake / pie / doughnut / quesadilla, pita for any
# sandwich, tortilla chips for the nachos dish, steak for pork rib, granola for a bar, spaghetti for mixed pasta dishes)
# or the raw-leaf row for cooked cabbage.
LOOKUP_MISS = {"cabbage", "corn_stick", "doughnut", "french_toast", "frankfurter_sandwich", "gyoza", "mac", "nachos",
               "pancake", "pasta_mixed_dishes", "peanut butter and jelly sandwiches", "pie", "pork_rib", "quesadilla",
               "sandwich", "tomato_slice", "waffle", "cereal bars"}


def cat_of(key: str) -> str:
    return re.sub(r"\(bowl\)", "", key.split("__")[0]).strip().lower()


def load_objects() -> list[dict]:
    gts = [json.loads(f.read_text()) for f in sorted((E2E / "gt").glob("*/gt.json"))]
    cats = sorted({cat_of(g["key"]) for g in gts})
    dev = {c for i, c in enumerate(cats) if i % 2 == 0}
    return [dict(key=g["key"], cat=cat_of(g["key"]), dev=cat_of(g["key"]) in dev, w=g["weight_g"], v=g["vol_gt"],
                 d_true=g["weight_g"] / g["vol_gt"], bowl=g["bowl"], category=g["category"]) for g in gts]


def oracle_vol_mass(name: str, vol: float, table=None) -> dict:
    kind, _ = dt.infer_kind(name, None, table)
    m = dt.estimate_mass(name, None, vol * (SINGLE_RATIO if kind == "single" else 1.0), table=table)
    return m


def ape(est, ref):
    return 100 * abs(est - ref) / ref


def ms(v):
    v = np.asarray([x for x in v if x is not None and np.isfinite(x)], float)
    return (float(np.median(v)), float(v.mean()), len(v)) if len(v) else (float("nan"), float("nan"), 0)


def fmt(t):
    return f"{t[0]:.1f} / {t[1]:.1f}"


def oracle_name_rows(objs: list[dict]) -> list[dict]:
    t = dt.default_table()
    rows = []
    for o in objs:
        if o["bowl"]:
            continue
        name = o["cat"].replace("_", " ")
        m = oracle_vol_mass(name, o["v"])
        row, meth, _ = t.match(name, m["kind"])
        rows.append(dict(o, name=name, kind=m["kind"], d_used=m["mass_g"] / o["v"], row=row.food if row else meth, method=meth,
                         row_estimate=bool(row and row.is_estimate), ape_dens=ape(m["mass_g"], o["w"])))
    # floor: leave-one-object-out per-category oracle density
    byc = defaultdict(list)
    for r in rows:
        byc[r["cat"]].append(r)
    for r in rows:
        oth = [x["d_true"] for x in byc[r["cat"]] if x is not r]
        r["ape_floor"] = 100 * abs(np.median(oth) / r["d_true"] - 1) if oth else None
        r["ape_floor_in"] = 100 * abs(np.median([x["d_true"] for x in byc[r["cat"]]]) / r["d_true"] - 1)
    return rows


def pred_name_oracle_vol_rows(objs: list[dict]) -> list[dict]:
    by = {o["key"]: o for o in objs}
    rows = []
    for f in sorted(B_RAW.glob("*.json")):
        raw = json.loads(f.read_text())
        o = by[raw["key"]]
        if o["bowl"] or not raw.get("result") or not raw["result"]["items"]:
            continue
        it = max(raw["result"]["items"], key=lambda i: i["volume_envelope_ml"])
        m = oracle_vol_mass(it["name"], o["v"])
        rows.append(dict(o, name=it["name"], ape_dens=ape(m["mass_g"], o["w"])))
    return rows


def pipeline_rows(raw_dir: Path, objs: list[dict], check: bool = False) -> list[dict]:
    by = {o["key"]: o for o in objs}
    rows = []
    for f in sorted(raw_dir.glob("*.json")):
        raw = json.loads(f.read_text())
        o = by[raw["key"]]
        if o["bowl"] or not raw.get("result") or not raw["result"]["items"]:
            continue
        its = raw["result"]["items"]
        mass = sum(dt.estimate_mass(i["name"], i["kind"], i.get("mass_volume_ml") or i["volume_envelope_ml"] or 0.0,
                                    i["footprint_cm2"], i["height_mm"])["mass_g"] for i in its)
        old = sum(i["mass_g"] or 0 for i in its)
        rows.append(dict(o, mass=mass, mass_saved=old, ape_mass=ape(mass, o["w"]), ape_saved=ape(old, o["w"])))
    return rows


def split_stats(rows, col, floor_col=None):
    out = {}
    for lab, sel in (("dev", True), ("held-out", False)):
        out[lab] = ms([r[col] for r in rows if r["dev"] == sel])
    return out


def decomposition(rows: list[dict]) -> list[dict]:
    """Dev-only. Buckets: lookup miss (hand list), estimate row (matched row is an uncited author estimate),
    cited row (USDA/INFOODS volume measure, correct food). Each object's APE = floor part (within-category spread, LOO)
    + excess (the rest, signed-free: max(APE - floor, 0))."""
    out = []
    dev = [r for r in rows if r["dev"] and r["ape_floor"] is not None]

    def bucket(r):
        if r["cat"] in LOOKUP_MISS:
            return "lookup miss (wrong/proxy row or kind fallback)"
        if r["row_estimate"]:
            return "correct food, uncited estimate row"
        return "correct food, cited cup/volume row"
    g = defaultdict(list)
    for r in dev:
        g[bucket(r)].append(r)
    tot_excess = sum(max(r["ape_dens"] - r["ape_floor"], 0) for r in dev)
    for k, v in sorted(g.items()):
        ex = sum(max(r["ape_dens"] - r["ape_floor"], 0) for r in v)
        out.append(dict(bucket=k, n_obj=len(v), n_cat=len({r["cat"] for r in v}), ape_med=float(np.median([r["ape_dens"] for r in v])),
                        ape_mean=float(np.mean([r["ape_dens"] for r in v])), floor_med=float(np.median([r["ape_floor"] for r in v])),
                        floor_mean=float(np.mean([r["ape_floor"] for r in v])), excess_share=ex / tot_excess))
    return out


def kind_bias(rows, sel):
    out = {}
    for k in sorted({r["kind"] for r in rows}):
        v = [r["d_true"] / r["d_used"] for r in rows if r["kind"] == k and r["dev"] == sel]
        if v:
            out[k] = (round(float(np.median(v)), 2), len(v))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", default="after")
    ap.add_argument("--out", type=Path, default=RUNS / "density_v2")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    objs = load_objects()
    orows = oracle_name_rows(objs)
    prow = pred_name_oracle_vol_rows(objs)
    A = pipeline_rows(A_RAW, objs)
    B = pipeline_rows(B_RAW, objs)
    if a.check:
        for lab, rs in (("A", A), ("B", B)):
            bad = [r["key"] for r in rs if abs(r["mass"] - r["mass_saved"]) > 1e-6 * max(1, r["mass_saved"])]
            print(f"{lab}: {len(rs) - len(bad)}/{len(rs)} reproduce saved mass_g", bad[:5])
        return
    res = dict(label=a.label,
               oracle_vol_oracle_name=split_stats(orows, "ape_dens"), oracle_vol_pred_name=split_stats(prow, "ape_dens"),
               pipeline_A_oracle_name=split_stats(A, "ape_mass"), pipeline_B_pred_name=split_stats(B, "ape_mass"),
               floor_loo={k: ms([r["ape_floor"] for r in orows if r["dev"] == s]) for k, s in (("dev", True), ("held-out", False))},
               floor_in_sample={k: ms([r["ape_floor_in"] for r in orows if r["dev"] == s]) for k, s in (("dev", True), ("held-out", False))},
               decomposition=decomposition(orows), kind_bias_dev=kind_bias(orows, True), kind_bias_held=kind_bias(orows, False),
               per_cat_dev={c: dict(row=v[0]["row"], method=v[0]["method"], kind=v[0]["kind"], d_used=v[0]["d_used"],
                                    d_true_med=float(np.median([x["d_true"] for x in v])), ape_med=float(np.median([x["ape_dens"] for x in v])))
                            for c in sorted({r["cat"] for r in orows if r["dev"]}) for v in [[r for r in orows if r["cat"] == c]]})
    (a.out / f"{a.label}.json").write_text(json.dumps(res, indent=1))
    md = [f"## {a.label}: median / mean APE %", "", "| metric | dev | held-out |", "|---|---|---|"]
    for k in ("oracle_vol_oracle_name", "oracle_vol_pred_name", "pipeline_A_oracle_name", "pipeline_B_pred_name"):
        md.append(f"| {k} | {fmt(res[k]['dev'])} (n={res[k]['dev'][2]}) | {fmt(res[k]['held-out'])} (n={res[k]['held-out'][2]}) |")
    md.append(f"| floor, per-category oracle density (leave-one-object-out) | {fmt(res['floor_loo']['dev'])} | {fmt(res['floor_loo']['held-out'])} |")
    md += ["", "### dev decomposition (oracle volume, oracle name)", "",
           "| bucket | objects (cats) | APE med / mean | floor part med / mean | share of excess APE |", "|---|---|---|---|---|"]
    for d in res["decomposition"]:
        md.append(f"| {d['bucket']} | {d['n_obj']} ({d['n_cat']}) | {d['ape_med']:.1f} / {d['ape_mean']:.1f} | {d['floor_med']:.1f} / {d['floor_mean']:.1f} | {100*d['excess_share']:.0f} % |")
    md += ["", f"median d_true/d_used by kind, dev: {res['kind_bias_dev']}", f"held-out: {res['kind_bias_held']}"]
    (a.out / f"{a.label}.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
