"""eval.fullplates_blend (docs/FULL_PLATES.md, stage 1): the arms, the bands, the HOLD exclusion, the per-plate total, the repeat-capture metric, the paired bootstrap, the rule of 0.6, the refusals,
and, on the committed rows and outputs, the row counts, the identity gate and the number check of the document.

`test_unit_*` run on hand-made numbers only (the mutation check of results/fullplates/stage1/mutants.json runs these); `test_data_*` read the committed files of results/fullplates/stage1/.
`FULLPLATES_BLEND_FILE=<path>` loads that file instead of the module (the mutation harness, pipeline/tools/fullplates_mutants.py).
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import size_policy as SP  # noqa: E402
from eval import size_policy_study as SS  # noqa: E402
from eval import szp_meta as META  # noqa: E402
from eval.voldial_r2a import log_blend  # noqa: E402


def _load_module():
    p = os.environ.get("FULLPLATES_BLEND_FILE")
    if p:
        spec = importlib.util.spec_from_file_location("eval.fullplates_blend", p)
        mod = importlib.util.module_from_spec(spec)
        sys.modules["eval.fullplates_blend"] = mod
        spec.loader.exec_module(mod)
        return mod
    from eval import fullplates_blend
    return fullplates_blend


FB = _load_module()
REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "results/fullplates/stage1"
DECL_SHA = "070a8eed147814fa7fc899805202a5b37baa37098e5a7032e81774a9416c0cbe"


# ------------------------------------------------------------------ helpers
def toy_fit(n_scenes: int = 12, seed: int = 0) -> pd.DataFrame:
    """Rows of three cells per scene (T2 / ip, T2 / v3b, T0 / ip), three items each, four families (a scene belongs to one family), true volumes 5 to 120 mL."""
    rng = np.random.default_rng(seed)
    rows = []
    for s in range(n_scenes):
        for cap, sen in (("T2", "ip"), ("T2", "v3b"), ("T0", "ip")):
            for i in range(3):
                vt = float(rng.uniform(5, 120))
                rows.append({"celltag": f"X_{cap}_{sen}", "set": "A", "capture": cap, "sensor": sen, "scene": f"s{s:02d}", "item_id": i, "family": f"f{s % 4}", "true_vol_ml": vt,
                             "geom_vol_ml": vt * float(rng.uniform(0.7, 1.5)), "dual_v_carve": vt * float(rng.uniform(0.8, 1.6)), "dual_v_plane": vt * float(rng.uniform(0.6, 1.2)),
                             "dual_path_plane": int(s % 3 == 0), "f_footprint_cm2": float(rng.uniform(5, 40)), "f_x_n_nbr": int(rng.integers(0, 3)), "f_sl_dish_dz_mm": 5.0})
    return pd.DataFrame(rows)


def ref_score_interval(fit, outs, a, b, cluster, seed, B, tables=(("T2", "ip"), ("T2", "v3b"))):
    """Percentile interval of score(a) - score(b) written out from SIZE_POLICY 0.7: default_rng(seed).integers(0, n, (B, n)), the clusters drawn with all their rows, the larger of the medians of
    the two tables, the same draw for both arms."""
    labels = sorted(set(fit[cluster].astype(str)))
    pos = {x: i for i, x in enumerate(labels)}
    n = len(labels)
    picks = np.random.default_rng(seed).integers(0, n, (B, n))
    li = np.array([pos[str(x)] for x in fit[cluster]])
    vt = fit["true_vol_ml"].to_numpy(float)
    d = []
    for k in range(B):
        w = np.bincount(picks[k], minlength=n)[li]
        sc = []
        for name in (a, b):
            meds = []
            for cap, sen in tables:
                m = ((fit["capture"] == cap) & (fit["sensor"] == sen)).to_numpy()
                e = 100.0 * np.abs(outs[name][m] - vt[m]) / vt[m]
                meds.append(np.median(np.repeat(e, w[m])))
            sc.append(max(meds))
        d.append(sc[0] - sc[1])
    d = np.array(d)
    return float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


# ------------------------------------------------------------------ arms
def test_unit_arms_c1_equals_log_blend_including_volumes_below_one_ml():
    vs = np.array([10.0, 0.5, 3.0, 50.0, 5.0])
    vc = np.array([12.0, 0.0, 0.4, 80.0, 1.0])
    vp = np.array([8.0, 0.2, 7.0, 40.0, 16.0])
    out = FB.arm_volumes(vs, vc, vp)
    assert np.array_equal(out["C1"], log_blend(vp, vc, 0.75))
    explicit = np.exp(0.75 * np.log(np.maximum(vp, 1.0)) + 0.25 * np.log(np.maximum(vc, 1.0)))
    np.testing.assert_allclose(out["C1"], explicit, rtol=1e-14)
    assert out["C1"][1] == pytest.approx(1.0)                           # both volumes below 1 mL: the floor gives exactly 1 mL
    assert out["C1"][2] == pytest.approx(7.0 ** 0.75)                   # Vc = 0.4 mL is floored to 1 mL, Vp = 7 mL is not
    assert out["C1"][4] == pytest.approx(8.0)                           # 16 ** 0.75 with Vc = 1: the weight 0.75 sits on the PLANE volume
    assert not np.allclose(out["C1"][[0, 3, 4]], log_blend(vc, vp, 0.75)[[0, 3, 4]])      # plane and carve are not interchangeable


def test_unit_arms_r0_cv_c2_are_unfloored_and_the_readouts_use_their_weights():
    vs = np.array([0.5, 20.0])
    vc = np.array([0.25, 30.0])
    vp = np.array([0.0, 10.0])
    out = FB.arm_volumes(vs, vc, vp)
    assert np.array_equal(out["R0"], vs) and np.array_equal(out["CV"], vc) and np.array_equal(out["C2"], vp)
    assert np.array_equal(out["BL25"], log_blend(vp, vc, 0.25))
    assert np.array_equal(out["BL50"], log_blend(vp, vc, 0.5))
    assert out["BL50"][1] == pytest.approx(np.sqrt(300.0))
    assert FB.W_C1 == 0.75 and FB.W_BL25 == 0.25 and FB.W_BL50 == 0.5


def test_unit_arms_refuse_non_finite_volumes_and_add_p4_only_when_asked():
    with pytest.raises(ValueError):
        FB.arm_volumes([1.0, np.nan], [1.0, 2.0], [1.0, 2.0])
    with pytest.raises(ValueError):
        FB.arm_volumes([1.0, 2.0], [np.inf, 2.0], [1.0, 2.0])
    vs, vc, vp = np.array([30.0, 90.0]), np.array([40.0, 100.0]), np.array([20.0, 80.0])
    assert "P4" not in FB.arm_volumes(vs, vc, vp)
    p4 = {"tau": 80.0, "k": 2}
    assert np.array_equal(FB.arm_volumes(vs, vc, vp, p4)["P4"], SP.apply("P4", p4, vs, vc, vp))


# ------------------------------------------------------------------ bands, statistics
def test_unit_bands_edges_go_to_the_upper_band():
    vt = np.array([0.0, 9.999, 10.0, 19.999, 20.0, 39.999, 40.0, 79.999, 80.0, 1000.0])
    assert FB.band_index(vt).tolist() == [0, 0, 1, 1, 2, 2, 3, 3, 4, 4]
    assert FB.band_labels(np.array([10.0, 80.0])).tolist() == ["10-20", ">=80"]
    assert FB.BIG_ML == 80.0 and FB.SMALL_ML == 10.0
    d = FB.add_strata(pd.DataFrame({"true_vol_ml": [9.0, 10.0, 80.0], "dual_path_plane": [0, 1, 1], "f_x_n_nbr": [0, 1, 2], "f_sl_dish_dz_mm": [5.0, 5.5, np.nan]}))
    assert d["band"].astype(str).tolist() == ["<10", "10-20", ">=80"]
    assert d["path"].tolist() == ["carve", "plane", "plane"]
    assert d["nbr"].tolist() == ["alone", "with neighbour", "with neighbour"]
    assert d["dish"].tolist() == ["at floor", "above floor", "missing"]


def test_unit_item_stats_inclusive_share_p90_and_signed():
    v = np.array([5.5, 6.0, 4.0])
    vt = np.array([5.0, 5.0, 5.0])
    s = FB.item_stats(v, vt)
    assert s["n"] == 3 and s["median_ape"] == pytest.approx(20.0) and s["median_signed"] == pytest.approx(10.0)
    assert s["share_ape_le_10"] == pytest.approx(1.0 / 3.0)                       # an APE of exactly 10 counts
    assert s["mean_ape"] == pytest.approx(50.0 / 3.0) and s["mean_signed"] == pytest.approx(10.0 / 3.0)
    assert s["p90_ape"] == pytest.approx(np.percentile([10.0, 20.0, 20.0], 90))
    v2 = np.array([1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 100.0])
    assert FB.item_stats(v2, np.ones(10))["p90_ape"] == pytest.approx(np.percentile(100.0 * (v2 - 1.0), 90))


def test_unit_arm_score_is_the_larger_of_the_two_tables():
    assert FB.arm_score([3.0, 7.0]) == 7.0
    assert FB.arm_score([9.0, 2.0]) == 9.0


def test_unit_plate_totals_are_ratios_of_sums_and_absolute():
    t = FB.plate_totals(["p1", "p1", "p2", "p3", "p3"], [15.0, 5.0, 7.0, 12.0, 4.0], [10.0, 10.0, 10.0, 10.0, 10.0])
    assert t["scene"].tolist() == ["p1", "p2", "p3"]
    assert t["ape"].tolist() == pytest.approx([0.0, 30.0, 20.0])                  # p1: items 50 % over and 50 % under cancel in the total
    assert t["signed"].tolist() == pytest.approx([0.0, -30.0, -20.0])             # an under-estimate has a positive APE and a negative signed error
    assert t["n_items"].tolist() == [2, 1, 2]
    assert t["v_sum"].tolist() == [20.0, 7.0, 16.0] and t["vt_sum"].tolist() == [20.0, 10.0, 20.0]


def test_unit_repeat_spread_is_the_largest_log_ratio_between_two_captures():
    w = np.array([[2.0, 4.0, 8.0], [10.0, 10.0, 10.0], [0.0, 2.0, 4.0], [4.0, 1.0, 2.0]])
    s = FB.repeat_spread(w)
    assert s[0] == pytest.approx(np.log(4.0))                        # ln 8 - ln 2
    assert s[1] == 0.0
    assert s[2] == pytest.approx(np.log(4.0))                        # the zero volume is floored at 1 mL: ln 4 - ln 1
    assert s[3] == pytest.approx(np.log(4.0))                        # largest ratio between non-adjacent captures
    assert np.isfinite(s).all()
    assert FB.repeat_spread(np.array([[3.0, 3.0, 12.0]]))[0] == pytest.approx(np.log(4.0))


def test_unit_repeat_table_keeps_items_found_in_all_captures_and_checks_the_truth():
    rows = []
    for scene in ("pa", "pb"):
        for cap, f in (("T2", 1.0), ("R2", 1.1), ("R3", 1.3)):
            for i in range(3):
                if scene == "pb" and i == 2 and cap == "R3":
                    continue                                          # item 2 of plate pb is missing in one capture
                vt = 10.0 * (i + 1)
                rows.append({"capture": cap, "scene": scene, "item_id": i, "family": f"f{i % 2}", "true_vol_ml": vt, "geom_vol_ml": vt * f, "dual_v_carve": vt * f * 1.2, "dual_v_plane": vt * f * 0.9})
    rep = pd.DataFrame(rows)
    summ, items = FB.repeat_table(rep, ["pa", "pb"], None, B=50)
    assert int(summ["n_items"].iloc[0]) == 5 and set(items["scene"]) == {"pa", "pb"}
    r0 = summ[summ["arm"] == "R0"].iloc[0]
    assert r0["median_spread_ln"] == pytest.approx(np.log(1.3))              # every item's captures differ by the factors 1, 1.1, 1.3
    c2 = summ[summ["arm"] == "C2"].iloc[0]
    assert c2["median_spread_ln"] == pytest.approx(np.log(1.3))
    bad = rep.copy()
    bad.loc[(bad["capture"] == "R2") & (bad["scene"] == "pa") & (bad["item_id"] == 0), "true_vol_ml"] = 99.0
    with pytest.raises(ValueError):
        FB.repeat_table(bad, ["pa", "pb"], None, B=20)


def test_unit_equivalent_thickness_is_ten_times_the_excess_over_the_footprint():
    assert FB.equivalent_thickness(12.0, 10.0, 4.0) == pytest.approx(5.0)
    assert FB.equivalent_thickness(8.0, 10.0, 4.0) == pytest.approx(-5.0)
    d = FB.add_strata(pd.DataFrame({"true_vol_ml": [10.0, 12.0, 100.0, 120.0], "f_footprint_cm2": [4.0, 4.0, 10.0, 10.0], "dual_path_plane": 0, "f_x_n_nbr": 0,
                                    "f_sl_dish_dz_mm": [5.0, 5.0, 6.0, np.nan]}))
    outs = {"C2": np.array([12.0, 12.0, 105.0, 130.0]), "CV": np.array([14.0, 14.0, 110.0, 140.0])}
    t = FB.thickness_table(d, outs)
    r = t[(t["band"] == "10-20") & (t["dish"] == "all") & (t["arm"] == "C2")].iloc[0]
    assert r["n"] == 2 and r["d_median_mm"] == pytest.approx(2.5)                # items (12 - 10) * 10 / 4 = 5 and (12 - 12) * 10 / 4 = 0: median 2.5
    assert r["d_q25_mm"] == pytest.approx(1.25) and r["d_q75_mm"] == pytest.approx(3.75)
    r = t[(t["band"] == ">=80") & (t["dish"] == "above floor") & (t["arm"] == "CV")].iloc[0]
    assert r["n"] == 1 and r["d_median_mm"] == pytest.approx(10.0)
    r = t[(t["band"] == ">=80") & (t["dish"] == "missing") & (t["arm"] == "C2")].iloc[0]
    assert r["n"] == 1 and r["d_median_mm"] == pytest.approx(10.0)
    assert t[(t["band"] == "all") & (t["dish"] == "all") & (t["arm"] == "C2")].iloc[0]["n"] == 4


# ------------------------------------------------------------------ HOLD
def test_unit_hold_split_excludes_the_hold_families_exactly():
    names = META.hold_list(REPO)
    assert len(names) == 11 and "Edamame" in names and "Cereal bars+Nutrition bars" in names
    fam = ["Edamame", "Kiwi", "Cereal bars+Nutrition bars", "edamame", "Peach", "Burrito", "Kiwi"]
    df = pd.DataFrame({"family": fam, "hold": [1 if f in names else 0 for f in fam], "x": range(7)})
    rest, hold = FB.split_hold(df, names)
    assert hold["family"].tolist() == ["Edamame", "Cereal bars+Nutrition bars", "Peach", "Burrito"]
    assert rest["family"].tolist() == ["Kiwi", "edamame", "Kiwi"]                   # a name that differs in case is not a HOLD family
    assert len(rest) + len(hold) == len(df) and not set(rest["family"]) & set(names)
    bad = df.copy()
    bad.loc[0, "hold"] = 0
    with pytest.raises(ValueError):
        FB.split_hold(bad, names)


def test_unit_the_rows_of_the_decision_never_hold_a_hold_family(tmp_path):
    # a hand-made slim file with the real cell counts is too large; the loader's own guard is checked on a frame instead
    df = pd.DataFrame({"family": ["Edamame", "Kiwi"], "hold": [1, 0]})
    rest, hold = FB.split_hold(df, ["Edamame"])
    assert rest["family"].tolist() == ["Kiwi"] and hold["family"].tolist() == ["Edamame"]


# ------------------------------------------------------------------ paired bootstrap
def test_unit_score_block_matches_a_reference_bootstrap_and_is_paired():
    fit = toy_fit()
    outs = FB.frame_arms(fit)
    B = 200
    sb = FB.score_block(fit, outs, (("C1", "R0"), ("C1", "C2")), B=B, seeds=(11, 22))
    for cluster, seed in (("family", 11), ("scene", 22)):
        lo, hi = ref_score_interval(fit, outs, "C1", "R0", cluster, seed, B)
        d = sb["diff"][cluster]["C1-R0"]
        assert d["lo"] == pytest.approx(lo, abs=1e-12) and d["hi"] == pytest.approx(hi, abs=1e-12)
        lo2, hi2 = ref_score_interval(fit, outs, "C1", "C2", cluster, seed, B)
        assert sb["diff"][cluster]["C1-C2"]["lo"] == pytest.approx(lo2, abs=1e-12) and sb["diff"][cluster]["C1-C2"]["hi"] == pytest.approx(hi2, abs=1e-12)
    assert sb["score"]["C1"] - sb["score"]["R0"] == pytest.approx(sb["diff"]["family"]["C1-R0"]["diff"])


def test_unit_the_same_draws_serve_both_arms_so_equal_arms_have_a_zero_interval():
    fit = toy_fit()
    v = fit["geom_vol_ml"].to_numpy(float)
    sb = FB.score_block(fit, {"X": v, "Y": v.copy()}, (("X", "Y"),), B=100, seeds=(3, 4))
    for cluster in ("family", "scene"):
        d = sb["diff"][cluster]["X-Y"]
        assert d["diff"] == 0.0 and d["lo"] == 0.0 and d["hi"] == 0.0


def test_unit_the_score_reads_the_two_t2_tables_and_takes_the_larger():
    fit = toy_fit()
    vt = fit["true_vol_ml"].to_numpy(float)
    m_ip = ((fit["capture"] == "T2") & (fit["sensor"] == "ip")).to_numpy()
    m_v3 = ((fit["capture"] == "T2") & (fit["sensor"] == "v3b")).to_numpy()
    m_t0 = (fit["capture"] == "T0").to_numpy()
    a = vt.copy()
    a[m_ip] = vt[m_ip] * 1.05                                         # median APE 5 on T2 / ip
    a[m_v3] = vt[m_v3] * 1.30                                         # median APE 30 on T2 / lidar_v3b
    a[m_t0] = vt[m_t0] * 3.0                                          # T0 rows are not part of the score
    b = vt.copy()
    b[m_ip] = vt[m_ip] * 1.40
    b[m_v3] = vt[m_v3] * 1.10
    sb = FB.score_block(fit, {"A": a, "B": b}, (("A", "B"),), B=20, seeds=(1, 2))
    assert sb["table_medians"]["A"]["T2/ip"] == pytest.approx(5.0) and sb["table_medians"]["A"]["T2/v3b"] == pytest.approx(30.0)
    assert sb["score"]["A"] == pytest.approx(30.0) and sb["score"]["B"] == pytest.approx(40.0)
    assert sb["diff"]["family"]["A-B"]["diff"] == pytest.approx(-10.0)
    assert sb["tables"] == ["T2/ip", "T2/v3b"]


def test_unit_seed_readout_counts_and_matches_the_reference():
    fit = toy_fit()
    outs = FB.frame_arms(fit)
    B = 100
    seeds = (5, 6, 7)
    df = FB.seed_readout(fit, outs, "family", seeds, B)
    assert df["seed"].tolist() == [5, 6, 7]
    for _, r in df.iterrows():
        lo, hi = ref_score_interval(fit, outs, "C1", "R0", "family", int(r["seed"]), B)
        assert r["lo"] == pytest.approx(lo, abs=1e-12) and r["hi"] == pytest.approx(hi, abs=1e-12)
        assert bool(r["upper_below_0"]) == bool(hi < 0) and bool(r["excludes_0"]) == bool(hi < 0 or lo > 0)
    c = FB.seed_counts(df)
    assert c["n_seeds"] == 3 and c["excludes_0"] + c["straddles_0"] == 3
    assert FB.SEEDS_100[0] == 20270001 and FB.SEEDS_100[-1] == 20270100 and len(FB.SEEDS_100) == 100
    assert (FB.SEED_FAMILY, FB.SEED_SCENE, FB.B_DEFAULT) == (20261204, 20261205, 10000)


def test_unit_interval_table_pairs_the_arms_and_reports_both_cluster_kinds():
    d = toy_fit()
    d = d[(d["capture"] == "T2") & (d["sensor"] == "ip")].reset_index(drop=True)
    d["unit"] = "toy"
    outs = FB.frame_arms(d)
    outs["C1"] = outs["R0"].copy()                                    # identical arms: every paired interval is exactly [0, 0]
    t = FB.interval_table(d, outs, ["unit"], B=60)
    c1 = t[t["arm"] == "C1"].iloc[0]
    for tag in ("fam", "scn"):
        assert c1["d_R0"] == 0.0 and c1[f"d_R0_{tag}_lo"] == 0.0 and c1[f"d_R0_{tag}_hi"] == 0.0
    r0 = t[t["arm"] == "R0"].iloc[0]
    assert r0["ape_scn_lo"] <= r0["ape_scn_hi"] and r0["ape_fam_lo"] <= r0["ape_fam_hi"]
    cv = t[t["arm"] == "CV"].iloc[0]
    assert np.isnan(cv["ape_fam_lo"])                                  # no interval for the read-out arms
    assert cv["d_median_vs_R0"] == pytest.approx(float(np.median(SP.ape(outs["CV"], d["true_vol_ml"]))) - float(np.median(SP.ape(outs["R0"], d["true_vol_ml"]))))


def test_unit_plates_table_groups_by_gate_path_and_pairs_the_arms():
    d = toy_fit()
    d = d[(d["capture"] == "T2") & (d["sensor"] == "ip")].reset_index(drop=True)
    outs = FB.frame_arms(d)
    outs["C1"] = outs["R0"].copy()
    t = FB.plates_table(d, outs, B=50)
    assert set(t["group"]) == {"all", "carve plates", "plane plates"}
    allr = t[(t["group"] == "all") & (t["arm"] == "R0")].iloc[0]
    assert allr["n_plates"] == d["scene"].nunique() and allr["n_items"] == len(d)
    tot = FB.plate_totals(d["scene"], outs["R0"], d["true_vol_ml"])
    assert allr["median_ape"] == pytest.approx(float(np.median(tot["ape"]))) and allr["median_signed"] == pytest.approx(float(np.median(tot["signed"])))
    c1 = t[(t["group"] == "all") & (t["arm"] == "C1")].iloc[0]
    assert c1["d_R0"] == 0.0 and c1["d_R0_scn_lo"] == 0.0 and c1["d_R0_scn_hi"] == 0.0
    n_plane = d.loc[d["dual_path_plane"] == 1, "scene"].nunique()
    assert t[(t["group"] == "plane plates") & (t["arm"] == "R0")].iloc[0]["n_plates"] == n_plane
    bad = d.copy()
    bad.loc[0, "dual_path_plane"] = 1 - int(bad.loc[0, "dual_path_plane"])
    with pytest.raises(ValueError):
        FB.plates_table(bad, FB.frame_arms(bad), B=10)


# ------------------------------------------------------------------ the rule
def _inp(**kw):
    inp = {"g4": {"c1": 8.0, "r0": 9.0}, "cond1": {"diff": -3.0, "lo": -4.0, "hi": -1.0},
           "big": {"ip": {"c1": 8.0, "r0": 8.0}, "v3b": {"c1": 7.0, "r0": 7.5}},
           "bias": {"ip": {"c1": -2.0, "r0": 3.0}, "v3b": {"c1": 1.0, "r0": -2.0}}}
    for k, v in kw.items():
        inp[k] = v
    return inp


def test_unit_rule_all_four_conditions_pass():
    r = FB.evaluate_rule(_inp())
    assert r["carries_over"] and r["failing"] == [] and r["sentence"] == "C1 carries over to plates."
    assert r["cond1"]["pass"] and r["cond2"]["pass"] and r["cond3"]["pass"] and r["cond4"]["pass"]
    assert "primary volume arm" in r["consequence"] and r["limit_sentence"] == "the only weighed real foods do not support the blend over the shipped gate."


def test_unit_rule_g4_limit_is_inclusive_and_condition_two_follows_it():
    ok = FB.evaluate_rule(_inp(g4={"c1": 10.0, "r0": 9.0}))
    assert ok["q1"]["diff"] == 1.0 and ok["q1"]["pass"] and ok["cond2"]["pass"]
    bad = FB.evaluate_rule(_inp(g4={"c1": 10.000001, "r0": 9.0}))
    assert not bad["q1"]["pass"] and not bad["cond2"]["pass"] and bad["failing"] == [2] and not bad["carries_over"]
    assert "condition 2" in bad["sentence"] and "secondary arm" in bad["consequence"]
    better = FB.evaluate_rule(_inp(g4={"c1": 5.0, "r0": 9.0}))
    assert better["q1"]["pass"]                                       # a large improvement is not "worse by more than 1.0"


def test_unit_rule_condition_one_needs_the_upper_end_below_zero_strictly():
    assert not FB.evaluate_rule(_inp(cond1={"diff": -2.0, "lo": -4.0, "hi": 0.0}))["cond1"]["pass"]
    assert FB.evaluate_rule(_inp(cond1={"diff": -2.0, "lo": -4.0, "hi": -1e-12}))["cond1"]["pass"]
    r = FB.evaluate_rule(_inp(cond1={"diff": 2.0, "lo": 1.0, "hi": 4.0}))
    assert not r["cond1"]["pass"] and r["failing"] == [1]                   # an interval above 0 is the wrong side
    r = FB.evaluate_rule(_inp(cond1={"diff": -2.0, "lo": -5.0, "hi": 0.5}))
    assert not r["cond1"]["pass"]


def test_unit_rule_condition_three_is_per_sensor_and_inclusive():
    assert FB.evaluate_rule(_inp(big={"ip": {"c1": 9.0, "r0": 8.0}, "v3b": {"c1": 7.0, "r0": 7.5}}))["cond3"]["pass"]
    r = FB.evaluate_rule(_inp(big={"ip": {"c1": 9.0001, "r0": 8.0}, "v3b": {"c1": 7.0, "r0": 7.5}}))
    assert not r["cond3"]["ip"]["pass"] and r["cond3"]["v3b"]["pass"] and not r["cond3"]["pass"] and r["failing"] == [3]
    r = FB.evaluate_rule(_inp(big={"ip": {"c1": 8.0, "r0": 8.0}, "v3b": {"c1": 9.0, "r0": 7.5}}))
    assert r["cond3"]["ip"]["pass"] and not r["cond3"]["v3b"]["pass"] and not r["cond3"]["pass"]
    assert FB.COND3_PP == 1.0 and FB.G4_PP == 1.0 and FB.BIG_ML == 80.0


def test_unit_rule_condition_four_compares_absolute_signed_medians_per_sensor():
    r = FB.evaluate_rule(_inp(bias={"ip": {"c1": -3.0, "r0": 2.0}, "v3b": {"c1": 1.0, "r0": -2.0}}))
    assert not r["cond4"]["ip"]["pass"] and r["cond4"]["v3b"]["pass"] and not r["cond4"]["pass"] and r["failing"] == [4]
    r = FB.evaluate_rule(_inp(bias={"ip": {"c1": 1.0, "r0": -4.0}, "v3b": {"c1": -2.0, "r0": -2.0}}))
    assert r["cond4"]["ip"]["pass"] and r["cond4"]["v3b"]["pass"] and r["cond4"]["pass"]          # +1 is nearer 0 than -4; equal magnitudes pass
    r = FB.evaluate_rule(_inp(bias={"ip": {"c1": -4.0, "r0": 5.0}, "v3b": {"c1": 2.0, "r0": -5.0}}))
    assert r["cond4"]["pass"]


def test_unit_rule_reports_the_absolute_bound_next_to_condition_four():
    r = FB.evaluate_rule(_inp(bias={"ip": {"c1": -5.0, "r0": 8.0}, "v3b": {"c1": 5.0001, "r0": -9.0}}))
    assert r["cond4"]["pass"]                                                                         # nearer to 0 than R0 under both sensors
    assert r["cond4"]["ip"]["abs_bound_c1_pass"] and not r["cond4"]["v3b"]["abs_bound_c1_pass"] and not r["cond4"]["abs_bound_c1_pass"]
    assert not r["cond4"]["ip"]["abs_bound_r0_pass"] and r["cond4"]["abs_bound_limit"] == 5.0
    assert FB.evaluate_rule(_inp())["cond4"]["abs_bound_c1_pass"]


def test_unit_rule_names_every_failing_condition():
    r = FB.evaluate_rule(_inp(g4={"c1": 12.0, "r0": 9.0}, cond1={"diff": -1.0, "lo": -2.0, "hi": 0.3}, bias={"ip": {"c1": 9.0, "r0": 1.0}, "v3b": {"c1": 1.0, "r0": 1.0}}))
    assert r["failing"] == [1, 2, 4] and "condition 1, condition 2, condition 4" in r["sentence"]


def test_unit_h_layer_reading_is_mechanical():
    ape = {"10-20": 20.0, "20-40": 15.0, "40-80": 10.0}
    a = FB.h_layer_reading({"10-20": 2.0, "20-40": 2.5, "40-80": 2.9}, ape)
    assert a["flat"] and not a["grows"] and a["ape_falls"] and a["ratio_max_over_min"] == pytest.approx(1.45)
    b = FB.h_layer_reading({"10-20": 2.0, "20-40": 2.0, "40-80": 3.2}, ape)
    assert not b["flat"] and b["grows"]
    c = FB.h_layer_reading({"10-20": 2.0, "20-40": 1.0, "40-80": -0.5}, ape)
    assert not c["flat"] and not c["grows"] and not c["all_positive"]
    d = FB.h_layer_reading({"10-20": 2.0, "20-40": 2.0, "40-80": 2.0}, {"10-20": 10.0, "20-40": 15.0, "40-80": 20.0})
    assert d["flat"] and not d["ape_falls"]
    assert FB.H_RATIO_MAX == 1.5


# ------------------------------------------------------------------ declaration, refusals, comparison, blocks
def test_unit_declaration_block_and_hash():
    doc = "# title\n\nsentence\n\n## 0. Declaration (x)\n\ntext\n\n## 1. Next\n\nbody\n"
    assert FB.declaration_block(doc) == "## 0. Declaration (x)\n\ntext\n"
    only = "# t\n\n## 0. Declaration (x)\n\ntext\n"
    assert FB.declaration_block(only) == "## 0. Declaration (x)\n\ntext\n"
    assert not FB.declaration_ok(doc)
    assert not FB.declaration_ok("no section zero here")
    assert FB.DECL_SHA256 == DECL_SHA


def test_data_the_document_carries_the_declaration_byte_for_byte():
    doc = (REPO / "docs/FULL_PLATES.md").read_text()
    assert FB.declaration_ok(doc)
    assert hashlib.sha256(FB.declaration_block(doc).encode()).hexdigest() == DECL_SHA
    assert doc.startswith("# FULL_PLATES: the owner's blend carried from single foods to full plates (track MAIN/fullplates)\n")
    ex = FB.declared_expectations(doc)
    assert sorted(ex) == list("abcdef") and ex["a"].startswith("G4 passes")
    mutated = doc.replace("Edamame", "edamame", 1) if "Edamame" in doc else doc.replace("C1", "C3", 1)
    assert not FB.declaration_ok(mutated)


def _tmp_repo(tmp_path):
    def git(*a):
        return subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@t", *a], capture_output=True, text=True, check=True)
    git("init", "-q")
    return git


def test_unit_uncommitted_reports_untracked_and_changed_files(tmp_path):
    git = _tmp_repo(tmp_path)
    (tmp_path / "a.txt").write_text("a")
    (tmp_path / "b.txt").write_text("b")
    git("add", "a.txt", "b.txt")
    git("commit", "-q", "-m", "x")
    (tmp_path / "b.txt").write_text("b2")
    (tmp_path / "c.txt").write_text("c")
    assert FB.uncommitted([tmp_path / "a.txt"], tmp_path) == []
    assert FB.uncommitted([tmp_path / "b.txt"], tmp_path) == ["b.txt (changed since HEAD)"]
    assert FB.uncommitted([tmp_path / "c.txt"], tmp_path) == ["c.txt (not tracked)"]


def test_unit_the_identity_gate_comes_before_any_c1_number(tmp_path):
    git = _tmp_repo(tmp_path)
    out = tmp_path / "res"
    out.mkdir()
    with pytest.raises(SystemExit):
        FB.require_identity(out, tmp_path)                                             # no identity.json
    (out / "identity.json").write_text(json.dumps({"all_equal": False}))
    git("add", "res/identity.json")
    git("commit", "-q", "-m", "x")
    with pytest.raises(SystemExit):
        FB.require_identity(out, tmp_path)                                             # a number was not reproduced
    (out / "identity.json").write_text(json.dumps({"all_equal": True}))
    with pytest.raises(SystemExit):
        FB.require_identity(out, tmp_path)                                             # passed but not committed
    git("add", "res/identity.json")
    git("commit", "-q", "-m", "y")
    assert FB.require_identity(out, tmp_path)["all_equal"] is True


def test_unit_compare_published_uses_a_tolerance_and_reports_the_floor_effect():
    pub = pd.DataFrame({"policy": ["P0", "P1"], "median_ape": [10.0, 5.0], "mean_ape": [12.0, np.nan]})
    rec = pd.DataFrame({"policy": ["P0", "P1"], "median_ape": [10.0 + 1e-12, 5.1], "mean_ape": [12.0, 3.0]})
    unf = pd.DataFrame({"policy": ["P0", "P1"], "median_ape": [10.0, 5.1], "mean_ape": [12.5, 3.0]})
    r = FB.compare_published(pub, rec, unf, ["policy"], ["median_ape", "mean_ape"], "t", True)
    by = {(x["key"], x["column"]): x for x in r}
    assert by[("P0", "median_ape")]["equal"] and not by[("P1", "median_ape")]["equal"]
    assert ("P1", "mean_ape") not in by                                                 # a blank published cell is skipped
    assert by[("P0", "mean_ape")]["floor_changes"] and not by[("P0", "median_ape")]["floor_changes"]
    assert by[("P1", "median_ape")]["equal_2dp"] is False and by[("P0", "median_ape")]["equal_2dp"] is True


def test_unit_blocks_are_pasted_verbatim_and_a_missing_block_is_an_error():
    b = FB.block("alpha", "| a |\n|---|\n| 1 |")
    assert b == "<!-- block: alpha -->\n| a |\n|---|\n| 1 |\n<!-- end: alpha -->\n"
    doc = "intro\n\n<!-- block: alpha -->\n<!-- end: alpha -->\n\nouter\n"
    out = FB.paste_blocks(doc, {"alpha": b})
    assert b in out and out.startswith("intro\n\n") and out.endswith("\nouter\n")
    assert FB.parse_blocks(out) == {"alpha": b}
    with pytest.raises(KeyError):
        FB.paste_blocks(doc, {})
    assert FB.paste_blocks(out, {"alpha": b}) == out                                   # pasting again changes nothing


# ------------------------------------------------------------------ the committed rows (data tests)
def test_data_row_counts_per_cell_match_the_inventory():
    rows = FB.load_rows(OUT / "rows_slim.csv.gz")
    exp = {"D_T0_ip": 66, "D_T2_ip": 66, "C_T2_ip": 381, "C_R2_ip": 371, "C_R3_ip": 372, "A_T0_ip": 1209, "A_T2_ip": 1208, "A_T2_v3b": 1207, "B_T0_ip": 397, "B_T2_ip": 397, "B_T0_v3b": 397, "B_T2_v3b": 397}
    assert {c: v["collected"] for c, v in rows.summary["cells"].items()} == exp
    assert {c: v["usable"] + v["hold"] for c, v in rows.summary["cells"].items()} == exp
    assert rows.summary["rows_collected"] == 6468 and rows.summary["rows_usable"] + rows.summary["rows_hold_family"] == 6468


def test_data_the_fit_rows_exclude_exactly_the_eleven_hold_families():
    names = set(META.hold_list(REPO))
    raw = FB.read_slim(OUT / "rows_slim.csv.gz")
    rows = FB.load_rows(OUT / "rows_slim.csv.gz")
    assert len(names) == 11 and names <= set(raw["family"])
    assert not set(rows.df["family"]) & names and not set(rows.fit["family"]) & names
    in_hold = raw["family"].isin(names)
    assert int(in_hold.sum()) == rows.summary["rows_hold_family"] == 1541
    assert set(raw.loc[in_hold, "set"]) == {"A", "D"}                                  # HOLD items sit in the sealed set and one older plate
    assert (raw.loc[in_hold, "hold"] == 1).all() and (raw.loc[~in_hold, "hold"] == 0).all()
    assert len(rows.fit) == 3673 and set(rows.fit["set"]) == {"A", "B"} and rows.summary["fit_families"] == 45
    assert rows.hold is None                                                           # the HOLD rows are not loaded unless the HOLD stage asks
    held = FB.load_rows(OUT / "rows_slim.csv.gz", keep_hold=True).hold
    assert len(held) == 1541 and set(held["family"]) <= names


def test_data_the_fit_rows_hash_equals_the_published_selection_hash():
    from eval import size_policy_run as RUN
    rows = FB.load_rows(OUT / "rows_slim.csv.gz")
    sel = json.loads((REPO / "results/sizepolicy/selection.json").read_text())
    assert RUN.fit_rows_sha256(rows.fit) == sel["provenance"]["fit_rows_sha256"]


def test_data_sources_json_names_the_inputs_and_the_slim_file():
    src = json.loads((OUT / "SOURCES.json").read_text())
    assert src["sources"]["ACD_items.csv"]["rows"] == 4880 and src["sources"]["B_items.csv"]["rows"] == 1588
    assert src["sources"]["ACD_items.csv"]["columns"] == 177
    for v in src["sources"].values():
        assert len(v["sha256"]) == 64
    assert src["slim"]["rows"] == 6468
    assert hashlib.sha256((OUT / "rows_slim.csv.gz").read_bytes()).hexdigest() == src["slim"]["sha256"]
    raw = FB.read_slim(OUT / "rows_slim.csv.gz")
    assert hashlib.sha256(raw[list(FB.SLIM_COLS)].to_csv(index=False).encode()).hexdigest() == src["slim"]["csv_sha256"]
    assert len(src["hold_families"]) == 11
    assert src["checks"]["geom_vol_equals_dual_v_stock"] and src["checks"]["rows_per_cell"]["A_T2_v3b"] == 1207


def test_data_no_scene_of_the_forbidden_range_is_in_the_rows():
    from eval.voldial_common import forbidden_scene
    raw = FB.read_slim(OUT / "rows_slim.csv.gz")
    assert not any(forbidden_scene(s) for s in set(raw["scene"]))


def test_data_units_and_arms_on_the_real_rows():
    rows = FB.load_rows(OUT / "rows_slim.csv.gz")
    assert len(rows.units["FIT_T2_ip"]) == 695 + 397 and len(rows.units["FIT_T2_v3b"]) == 695 + 397
    assert len(rows.units["FIT_T0_ip"]) == 695 + 397 and len(rows.units["FIT_T0_v3b"]) == 397
    d = rows.units["C_T2_ip"]
    outs = FB.unit_arms("C_T2_ip", d)
    assert set(outs) == {"R0", "CV", "C2", "C1", "BL25", "BL50", "P4"}
    assert "P4" not in FB.unit_arms("FIT_T2_ip", rows.units["FIT_T2_ip"])
    assert np.array_equal(outs["C1"], log_blend(d["dual_v_plane"].to_numpy(float), d["dual_v_carve"].to_numpy(float), 0.75))
    assert np.array_equal(outs["R0"], d["geom_vol_ml"].to_numpy(float))
