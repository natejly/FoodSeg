"""Tests of the round-2b analysis (eval.voldial_r2b, tools.voldial_r2b_run, tools.voldial_r2b_inputs) on synthetic rows: planted best settings, the rule's tie order, leave-one-category-out, paired differences,
blends and the two-scan pairing, convex against concave, robustness, the identity / closure / sanity checks, the short list and the SAM analysis."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from eval import voldial_common as C
from eval import voldial_r2b as R
from tools import voldial_r2b_inputs as RI
from tools import voldial_r2b_md as MD
from tools import voldial_r2b_run as RUN

VARS = ("on_carve", "only", "deep", "free")


def make_items(n_cat=8, per_cat=2, seed=0, captures=("T0", "T2"), rungs=("B",), masks="gt", best=("only", 4.0, 3), plane_bias=0.12):
    """Rows of a batch run with --hull: truth, gate / carve / plane volumes and the 60 H volumes.  The planted best H setting (variant, d, m) has no bias and 2 % noise; every other setting is biased by
    3 % per grid step away from it; plane closing is biased by `plane_bias`, the gate by 15 %."""
    rng = np.random.default_rng(seed)
    rows = []
    sid = 998000
    objs = []
    for c in range(n_cat):
        for k in range(per_cat):
            objs.append((f"s{sid}", f"cat{c}", f"obj{c}_{k}", float(np.exp(rng.normal(4.3, 0.6))), float(rng.uniform(0.5, 0.95))))
            sid += 1
    for cap in captures:
        for sensor in ("ip", "v3b"):
            for rung in rungs:
                for scene, cat, obj, vol, conv in objs:
                    r = {"celltag": f"EASY_{cap}_{sensor}_{rung}_{masks}_stock", "set": "EASY", "scene": scene, "capture": cap, "sensor": sensor, "rung": rung, "masks": masks, "knob": "stock", "split": "DEV", "item_id": 1,
                         "gt_id": 1, "name": "x", "true_vol_ml": vol, "n_gt": 1, "scored": True, "v_stock": vol * (1 + 0.15 * rng.choice([-1, 1]) * rng.uniform(0.5, 1.5)), "v_carve": vol * (1 + 0.1 * rng.normal()),
                         "v_plane": vol * (1 + plane_bias + 0.03 * rng.normal()), "gate_used": True, "category": cat, "object": obj, "gt_convexity": conv, "h_n_views": 24.0, "h_n_views_used": 24.0, "h_pts_outside_frac": 0.01}
                    for vi, var in enumerate(VARS):
                        for di, d in enumerate(R.D_GRID):
                            for mi, m in enumerate(R.M_GRID):
                                bd = (abs(di - R.D_GRID.index(best[1])) + abs(mi - R.M_GRID.index(best[2]))) * 0.03 + (0 if var == best[0] else 0.06)
                                r[R.hcol(var, d, m)] = vol * (1 + bd + 0.02 * rng.normal())
                    rows.append(r)
    return pd.DataFrame(rows)


@pytest.fixture(scope="module")
def items():
    return make_items(captures=("T0", "T2", "T6"), rungs=("B", "P", "NP"))


@pytest.fixture(scope="module")
def prep(items):
    return R.prepare(items)


def test_log_blend_conventions():
    a, b = np.array([100.0, 0.2]), np.array([50.0, 0.4])
    assert np.allclose(R.log_blend(a, b, 1.0), a) and np.allclose(R.log_blend(a, b, 0.0), b)
    assert R.log_blend(a, b, 0.5)[0] == pytest.approx(np.sqrt(100.0 * 50.0))
    assert R.log_blend(a, b, 0.5)[1] == pytest.approx(1.0)                      # both floored at 1 mL
    assert R.log_blend(a, b, 0.25)[0] == pytest.approx(np.exp(0.25 * np.log(100.0) + 0.75 * np.log(50.0)))


def test_prepare_frame_populations_and_duplicates(items, prep):
    assert prep["convex"].isin(["convex", "concave"]).all() and set(prep.loc[prep["flagged"], "scene"]) == {"s998000"}      # the only declared flagged scene among the synthetic ids s998000 ... s998015
    fr = R.context_frame(prep, "T2", "B", "gt")
    assert len(fr) == 32 and not fr.index.has_duplicates
    assert (R.context_frame(prep, "T2", "B", "gt", "ge20")["true_vol_ml"] >= 20).all()
    dup = pd.concat([prep, prep[prep["capture"] == "T2"].head(1)])
    with pytest.raises(ValueError):
        R.context_frame(dup, "T2", "B", "gt")
    with pytest.raises(ValueError):
        R.context_frame(prep, "T2", "B", "gt", "zzz")


def test_matrix_configs_counts_order_and_plane0(prep):
    fr = R.context_frame(prep, "T2", "B", "gt")
    t0 = R.context_frame(prep, "T0", "B", "gt")
    M, info = R.build_matrix(fr, ("only", "deep"), t0["v_plane"])
    n = 3 + 1 + 2 * 15 * (1 + 5 + 5)
    assert len(M.cfgs) == n and len(set(M.names)) == n
    assert sorted(c["order"] for c in M.cfgs) == list(range(n))
    assert M.stock_idx == 0 and M.cfgs[M.name_idx["BS|only|d4m3|w1"]]["changes"] == 1 and M.cfgs[M.name_idx["BS|only|d4m3|w0.5"]]["changes"] == 4 and M.cfgs[M.name_idx["HV|only|d4m3"]]["changes"] == 3
    # w = 0 and w = 1 are the plain estimators
    assert np.allclose(M.V[:, M.name_idx["BS|only|d4m3|w1"]], M.V[:, M.name_idx["ref|plane"]]) and np.allclose(M.V[:, M.name_idx["BS|only|d4m3|w0"]], M.V[:, M.name_idx["HV|only|d4m3"]])
    assert np.allclose(M.V[:, M.name_idx["BT|only|d4m3|w1"]], M.V[:, M.name_idx["ref|plane_T0"]])
    # the T0 plane volume is that of the same sensor, scene and item
    k = fr.iloc[5]
    assert M.V[5, M.name_idx["ref|plane_T0"]] == pytest.approx(t0.loc[(k["sensor"], k["scene"], k["gt_id"]), "v_plane"])
    # plan order: d descending, then m descending, then w descending (the setting nearest to F7 off first)
    o = lambda nm: M.cfgs[M.name_idx[nm]]["order"]                                                 # noqa: E731
    assert o("HV|only|d8m8") < o("HV|only|d8m5") < o("HV|only|d4m8") < o("HV|only|d2m1")
    assert o("BS|only|d4m3|w1") < o("BS|only|d4m3|w0.75") < o("BS|only|d4m3|w0")


def test_rule_tolerance_and_tie_order():
    fr = R.context_frame(R.prepare(make_items(n_cat=6, captures=("T2",))), "T2", "B", "gt")
    M, _ = R.build_matrix(fr, ("only",))
    cand = M.mask("HV", "only")
    sc = np.full(len(M.cfgs), 50.0)
    sc[M.name_idx["HV|only|d2m1"]] = 5.0                       # the strict best
    sc[M.name_idx["HV|only|d8m8"]] = 5.2                       # within 0.3 and nearer to stock (removes fewest voxels)
    sc[M.name_idx["HV|only|d4m3"]] = 5.4                       # outside the tolerance
    assert M.cfgs[R.pick(M, sc, cand, R.TOL)]["name"] == "HV|only|d8m8"
    assert M.cfgs[R.pick(M, sc, cand, 0.0)]["name"] == "HV|only|d2m1"
    # an exact tie in the strict rule goes to the plan order
    sc[M.name_idx["HV|only|d8m8"]] = 5.0
    assert M.cfgs[R.pick(M, sc, cand, 0.0)]["name"] == "HV|only|d8m8"


def test_loco_covers_rows_once_and_finds_the_planted_best(prep):
    fr = R.context_frame(prep, "T2", "B", "gt")
    M, _ = R.build_matrix(fr, ("only", "free"))
    cand = M.mask("HV", "only")
    lo = R.loco(M, cand, 0.0)
    assert sorted(lo["rows"]) == list(range(len(M.cat))) and set(lo["chosen"]) == set(M.cat)
    assert {M.cfgs[j]["name"] for j in lo["chosen"].values()} == {"HV|only|d4m3"}
    pl = R.pooled(M, lo)
    assert all(len(pl["ape"][s]) == 16 for s in ("ip", "v3b"))
    pl2 = R.pooled(M, None, M.name_idx["HV|only|d4m3"])
    assert R.summary(pl)["score"] == pytest.approx(R.summary(pl2)["score"])


def test_family_row_planted_best_beats_plane_and_gate(prep):
    ctx = R.analyse_context(prep, "T2", "B", "gt", "all", ("only", "deep"), B=300)
    assert ctx["drops"]["rows_without_h"] == 0 and ctx["drops"]["rows_without_t0_pair"] == 0
    hv = {r["variant"]: r for r in ctx["rows"] if r["family"] == "HV"}
    r = hv["only"]
    assert r["pick_setting"] == "d4m3" and r["strict_setting"] == "d4m3" and r["pick_edge"] == ""
    assert r["loco_score"] < r["ref_plane_score"] and r["loco_minus_plane_hi"] < 0 and r["loco_minus_gate_hi"] < 0
    assert r["loco_minus_plane_lo"] <= r["loco_minus_plane"] <= r["loco_minus_plane_hi"] and r["loco_lo"] <= r["loco_score"] <= r["loco_hi"]
    assert hv["deep"]["loco_score"] > r["loco_score"]                                  # the planted best is H_only
    assert "loco_minus_plane_T0" in r and "ref_plane_T0_score" in r and "loco_strict_minus_plane_T0_hi" in r        # raw H at T2 is also compared with plane closing of the T0 scan
    assert r["loco_n_distinct"] >= 1 and ":" in r["loco_folds"] and r["pick_g1"] in (True, False)
    fams = {(x["family"], x["variant"]) for x in ctx["rows"]}
    assert fams == {(f, v) for f in ("HV", "BS", "BT") for v in ("only", "deep")}
    pub = R.public_rows(ctx["rows"])
    assert "loco_minus_plane_excl0" in pub.columns and pub.loc[(pub["family"] == "HV") & (pub["variant"] == "only"), "loco_minus_plane_excl0"].iloc[0] == "below"
    assert not [c for c in pub.columns if c.startswith("_")]
    assert len(ctx["grid"]) == 2 * 15 and len(ctx["robust"]) == 2


def test_t0_has_no_two_scan_family_and_drops_are_counted(prep):
    ctx = R.analyse_context(prep, "T0", "B", "gt", "all", ("only",), B=200)
    assert {r["family"] for r in ctx["rows"]} == {"HV", "BS"}
    broken = prep.copy()
    broken.loc[broken.index[:3], R.hcol("only", 4.0, 3)] = np.nan
    c2 = R.analyse_context(broken, "T0", "B", "gt", "all", ("only",), B=200)
    assert c2["drops"]["rows_without_h"] == 3 and len(c2["frame"]) == len(ctx["frame"]) - 3
    # a variant whose columns are absent is skipped, not an error
    c3 = R.analyse_context(prep.drop(columns=[R.hcol("free", d, m) for d, m in R.GRID]), "T0", "B", "gt", "all", ("only", "free"), B=200)
    assert c3["variants"] == ["only"]


def test_robustness_and_edges(prep):
    ctx = R.analyse_context(prep, "T2", "B", "gt", "all", ("only",), B=200, with_blends=False)
    rb = ctx["robust"].iloc[0]
    assert rb["best_setting"] == "d4m3" and rb["n_within_0.3"] >= 1 and rb["n_within_0.3"] <= rb["n_within_1"] <= rb["n_within_2"] <= 15
    assert rb["worst_neighbour_excess"] > 0 and rb["spread"] >= rb["worst_neighbour_excess"] - 1e-9
    assert R.at_edge({"d": 2.0, "m": 5, "w": 0.0}) == ["d=2", "w=0"] and R.at_edge({"d": 4.0, "m": 8, "w": 0.5}) == ["m=8"]
    edge_best = R.prepare(make_items(best=("only", 8.0, 8)))
    c2 = R.analyse_context(edge_best, "T2", "B", "gt", "all", ("only",), B=200, with_blends=False)
    r = c2["rows"][0]
    assert r["pick_setting"] == "d8m8" and r["pick_edge"] == "d=8,m=8" and "d=8" in r["loco_fold_edges"]


def test_blend_of_two_biased_estimators_can_win(prep):
    # H biased low (-10 %), plane biased high (+12 %): a blend with some weight on plane closing beats both plain estimators
    d = make_items(best=("only", 4.0, 3), plane_bias=0.12, seed=3)
    for var in VARS:
        for dd, mm in R.GRID:
            d[R.hcol(var, dd, mm)] = d["true_vol_ml"] * 0.90
    ctx = R.analyse_context(R.prepare(d), "T2", "B", "gt", "all", ("only",), B=300)
    bs = {r["family"]: r for r in ctx["rows"]}["BS"]
    assert 0.0 < float(bs["pick_setting"].split("|w")[1]) < 1.0
    assert bs["loco_score"] < bs["ref_plane_score"] and bs["loco_score"] < {r["family"]: r for r in ctx["rows"]}["HV"]["loco_score"]
    bt = {r["family"]: r for r in ctx["rows"]}["BT"]
    assert "plane_T0" in " ".join(k for k in bt if k.startswith("ref_")) and "loco_minus_plane_T0" in bt


def test_nosil_references_and_category_rows(prep):
    d = prep.copy()
    d["h_carve_ml"] = d["true_vol_ml"] * 1.2
    d["h_cand_ml"] = d["true_vol_ml"] * 1.3
    ctx = R.analyse_context(d, "T2", "B", "gt", "all", ("on_carve", "only", "deep"), B=200, with_blends=False)
    hv = {r["variant"]: r for r in ctx["rows"]}
    assert "ref_nosil_score" in hv["on_carve"] and "ref_nosil_score" in hv["only"] and "ref_nosil_score" not in hv["deep"]
    assert hv["on_carve"]["ref_nosil_score"] == pytest.approx(20.0) and hv["only"]["ref_nosil_score"] == pytest.approx(30.0)
    assert hv["only"]["loco_minus_nosil"] < 0 and hv["only"]["loco_minus_nosil_hi"] < 0                   # the planted H_only is much better than the candidate set
    cg = R.category_rows(ctx)
    assert set(cg["variant"]) == {"on_carve", "only", "deep"} and set(cg["category"]) == set(d["category"]) and (cg["items"] == 2).all()
    assert cg[cg["variant"] == "only"]["pick_median_ape"].max() < cg[cg["variant"] == "only"]["plane_median_ape"].min()
    # the references are absent without the columns, no error
    c0 = R.analyse_context(prep, "T2", "B", "gt", "all", ("only",), B=200, with_blends=False)
    assert "ref_nosil_score" not in c0["rows"][0]


def test_convexity_rows_split_by_class(prep):
    ctx = R.analyse_context(prep, "T2", "B", "gt", "all", ("only",), B=200, with_blends=False)
    cv = R.convexity_rows(ctx, ctx["variants"])
    assert set(cv["class"]) == {"convex", "concave"} and (cv["n_items"] >= 2).all()
    assert cv["n_items"].sum() == 16 and {"loco_score", "ref_plane_score", "loco_minus_plane_excl0", "class_specific_loco_score"} <= set(cv.columns)


def test_fixed_row_and_ranked_rows(prep):
    ctx = R.analyse_context(prep, "T2", "B", "gt", "all", ("only",), B=200)
    fx = R.fixed_row(ctx["M"], ctx["st"], "HV|only|d4m3")
    assert fx["minus_plane_excl0"] == "below" and fx["lo"] <= fx["score"] <= fx["hi"]
    rk = RUN.ranked_rows(ctx)
    assert [r["rank"] for r in rk] == list(range(1, len(rk) + 1)) and [r["score"] for r in rk] == sorted(r["score"] for r in rk)
    assert {"shipped gate", "forced carve", "plane closing", "plane closing at T0 (single scan)"} <= {r["entry"] for r in rk}


def test_compare_tol_budget_closure_and_sanity(prep):
    a = prep.copy()
    a["celltag"] = a["celltag"].astype(str)
    b = a.copy()
    r = RUN.compare_tol(a, b)
    assert r["pass"] and r["largest_difference_in_shared_numeric_columns"] == 0.0
    b["v_plane"] = b["v_plane"] + 5e-7
    assert RUN.compare_tol(a, b)["pass"]
    b["v_plane"] = b["v_plane"] + 5e-6
    r = RUN.compare_tol(a, b)
    assert not r["pass"] and "v_plane" in r["different_columns"]
    c = b.drop(columns=["v_plane"]).assign(h_extra_ml=1.0, x_s_rf_total_s=3.0)
    assert RUN.compare_tol(a.assign(x_s_rf_total_s=1.0), c)["columns_only_a"] == ["v_plane"]
    # budget closure: rows built the way item_budget closes
    it = a[a["capture"] == "T2"].head(4)
    hb = pd.DataFrame([{"celltag": r_["celltag"], "scene": r_["scene"], "item_id": r_["item_id"], "variant": "only", "setting": "d4m3", **{k: 0.0 for k in RUN.COMPS}, "total_ml": r_[R.hcol("only", 4, 3)] - r_["true_vol_ml"],
                        "gt_ml": r_["true_vol_ml"], "v_final_ml": r_[R.hcol("only", 4, 3)], "area_cm2": 100.0, "check_sum": 1e-14} for _, r_ in it.iterrows()])
    assert RUN.budget_closure(hb, a)["pass"]
    bad = hb.copy()
    bad.loc[bad.index[0], "v_final_ml"] += 0.01
    assert not RUN.budget_closure(bad, a)["pass"]
    san = it[["celltag", "scene", "item_id"] + [R.hcol("only", 4, 3), R.hcol("only", 2, 1)]]
    assert RUN.sanity_agreement(a, san)["pass"]
    assert not RUN.sanity_agreement(a, san.assign(**{R.hcol("only", 4, 3): san[R.hcol("only", 4, 3)] + 1e-3}))["pass"]


def test_run_tables_shortlist_components_and_sam(items, tmp_path):
    p = tmp_path / "items.csv"
    # the budget columns of the stock gate (b_*, b2_*), as the collector writes them
    it = items.copy()
    for pre in ("b_", "b2_"):
        for c in RUN.COMPS:
            it[f"{pre}{c}"] = 0.0
        it[f"{pre}total_ml"] = it["v_stock"] - it["true_vol_ml"]
        it[f"{pre}area_cm2"] = 120.0
        it[f"{pre}top"] = it[f"{pre}total_ml"]
    it.to_csv(p, index=False)
    hb_rows = []
    for _, r in it[(it["capture"].isin(R.CAPTURES))].iterrows():
        for var in ("on_carve", "only", "deep"):
            for d, m in R.GRID:
                v = r[R.hcol(var, d, m)]
                hb_rows.append({"celltag": r["celltag"], "scene": r["scene"], "item_id": r["item_id"], "variant": var, "setting": R.skey(d, m), **{k: 0.0 for k in RUN.COMPS}, "side": v - r["true_vol_ml"], "total_ml": v - r["true_vol_ml"],
                                "gt_ml": r["true_vol_ml"], "v_final_ml": v, "area_cm2": 100.0, "check_sum": 0.0})
    hb = tmp_path / "hb.csv"
    pd.DataFrame(hb_rows).to_csv(hb, index=False)
    out = tmp_path / "tables"
    res = RUN.run_tables(p, hb, out, B=150)
    assert res["contexts"] == 18 and res["family_rows"] > 0
    for f in ("f7_hv_best.csv", "f7_bs_best.csv", "f7_bt_best.csv", "f7_grid.csv", "f7_robustness.csv", "f7_convexity.csv", "f7_ranked.csv", "f7_drops.csv", "f7_fixed_at_rungs.csv", "f7_components_all.csv", "f7_components_without_flagged.csv"):
        assert (out / f).exists(), f
    hv = pd.read_csv(out / "f7_hv_best.csv")
    assert set(hv["rung"]) == {"B", "P", "NP"} and set(hv["population"]) == {"all", "ge20"} and set(hv["variant"]) == set(VARS)
    sl = json.loads((tmp_path / "shortlist.json").read_text())
    assert sl["entries"] and all(e["config"].split("|")[0] in ("HV", "BS", "BT") for e in sl["entries"]) and not any(e["capture"] == "T0" and e["family"] == "BT" for e in sl["entries"])
    assert len({(e["capture"], e["family"], e["variant"], e["config"]) for e in sl["entries"]}) == len(sl["entries"])
    comp = pd.read_csv(out / "f7_components_all.csv")
    assert {"gate (stock)", "forced carve", "H_only|d4m3"} <= set(comp["knob"]) and (comp["scenes_set"] == "all").all()
    # the flagged scenes are the declared six (none of them exists in the synthetic scene ids, so both tables agree here)
    assert len(pd.read_csv(out / "f7_components_without_flagged.csv")) > 0
    fx = pd.read_csv(out / "f7_fixed_at_rungs.csv")
    assert set(fx["rung"]) == {"B", "P", "NP"}
    # SAM: the same rows as SAM-mask cells with a worse H volume; only the short-listed settings are read
    sam = it[it["rung"] == "B"].copy()
    sam["masks"] = "sam"
    sam["celltag"] = sam["celltag"].str.replace("_gt_", "_sam_")
    for c in [R.hcol(v, d, m) for v in VARS for d, m in R.GRID]:
        sam[c] = sam[c] * 1.05
    sp = tmp_path / "sam_items.csv"
    sam.to_csv(sp, index=False)
    res = RUN.run_sam(p, sp, tmp_path / "shortlist.json", tmp_path / "tables_sam", B=150)
    t = pd.read_csv(tmp_path / "tables_sam" / "f7_sam.csv")
    assert res["rows"] == len(t) > 0 and set(t["capture"]) == set(R.CAPTURES)
    h = t[(t["why"] == "rule pick") & t["config"].str.startswith("HV")]
    assert len(h) > 0 and (h["mask_cost"] > 0).all()                              # SAM H volumes are 5 % too large in this synthetic case
    assert {"gate", "carve", "plane"} <= set(t[t["why"] == "reference"]["variant"])
    us = pd.read_csv(tmp_path / "tables_sam" / "f7_sam_usage.csv")
    assert (us["views_used_share_sam"] == 1.0).all() and (us["views_used_share_gt"] == 1.0).all() and (us["pts_outside_frac_median_sam"] == 0.01).all()
    assert (t[t["why"] == "reference"]["mask_cost"].abs() < 1e-9).all()          # the references do not depend on the mask source in this synthetic case
    assert (out / "f7_diagnostics.csv").exists() and {"pts_outside_frac_median", "candidate_set_signed_median" if "h_cand_ml" in it.columns else "views_used_share_median"} <= set(pd.read_csv(out / "f7_diagnostics.csv").columns)
    gp = pd.read_csv(out / "f7_rung_gaps.csv")
    assert set(gp["capture"]) == set(R.CAPTURES) and {"B_minus_P", "P_minus_NP", "B_minus_NP"} <= set(gp.columns) and gp[gp["population"] == "all"]["n_items"].min() == 16
    assert np.allclose(gp["B_minus_P"] + gp["P_minus_NP"], gp["B_minus_NP"])
    assert (out / "f7_categories.csv").exists()
    # the sensitivity run without the flagged scenes (s998000 is among the synthetic ids) writes tables but no short list
    (tmp_path / "shortlist.json").unlink()
    RUN.run_tables(p, hb, tmp_path / "tables_nf", B=100, drop_scenes=R.FLAGGED)
    assert not (tmp_path / "shortlist.json").exists() and not (tmp_path / "tables_nf" / "f7_components_all.csv").exists()
    assert pd.read_csv(tmp_path / "tables_nf" / "f7_hv_best.csv")["n_items"].max() == 15
    (tmp_path / "shortlist.json").write_text(json.dumps(sl))
    # the markdown report renders from the csv files (gates and cost included)
    ck = tmp_path / "checks.json"
    ck.write_text(json.dumps({"identity_vs_round1": {"n_rows_compared": 4, "n_shared_columns": 5, "largest_difference_in_shared_numeric_columns": 0.0, "n_rows_only_a": 0, "n_rows_only_b": 0, "pass": True},
                              "wiring": {"cells": 4, "cell_errors": 0, "rows_with_f7": 4, "rows": 4, "f7_error_rows": 0, "mismatch_rows": 0, "hull_run_errors": 0, "budget_errors": 0, "pass": True},
                              "budget_closure": {"rows": 9, "max_abs_check_sum": 1e-14, "max_abs_volume_vs_h_column": 1e-14, "pass": True}, "sanity_agreement": {"n_rows_compared": 2, "n_settings_compared": 3, "max_abs_diff_ml": 0.0, "pass": True}}))
    co = tmp_path / "cost.json"
    co.write_text(json.dumps({"cell_seconds": {"n": 4, "median": 10.0, "p90": 20.0, "max": 30.0, "sum": 50.0}}))
    ck2 = tmp_path / "checks_sam.json"
    ck2.write_text(json.dumps({**json.loads(ck.read_text()), "sanity_agreement": {"pass": True, "not_applicable": "x"}}))
    MD.main(["--tables", str(out), "--sam", str(tmp_path / "tables_sam"), "--out", str(tmp_path / "report.md"), "--checks", f"r2b={ck}", f"sam={ck2}", "--cost", f"r2b={co}"])
    md = (tmp_path / "report.md").read_text()
    es = MD.edge_summary(out)
    assert set(es["family"]) == {"HV", "BS", "BT"} and (es["rows"] > 0).all() and (es["pick with no edge"] <= es["rows"]).all()
    assert "Grid edges" in md and "Gates and cost" in md and "PASS" in md and "cell wall time" in md and "Cost of the pose error" in md and "Family HV" in md and "Blends of H" in md and "Convex against concave" in md and "SAM masks" in md and "Ranked list at T2" in md and "Components" in md and "H_only" in md
    assert "(plane closing)" in md and " *" in md


def test_inputs_builder_refuses_non_dev_and_forbidden(tmp_path):
    def cells(scenes, split="DEV"):
        return [C.Cell(f"EASY_T0_ip_B_{m}_stock", "EASY", f"/x/scans/{s}", "T0", "ip", "B", m, "-", "stock", True, split) for s in scenes for m in ("gt", "sam")]
    split = tmp_path / "split.tsv"
    pd.DataFrame({"category": ["a", "b", "c"], "object": ["o1", "o2", "o3"], "scene_id": ["s998000", "s998001", "s998002"], "split": ["DEV", "DEV", "TEST"]}).to_csv(split, sep="\t", index=False)
    dev = tmp_path / "dev.txt"
    dev.write_text("s998000\ns998001\n")
    cp = tmp_path / "cells.tsv"
    C.write_cells(cp, cells(["s998000", "s998001"]))
    s = RI.build(cp, split, dev, tmp_path / "o")
    assert s["n_written"] == 4 and (tmp_path / "o" / "cells_2b_gt.tsv").exists() and len(C.read_cells(tmp_path / "o" / "cells_2b_sam.tsv")) == 2
    for bad, why in ((cells(["s998000", "s998002"]), "TEST"), (cells(["s996500"]), "forbidden"), (cells(["s998000"], "TEST"), "split"), (cells(["s998000", "s998005"]), "absent")):
        C.write_cells(cp, bad)
        with pytest.raises(PermissionError):
            RI.build(cp, split, dev, tmp_path / "o2")


def test_cost_summary_from_cell_jsons_and_sacct(tmp_path):
    for i, (rung, cap, sec) in enumerate((("B", "T0", 80.0), ("B", "T6", 300.0), ("NP", "T2", 40.0))):
        d = tmp_path / f"EASY_{cap}_ip_{rung}_gt_stock"
        d.mkdir()
        (d / f"s99800{i}.json").write_text(json.dumps({"celltag": d.name, "scene": f"s99800{i}", "rung": rung, "capture": cap, "seconds": sec, "rows": [],
                                                       "hull_info": {"seconds_run1": 0.5, "budget_seconds_run1": 3.0, "seconds_run2": 0.7, "budget_seconds_run2": 4.0}}))
    sa = tmp_path / "sacct.txt"
    sa.write_text("JobID|Elapsed|MaxRSS|State\n1_0|00:30:00||COMPLETED\n1_0.batch|00:30:00|1500000K|COMPLETED\n1_1|01:00:00||COMPLETED\n1_1.batch|01:00:00|2000000K|COMPLETED\n1_2|00:10:00||FAILED\n")
    c = RUN.cost_summary([tmp_path], sa)
    assert c["cell_seconds"]["n"] == 3 and c["cell_seconds"]["max"] == 300.0 and c["f7_seconds_per_carve_run"]["n"] == 6 and c["budget_seconds_per_carve_run"]["median"] == 3.5
    assert c["task_elapsed_seconds"]["n"] == 2 and c["task_elapsed_seconds"]["max"] == 3600.0 and abs(c["batch_maxrss_mb"]["max"] - 2000000 / 1024.0) < 1e-6


def test_numcheck_finds_numbers_in_sources(tmp_path):
    from tools import voldial_r2b_numcheck as NC
    doc = "intro 0.3\n## 1. Results\nthe score was 7.7 [4.1, 12.1] and the difference -2.5, a rounded 3.1 and an invented 9.9"
    src = "| 7.7 [4.1, 12.1] |\n x,y\n -2.5\n 3.1234\n"
    r = NC.check(doc, src)
    assert r["numbers_checked"] == 6 and r["not_found"] == ["9.9"] and r["found_by_rounding"] == 1
    assert NC.check(doc, src, allow=["9.9"])["not_found"] == []


def test_checks_sanity_is_not_applied_to_sam_rows(tmp_path):
    base = make_items(n_cat=3, per_cat=1, captures=("T2",))
    for c in [c for c in base.columns if c.startswith("h_")]:
        base[c] = base[c]
    items = tmp_path / "items.csv"
    base.to_csv(items, index=False)
    root = tmp_path / "root" / "cell"
    root.mkdir(parents=True)
    san = tmp_path / "sanity.csv"
    base.assign(scene="s999999").to_csv(san, index=False)
    r = RUN.run_checks(items, items, [tmp_path / "root"], None, san, masks="gt")
    assert r["sanity_agreement"]["pass"] is False                       # no shared rows with the sanity file
    s = base.assign(masks="sam")
    s.to_csv(items, index=False)
    r = RUN.run_checks(items, items, [tmp_path / "root"], None, san, masks="sam")
    assert r["sanity_agreement"]["pass"] is True and "not_applicable" in r["sanity_agreement"]
