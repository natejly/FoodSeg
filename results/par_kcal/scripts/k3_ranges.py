#!/usr/bin/env python3
"""Stage K3, part B: ranges (split-conformal, 80 % nominal, on the log scale) at the TRUE volume, development objects only.

Run (from the worktree, through the wrapper, after `run_py.sh mod par_kcal_price build`):  run_py.sh script results/par_kcal/scripts/k3_ranges.py

Residuals r = ln(predicted / true) of the candidate function (pipeline/eval/par_kcal_price.py) at the true volume, primary development objects only, under the two
protocols of amendment A2: SEEN FOOD (each object priced with a table built WITHOUT that object: leave-one-object-out; modes dsh and d) and NEW FOOD (each object
priced with a table built without its whole family: leave-one-family-out; every mode equals S).  Mass, and kcal with E0 and with E1 (kcal predicted = predicted mass x
kcal per 100 g of the name / 100, against the object's own sheet kcal; objects without a kcal value are left out of the kcal sets and counted).
Half-width h = the ceil((n + 1) x 0.8)-th smallest |r|, one per quantity x source ('row' from the SEEN FOOD residuals of mode dsh, 'shipped rule' from the NEW FOOD
residuals).  Coverage without re-using an object for its own quantile: the half-width of a family comes from the OTHER families (nominal 50, 80, 90 %), with a
percentile interval over resamples of whole families (10 000, default_rng(20261205)).
Writes results/par_kcal/k3/{resid_true_volume.csv, halfwidths.json, coverage.csv, ranges_tables.md, gates_ranges.json}.
"""
import csv
import hashlib
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

from eval import par_kcal_e100 as E100
from eval import par_kcal_est as E
from eval import par_kcal_price as P
from eval import par_kcal_truth as T

ROOT = T.ROOT
OUT = ROOT / "results" / "par_kcal" / "k3"
K1 = ROOT / "results" / "par_kcal" / "k1"
CAND = ROOT / "results" / "par_kcal" / "frozen_candidate"
LEVELS = (0.5, 0.8, 0.9)
SEEN_TXT = "SEEN FOOD: leave-one-object-out, mode dsh"
NEW_TXT = "NEW FOOD: leave-one-family-out, every mode equals S"
SPECS = [  # quantity, source, residual column, protocol text
    ("mass", "row", "r_mass_seen_dsh", SEEN_TXT), ("mass", "shipped rule", "r_mass_new", NEW_TXT),
    ("kcal_e0", "row", "r_kcal_e0_seen_dsh", SEEN_TXT), ("kcal_e0", "shipped rule", "r_kcal_e0_new", NEW_TXT),
    ("kcal_e1", "row", "r_kcal_e1_seen_dsh", SEEN_TXT), ("kcal_e1", "shipped rule", "r_kcal_e1_new", NEW_TXT)]
EXTRA = [("mass", "row, mode d (extra)", "r_mass_seen_d", "SEEN FOOD: leave-one-object-out, mode d"),
         ("kcal_e0", "row, mode d (extra)", "r_kcal_e0_seen_d", "SEEN FOOD: leave-one-object-out, mode d"),
         ("kcal_e1", "row, mode d (extra)", "r_kcal_e1_seen_d", "SEEN FOOD: leave-one-object-out, mode d")]


def sha256(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def lr(pred, true):
    """ln(pred / true), None when either is missing or not positive."""
    if pred is None or true is None or not (math.isfinite(true) and true > 0 and pred > 0):
        return None
    return math.log(pred / true)


def f3(x):
    return f"{x:.3f}"


def pc(x):
    return f"{100 * x:.1f}"


def main() -> int:
    t0 = time.time()
    OUT.mkdir(parents=True, exist_ok=True)
    u, objs = E.build_universe(verbose=True)
    prim = [o for o in objs if not o["mass_suspect"]]
    tab_all = P.build_table(prim)
    gates = {}

    # ---- gate 1: the all-data table equals the K1 candidate table row by row; the written candidate file is the table built here
    d = json.loads((K1 / "table_alldata.json").read_text())["dsh"]["S"]
    fmap = {"d_row": "gm_true_density", "d_s": "X_density", "m": "m_ln_true_over_X", "w": "w", "d_shrunk": "shrunk_density"}
    diffs, names_ok = {a: 0.0 for a in fmap}, True
    for r in d["rows"]:
        t = tab_all["rows"].get(P.norm_name(r["name"]))
        if t is None or (t["category"], t["name"], t["n"]) != (r["category"], r["name"], r["n"]):
            names_ok = False
            continue
        for a, b in fmap.items():
            diffs[a] = max(diffs[a], abs(t[a] - r[b]))
    file_sha = (CAND / "table.sha256.txt").read_text().split()[0]
    gates["table"] = {"rows_k1": len(d["rows"]), "rows_here": len(tab_all["rows"]), "category_name_n_equal": names_ok, "max_abs_diff_by_field": diffs,
                      "abs_diff_t2": abs(tab_all["t2"] - d["t2"]), "abs_diff_s2": abs(tab_all["s2"] - d["s2"]), "t2": tab_all["t2"], "s2": tab_all["s2"],
                      "candidate_file_sha256": file_sha, "candidate_file_equals_table_built_here": P.table_sha256(tab_all) == file_sha,
                      "candidate_file_loads_equal": P.load_table() == json.loads(json.dumps(tab_all)), "n_primary_objects": len(prim)}
    gates["table"]["pass"] = bool(names_ok and gates["table"]["rows_k1"] == gates["table"]["rows_here"] and max(diffs.values()) <= 1e-12 and
                                  gates["table"]["abs_diff_t2"] <= 1e-12 and gates["table"]["abs_diff_s2"] <= 1e-12 and
                                  gates["table"]["candidate_file_equals_table_built_here"] and gates["table"]["candidate_file_loads_equal"])

    # ---- residuals through the function: SEEN FOOD (table without the object) and NEW FOOD (table without the family)
    famids = {}
    for o in prim:
        famids.setdefault(o["family"], []).append(o["id"])
    new_tab = {f: P.build_table(prim, exclude_ids=ids) for f, ids in famids.items()}
    recs = []
    for o in prim:
        seen = P.price_modes(o["name"], o["volume_ml"], P.build_table(prim, exclude_ids=[o["id"]]))
        new = P.price_modes(o["name"], o["volume_ml"], new_tab[o["family"]])
        kt = o["kcal"] if (math.isfinite(o["kcal"]) and o["kcal"] > 0) else None
        r = {"id": o["id"], "category": o["category"], "name": o["name"], "family": o["family"], "volume_ml": o["volume_ml"], "mass_true_g": o["mass_g"],
             "kcal_true": kt, "kcal100_e0": seen["s"]["kcal100_e0"], "kcal100_e1": seen["s"]["kcal100_e1"], "d_true": o["d_true"], "d_s": o["d_eff"],
             "dens_seen_dsh": seen["dsh"]["density_g_ml"], "dens_seen_d": seen["d"]["density_g_ml"], "dens_new": new["s"]["density_g_ml"],
             "seen_source": seen["dsh"]["density_source"], "seen_row_n": seen["dsh"]["row_n"]}
        for tag, res in (("seen_dsh", seen["dsh"]), ("seen_d", seen["d"]), ("new", new["s"])):
            r[f"r_mass_{tag}"] = lr(res["mass_g"], o["mass_g"])
            r[f"r_kcal_e0_{tag}"] = lr(res["kcal_e0"], kt)
            r[f"r_kcal_e1_{tag}"] = lr(res["kcal_e1"], kt)
        r["_new_modes_equal_diff"] = max(abs(new["dsh"]["mass_g"] - new["s"]["mass_g"]), abs(new["d"]["mass_g"] - new["s"]["mass_g"]))
        r["_new_all_shipped"] = all(new[m]["density_source"] == "shipped rule" for m in P.MODES)
        r["_new_s_minus_k1_mass_ship"] = abs(new["s"]["mass_g"] - o["mass_ship"])
        recs.append(r)

    # ---- gate 2: the function's densities equal the K1 estimators' densities (pred.csv) for every primary object
    k1d = {}
    with open(K1 / "pred.csv", newline="") as f:
        for row in csv.DictReader(f):
            if (row["protocol"], row["estimator"]) in (("SEEN", "Dsh(S)"), ("SEEN", "D(S)"), ("NEW", "S")):
                k1d[(row["protocol"], row["estimator"], row["id"])] = float(row["pred_density"])
    rel = {"SEEN Dsh(S)": 0.0, "SEEN D(S)": 0.0, "NEW S": 0.0}
    for r in recs:
        for lab, col, key in (("SEEN Dsh(S)", "dens_seen_dsh", ("SEEN", "Dsh(S)")), ("SEEN D(S)", "dens_seen_d", ("SEEN", "D(S)")), ("NEW S", "dens_new", ("NEW", "S"))):
            rel[lab] = max(rel[lab], abs(r[col] / k1d[key + (r["id"],)] - 1.0))
    gates["densities_equal_k1_predictions"] = {"objects": len(recs), "max_rel_diff": rel, "pass": bool(max(rel.values()) <= 1e-12)}
    gates["new_food_identity"] = {"objects": len(recs), "max_abs_diff_modes_dsh_d_vs_s_g": max(r["_new_modes_equal_diff"] for r in recs),
                                  "all_priced_by_shipped_rule": all(r["_new_all_shipped"] for r in recs), "max_abs_diff_s_vs_k1_mass_ship_g":
                                  max(r["_new_s_minus_k1_mass_ship"] for r in recs)}
    gates["new_food_identity"]["pass"] = bool(gates["new_food_identity"]["max_abs_diff_modes_dsh_d_vs_s_g"] == 0.0 and gates["new_food_identity"]["all_priced_by_shipped_rule"]
                                              and gates["new_food_identity"]["max_abs_diff_s_vs_k1_mass_ship_g"] == 0.0)

    # ---- resid_true_volume.csv
    cols = ["id", "category", "name", "family", "volume_ml", "mass_true_g", "kcal_true", "kcal100_e0", "kcal100_e1", "d_true", "d_s", "dens_seen_dsh", "dens_seen_d",
            "dens_new", "seen_source", "seen_row_n"] + [f"r_{q}_{t}" for q in ("mass", "kcal_e0", "kcal_e1") for t in ("seen_dsh", "seen_d", "new")]
    with open(OUT / "resid_true_volume.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in recs:
            w.writerow(["" if r[c] is None else r[c] for c in cols])

    # ---- half-widths and coverage
    hw = {"version": P.VERSION, "rule": "h = the ceil((n + 1) x 0.8)-th smallest |r| of r = ln(predicted / true) at the true volume (split-conformal, 80 % nominal); "
          "a range for a value v is [v exp(-h), v exp(h)]", "level": 0.8, "half_widths": {}, "other_levels": {}, "extra_mode_d": {},
          "counts": {"primary_objects": len(recs), "primary_with_kcal": sum(r["kcal_true"] is not None for r in recs),
                     "primary_without_kcal_left_out_of_kcal_sets": sum(r["kcal_true"] is None for r in recs), "families": len(famids),
                     "seen_food_objects_priced_by_the_shipped_rule_because_no_other_object_of_the_category": sum(r["seen_source"] == "shipped rule" for r in recs)}}
    cov_rows = []
    for q, src, col, proto in SPECS + EXTRA:
        pairs = [(abs(r[col]), r["family"]) for r in recs if r[col] is not None]
        absr, fams = [a for a, _ in pairs], [g for _, g in pairs]
        info = P.halfwidth_info(absr, 0.8)
        entry = {"quantity": q, "source": src, "protocol": proto, "residual_column": col, "n": info["n"], "quantile_index_k": info["k"], "level": 0.8,
                 "h": info["h"], "factor_down": math.exp(-info["h"]), "factor_up": math.exp(info["h"]), "median_abs_r": float(np.median(absr)), "n_families": len(set(fams))}
        if (q, src, col, proto) in EXTRA:
            hw["extra_mode_d"][f"{q}|{src}"] = entry
            continue
        hw["half_widths"][f"{q}|{src}"] = entry
        hw["other_levels"][f"{q}|{src}"] = {str(lv): P.halfwidth_info(absr, lv) for lv in LEVELS}
        for lv in LEVELS:
            cv = P.cv_coverage(absr, fams, lv)
            cov_rows.append({"quantity": q, "source": src, "protocol": proto, "nominal": lv, "n_objects": cv["n"], "n_families": cv["n_families"],
                             "h_all": P.halfwidth(absr, lv), "n_covered": cv["n_covered"], "covered_share": cv["share"], "ci_lo": cv["ci"][0], "ci_hi": cv["ci"][1]})
    hw["residual_file"] = {"path": "results/par_kcal/k3/resid_true_volume.csv", "sha256": sha256(OUT / "resid_true_volume.csv")}
    (OUT / "halfwidths.json").write_text(json.dumps(hw, indent=1, default=float) + "\n")
    with open(OUT / "coverage.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(cov_rows[0]))
        w.writeheader()
        w.writerows(cov_rows)

    # ---- tables
    L = ["# K3 part B: half-widths and coverage at the TRUE volume (development objects, primary only)", "",
         "Residual r = ln(predicted / true) at the true volume. Half-width h = the ceil((n + 1) x 0.8)-th smallest |r|; the range of a value v is [v exp(-h), v exp(h)]. "
         "Kcal truth is the object's own sheet kcal (the dataset's FNDDS code times the weight), so every kcal figure is agreement with that table.", "",
         "## R1. Half-widths (80 % nominal)", "",
         "| quantity | source | protocol | n | k | h (log scale) | range of a value v |", "|---|---|---|---|---|---|---|"]
    for key, e in list(hw["half_widths"].items()) + list(hw["extra_mode_d"].items()):
        L.append(f"| {e['quantity']} | {e['source']} | {e['protocol']} | {e['n']} | {e['quantile_index_k']} | {f3(e['h'])} | [{e['factor_down']:.2f} v, {e['factor_up']:.2f} v] |")
    L += ["", "## R2. Coverage at the true volume, the half-width of each family taken from the OTHER families", "",
          "| quantity | source | nominal | n obj | n fam | covered | share % [95% CI] |", "|---|---|---|---|---|---|---|"]
    for c in cov_rows:
        L.append(f"| {c['quantity']} | {c['source']} | {int(round(100 * c['nominal']))} % | {c['n_objects']} | {c['n_families']} | {c['n_covered']} | "
                 f"{pc(c['covered_share'])} [{pc(c['ci_lo'])}, {pc(c['ci_hi'])}] |")
    (OUT / "ranges_tables.md").write_text("\n".join(L) + "\n")

    gates["counts"] = hw["counts"]
    gates["hashes"] = {"resid_true_volume.csv": sha256(OUT / "resid_true_volume.csv"), "k1_pred.csv": sha256(K1 / "pred.csv"), "k1_table_alldata.json": sha256(K1 / "table_alldata.json"),
                       "module_par_kcal_price": sha256(Path(P.__file__)), "script_k3_ranges.py": sha256(__file__)}
    gates["seconds"] = round(time.time() - t0, 1)
    (OUT / "gates_ranges.json").write_text(json.dumps(gates, indent=1, default=float) + "\n")
    print("gates:", {k: v.get("pass") for k, v in gates.items() if isinstance(v, dict) and "pass" in v})
    print("half-widths:", {k: (e["n"], e["quantile_index_k"], round(e["h"], 4)) for k, e in hw["half_widths"].items()})
    print("seconds", gates["seconds"])
    return 0 if all(v.get("pass") for v in gates.values() if isinstance(v, dict) and "pass" in v) else 1


if __name__ == "__main__":
    sys.exit(main())
