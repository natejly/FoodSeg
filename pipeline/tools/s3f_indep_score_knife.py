#!/usr/bin/env python3
"""Step E of the independent re-derivation of the scoring event: knife edges and alternative readings, each a FULL run of
the verdict (selection, pooled predictions, bias, chain-mask condition, paired interval, label) on the engine of
pipeline/tools/s3f_indep_score.py, with C1 formed from plane closing and the forced carve (the reading of the second run).

    python3 pipeline/tools/s3f_indep_score_knife.py [--out results/s3dfit/indep_score]

Writes knife_runs.csv (named alternatives), knife_seeds.csv, knife_methods.csv, knife_tolerance_sweep.csv,
knife_drop_category.csv, knife_drop_item.csv, knife_margins.json, knife_summary.json.  numpy and pandas only.
"""
import argparse
import json
import os
import sys
import time

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import s3f_indep_score as T  # noqa: E402

METHODS = ["linear", "lower", "higher", "midpoint", "nearest", "inverted_cdf", "averaged_inverted_cdf", "closest_observation",
           "interpolated_inverted_cdf", "hazen", "weibull", "median_unbiased", "normal_unbiased"]


def prep():
    comb, d2, d1nt, cands, info = T.load_inputs()
    gt = T.add_candidates(T.matrices(comb, "gt", "B"), cands)
    sam = T.add_candidates(T.matrices(comb, "sam", "B"), cands)
    T.recompute_c1(gt)
    T.recompute_c1(sam)
    return gt, sam, cands


def summ(r, **extra):
    ch = r.get("chain", {})
    d = {"pick": r["pick"], "pick_score_in_sample": r["pick_score_in_sample"], "proc_score": r["procedure_loco_score"],
         "c1_score": r["c1_score"], "diff": r["diff_to_c1"], "lo": r["diff_to_c1_lo"], "hi": r["diff_to_c1_hi"],
         "bias_ok": r["bias_ok"], "signed_ip": r["signed_median_pooled"][0], "signed_v3b": r["signed_median_pooled"][1],
         "chain_diff": ch.get("diff_pick_minus_c1"), "chain_ok": r["chain_ok"], "chain_v2_ok": ch.get("variant2_ok"),
         "chain_v3_ok": ch.get("variant3_ok"), "label": r["label"], "n_distinct_fold_winners": len(r["winner_counts"]),
         "fold_winners": ";".join("%s x%d" % (k, v) for k, v in sorted(r["winner_counts"].items(), key=lambda kv: -kv[1])),
         "n_items": r["options"]["n_items"], "n_clusters": r["options"]["n_clusters"]}
    d.update(extra)
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(T.ROOT, "results", "s3dfit", "indep_score"))
    ap.add_argument("--B", type=int, default=T.B_DEFAULT)
    a = ap.parse_args()
    O = a.out
    t0 = time.time()
    gt, sam, cands = prep()
    B = a.B
    base = T.verdict_run(gt, sam, cands, B=B)
    runs = [summ(base, group="reference", variant="declared readings (tolerance inclusive, constants then plan order, worse sensor, category clusters, seed 20261206, B 10000, linear percentile)")]

    def go(group, variant, **kw):
        kw.setdefault("B", B)
        runs.append(summ(T.verdict_run(gt, sam, cands, **kw), group=group, variant=variant, **{"opt_" + k: str(v) for k, v in kw.items() if k != "B"}))

    go("tolerance", "0.3 read strict (score < best + 0.3)", strict=True)
    for tb in ("changes_then_score", "changes_reverse_plan", "plan_only", "best_only"):
        go("tie-break", tb, tiebreak=tb)
    go("score", "mean of the two sensors' medians instead of the worse sensor's", mode="mean")
    go("clusters", "food (scene) clusters instead of category clusters", cluster="scene")
    for Bx in (2000, 10000, 50000):
        go("B", "B = %d (seed 20261206)" % Bx, B=Bx)
    go("interval", "basic (pivot) bootstrap interval", ikind="basic")
    go("bias", "bias limit 2 % instead of 3 %", bias_lim=2.0)
    go("chain", "chain limit 0.5 instead of 1.0", chain_lim=0.5)
    c14 = {"candidates": [c for c in cands["candidates"] if c["composition"] != "V_sil"]}      # A2 item 5: 14 candidates without V_sil
    runs.append(summ(T.verdict_run(gt, sam, c14, B=B), group="candidate list", variant="the 14 candidates without V_sil (the other branch of A2 item 5)"))
    pd.DataFrame(runs).to_csv(os.path.join(O, "knife_runs.csv"), index=False, float_format="%.12g")
    print("named runs %.0fs" % (time.time() - t0), flush=True)
    # ---- percentile methods
    rows = []
    for m in METHODS:
        rows.append(summ(T.verdict_run(gt, sam, cands, B=B, method=m), method=m))
    pd.DataFrame(rows).to_csv(os.path.join(O, "knife_methods.csv"), index=False, float_format="%.12g")
    # ---- seeds: the declared one against 100 further seeds (B = 10000), and the same at B = 2000
    rows = []
    for k in range(101):
        seed = T.SEED + k
        for Bx in (10000, 2000):
            r = T.verdict_run(gt, sam, cands, B=Bx, seed=seed)
            rows.append(summ(r, seed=seed, B=Bx, declared=(k == 0)))
    sd = pd.DataFrame(rows)
    sd.to_csv(os.path.join(O, "knife_seeds.csv"), index=False, float_format="%.12g")
    print("seeds %.0fs" % (time.time() - t0), flush=True)
    # ---- B = 50000 over 10 seeds
    rows = []
    for k in range(10):
        r = T.verdict_run(gt, sam, cands, B=50000, seed=T.SEED + k)
        rows.append(summ(r, seed=T.SEED + k, B=50000))
    pd.DataFrame(rows).to_csv(os.path.join(O, "knife_seeds_B50000.csv"), index=False, float_format="%.12g")
    # ---- tolerance sweep
    rows = []
    for tol in list(np.round(np.arange(0.0, 3.0001, 0.05), 2)) + [4.0, 5.0, 10.0, 100.0]:
        rows.append(summ(T.verdict_run(gt, sam, cands, B=B, tol=float(tol)), tol=float(tol)))
    pd.DataFrame(rows).to_csv(os.path.join(O, "knife_tolerance_sweep.csv"), index=False, float_format="%.12g")
    # ---- leave-one-category-out of the whole procedure
    rows = []
    for c in sorted(set(gt["cat"].tolist())):
        rows.append(summ(T.verdict_run(gt, sam, cands, B=B, drop=c), dropped_category=c, n_dropped_items=int((gt["cat"] == c).sum())))
    pd.DataFrame(rows).to_csv(os.path.join(O, "knife_drop_category.csv"), index=False, float_format="%.12g")
    # ---- leave-one-item-out of the whole procedure
    rows = []
    for i, sc in enumerate(gt["scenes"]):
        mask = np.ones(gt["n"], bool)
        mask[i] = False
        rows.append(summ(T.verdict_run(gt, sam, cands, B=B, restrict=mask), dropped_scene=sc, dropped_category=gt["cat"][i]))
    pd.DataFrame(rows).to_csv(os.path.join(O, "knife_drop_item.csv"), index=False, float_format="%.12g")
    print("drops %.0fs" % (time.time() - t0), flush=True)
    # ---- margins of the declared run
    meta = cands["candidates"]
    names = [c["name"] for c in meta]
    fin = base["loco"]["final"]
    sc = np.array(fin["scores"])
    order = np.argsort(sc)
    margins = {"final_scores_sorted": [(names[i], float(sc[i]), float(sc[i] - sc[order[0]])) for i in order],
               "tolerance_boundary": fin["threshold"], "within": fin["within"],
               "nearest_score_to_boundary": {"candidate": fin["margin_candidate"], "gap": fin["margin_to_threshold"]},
               "min_fold_margin_to_boundary": min(f["margin_to_threshold"] for f in base["loco"]["folds"]),
               "folds_where_winner_is_not_the_best_in_sample": [f["held_out"] + ": best " + f["best_name"] + ", winner " + f["winner"] for f in base["loco"]["folds"] if f["winner"] != f["best_name"]],
               "fold_within_set_sizes": {f["held_out"]: f["n_within"] for f in base["loco"]["folds"]},
               "bias": {"signed_ip": base["signed_median_pooled"][0], "signed_v3b": base["signed_median_pooled"][1], "limit": 3.0,
                        "margin_v3b": 3.0 - abs(base["signed_median_pooled"][1])},
               "interval": {"lo": base["diff_to_c1_lo"], "hi": base["diff_to_c1_hi"], "distance_hi_to_0": base["diff_to_c1_hi"], "distance_lo_to_0": -base["diff_to_c1_lo"]},
               "chain": base["chain"]}
    # the tolerance range over which the fold winners (hence the pooled predictions) and the final pick stay as declared
    V = np.stack([gt["vols"][n] for n in names])

    def winners(tol):
        res = T.loco(V, gt["cat"], names, meta, tol, False, "declared", "worse", gt["truth"])
        return tuple(f["winner"] for f in res["folds"]), res["final"]["pick"]
    w0 = winners(T.TOL)
    reg = {}
    for nm, idx in (("fold_winners_and_pick", None), ("final_pick", 1)):
        lo = hi = T.TOL
        while lo > 0.0 and (winners(round(lo - 0.0005, 6)) == w0 if idx is None else winners(round(lo - 0.0005, 6))[1] == w0[1]):
            lo = round(lo - 0.0005, 6)
        while hi < 5.0 and (winners(round(hi + 0.0005, 6)) == w0 if idx is None else winners(round(hi + 0.0005, 6))[1] == w0[1]):
            hi = round(hi + 0.0005, 6)
        reg[nm] = [lo, hi]
    margins["tolerance_stable_region"] = reg
    gv = pd.read_csv(os.path.join(O, "own_guard_views.csv"))
    gm = {}
    for fit in ("R7", "R8"):
        r_ = gv["ratio_" + fit].to_numpy(float)
        gm[fit] = {"n_views": int(len(r_)), "n_above_3": int((r_ > 3.0).sum()), "n_at_least_3": int((r_ >= 3.0).sum()),
                   "smallest_distance_of_a_ratio_to_3": float(np.abs(r_ - 3.0).min()), "n_within_1_percent_of_3": int((np.abs(r_ / 3.0 - 1.0) < 0.01).sum()),
                   "n_above_2.5": int((r_ > 2.5).sum()), "n_above_4": int((r_ > 4.0).sum())}
    margins["guard_threshold"] = gm
    json.dump(margins, open(os.path.join(O, "knife_margins.json"), "w"), indent=1, default=float)
    # ---- summary
    rr = pd.DataFrame(runs)
    kw = dict(keep_default_na=False, na_values=[""])           # the label "NULL" must not be read as a missing value
    dc = pd.read_csv(os.path.join(O, "knife_drop_category.csv"), **kw)
    di = pd.read_csv(os.path.join(O, "knife_drop_item.csv"), **kw)
    ts = pd.read_csv(os.path.join(O, "knife_tolerance_sweep.csv"), **kw)
    me = pd.read_csv(os.path.join(O, "knife_methods.csv"), **kw)
    s50 = pd.read_csv(os.path.join(O, "knife_seeds_B50000.csv"), **kw)
    ref_pick = base["pick"]
    out = {
        "reference": {"pick": ref_pick, "label": base["label"], "diff": base["diff_to_c1"], "lo": base["diff_to_c1_lo"], "hi": base["diff_to_c1_hi"]},
        "named_runs_labels": {r["group"] + ": " + r["variant"][:60]: [r["label"], r["pick"], round(r["diff"], 3), round(r["lo"], 3), round(r["hi"], 3)] for r in runs},
        "methods_labels": dict(zip(me["method"], zip(me["label"], me["lo"].round(3), me["hi"].round(3)))),
        "seeds_B10000": {"n": int((sd["B"] == 10000).sum()), "labels": sd[sd["B"] == 10000]["label"].value_counts().to_dict(),
                         "lo_range": [float(sd[sd["B"] == 10000]["lo"].min()), float(sd[sd["B"] == 10000]["lo"].max())],
                         "hi_range": [float(sd[sd["B"] == 10000]["hi"].min()), float(sd[sd["B"] == 10000]["hi"].max())],
                         "picks": sd[sd["B"] == 10000]["pick"].value_counts().to_dict()},
        "seeds_B2000": {"n": int((sd["B"] == 2000).sum()), "labels": sd[sd["B"] == 2000]["label"].value_counts().to_dict(),
                        "lo_range": [float(sd[sd["B"] == 2000]["lo"].min()), float(sd[sd["B"] == 2000]["lo"].max())],
                        "hi_range": [float(sd[sd["B"] == 2000]["hi"].min()), float(sd[sd["B"] == 2000]["hi"].max())]},
        "seeds_B50000": {"n": int(len(s50)), "labels": s50["label"].value_counts().to_dict(),
                         "lo_range": [float(s50["lo"].min()), float(s50["lo"].max())], "hi_range": [float(s50["hi"].min()), float(s50["hi"].max())]},
        "tolerance_sweep": {"picks": ts.groupby("pick")["tol"].agg(["min", "max", "count"]).round(2).to_dict("index"),
                            "labels": ts["label"].value_counts().to_dict()},
        "drop_category": {"labels": dc["label"].value_counts().to_dict(), "picks": dc["pick"].value_counts().to_dict(),
                          "pick_changed_by": dc[dc["pick"] != ref_pick][["dropped_category", "pick"]].values.tolist(),
                          "label_changed_by": dc[dc["label"] != base["label"]][["dropped_category", "label", "lo", "hi"]].values.tolist(),
                          "hi_range": [float(dc["hi"].min()), float(dc["hi"].max())], "lo_range": [float(dc["lo"].min()), float(dc["lo"].max())],
                          "bias_failed_by": dc[~dc["bias_ok"]]["dropped_category"].tolist(),
                          "chain_failed_by": dc[~dc["chain_ok"]]["dropped_category"].tolist()},
        "drop_item": {"labels": di["label"].value_counts().to_dict(), "picks": di["pick"].value_counts().to_dict(),
                      "pick_changed_by": di[di["pick"] != ref_pick][["dropped_scene", "dropped_category", "pick"]].values.tolist(),
                      "label_changed_by": di[di["label"] != base["label"]][["dropped_scene", "dropped_category", "label"]].values.tolist(),
                      "hi_range": [float(di["hi"].min()), float(di["hi"].max())], "lo_range": [float(di["lo"].min()), float(di["lo"].max())],
                      "bias_failed_by": di[~di["bias_ok"]][["dropped_scene", "dropped_category"]].values.tolist(),
                      "chain_failed_by": di[~di["chain_ok"]][["dropped_scene", "dropped_category"]].values.tolist()},
        "seconds": round(time.time() - t0, 1)}
    json.dump(out, open(os.path.join(O, "knife_summary.json"), "w"), indent=1, default=float)
    print(json.dumps(out, indent=1, default=float)[:6000])


if __name__ == "__main__":
    main()
