#!/usr/bin/env python3
"""Stage K7a: version 2 of the re-pricing function, developed after the look (docs/KCAL_STAGE.md amendment A4, section 7).

Run (worktree root, through the wrapper):  run_py.sh script results/par_kcal/scripts/k7_run_a.py [--boot B] [--out DIR] [--cand DIR] [--gates-only]

Order: (1) FREEZE.json and the frozen pipeline are validated; (2) U2 is loaded through the allow-list reader (pipeline/eval/par_kcal_v2.py); (3) the gates GA1 to GA3 run and are
written to gates_a.json; the script stops there if one fails and no result number is computed or printed; (4) the results: T1 NEW FOOD, T2 SEEN FOOD, T3 the candidate table,
T4 the ranges, T5 the flags; item files, tables_a.md, a_selection.json.  GA4 (the 17 frozen files unchanged, no existing file changed) is evaluated at the end by k7_gate_a4.py.
Everything of version 2 is a development figure, cross-validated at best (amendment A4).
"""
import argparse
import csv
import hashlib
import json
import math
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from eval import par_kcal_est as E
from eval import par_kcal_heldout as H
from eval import par_kcal_price as P
from eval import par_kcal_truth as T
from eval import par_kcal_v2 as V

ROOT = T.ROOT
RES = ROOT / "results" / "par_kcal"
K1, K3, FROZEN, HELD = RES / "k1", RES / "k3", RES / "frozen", RES / "heldout"
TOL = 1e-9
STATS = ("median_ape", "mean_ape", "p90_ape", "median_signed")
CELL_COLS = ["table", "protocol", "estimator", "population", "subset_type", "subset", "n", "n_fam"] + [s + x for s in STATS for x in ("", "_lo", "_hi")]
PAIR_COLS = ["table", "protocol", "estimator", "against", "population", "subset_type", "subset", "n", "n_fam", "diff_median", "diff_median_lo", "diff_median_hi",
             "median_of_diffs", "median_of_diffs_lo", "median_of_diffs_hi", "word"]
TITLE = "version 2, after the look"
EXPECTATION = ("planner's expectation of amendment A4 item 4, written before anything was computed: X2 = S again; NEW FOOD on U2 between 10 and 13 %; SEEN FOOD with Dsh "
               "between 5.5 and 8 %; about 54 rows")


def sha256(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def jdump(o) -> str:
    return json.dumps(H.jclean(o), indent=1) + "\n"


# ================================================================== gates ==============================================================================
def gate_a1(objs, B):
    """The new code on the 184 development objects with the version-1 population and the version-1 family labels reproduces stage K1 (cells, pairs, selection), the frozen table
    and the frozen half-widths (and the coverage of stage K3)."""
    g = {}
    dev = [o for o in objs if o["origin"] == "development"]
    fam184 = V.families_of_universe(dev)
    dev1 = [dict(o, family=fam184[o["category"]]) for o in dev]
    k1 = json.loads((K1 / "tables.json").read_text())
    with_ci = (B == k1["B"])
    cells = {c["id"]: c for c in k1["cells"]}
    pairs = {(p["protocol"], p["estimator"], p["against"], p["line"]): p for p in k1["paired"]}
    ests = {"NEW": ["S"] + E.CANDIDATES, "SEEN": ["S", "F"] + E.CANDIDATES + ["D(S)", "Dsh(S)"]}
    tv = V.view_train(dev1, "primary_v1")
    scores, folds = {}, {}
    for proto, es in ests.items():
        res, info = E.run_protocol(tv, proto, es)
        folds[proto] = info
        for e, v in res.items():
            scores[(proto, e)] = E.Scores(dev1, v)
    worst_cell, n_cells = 0.0, 0
    for (proto, e), sc in scores.items():
        for line in ("primary", "with_suspect"):
            mine = E.make_cell(dev1, sc, scores[(proto, "S")], ("all", "all objects", None), line, B, proto, e)
            worst_cell = max(worst_cell, E._same_cell(mine, cells[f"{proto}|{e}|{line}|all|all objects"], with_ci))
            n_cells += 1
    worst_pair, n_pairs, words_equal, pm = 0.0, 0, True, {}
    for (proto, e), sc in scores.items():
        if e == "S":
            continue
        for line in ("primary", "with_suspect"):
            p = E.paired(dev1, sc, scores[(proto, "S")], line, B)
            pm[(proto, e, line)] = p
            r = pairs[(proto, e, "S", line)]
            d = max(abs(p["diff_median"]["point"] - r["diff_median"]["point"]), abs(p["median_of_diffs"]["point"] - r["median_of_diffs"]["point"]))
            if with_ci:
                d = max([d] + [abs(x - y) for x, y in zip(p["diff_median"]["ci"] + p["median_of_diffs"]["ci"], r["diff_median"]["ci"] + r["median_of_diffs"]["ci"])])
            if (p["n"], p["n_fam"]) != (r["n"], r["n_fam"]):
                d = math.inf
            worst_pair = max(worst_pair, d)
            words_equal = words_equal and p["word"] == r["word"]
            n_pairs += 1
    fit_all = V.fit_on(dev1, "primary_v1")
    prim_idx = [i for i, o in enumerate(dev1) if not o["mass_suspect"]]
    sel = E.apply_rule({e: pm[("NEW", e, "primary")] for e in E.CANDIDATES}, {e: float(np.median(scores[("NEW", e)].ape[prim_idx])) for e in E.CANDIDATES},
                       {e: E.n_constants(e, fit_all) for e in ["S"] + E.CANDIDATES})
    sel1 = json.loads((K1 / "selection.json").read_text())
    sel_ok = bool(sel["X"] == sel1["X"] and sel["n_candidates_compared"] == sel1["n_candidates_compared"] and sel["words_new_food"] == sel1["words_new_food"])
    # the table
    tab = V.build_table_v2(dev1, flag="primary_v1")
    fr = json.loads((FROZEN / "table.json").read_text())
    worst_row, names_ok = 0.0, set(tab["rows"]) == set(fr["rows"])
    for k, r in fr["rows"].items():
        t = tab["rows"].get(k)
        if t is None or (t["category"], t["name"], t["n"]) != (r["category"], r["name"], r["n"]):
            names_ok = False
            continue
        for f in ("d_row", "d_s", "m", "w", "d_shrunk"):
            worst_row = max(worst_row, abs(t[f] - r[f]))
    d_t2s2 = max(abs(tab["t2"] - fr["t2"]), abs(tab["s2"] - fr["s2"]))
    # half-widths and coverage
    prim = [o for o in dev1 if o["primary_v1"]]
    recs = V.residual_records(prim, flag="primary_v1")
    V.set_populations(recs, "v1")
    hw, cov = V.halfwidths_from_records(recs, B=B, with_all_weighed=False)
    frh = json.loads((FROZEN / "halfwidths.json").read_text())
    worst_h, hw_ok, hw_detail = 0.0, True, {}
    for key, e in frh["half_widths"].items():
        m = hw["half_widths"][key]
        hw_ok = hw_ok and (m["n"], m["quantile_index_k"]) == (e["n"], e["quantile_index_k"])
        d = abs(m["h"] - e["h"])
        for lv, info in frh["other_levels"][key].items():
            d = max(d, abs(hw["other_levels"][key][lv]["h"] - info["h"]))
        worst_h = max(worst_h, d)
        hw_detail[key] = {"n": m["n"], "k": m["quantile_index_k"], "h": m["h"], "frozen_h": e["h"]}
    mine_c = {(r["quantity"], r["source"], r["nominal"]): r for r in cov}
    worst_cov, cov_ok, n_cov = 0.0, True, 0
    for r in csv.DictReader(open(K3 / "coverage.csv")):
        m = mine_c[(r["quantity"], r["source"], float(r["nominal"]))]
        cov_ok = cov_ok and (m["n_objects"], m["n_families"], m["n_covered"]) == (int(r["n_objects"]), int(r["n_families"]), int(r["n_covered"]))
        worst_cov = max(worst_cov, abs(m["covered_share"] - float(r["covered_share"])), abs(m["h_all"] - float(r["h_all"])))
        if with_ci:
            worst_cov = max(worst_cov, abs(m["ci_lo"] - float(r["ci_lo"])), abs(m["ci_hi"] - float(r["ci_hi"])))
        n_cov += 1
    g["new_food_and_seen_food_cells"] = {"cells_compared": n_cells, "interval_ends_compared": with_ci, "max_abs_diff": worst_cell, "pass": bool(worst_cell <= TOL)}
    g["paired_lines"] = {"pairs_compared": n_pairs, "max_abs_diff": worst_pair, "words_equal": words_equal, "pass": bool(worst_pair <= TOL and words_equal)}
    g["selection"] = {"X": sel["X"], "k1_X": sel1["X"], "n_candidates_compared": sel["n_candidates_compared"], "words_equal_k1": sel_ok, "pass": sel_ok}
    g["table"] = {"rows_frozen": len(fr["rows"]), "rows_here": len(tab["rows"]), "rows_keys_and_names_equal": names_ok, "max_abs_diff_row_fields": worst_row, "max_abs_diff_t2_s2": d_t2s2,
                  "object_ids_equal": tab["object_ids"] == fr["object_ids"], "t2": tab["t2"], "s2": tab["s2"],
                  "pass": bool(names_ok and len(fr["rows"]) == len(tab["rows"]) and worst_row <= TOL and d_t2s2 <= TOL and tab["object_ids"] == fr["object_ids"])}
    g["half_widths"] = {"detail": hw_detail, "n_and_k_equal": hw_ok, "max_abs_diff_h_all_levels": worst_h, "pass": bool(hw_ok and worst_h <= TOL)}
    g["coverage_vs_k3"] = {"rows_compared": n_cov, "counts_equal": cov_ok, "max_abs_diff": worst_cov, "interval_ends_compared": with_ci, "pass": bool(cov_ok and worst_cov <= TOL)}
    g["n_objects"] = {"development": len(dev), "primary_v1": len(prim), "families_v1_map": len({o["family"] for o in dev1})}
    g["pass"] = bool(all(g[k]["pass"] for k in g if isinstance(g[k], dict) and "pass" in g[k]))
    return g


def gate_a2(objs):
    """The 46 objects of G1 and G2 (and the 13 of G3): the function at the true volume with the FROZEN table gives the numbers of results/par_kcal/heldout/h1_objects.csv."""
    ho = H.load_heldout_ids()
    ids12 = {e["id"] for gname in ("G1", "G2") for e in ho[gname]}
    ids3 = {e["id"] for e in ho["G3"]}
    sel = [dict(o) for o in objs if o["id"] in ids12 | ids3]
    H.price_objects(sel, json.loads((FROZEN / "table.json").read_text()))
    H.assert_every_mode_is_S(sel)
    file_rows = {r["id"]: r for r in csv.DictReader(open(HELD / "h1_objects.csv"))}
    fn_mode = next(iter(file_rows.values()))["fn_mode"]
    mine = {r["id"]: r for r in H.h1_rows(sel, fn_mode)}
    num_cols = ["volume_ml", "mass_g", "kcal", "kcal100_own", "d_true", "d_s", "mass_fn", "mass_s", "mass_dsh", "mass_d", "kcal100_e0", "kcal100_e1", "kcal_e0", "kcal_e1"]
    txt_cols = ["kind", "density_source", "mass_suspect"]
    worst = {"G1+G2": 0.0, "G3": 0.0}
    bad_text = 0
    for i, r in mine.items():
        f = file_rows[i]
        key = "G3" if i in ids3 else "G1+G2"
        for c in num_cols:
            a, b = r[c], (float(f[c]) if f[c] != "" else None)
            if a is None or b is None:
                if (a is None) != (b is None):
                    worst[key] = math.inf
                continue
            worst[key] = max(worst[key], abs(a - b) / max(1.0, abs(b)))
        bad_text += sum(str(r[c]) != str(f[c]) and not (c == "mass_suspect" and int(float(f[c])) == int(r[c])) for c in txt_cols)
    g = {"objects_compared": {"G1+G2": len(ids12), "G3": len(ids3)}, "objects_found": len(mine), "fn_mode": fn_mode, "columns_compared": num_cols + txt_cols,
         "max_scaled_diff": worst, "text_mismatches": bad_text, "every_mode_is_S": True}
    g["pass"] = bool(len(mine) == 59 and worst["G1+G2"] <= TOL and worst["G3"] <= TOL and bad_text == 0)
    return g


def gate_a3(allowed):
    """Exactly the 243 ids were requested; any other id is refused; none of the 102 other held-out ids was passed to the reader (ids and split labels of SPLIT_v2.json only)."""
    req = V.requested_ids()
    spl = V.split_labels()
    test_ids = {i for i, s in spl.items() if s == "test"}
    other = test_ids - set(allowed)
    refused = False
    try:
        V.read_pool_v2(["__not_on_the_allow_list__"], allowed)
    except PermissionError:
        refused = True
    g = {"requested_distinct": len(req), "allowed": len(allowed), "requested_equals_allowed": bool(req == allowed), "allowed_sha256": V.ids_sha256(allowed),
         "heldout_pool_meshes_split_test": len(test_ids), "of_which_allowed": len(test_ids & set(allowed)), "other_heldout_ids": len(other),
         "other_heldout_ids_requested": len(other & req), "unknown_id_refused": refused, "request_log_unchanged_by_the_refusal": bool(V.requested_ids() == req)}
    g["pass"] = bool(len(req) == V.EXPECTED_TOTAL and req == frozenset(allowed) and len(other) == 102 and not (other & req) and refused and g["request_log_unchanged_by_the_refusal"])
    return g


def gate_extras(U, freeze):
    objs = U["objects"]
    union_bad = sum(int(bool(o["mass_suspect"]) != bool(o["flag_cat_density"] or o["flag_atwater"])) for o in objs)
    pipe = H.verify_pipeline(freeze.record)
    fam_cats, fam_names = defaultdict(set), defaultdict(set)
    for o in objs:
        fam_cats[o["family"]].add(o["category"])
        fam_names[o["family"]].add(o["name"])
    multi = {f: sorted(c) for f, c in fam_cats.items() if len(c) > 1}
    other_flags = Counter(x for fl in U["flags"].values() for x in fl if x not in ("cat_density", "atwater", "fill"))
    cat_names = defaultdict(set)
    for o in objs:
        cat_names[o["category"]].add(o["name"])
    return {"loader_equivalence_184_records": U["loader_equivalence"], "mass_suspect_not_equal_to_union_of_cat_density_and_atwater": union_bad,
            "other_flag_names": dict(other_flags), "pipeline_fingerprint_and_data_match_freeze": pipe["all_match"], "freeze_json_sha256": freeze.sha256, "freeze_files": freeze.n_files,
            "families": len(fam_cats), "categories": len(cat_names), "families_with_more_than_one_category": multi,
            "categories_with_more_than_one_name": {c: sorted(n) for c, n in cat_names.items() if len(n) > 1},
            "pass": bool(U["loader_equivalence"]["mismatching_fields"] == 0 and pipe["all_match"] and not any(len(n) > 1 for n in cat_names.values()))}


# ================================================================== results ============================================================================
def cell_row(table, proto, e, pop, stype, label, c):
    r = {"table": table, "protocol": proto, "estimator": e, "population": pop, "subset_type": stype, "subset": label, "n": c["n"], "n_fam": c["n_fam"]}
    for s in STATS:
        r[s], r[s + "_lo"], r[s + "_hi"] = c["point"][s], c["ci"][s][0], c["ci"][s][1]
    return r


def pair_row(table, proto, e, ref, pop, stype, label, p):
    word = p["word"] if p["n_fam"] >= E.MIN_FAM else H.NOT_ASSESSED
    return {"table": table, "protocol": proto, "estimator": e, "against": ref, "population": pop, "subset_type": stype, "subset": label, "n": p["n"], "n_fam": p["n_fam"],
            "diff_median": p["diff_median"]["point"], "diff_median_lo": p["diff_median"]["ci"][0], "diff_median_hi": p["diff_median"]["ci"][1],
            "median_of_diffs": p["median_of_diffs"]["point"], "median_of_diffs_lo": p["median_of_diffs"]["ci"][0], "median_of_diffs_hi": p["median_of_diffs"]["ci"][1], "word": word}


def run_results(objs, B, out, cand, freeze, gates):
    t0 = time.time()
    views = {p: V.view_pop(objs, V.POP_FLAG[p]) for p in V.POPULATIONS}
    # ---- protocols (training population: mass-ok objects)
    tv = V.view_train(objs, "mass_ok")
    res_new, info_new = E.run_protocol(tv, "NEW", ["S"] + E.CANDIDATES)
    sc_new = {e: E.Scores(objs, v) for e, v in res_new.items()}
    fit_all = V.fit_on(objs, "mass_ok")
    nconst = {e: E.n_constants(e, fit_all) for e in ["S"] + E.CANDIDATES}
    pnew = {p: {e: E.paired(views[p], sc_new[e], sc_new["S"], "primary", B) for e in E.CANDIDATES} for p in V.POPULATIONS}
    idx_a = [i for i, o in enumerate(objs) if o["mass_ok"]]
    score = {e: float(np.nanmedian(sc_new[e].ape[idx_a])) for e in E.CANDIDATES}
    sel = E.apply_rule(pnew["mass_ok"], score, nconst)
    X2 = sel["X"]
    selection = {"X2": X2, "n_estimators_compared": sel["n_candidates_compared"], "estimators_compared": E.CANDIDATES, "population_of_the_rule": "mass_ok",
                 "rule": "0.6, unchanged: an estimator replaces S only if the interval of the paired difference (estimator minus S, difference of the medians, NEW FOOD) lies entirely "
                         "below 0 and the median of the per-object differences is negative; among several the lowest median APE, then the fewest fitted constants. Applied to the "
                         "mass-ok objects (the primary line of version 2).",
                 "candidates": sel["candidates"], "better": sel["better"], "words_new_food_mass_ok": sel["words_new_food"],
                 "words_by_population": {p: E.words_by([{"estimator": e, "word": pnew[p][e]["word"]} for e in E.CANDIDATES]) for p in V.POPULATIONS},
                 "fitted_constants": nconst, "folds_new": info_new, "planner_expectation": EXPECTATION}
    if X2 != "S":
        (out / "a_selection.json").write_text(jdump(selection))
        print(f"STOP: the selection rule returned X2 = {X2}, not S; the table builder of version 2 prices names without a row by S only. a_selection.json written; nothing else.")
        return 2
    ests_seen = ["S", "F", "D(S)", "Dsh(S)"]
    res_seen, info_seen = E.run_protocol(tv, "SEEN", ests_seen)
    sc_seen = {e: E.Scores(objs, v) for e, v in res_seen.items()}
    selection["folds_seen"] = info_seen
    dens = {("NEW", e): v for e, v in res_new.items()}
    dens.update({("SEEN", e): v for e, v in res_seen.items()})
    scores = {("NEW", e): s for e, s in sc_new.items()}
    scores.update({("SEEN", e): s for e, s in sc_seen.items()})
    # ---- cells
    kinds = sorted({o["kind"] for o in objs if o["mass_ok"]})
    subsets = [("all", "all objects", None)] + [("kind", k, {"col": "kind", "vals": [k]}) for k in kinds] + [("origin", g, {"col": "origin", "vals": [g]}) for g in V.ORIGINS]
    cell_rows, cell_idx, cache = [], {}, {}
    for (proto, e), sc in scores.items():
        table = "T1" if proto == "NEW" else "T2"
        for pop in V.POPULATIONS:
            for spec in subsets:
                if proto == "NEW" and spec[0] != "all":
                    continue
                ck = (tuple(dens[(proto, e)]), pop, spec[0], spec[1])
                if ck not in cache:
                    cache[ck] = E.make_cell(views[pop], sc, scores[(proto, "S")], spec, "primary", B, proto, e)
                c = cache[ck]
                if c is None:
                    continue
                cell_rows.append(cell_row(table, proto, e, pop, spec[0], spec[1], c))
                cell_idx[(proto, e, pop, spec[0], spec[1])] = c
    # ---- pairs
    pair_rows, pair_idx, pair4 = [], {}, {}

    def add_pair(table, proto, e, ref, pop, spec):
        view = views[pop]
        if spec[2] is None:
            p = E.paired(view, scores[(proto, e)], scores[(proto, ref)], "primary", B)
            pair4[(proto, e, ref, pop)] = p
        else:
            sub = [i for i, o in enumerate(view) if not o["mass_suspect"] and str(o[spec[2]["col"]]) in spec[2]["vals"]
                   and scores[(proto, e)].ok[i] and scores[(proto, ref)].ok[i]]
            if not sub:
                return
            so = [view[i] for i in sub]
            p = E.paired(so, E.Scores(so, [scores[(proto, e)].dens[i] for i in sub]), E.Scores(so, [scores[(proto, ref)].dens[i] for i in sub]), "primary", B)
        pair_rows.append(pair_row(table, proto, e, ref, pop, spec[0], spec[1], p))
        pair_idx[(proto, e, ref, pop, spec[0], spec[1])] = p

    for pop in V.POPULATIONS:
        for e in E.CANDIDATES:
            add_pair("T1", "NEW", e, "S", pop, subsets[0])
        for e in ("F", "D(S)", "Dsh(S)"):
            add_pair("T2", "SEEN", e, "S", pop, subsets[0])
        add_pair("T2", "SEEN", "Dsh(S)", "D(S)", pop, subsets[0])
        for spec in subsets[1:]:
            for e in ("F", "D(S)", "Dsh(S)"):
                add_pair("T2", "SEEN", e, "S", pop, spec)
    # ---- the table of version 2, residuals, half-widths
    table = V.build_table_v2(objs, flag="mass_ok")
    cand.mkdir(parents=True, exist_ok=True)
    tsha = P.write_table(table, cand / "table.json", cand / "table.sha256.txt")
    recs = V.residual_records(objs, flag="mass_ok")
    V.set_populations(recs, "v2")
    hw, cov = V.halfwidths_from_records(recs, B=B)
    rcols = ["id", "category", "name", "family", "origin", "mass_ok", "mass_suspect", "kind", "volume_ml", "mass_true_g", "kcal_true", "kcal100_e0", "kcal100_e1", "d_true", "d_s",
             "dens_seen_dsh", "dens_seen_d", "dens_new", "seen_source", "seen_row_n"] + [f"r_{q}_{t}" for q in ("mass", "kcal_e0", "kcal_e1") for t in ("seen_dsh", "seen_d", "new")]
    H.write_csv(cand / "resid_true_volume.csv", recs, rcols)
    hw["residual_file"] = {"path": "results/par_kcal/v2_candidate/resid_true_volume.csv", "sha256": sha256(cand / "resid_true_volume.csv")}
    hw["table_file"] = {"path": "results/par_kcal/v2_candidate/table.json", "sha256": tsha}
    (cand / "halfwidths.json").write_text(jdump(hw))
    ccols = ["basis", "quantity", "source", "protocol", "nominal", "n_objects", "n_families", "h_all", "n_covered", "covered_share", "ci_lo", "ci_hi"]
    H.write_csv(out / "a_coverage.csv", cov, ccols)
    new_identity = {"max_abs_diff_modes_dsh_d_vs_s_g": max(r["_new_modes_equal_diff"] for r in recs), "all_priced_by_the_shipped_rule": all(r["_new_all_shipped"] for r in recs),
                    "max_abs_diff_s_vs_shipped_mass_g": max(r["_new_s_minus_mass_ship"] for r in recs)}
    new_identity["pass"] = bool(new_identity["max_abs_diff_modes_dsh_d_vs_s_g"] == 0.0 and new_identity["all_priced_by_the_shipped_rule"] and new_identity["max_abs_diff_s_vs_shipped_mass_g"] == 0.0)
    # ---- the rows against version 1
    v1 = json.loads((FROZEN / "table.json").read_text())
    by_cat = defaultdict(list)
    for o in objs:
        by_cat[o["category"]].append(o)
    cmp_rows = []
    for cat in sorted(by_cat):
        lst = sorted(by_cat[cat], key=lambda o: str(o["id"]))
        key = P.norm_name(lst[0]["name"])
        r2, r1 = table["rows"].get(key), v1["rows"].get(key)
        d_s = r2["d_s"] if r2 else lst[0]["d_eff"]
        cmp_rows.append({"category": cat, "name": lst[0]["name"], "family": lst[0]["family"], "n_objects": len(lst), "n_mass_ok": sum(o["mass_ok"] for o in lst),
                         "n_row": r2["n"] if r2 else None, "gm_true_density": r2["d_row"] if r2 else None, "s_density": d_s,
                         "v1_density": r1["d_shrunk"] if r1 else d_s, "v1_source": "row" if r1 else "shipped rule", "v1_n": r1["n"] if r1 else None,
                         "v2_row_density": r2["d_shrunk"] if r2 else None, "v2_w": r2["w"] if r2 else None, "shipped_kind": lst[0]["kind"],
                         "new_row": int(bool(r2) and not r1), "row_lost": int(bool(r1) and not r2), "origins": "+".join(sorted({o["origin"] for o in lst}))})
    rcols2 = ["category", "name", "family", "origins", "n_objects", "n_mass_ok", "n_row", "gm_true_density", "s_density", "v1_density", "v1_source", "v1_n", "v2_row_density", "v2_w",
              "shipped_kind", "new_row", "row_lost"]
    H.write_csv(out / "a_rows_compare.csv", cmp_rows, rcols2)
    # ---- item files
    kc = {r["id"]: r for r in recs}
    ocols = ["id", "category", "name", "family", "origin", "pool_split", "kind", "mass_suspect", "flag_cat_density", "flag_atwater", "flag_fill", "mass_ok", "primary_v1", "volume_ml",
             "mass_g", "kcal", "kcal100_own", "d_true", "d_eff", "mass_ship", "kcal100_e0", "kcal100_e1", "audit_flags"]
    orows = [dict(o, pool_split=o.get("mesh_split") or "", kcal100_e0=kc[o["id"]]["kcal100_e0"], kcal100_e1=kc[o["id"]]["kcal100_e1"],
                  kcal=(o["kcal"] if math.isfinite(o["kcal"]) else None)) for o in objs]
    H.write_csv(out / "a_objects.csv", orows, ocols)
    prow = []
    for (proto, e) in sorted(scores, key=lambda k: (k[0], k[1])):
        sc = scores[(proto, e)]
        for i, o in enumerate(objs):
            ok = bool(sc.ok[i])
            prow.append({"protocol": proto, "estimator": e, "id": o["id"], "origin": o["origin"], "mass_ok": o["mass_ok"], "mass_suspect": o["mass_suspect"],
                         "pred_density": dens[(proto, e)][i] if ok else None, "pred_mass": sc.mass[i] if ok else None, "ape": sc.ape[i] if ok else None, "signed": sc.signed[i] if ok else None})
    H.write_csv(out / "a_pred.csv", prow, ["protocol", "estimator", "id", "origin", "mass_ok", "mass_suspect", "pred_density", "pred_mass", "ape", "signed"])
    H.write_csv(out / "a_cells.csv", cell_rows, CELL_COLS)
    H.write_csv(out / "a_paired.csv", pair_rows, PAIR_COLS)
    fc = V.flag_counts(objs)
    H.write_csv(out / "a_flag_counts.csv", fc, ["origin", "objects", "cat_density", "atwater", "both", "fill", "mass_suspect", "mass_ok"])
    # ---- the selection file and the expectation
    k1 = json.loads((K1 / "tables.json").read_text())
    k1c = {c["id"]: c for c in k1["cells"]}
    s_new = cell_idx[("NEW", "S", "mass_ok", "all", "all objects")]
    dsh = cell_idx[("SEEN", "Dsh(S)", "mass_ok", "all", "all objects")]
    pd = pair_idx[("SEEN", "Dsh(S)", "S", "mass_ok", "all", "all objects")]
    selection["dsh_against_S_seen_food_mass_ok"] = {"word": pd["word"], "diff_median": pd["diff_median"], "median_of_diffs": pd["median_of_diffs"]}
    selection["expectation_check"] = {"X2_is_S": X2 == "S", "new_food_median_ape_S_mass_ok": s_new["point"]["median_ape"], "new_food_in_10_to_13": bool(10.0 <= s_new["point"]["median_ape"] <= 13.0),
                                      "seen_food_median_ape_Dsh_mass_ok": dsh["point"]["median_ape"], "seen_food_in_5.5_to_8": bool(5.5 <= dsh["point"]["median_ape"] <= 8.0),
                                      "rows": table["n_categories"], "rows_about_54": bool(abs(table["n_categories"] - 54) <= 2)}
    selection["k1_reference"] = {"NEW|S|primary": {"n": k1c["NEW|S|primary|all|all objects"]["n"], "n_fam": k1c["NEW|S|primary|all|all objects"]["n_fam"],
                                                   "median_ape": k1c["NEW|S|primary|all|all objects"]["point"]["median_ape"], "ci": k1c["NEW|S|primary|all|all objects"]["ci"]["median_ape"]},
                                 "SEEN|Dsh(S)|primary": {"n": k1c["SEEN|Dsh(S)|primary|all|all objects"]["n"], "n_fam": k1c["SEEN|Dsh(S)|primary|all|all objects"]["n_fam"],
                                                         "median_ape": k1c["SEEN|Dsh(S)|primary|all|all objects"]["point"]["median_ape"],
                                                         "ci": k1c["SEEN|Dsh(S)|primary|all|all objects"]["ci"]["median_ape"]}}
    shared = [r for r in cmp_rows if r["v1_source"] == "row" and r["v2_row_density"]]
    newr = [r for r in cmp_rows if r["new_row"]]
    chg = [abs(r["v2_row_density"] / r["v1_density"] - 1) * 100 for r in shared]
    corr = [abs(r["v2_row_density"] / r["s_density"] - 1) * 100 for r in newr]
    selection["row_summary"] = {"rows_shared_with_version_1": len(shared), "shared_rows_change_vs_v1_pct_median": float(np.median(chg)), "shared_rows_change_vs_v1_pct_max": max(chg),
                                "new_rows": len(newr), "new_rows_vs_S_pct_median": float(np.median(corr)), "new_rows_vs_S_pct_max": max(corr)}
    gcat = defaultdict(list)
    for o in objs:
        if o["mass_ok"]:
            gcat[o["category"]].append(math.log(o["d_true"] / o["d_eff"]))
    t2c, s2c = E.variance_components(gcat)
    ncat = sorted(len(v) for v in gcat.values())
    selection["variance_by_category_extra"] = {"t2": t2c, "s2": s2c, "w_min": ncat[0] * t2c / (ncat[0] * t2c + s2c), "w_max": ncat[-1] * t2c / (ncat[-1] * t2c + s2c),
                                               "note": "extra, not used: the same one-way random-effects estimate with the CATEGORY as the group instead of the family"}
    selection["new_rows"] = [r["category"] for r in cmp_rows if r["new_row"]]
    selection["rows_lost"] = [r["category"] for r in cmp_rows if r["row_lost"]]
    selection["categories_without_row"] = [r["category"] for r in cmp_rows if r["n_row"] is None]
    (out / "a_selection.json").write_text(jdump(selection))
    # ---- tables_a.md
    ctx = dict(objs=objs, B=B, cell_idx=cell_idx, pair_idx=pair_idx, pair4=pair4, table=table, tsha=tsha, cmp_rows=cmp_rows, hw=hw, cov=cov, fc=fc, selection=selection, k1=k1c, kinds=kinds,
               subsets=subsets, recs=recs, nconst=nconst)
    (out / "tables_a.md").write_text(render(ctx))
    gates["after_results"] = {"new_food_identity_of_the_residual_tables": new_identity, "seconds_results": round(time.time() - t0, 1)}
    gates["all_pass"] = bool(gates["GA1"]["pass"] and gates["GA2"]["pass"] and gates["GA3"]["pass"] and gates["extras"]["pass"] and new_identity["pass"])
    (out / "gates_a.json").write_text(jdump(gates))
    return 0


# ================================================================== rendering ==========================================================================
F1 = E.fmt


def pct(x):
    return f"{100 * x:.1f}"


def render(ctx):
    cell_idx, pair_idx, table, hw, cov, fc, sel, k1 = (ctx[k] for k in ("cell_idx", "pair_idx", "table", "hw", "cov", "fc", "selection", "k1"))
    B = ctx["B"]
    objs = ctx["objs"]
    L = [f"# Stage K7a tables ({TITLE}): density and ranges of version 2 on the larger universe U2", "",
         "Generated by `results/par_kcal/scripts/k7_run_a.py`; every number below comes from the item files of this folder and of `results/par_kcal/v2_candidate/`. "
         f"These are DEVELOPMENT figures of version 2, {TITLE}: U2 holds 243 pool objects (the 184 development objects and the 59 objects of the earlier held-out scoring), all of them "
         "development data of version 2, and every figure of a protocol is cross-validated at best (never held out). APE = 100 |predicted mass / true mass - 1| (percent) at the TRUE "
         "volume and the TRUE name, so it is the density error; signed = 100 (predicted / true - 1). "
         f"Intervals: 95 % percentile bootstrap over whole families, {B} resamples, `numpy.random.default_rng({T.SEED})`, a fresh generator per cell; a paired comparison uses the "
         "SAME family draws for both arms. † = fewer than 5 families in the cell (the interval is not meaningful). Paired columns: estimator minus the reference, in percentage points of "
         "median APE; word: BETTER only when the interval of the difference of the medians lies entirely below 0 AND the median of the per-object APE differences is negative, "
         "WORSE the mirror image, DISAGREE when the two point estimates have opposite signs, otherwise NO RESOLVABLE DIFFERENCE.", "",
         "Mass populations (amendment A4 item 3): (a) mass-ok = no `cat_density` flag, the primary line of version 2 and the training population of every fit; (b) all weighed objects; "
         "(c) objects without `mass_suspect` (the definition of sections 1 to 3, scored here for comparison; they train as part of (a)). Families are those of the merge map of 0.3 "
         "applied to the categories present in U2.", "",
         f"Estimators compared with S by the selection rule under NEW FOOD: {sel['n_estimators_compared']} ({', '.join(E.CANDIDATES)}). No multiplicity correction is applied.", ""]
    # ---- A1 universe
    L += [f"## Table A1 ({TITLE}): the universe U2 by origin and the audit flags", "",
          "| origin | objects | cat_density | atwater | both | fill | mass_suspect | mass-ok |", "|---|---|---|---|---|---|---|---|"]
    for r in fc:
        L.append(f"| {r['origin']} | {r['objects']} | {r['cat_density']} | {r['atwater']} | {r['both']} | {r['fill']} | {r['mass_suspect']} | {r['mass_ok']} |")
    L.append("")
    fam_n = {p: len({o["family"] for o in objs if (o[V.POP_FLAG[p]] if V.POP_FLAG[p] else True)}) for p in V.POPULATIONS}
    L += [f"## Table A1b ({TITLE}): objects and families by mass population", "", "| population | objects | families |", "|---|---|---|"]
    for p in V.POPULATIONS:
        L.append(f"| {V.POP_TEXT[p]} | {sum(1 for o in objs if (o[V.POP_FLAG[p]] if V.POP_FLAG[p] else True))} | {fam_n[p]} |")
    L.append("")
    # ---- T1
    new_order = ["S"] + E.CANDIDATES
    letters = {"mass_ok": "", "all_weighed": "b", "no_mass_suspect": "c"}
    t1_names = {"mass_ok": "mass-ok objects, the primary line of version 2", "all_weighed": "all weighed objects", "no_mass_suspect": "objects without mass_suspect (the definition of sections 1 to 3)"}
    for pop in V.POPULATIONS:
        L += E.main_table(f"Table A2{letters[pop]} ({TITLE}): T1 NEW FOOD (leave-one-family-out) on U2, {t1_names[pop]}: every estimator against the shipped rule S", "NEW", pop, new_order, cell_idx, ctx["pair4"])
    kr = sel["k1_reference"]["NEW|S|primary"]
    L += [f"Line of S on the old universe (version 1, stage K1, 166 objects without `mass_suspect`, {kr['n_fam']} families, new food): median APE {F1(kr['median_ape'])} "
          f"[{F1(kr['ci'][0])}, {F1(kr['ci'][1])}] (`results/par_kcal/k1/tables.json`).", ""]
    # ---- selection
    L += [f"## Table A2s ({TITLE}): what the selection rule of 0.6 returned on U2", "", f"X2 = {sel['X2']}. The rule was applied to the mass-ok objects; {sel['n_estimators_compared']} estimators were compared with S "
          f"({', '.join(E.CANDIDATES)}). BETTER: {', '.join(sel['better']) if sel['better'] else 'none'}.", "", "| population | " + " | ".join(E.WORDS) + " |", "|---|---|---|---|---|"]
    for pop in V.POPULATIONS:
        wd = sel["words_by_population"][pop]
        L.append(f"| {V.POP_TEXT[pop]} | " + " | ".join(str(len(wd[w])) + (": " + ", ".join(wd[w]) if wd[w] else "") for w in E.WORDS) + " |")
    L.append("")
    # ---- T2
    seen_order = ["S", "F", "D(S)", "Dsh(S)"]
    for pop in V.POPULATIONS:
        L += E.main_table(f"Table A3{letters[pop]} ({TITLE}): T2 SEEN FOOD (leave-one-object-out) on U2, {t1_names[pop]}: F, X2 = S, D(S) and Dsh(S) against the shipped rule S", "SEEN", pop, seen_order, cell_idx, ctx["pair4"])
    p_dd = pair_idx[("SEEN", "Dsh(S)", "D(S)", "mass_ok", "all", "all objects")]
    L += [f"Extra pair, mass-ok objects: Dsh(S) minus D(S): difference of the medians {F1(p_dd['diff_median']['point'])} [{F1(p_dd['diff_median']['ci'][0])}, {F1(p_dd['diff_median']['ci'][1])}], "
          f"median of per-object differences {F1(p_dd['median_of_diffs']['point'])} [{F1(p_dd['median_of_diffs']['ci'][0])}, {F1(p_dd['median_of_diffs']['ci'][1])}], word {p_dd['word']}.", ""]
    ks = sel["k1_reference"]["SEEN|Dsh(S)|primary"]
    L += [f"Line of Dsh(S) on the old universe (version 1, stage K1, 166 objects, {ks['n_fam']} families, seen food): median APE {F1(ks['median_ape'])} [{F1(ks['ci'][0])}, {F1(ks['ci'][1])}].", ""]
    for stype, what, lab_name in (("kind", "by shipped kind", "kind"), ("origin", "by origin of the object (development, G1, G2, G3)", "origin")):
        subs = [s for s in ctx["subsets"] if s[0] == stype]
        L += [f"## Table A3{'d' if stype == 'kind' else 'e'} ({TITLE}): T2 SEEN FOOD on U2, mass-ok objects, {what}: median APE [95% CI]; Dsh(S) against S", "",
              f"| {lab_name} | n obj | n fam | S | F | D(S) | Dsh(S) | Dsh(S) minus S: difference of the medians [95% CI] | word |", "|---|---|---|---|---|---|---|---|---|"]
        for spec in subs:
            base = cell_idx.get(("SEEN", "S", "mass_ok", spec[0], spec[1]))
            if base is None:
                continue
            cells = []
            for e in seen_order:
                c = cell_idx.get(("SEEN", e, "mass_ok", spec[0], spec[1]))
                cells.append("" if c is None else E._one(c, "median_ape") + ("" if c["n"] == base["n"] else f" (n={c['n']})"))
            p = pair_idx.get(("SEEN", "Dsh(S)", "S", "mass_ok", spec[0], spec[1]))
            pt = "- | -" if p is None else (f"{F1(p['diff_median']['point'])} [{F1(p['diff_median']['ci'][0])}, {F1(p['diff_median']['ci'][1])}] | "
                                              f"{p['word'] if p['n_fam'] >= E.MIN_FAM else H.NOT_ASSESSED}")
            L.append(f"| {spec[1]} | {base['n']} | {E._nf(base)} | " + " | ".join(cells) + f" | {pt} |")
        L.append("")
    # ---- T3
    t2, s2 = table["t2"], table["s2"]
    ws = sorted(r["w"] for r in table["rows"].values())
    L += [f"## Table A4 ({TITLE}): T3 the candidate table of version 2 (Dsh(S), rows from the mass-ok objects of U2)", "",
          f"{table['n_categories']} rows from {table['n_objects']} mass-ok objects (`results/par_kcal/v2_candidate/table.json`, sha256 `{ctx['tsha']}`). Variance of ln(true / S) over the mass-ok objects, "
          f"one-way random-effects estimate with the family as the group: between families t2 = {F1(t2, 4)} (sd {F1(math.sqrt(t2), 3)}), within families s2 = {F1(s2, 4)} "
          f"(sd {F1(math.sqrt(s2), 3)}); w = n t2 / (n t2 + s2) runs from {F1(ws[0], 3)} to {F1(ws[-1], 3)} (median {F1(float(np.median(ws)), 3)}). Densities in g/mL; shrunk density = S exp(w m).", "",
          "| category | name | n | geometric-mean true density | S density | m | w | shrunk density |", "|---|---|---|---|---|---|---|---|"]
    for key, r in table["rows"].items():
        L.append(f"| {r['category']} | {r['name']} | {r['n']} | {F1(r['d_row'], 3)} | {F1(r['d_s'], 3)} | {F1(r['m'], 3)} | {F1(r['w'], 3)} | {F1(r['d_shrunk'], 3)} |")
    L.append("")
    cr = ctx["cmp_rows"]
    L += [f"## Table A4b ({TITLE}): the rows of version 2 against version 1, per category", "",
          "Density in g/mL. Version-1 density = the row of the frozen table (`row`) or the shipped rule S (`shipped rule`) for the category's name; version-2 row = the shrunk density of the "
          "table above. n = objects that build the version-2 row (mass-ok); n(all) = objects of the category in U2.", "",
          "| category | origins | n(all) | n | geometric-mean true density | S density | version-1 density | version-1 source | version-2 row | w | shipped kind | new row |", "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in cr:
        L.append(f"| {r['category']} | {r['origins']} | {r['n_objects']} | {r['n_row'] if r['n_row'] is not None else ''} | {F1(r['gm_true_density'], 3) if r['gm_true_density'] else ''} | {F1(r['s_density'], 3)} | "
                 f"{F1(r['v1_density'], 3)} | {r['v1_source']} | {F1(r['v2_row_density'], 3) if r['v2_row_density'] else ''} | {F1(r['v2_w'], 3) if r['v2_w'] is not None else ''} | {r['shipped_kind']} | "
                 f"{'yes' if r['new_row'] else ''} |")
    L.append("")
    L += [f"Rows: version 1 {len(json.loads((FROZEN / 'table.json').read_text())['rows'])}, version 2 {table['n_categories']}. Categories whose row is new in version 2 ({len(sel['new_rows'])}): "
          f"{', '.join(sel['new_rows'])}. Categories of U2 without a row ({len(sel['categories_without_row'])}): {', '.join(sel['categories_without_row']) if sel['categories_without_row'] else 'none'}. "
          f"Categories that had a row in version 1 and have none now ({len(sel['rows_lost'])}): {', '.join(sel['rows_lost']) if sel['rows_lost'] else 'none'}.", ""]
    rs, vc = sel["row_summary"], sel["variance_by_category_extra"]
    L += [f"The {rs['rows_shared_with_version_1']} rows that version 1 also had change by a median of {F1(rs['shared_rows_change_vs_v1_pct_median'])} % and at most {F1(rs['shared_rows_change_vs_v1_pct_max'])} % "
          f"(version-2 row against version-1 row). The {rs['new_rows']} new rows differ from the shipped density S by a median of {F1(rs['new_rows_vs_S_pct_median'])} % and at most "
          f"{F1(rs['new_rows_vs_S_pct_max'])} %. Extra, not used: with the category as the group of the variance estimate instead of the family, t2 = {F1(vc['t2'], 4)}, s2 = {F1(vc['s2'], 4)}, "
          f"and w would run from {F1(vc['w_min'], 3)} to {F1(vc['w_max'], 3)}.", ""]
    # ---- T4
    frh = json.loads((FROZEN / "halfwidths.json").read_text())
    L += [f"## Table A5 ({TITLE}): T4 the six half-widths (80 % nominal, log scale) of version 2 next to those of version 1", "",
          "Residual r = ln(predicted / true) at the true volume. Half-width h = the ceil((n + 1) x 0.8)-th smallest |r|; the range of a value v is [v exp(-h), v exp(h)]. Source `row`: SEEN FOOD "
          "residuals (table without the object); source `shipped rule`: NEW FOOD residuals (table without the family). Version 2: mass on the mass-ok objects, kcal on the objects without "
          "`mass_suspect`; version 1: the primary objects of the 184. Kcal truth is the object's own sheet kcal (the dataset's FNDDS code times the weight), so every kcal figure is agreement "
          "with that table. No held-out check of the ranges of version 2 exists.", "",
          "| quantity | source | n (v2) | k (v2) | h (v2) | range of a value v (v2) | n (v1) | h (v1) | range of a value v (v1) |", "|---|---|---|---|---|---|---|---|---|"]
    for key, e in hw["half_widths"].items():
        o1 = frh["half_widths"][key]
        L.append(f"| {e['quantity']} | {e['source']} | {e['n']} | {e['quantile_index_k']} | {F1(e['h'], 3)} | [{e['factor_down']:.2f} v, {e['factor_up']:.2f} v] | {o1['n']} | {F1(o1['h'], 3)} | "
                 f"[{o1['factor_down']:.2f} v, {o1['factor_up']:.2f} v] |")
    L.append("")
    k3c = {(r["quantity"], r["source"], float(r["nominal"])): r for r in csv.DictReader(open(K3 / "coverage.csv"))}
    for basis, letter, what in (("declared population", "b", "the half-width of each family from the OTHER families, applied to the same declared population (mass-ok for mass, no mass_suspect for kcal)"),
                                ("all weighed objects", "c", "the half-width of each family from the OTHER families of the declared population, applied to ALL weighed objects of the family")):
        L += [f"## Table A5{letter} ({TITLE}): cross-family coverage of the ranges, {basis}", "", what + ". Version 1 (stage K3, 166 primary objects) for comparison where the basis is the declared population.", "",
              "| quantity | source | nominal | n obj | n fam | covered | share % [95% CI] | version 1 share % |", "|---|---|---|---|---|---|---|---|"]
        for c in [c for c in cov if c["basis"] == basis]:
            k3r = k3c.get((c["quantity"], c["source"], c["nominal"]))
            v1s = pct(float(k3r["covered_share"])) if (k3r and basis == "declared population") else ""
            L.append(f"| {c['quantity']} | {c['source']} | {int(round(100 * c['nominal']))} % | {c['n_objects']} | {c['n_families']} | {c['n_covered']} | {pct(c['covered_share'])} [{pct(c['ci_lo'])}, {pct(c['ci_hi'])}] | {v1s} |")
        L.append("")
    # ---- T5
    L += [f"## Table A6 ({TITLE}): T5 the mass lines of T1 and T2 on the three populations side by side (median APE [95% CI], n objects / families)", "",
          "| line | " + " | ".join(V.POP_TEXT[p] for p in V.POPULATIONS) + " |", "|---|---|---|---|"]
    for proto, e, lab in (("NEW", "S", "T1 NEW FOOD, S (= X2)"), ("SEEN", "S", "T2 SEEN FOOD, S"), ("SEEN", "F", "T2 SEEN FOOD, F"), ("SEEN", "D(S)", "T2 SEEN FOOD, D(S)"), ("SEEN", "Dsh(S)", "T2 SEEN FOOD, Dsh(S)")):
        cs = [cell_idx.get((proto, e, p, "all", "all objects")) for p in V.POPULATIONS]
        L.append(f"| {lab} | " + " | ".join(f"{E._one(c, 'median_ape')} ({c['n']} / {E._nf(c)})" for c in cs) + " |")
    L.append("")
    return "\n".join(L)


# ================================================================== main ===============================================================================
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--boot", type=int, default=T.B_BOOT)
    ap.add_argument("--out", default=str(RES / "k7"))
    ap.add_argument("--cand", default=str(RES / "v2_candidate"))
    ap.add_argument("--gates-only", action="store_true")
    a = ap.parse_args(argv)
    out, cand, B = Path(a.out), Path(a.cand), a.boot
    out.mkdir(parents=True, exist_ok=True)
    t0 = time.time()
    freeze = H.validate_freeze()
    with V.guards_lifted(freeze):
        U = V.load_union(freeze)
        objs = U["objects"]
        gates = {"what": "stage K7a gates (version 2, after the look)", "B": B, "universe": U["counts"]}
        gates["GA1"] = gate_a1(objs, B)
        gates["GA2"] = gate_a2(objs)
        gates["GA3"] = gate_a3(U["allowed"])
        gates["GA4"] = {"status": "evaluated at the end by results/par_kcal/scripts/k7_gate_a4.py (verify of the 17 frozen files; git diff against commit 6915c694)"}
        gates["extras"] = gate_extras(U, freeze)
        gates["hashes"] = {"par_kcal_v2.py": sha256(Path(V.__file__)), "k7_run_a.py": sha256(__file__), "allowed_ids_sha256": V.ids_sha256(U["allowed"])}
        gates["seconds_gates"] = round(time.time() - t0, 1)
        gates["all_pass_before_results"] = bool(gates["GA1"]["pass"] and gates["GA2"]["pass"] and gates["GA3"]["pass"] and gates["extras"]["pass"])
        (out / "gates_a.json").write_text(jdump(gates))
        print("gates:", {k: gates[k].get("pass") for k in ("GA1", "GA2", "GA3", "extras")}, f"({gates['seconds_gates']} s)")
        if not gates["all_pass_before_results"]:
            for k in ("GA1", "GA2", "GA3", "extras"):
                if not gates[k]["pass"]:
                    print("FAILED", k, json.dumps(H.jclean(gates[k]))[:1500])
            print("STOP: a gate failed; no result number was computed or printed.")
            return 1
        if a.gates_only:
            return 0
        rc = run_results(objs, B, out, cand, freeze, gates)
    print(f"done in {time.time() - t0:.0f} s, rc {rc}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
