#!/usr/bin/env python3
"""Step D of the independent re-derivation of the scoring event: my own numbers (own_* = first run, own2_* = second,
labelled run) against the committed outputs of the event, pair by pair.

    python3 pipeline/tools/s3f_indep_score_compare.py [--out results/s3dfit/indep_score]

A pair is one number (or one string) of a committed file and the same quantity of mine.  Classes: 0 = equal to 1e-9
(|a - b| <= 1e-9 * max(1, |b|)), 1 = equal only at the looser 1e-6, 2 = different.  Written: compare_counts.csv (per
unit and run), compare_differences.csv (every pair of class 1 or 2), compare_summary.json.
numpy and pandas only; reads the committed outputs of results/s3dfit/stage2 (opened only after my own numbers were
committed).
"""
import argparse
import json
import math
import os

import numpy as np
import pandas as pd

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
S2 = os.path.join(ROOT, "results", "s3dfit", "stage2")
RA = os.path.join(S2, "readouts_a42")
R1 = os.path.join(S2, "run1_readout")
T1, T2 = 1e-9, 1e-6

TABLE_MAP = {"median_ip": "med_ip", "lo_ip": "med_ip_lo", "hi_ip": "med_ip_hi", "signed_ip": "signed_ip", "p90_ip": "p90_ip",
             "median_v3b": "med_v3b", "lo_v3b": "med_v3b_lo", "hi_v3b": "med_v3b_hi", "signed_v3b": "signed_v3b",
             "p90_v3b": "p90_v3b", "score": "score", "score_lo": "score_lo", "score_hi": "score_hi",
             "d_plane": "d_C2", "d_plane_lo": "d_C2_lo", "d_plane_hi": "d_C2_hi",
             "d_c1": "d_C1", "d_c1_lo": "d_C1_lo", "d_c1_hi": "d_C1_hi"}
PROC_NUM = ["n_scenes", "score", "score_lo", "score_hi", "ref_score", "diff_c1", "diff_c1_lo", "diff_c1_hi", "signed_ip",
            "signed_v3b", "folds"]


def classify(a, b):
    """0, 1 or 2 for arrays a (committed) and b (mine)."""
    a = np.asarray(a, float)
    b = np.asarray(b, float)
    out = np.full(a.shape, 2, dtype=int)
    both_nan = np.isnan(a) & np.isnan(b)
    d = np.abs(a - b)
    sc = np.maximum(1.0, np.abs(b))
    ok = ~np.isnan(d)
    out[ok & (d <= T2 * sc)] = 1
    out[ok & (d <= T1 * sc)] = 0
    out[both_nan] = 0
    inf_eq = np.isinf(a) & np.isinf(b) & (np.sign(a) == np.sign(b))
    out[inf_eq] = 0
    return out, d


class Acc:
    def __init__(self):
        self.counts = []
        self.diffs = []

    def add(self, unit, run, n_com, n_matched, n_only_own, num_cols, com, own, keys, str_cols=(), note=""):
        """com / own: merged frames with columns <c>_com / <c>_own for c in num_cols and str_cols; keys = list of key columns."""
        n_pairs = n_eq = n_loose = n_diff = 0
        max_abs = max_rel = 0.0
        for c in num_cols:
            cl, d = classify(com[c + "_com"].to_numpy(float), com[c + "_own"].to_numpy(float))
            n_pairs += len(cl)
            n_eq += int((cl == 0).sum())
            n_loose += int((cl == 1).sum())
            n_diff += int((cl == 2).sum())
            if len(d):
                dd = d[~np.isnan(d)]
                if len(dd):
                    max_abs = max(max_abs, float(dd.max()))
                    rel = dd / np.maximum(1.0, np.abs(com[c + "_own"].to_numpy(float)[~np.isnan(d)]))
                    max_rel = max(max_rel, float(rel.max()))
            for i in np.flatnonzero(cl > 0):
                self.diffs.append({"unit": unit, "run": run, "key": "|".join(str(com.iloc[i][k]) for k in keys), "column": c,
                                   "committed": float(com[c + "_com"].iloc[i]), "own": float(com[c + "_own"].iloc[i]),
                                   "abs_diff": float(d[i]), "class": int(cl[i])})
        for c in str_cols:
            eq = (com[c + "_com"].astype(str) == com[c + "_own"].astype(str)).to_numpy()
            n_pairs += len(eq)
            n_eq += int(eq.sum())
            n_diff += int((~eq).sum())
            for i in np.flatnonzero(~eq):
                self.diffs.append({"unit": unit, "run": run, "key": "|".join(str(com.iloc[i][k]) for k in keys), "column": c,
                                   "committed": str(com[c + "_com"].iloc[i]), "own": str(com[c + "_own"].iloc[i]),
                                   "abs_diff": float("nan"), "class": 2})
        self.counts.append({"unit": unit, "run": run, "n_rows_committed": n_com, "n_rows_matched": n_matched,
                            "n_rows_committed_without_counterpart": n_com - n_matched, "n_rows_own_not_in_committed": n_only_own,
                            "n_pairs": n_pairs, "n_equal_1e9": n_eq, "n_equal_only_1e6": n_loose, "n_different": n_diff,
                            "max_abs_diff": max_abs, "max_rel_diff": max_rel, "note": note})

    def add_scalar_pairs(self, unit, run, pairs, note=""):
        """pairs: list of (name, committed, own)."""
        n_eq = n_loose = n_diff = 0
        max_abs = 0.0
        for name, a, b in pairs:
            if isinstance(a, (bool, str)) or isinstance(b, (bool, str)) or a is None or b is None:
                eq = (a == b)
                n_eq += int(eq)
                n_diff += int(not eq)
                if not eq:
                    self.diffs.append({"unit": unit, "run": run, "key": name, "column": "value", "committed": str(a), "own": str(b),
                                       "abs_diff": float("nan"), "class": 2})
                continue
            cl, d = classify(np.array([a]), np.array([b]))
            n_eq += int(cl[0] == 0)
            n_loose += int(cl[0] == 1)
            n_diff += int(cl[0] == 2)
            if not math.isnan(float(d[0])):
                max_abs = max(max_abs, float(d[0]))
            if cl[0] > 0:
                self.diffs.append({"unit": unit, "run": run, "key": name, "column": "value", "committed": float(a), "own": float(b),
                                   "abs_diff": float(d[0]), "class": int(cl[0])})
        self.counts.append({"unit": unit, "run": run, "n_rows_committed": len(pairs), "n_rows_matched": len(pairs),
                            "n_rows_committed_without_counterpart": 0, "n_rows_own_not_in_committed": 0, "n_pairs": len(pairs),
                            "n_equal_1e9": n_eq, "n_equal_only_1e6": n_loose, "n_different": n_diff, "max_abs_diff": max_abs,
                            "max_rel_diff": float("nan"), "note": note})


def merge(com, own, keys, num_map, str_cols=()):
    """num_map: committed column -> own column.  Returns merged frame, n_committed, n_matched, n_only_own."""
    c = com[keys + list(num_map.keys()) + list(str_cols)].copy()
    o = own[[k for k in keys] + [v for v in num_map.values()] + list(str_cols)].copy()
    c = c.rename(columns={k: k + "_com" for k in list(num_map.keys()) + list(str_cols)})
    o = o.rename(columns={**{v: k + "_own" for k, v in num_map.items()}, **{s: s + "_own" for s in str_cols}})
    m = c.merge(o, on=keys, how="inner")
    return m, len(c), len(m), len(o) - len(m)


def rd(p):
    return pd.read_csv(p, low_memory=False)


# --------------------------------------------------------------------------------------------- units
def unit_verdict(acc, run, com, own, tab_sam, note="", unit="fit_verdict.json"):
    """fit_verdict.json against <prefix>_verdict.json (+ the sam table row of the pick for the chain intervals)."""
    v, pp = com["verdict"], com["procedure_primary"]
    pick = own["pick"]
    ch = tab_sam[tab_sam["arm"] == pick].iloc[0]
    pairs = [
        ("label", v["label"], own["label"]), ("improves", v["improves"], own["excludes_zero_improving"]),
        ("wrong_side", v["wrong_side"], own["excludes_zero_worse"]), ("bias_ok", v["bias_ok"], own["bias_ok"]),
        ("chain_ok", v["chain_ok"], own["chain_ok"]), ("chain_diff", v["chain_diff"], own["chain"]["diff_pick_minus_c1"]),
        ("diff", v["diff"], own["diff_to_c1"]), ("diff_lo", v["diff_lo"], own["diff_to_c1_lo"]), ("diff_hi", v["diff_hi"], own["diff_to_c1_hi"]),
        ("score", v["score"], own["procedure_loco_score"]), ("c1_score", v["c1_score"], own["c1_score"]),
        ("signed_ip", v["signed"]["ip"], own["signed_median_pooled"][0]), ("signed_v3b", v["signed"]["v3b"], own["signed_median_pooled"][1]),
        ("chosen_on_gt", v["chosen_on_gt"], pick), ("chain.config", v["chain"]["config"], pick),
        ("chain.score", v["chain"]["score"], own["chain"]["pick_score_sam"]), ("chain.ref_score", v["chain"]["ref_score"], own["chain"]["c1_score_sam"]),
        ("chain.diff", v["chain"]["diff"], own["chain"]["diff_pick_minus_c1"]),
        ("chain.score_lo", v["chain"]["score_lo"], float(ch["score_lo"])), ("chain.score_hi", v["chain"]["score_hi"], float(ch["score_hi"])),
        ("chain.signed_ip", v["chain"]["signed"]["ip"], float(ch["signed_ip"])), ("chain.signed_v3b", v["chain"]["signed"]["v3b"], float(ch["signed_v3b"])),
        ("chain.diff_lo", v["chain"]["diff_lo"], float(ch["d_C1_lo"])), ("chain.diff_hi", v["chain"]["diff_hi"], float(ch["d_C1_hi"])),
        ("proc.median_ip", pp["median"]["ip"], own["procedure_median_ape"][0]), ("proc.median_v3b", pp["median"]["v3b"], own["procedure_median_ape"][1]),
        ("proc.score_lo", pp["score_lo"], own["procedure_score_interval"][0]), ("proc.score_hi", pp["score_hi"], own["procedure_score_interval"][1]),
        ("proc.ref_score", pp["ref_score"], own["c1_score"]), ("proc.insample_choice", pp["insample_choice"], pick),
        ("proc.insample_score", pp["insample_score"], own["pick_score_in_sample"]), ("proc.n_ip", float(pp["n"]["ip"]), float(own["options"]["n_items"])),
    ]
    if "procedure_p90_ape" in own:
        pairs += [("proc.p90_ip", pp["p90"]["ip"], own["procedure_p90_ape"][0]), ("proc.p90_v3b", pp["p90"]["v3b"], own["procedure_p90_ape"][1])]
    mine = {f["held_out"]: f["winner"] for f in own["loco"]["folds"]}
    for cat, name in pp["chosen_per_fold"].items():
        pairs.append(("fold." + cat, name, mine.get(cat)))
    acc.add_scalar_pairs(unit, run, pairs, note)


def unit_tables(acc, run, com_dir, own_dir, own_prefix, contexts, name_fmt_com, name_fmt_own, unit):
    for masks, rung, sname, pop in contexts:
        com = rd(os.path.join(com_dir, name_fmt_com.format(m=masks, r=rung, s=sname, p=pop)))
        com = com[com["table"] == "plain"]
        if callable(name_fmt_own):
            own = rd(os.path.join(own_dir, name_fmt_own(masks, rung, sname, pop)))
        else:
            own = rd(os.path.join(own_dir, name_fmt_own.format(m=masks, r=rung, s=sname, p=pop)))
        com = com.rename(columns={"config": "arm"})
        mg, nc, nm, no = merge(com, own, ["arm"], TABLE_MAP)
        acc.add("%s %s/%s/%s/%s" % (unit, masks, rung, sname, pop), run, nc, nm, no, list(TABLE_MAP.keys()), mg, mg, ["arm"])


def unit_procedures(acc, run, com_path, own_path, keys, unit):
    com, own = rd(com_path), rd(own_path)
    mg, nc, nm, no = merge(com, own, keys, {c: c for c in PROC_NUM}, ["insample_choice"])
    acc.add(unit, run, nc, nm, no, PROC_NUM, mg, mg, keys, ["insample_choice"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "s3dfit", "indep_score"))
    a = ap.parse_args()
    O = a.out
    acc = Acc()
    ctx12 = [(m, r, s, p) for (m, r) in (("gt", "B"), ("gt", "NP"), ("sam", "B")) for s in ("all46", "without6") for p in ("all", "ge20")]
    ctx6 = [(m, r, "all46", p) for (m, r) in (("gt", "B"), ("gt", "NP"), ("sam", "B")) for p in ("all", "ge20")]
    # ---- (a) verdict, procedures, tables: second run (own2) and first run (own)
    cv = json.load(open(os.path.join(S2, "fit_verdict.json")))
    for run, pre in (("own2", "own2"), ("own", "own")):
        ov = json.load(open(os.path.join(O, "%s_verdict.json" % pre)))
        tab_sam = rd(os.path.join(O, "%s_table_sam_B_all46_all.csv" % pre if pre == "own2" else "own_table_sam_B_all46.csv"))
        unit_verdict(acc, run, cv, ov, tab_sam)
    unit_procedures(acc, "own2", os.path.join(S2, "fit_procedures.csv"), os.path.join(O, "own2_procedures.csv"), ["masks", "rung", "set", "pop"], "fit_procedures.csv")
    unit_tables(acc, "own2", S2, O, "own2", ctx12, "fit_table_{m}_{r}_{s}_{p}.csv", "own2_table_{m}_{r}_{s}_{p}.csv", "fit_table")
    # first run: tables of the sets all46 (all, ge20) only
    unit_tables(acc, "own", S2, O, "own", ctx6, "fit_table_{m}_{r}_{s}_{p}.csv",
                lambda m, r, s, p: "own_table_%s_%s_%s.csv" % (m, r, "all46" if p == "all" else "ge20"), "fit_table")
    # ---- run 1 whole (first run, double-wall input)
    cv1 = json.load(open(os.path.join(R1, "fit_verdict.json")))
    ov1 = json.load(open(os.path.join(O, "own2_run1_verdict.json")))
    unit_verdict(acc, "own2", cv1, ov1, rd(os.path.join(O, "own2_run1_table_sam_B_all46_all.csv")), note="run 1 whole (read-out)",
                 unit="run1_readout/fit_verdict.json")
    unit_procedures(acc, "own2", os.path.join(R1, "fit_procedures.csv"), os.path.join(O, "own2_run1_procedures.csv"), ["masks", "rung", "set", "pop"], "run1_readout/fit_procedures.csv")
    unit_tables(acc, "own2", R1, O, "own2_run1", ctx12, "fit_table_{m}_{r}_{s}_{p}.csv", "own2_run1_table_{m}_{r}_{s}_{p}.csv", "run1_readout/fit_table")
    # ---- (b) the guard
    g = rd(os.path.join(RA, "guarded_rows.csv"))
    parts = g["arm"].str.replace("|guarded", "", regex=False).str.split("|", expand=True)
    g["fit"], g["comp"], g["agg"] = parts[0], parts[1], parts[2]
    og = rd(os.path.join(O, "own2_guard_rows.csv"))
    mg, nc, nm, no = merge(g.rename(columns={"volume_ml": "volume_ml", "n_guarded": "n_guarded"}), og.rename(columns={"guarded": "volume_ml", "n_replaced": "n_guarded"}),
                           ["scene", "sensor", "masks", "rung", "fit", "comp", "agg"], {"volume_ml": "volume_ml", "n_guarded": "n_guarded"})
    acc.add("guarded_rows.csv (MED, SIL, BESTSIL; BESTRES not re-derived)", "own2", nc, nm, no, ["volume_ml", "n_guarded"], mg, mg, ["scene", "sensor", "masks", "rung", "fit", "comp", "agg"])
    gt_ = rd(os.path.join(RA, "guard_tables.csv"))
    for masks, rung, sname, pop in ctx12:
        c = gt_[(gt_["masks"] == masks) & (gt_["rung"] == rung) & (gt_["set"] == sname) & (gt_["pop"] == pop)].rename(columns={"config": "arm"})
        o = rd(os.path.join(O, "own2_table_%s_%s_%s_%s.csv" % (masks, rung, sname, pop)))
        mg, nc, nm, no = merge(c, o, ["arm"], TABLE_MAP)
        acc.add("guard_tables.csv %s/%s/%s/%s" % (masks, rung, sname, pop), "own2", nc, nm, no, list(TABLE_MAP.keys()), mg, mg, ["arm"])
    # ---- (b') the guarded BESTRES arms: third labelled run (own3), P1 with E0i's residual
    gb = g[g["agg"] == "BESTRES"]
    og3 = rd(os.path.join(O, "own3_guard_rows.csv"))
    og3 = og3[og3["agg"] == "BESTRES"]
    mg, nc, nm, no = merge(gb, og3.rename(columns={"guarded": "volume_ml", "n_replaced": "n_guarded"}),
                           ["scene", "sensor", "masks", "rung", "fit", "comp", "agg"], {"volume_ml": "volume_ml", "n_guarded": "n_guarded"})
    acc.add("guarded_rows.csv BESTRES rows", "own3", nc, nm, no, ["volume_ml", "n_guarded"], mg, mg, ["scene", "sensor", "masks", "rung", "fit", "comp", "agg"])
    t3 = rd(os.path.join(O, "own3_guard_bestres_tables.csv"))
    for masks, rung, sname, pop in ctx12:
        c = gt_[(gt_["masks"] == masks) & (gt_["rung"] == rung) & (gt_["set"] == sname) & (gt_["pop"] == pop)].rename(columns={"config": "arm"})
        c = c[c["arm"].str.contains("BESTRES") & c["arm"].str.contains("guarded")]
        o = t3[(t3["masks"] == masks) & (t3["rung"] == rung) & (t3["set"] == sname) & (t3["pop"] == pop)]
        mg, nc, nm, no = merge(c, o, ["arm"], TABLE_MAP)
        acc.add("guard_tables.csv BESTRES configs %s/%s/%s/%s" % (masks, rung, sname, pop), "own3", nc, nm, no, list(TABLE_MAP.keys()), mg, mg, ["arm"])
    # ---- the pruning decision of A2 item 4 (an input of the verdict), re-derived by `s3f_indep_score.py pruning-check`
    pj = json.load(open(os.path.join(S2, "pruning.json")))
    oj_ = json.load(open(os.path.join(O, "own_pruning_check.json")))
    P_ = [("plane_score", pj["compositions"]["V_close"]["plane_score"], oj_["plane_score"])]
    for comp, d_ in pj["compositions"].items():
        P_ += [(comp + ".true_oracle_score", d_["true_oracle_score"], oj_[comp]["true_oracle_score"]), (comp + ".pruned", d_["pruned"], oj_[comp]["pruned_by_the_rule"])]
    P_.append(("v_sil_is_candidate", pj["v_sil_is_candidate"], not oj_["V_sil"]["pruned_by_the_rule"]))
    acc.add_scalar_pairs("pruning.json", "own2", P_)
    # ---- (c) group tables and procedures
    gtp = rd(os.path.join(RA, "group_tables_plain.csv")).rename(columns={"config": "arm"})
    ogt = rd(os.path.join(O, "own2_group_tables.csv"))
    gkeys = ["group", "masks", "rung", "set", "pop"]
    for gk, sub in gtp.groupby(gkeys):
        o = ogt[(ogt["group"] == gk[0]) & (ogt["masks"] == gk[1]) & (ogt["rung"] == gk[2]) & (ogt["set"] == gk[3]) & (ogt["pop"] == gk[4])]
        mg, nc, nm, no = merge(sub, o, ["arm"], TABLE_MAP)
        acc.add("group_tables_plain.csv " + "/".join(gk), "own2", nc, nm, no, list(TABLE_MAP.keys()), mg, mg, ["arm"])
    unit_procedures(acc, "own2", os.path.join(RA, "group_procedures.csv"), os.path.join(O, "own2_group_procedures.csv"), gkeys, "group_procedures.csv")
    # ---- (d) E0i on the two shape inputs
    e = rd(os.path.join(RA, "e0i_two_inputs.csv"))
    oe = rd(os.path.join(O, "own2_e0i_two_inputs.csv"))
    emap = {}
    for run in ("run2", "run1"):
        for k_c, k_o in (("median_ip", "med_ip"), ("median_ip_lo", "med_ip_lo"), ("median_ip_hi", "med_ip_hi"), ("signed_ip", "signed_ip"), ("p90_ip", "p90_ip"),
                         ("median_v3b", "med_v3b"), ("median_v3b_lo", "med_v3b_lo"), ("median_v3b_hi", "med_v3b_hi"), ("signed_v3b", "signed_v3b"),
                         ("p90_v3b", "p90_v3b"), ("score", "score"), ("score_lo", "score_lo"), ("score_hi", "score_hi")):
            emap["%s_%s" % (run, k_c)] = "%s_%s" % (run, k_o)
    emap.update({"d_run2_minus_run1": "d_run2_minus_run1", "d_run2_minus_run1_lo": "d_lo", "d_run2_minus_run1_hi": "d_hi", "n_rows": "n_rows"})
    mg, nc, nm, no = merge(e, oe, ["masks", "rung", "set", "pop", "arm"], emap)
    acc.add("e0i_two_inputs.csv", "own2", nc, nm, no, list(emap.keys()), mg, mg, ["masks", "rung", "set", "pop", "arm"])
    pc = rd(os.path.join(RA, "e0i_per_cell.csv"))
    opc = rd(os.path.join(O, "own2_e0i_per_cell.csv"))
    pmap = {c: c for c in ("volume_ml_run2", "ape_run2", "signed_run2", "volume_ml_run1", "ape_run1", "signed_run1", "ape_run2_minus_run1")}
    mg, nc, nm, no = merge(pc, opc, ["celltag", "scene"], pmap)
    acc.add("e0i_per_cell.csv (volumes and errors; the extent and placed-solid columns are not re-derived)", "own2", nc, nm, no, list(pmap.keys()), mg, mg, ["celltag", "scene"])
    # ---- (e) the judgement lines
    cj = json.load(open(os.path.join(RA, "readouts_a42.json")))["expectations"]
    for run, pre in (("own2", "own2"), ("own", "own")):
        oj = json.load(open(os.path.join(O, "%s_judgement.json" % pre)))
        tab = rd(os.path.join(O, "own2_table_gt_B_all46_all.csv" if pre == "own2" else "own_table_gt_B_all46.csv")).set_index("arm")
        P = []
        held = lambda s: s == "HELD"
        P.append(("E1.verdict_holds", held(cj["E1_verdict_null_or_worse"]["verdict"]), oj["1_verdict_null_or_worse"]["holds"]))
        P.append(("E1.label", cj["E1_verdict_null_or_worse"]["label"], oj["1_verdict_null_or_worse"]["label"]))
        P.append(("E2.holds", held(cj["E2_pure_v_mesh_above_15"]["verdict"]), oj["2_pure_vmesh_score_above_15"]["holds"]))
        for k, v in cj["E2_pure_v_mesh_above_15"]["scores"].items():
            P.append(("E2.score." + k, v, oj["2_pure_vmesh_score_above_15"]["scores"][k]))
        P.append(("E3.holds", held(cj["E3_pure_v_close_within_1_5_of_the_blend"]["verdict"]), oj["3_vclose_within_1p5_of_C1"]["holds"]))
        for k, v in cj["E3_pure_v_close_within_1_5_of_the_blend"]["differences_to_c1"].items():
            P.append(("E3.diff." + k, v, oj["3_vclose_within_1p5_of_C1"]["diffs"][k]))
        P.append(("E4.holds", held(cj["E4_blended_within_1_of_plane_closing"]["verdict"]), oj["4_blended_within_1_of_plane"]["holds"]))
        for k, v in cj["E4_blended_within_1_of_plane_closing"]["differences_to_c2"].items():
            P.append(("E4.diff." + k, v, oj["4_blended_within_1_of_plane"]["diffs"][k]))
        P.append(("E5.holds", held(cj["E5_guard_improves_v_mesh_by_more_than_2"]["verdict"]), oj["5a_guard_improves_vmesh_by_more_than_2"]["holds"]))
        for k, v in cj["E5_guard_improves_v_mesh_by_more_than_2"]["gains"].items():
            P.append(("E5.gain." + k, v, oj["5a_guard_improves_vmesh_by_more_than_2"]["improvement_points"][k + "|guarded"]))
        P.append(("E6.holds", held(cj["E6_guard_leaves_v_close_within_0_5"]["verdict"]), oj["5b_guard_leaves_vclose_within_0p5"]["holds"]))
        for k, v in cj["E6_guard_leaves_v_close_within_0_5"]["differences"].items():
            P.append(("E6.diff." + k, v, oj["5b_guard_leaves_vclose_within_0p5"]["change_points_MED"][k + "|guarded"]))
        P.append(("E7.holds", held(cj["E7_five_categories_every_pure_arm_worse_than_plane_closing"]["verdict"]), oj["6_five_categories_pure_worse_than_plane"]["holds"]))
        pl = oj["6_five_categories_pure_worse_than_plane"]["plane_score_group"]
        P.append(("E7.plane_closing_group", cj["E7_five_categories_every_pure_arm_worse_than_plane_closing"]["plane_closing"], pl))
        for k, v in cj["E7_five_categories_every_pure_arm_worse_than_plane_closing"]["scores"].items():
            P.append(("E7.score." + k, v, pl + oj["6_five_categories_pure_worse_than_plane"]["diffs_candidates"][k]))
        P.append(("T1.score_TRUEfit_R7_V_mesh", cj["T1_true_x_fit_r7_v_mesh_below_5"]["score"], float(tab.loc["TRUEfit-R7|V_mesh", "score"])))
        P.append(("T1.holds_below_5", held(cj["T1_true_x_fit_r7_v_mesh_below_5"]["verdict"]), bool(tab.loc["TRUEfit-R7|V_mesh", "score"] < 5.0)))
        for k, v in cj["T1_true_x_fit_r7_v_mesh_below_5"]["all_true_x_fit_scores"].items():
            P.append(("T1.score." + k, v, float(tab.loc[k, "score"])))
        for k, d in cj["guard_all_pure_candidates"].items():
            P.append(("guard.unguarded." + k, d["unguarded"], float(tab.loc[k, "score"])))
        acc.add_scalar_pairs("readouts_a42.json judgement lines (E1 to E7, T1, guard summary; height read-out not re-derived)", run, P)
    # ---- write
    counts = pd.DataFrame(acc.counts)
    counts.to_csv(os.path.join(O, "compare_counts.csv"), index=False, float_format="%.6g")
    diffs = pd.DataFrame(acc.diffs)
    diffs.to_csv(os.path.join(O, "compare_differences.csv"), index=False, float_format="%.17g")
    summ = {}
    for run, g_ in counts.groupby("run"):
        summ[run] = {"n_units": int(len(g_)), "n_pairs": int(g_["n_pairs"].sum()), "n_equal_1e9": int(g_["n_equal_1e9"].sum()),
                     "n_equal_only_1e6": int(g_["n_equal_only_1e6"].sum()), "n_different": int(g_["n_different"].sum()),
                     "n_rows_committed_without_counterpart": int(g_["n_rows_committed_without_counterpart"].sum()),
                     "max_abs_diff_over_units": float(g_["max_abs_diff"].max())}
    if len(diffs):
        summ["differences_by_run_and_class"] = {"%s/class%d" % (r, c): int(n) for (r, c), n in diffs.groupby(["run", "class"]).size().items()}
    json.dump(summ, open(os.path.join(O, "compare_summary.json"), "w"), indent=1)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
