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
    i = doc.index("## 0. Declaration")
    assert not FB.declaration_ok(doc[:i] + doc[i:].replace("C1", "C3", 1))                 # one changed character inside section 0 is detected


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


# ------------------------------------------------------------------ the numbers of the rule from rows (core_numbers), expectations, rendering, refusals of the HOLD stage
def tiny_core_frames():
    """toy_fit with the true volumes of four T2 / iphone_v2 items set to 9.99, 10, 79.99 and 80 mL (the band edges) and every other T2 row at 50 mL; stock volumes are fixed factors of the truth."""
    fit = toy_fit(n_scenes=8, seed=3)
    t2 = (fit["capture"] == "T2").to_numpy()
    ip = ((fit["capture"] == "T2") & (fit["sensor"] == "ip")).to_numpy()
    fit.loc[t2, "true_vol_ml"] = 50.0
    idx = list(fit.index[ip][:4])
    for i, v in zip(idx, (9.99, 10.0, 79.99, 80.0)):
        fit.loc[i, "true_vol_ml"] = v
    fit["geom_vol_ml"] = fit["true_vol_ml"] * 1.10
    fit["dual_v_carve"] = fit["true_vol_ml"] * 1.20
    fit["dual_v_plane"] = fit["true_vol_ml"] * 0.90
    val = fit[(fit["capture"] == "T2") & (fit["sensor"] == "ip")].reset_index(drop=True).copy()
    return fit, val, idx


def test_unit_core_numbers_use_the_t2_rows_and_put_the_edges_in_the_upper_band():
    fit, val, idx = tiny_core_frames()
    t0 = (fit["capture"] == "T0").to_numpy()
    fit.loc[t0, "geom_vol_ml"] = fit.loc[t0, "true_vol_ml"] * 7.0                 # T0 rows must not enter any number
    c = FB.core_numbers(fit, val, B=20)
    assert c["big"]["ip"]["n"] == 1 and c["small"]["ip"]["n"] == 1                 # 80 mL counts as big, 10 mL does not count as small
    assert c["big"]["ip"]["R0"] == pytest.approx(10.0) and c["big"]["ip"]["CV"] == pytest.approx(20.0) and c["big"]["ip"]["C2"] == pytest.approx(10.0)
    assert c["small"]["ip"]["R0"] == pytest.approx(10.0)
    assert c["big"]["v3b"]["n"] == 0 and c["small"]["v3b"]["n"] == 0                      # the other sensor model has no item at the edges: nothing is borrowed from T2 / iphone_v2
    m_ip = ((fit["capture"] == "T2") & (fit["sensor"] == "ip")).to_numpy()
    assert c["n_t2_rows"]["ip"] == int(m_ip.sum())
    assert c["bias"]["ip"]["R0"] == pytest.approx(10.0) and c["bias"]["ip"]["C2"] == pytest.approx(-10.0) and c["bias"]["ip"]["CV"] == pytest.approx(20.0)
    sc = c["score"]
    assert sc["score"]["R0"] == pytest.approx(10.0) and sc["table_medians"]["R0"]["T2/ip"] == pytest.approx(10.0)       # T0 rows (x 7) are not in the score
    assert c["g4"]["R0"]["n"] == len(val) and c["g4"]["R0"]["median_ape"] == pytest.approx(10.0) and c["g4"]["C2"]["median_signed"] == pytest.approx(-10.0)
    assert set(c["g4"]) == {"R0", "CV", "C2", "C1", "BL25", "BL50"}
    c4 = FB.core_numbers(fit, val, B=20, p4={"tau": 80.0, "k": 2})
    assert "P4" in c4["g4"]


def test_unit_core_numbers_signed_median_keeps_the_sign():
    fit, val, idx = tiny_core_frames()
    fit["geom_vol_ml"] = fit["true_vol_ml"] * 0.70
    c = FB.core_numbers(fit, val, B=10)
    assert c["bias"]["ip"]["R0"] == pytest.approx(-30.0) and c["big"]["ip"]["R0"] == pytest.approx(30.0)


def _exp_inputs(c1_val=8.5, signed=-3.0, score=13.0, diff=-3.5, hi=-1.0, small=((140.0, 150.0), (100.5, 101.0)), big=((8.0, 8.5), (7.0, 7.6)), bias=((-2.0, 3.0), (1.0, -2.0))):
    core = {"g4": {"C1": {"median_ape": c1_val, "median_signed": signed}, "R0": {"median_ape": 9.0}},
            "score": {"score": {"C1": score}, "diff": {"family": {"C1-R0": {"diff": diff, "lo": diff - 1.0, "hi": hi}}}},
            "small": {s: {"R0": small[i][0], "C1": small[i][1]} for i, s in enumerate(("ip", "v3b"))},
            "big": {s: {"R0": big[i][0], "C1": big[i][1]} for i, s in enumerate(("ip", "v3b"))},
            "bias": {s: {"R0": bias[i][1], "C1": bias[i][0]} for i, s in enumerate(("ip", "v3b"))}}
    inp = {"g4": {"c1": c1_val, "r0": 9.0}, "cond1": {"diff": diff, "lo": diff - 1.0, "hi": hi},
           "big": {s: {"c1": big[i][1], "r0": big[i][0]} for i, s in enumerate(("ip", "v3b"))}, "bias": {s: {"c1": bias[i][0], "r0": bias[i][1]} for i, s in enumerate(("ip", "v3b"))}}
    return core, FB.evaluate_rule(inp)


def _rd(flats):
    return {k: {"flat": f, "all_positive": True, "d": [2.0, 2.2, 2.4], "ratio_max_over_min": 1.2 if f else 2.0} for k, f in zip(("ip/C2", "ip/CV", "v3b/C2", "v3b/CV"), flats)}


def test_unit_expectations_a_to_f_follow_the_declared_ranges():
    texts = {k: k for k in "abcdef"}
    core, rule = _exp_inputs()
    e = {x["id"]: x for x in FB.expectations(core, rule, {}, _rd([True] * 4), texts)}
    assert [e[k]["held"] for k in "abcdef"] == [True, True, True, True, False, True]            # (e) fails here: the absolute bound holds under both sensor models
    # (a): range of C1 and of the signed median, and G4
    core, rule = _exp_inputs(c1_val=9.6)
    assert [x for x in FB.expectations(core, rule, {}, _rd([True] * 4), texts) if x["id"] == "a"][0]["held"] is False
    core, rule = _exp_inputs(signed=-7.0)
    assert [x for x in FB.expectations(core, rule, {}, _rd([True] * 4), texts) if x["id"] == "a"][0]["held"] is False
    core, rule = _exp_inputs(c1_val=10.5)
    assert [x for x in FB.expectations(core, rule, {}, _rd([True] * 4), texts) if x["id"] == "a"][0]["held"] is False
    # (b): the score range, the difference range, the interval
    for kw in ({"score": 11.9}, {"score": 14.6}, {"diff": -5.0}, {"diff": -2.0}, {"hi": 0.0}):
        core, rule = _exp_inputs(**kw)
        assert [x for x in FB.expectations(core, rule, {}, _rd([True] * 4), texts) if x["id"] == "b"][0]["held"] is False, kw
    # (c): below 10 mL C1 no better than R0, both above 100 percent
    for kw in ({"small": ((140.0, 120.0), (100.5, 101.0))}, {"small": ((90.0, 150.0), (100.5, 101.0))}, {"small": ((140.0, 150.0), (100.5, 99.0))}):
        core, rule = _exp_inputs(**kw)
        assert [x for x in FB.expectations(core, rule, {}, _rd([True] * 4), texts) if x["id"] == "c"][0]["held"] is False, kw
    # (d): within one point of R0 at 80 mL and above, in both directions
    for kw in ({"big": ((8.0, 6.9), (7.0, 7.6))}, {"big": ((8.0, 8.5), (7.0, 8.2))}):
        core, rule = _exp_inputs(**kw)
        assert [x for x in FB.expectations(core, rule, {}, _rd([True] * 4), texts) if x["id"] == "d"][0]["held"] is False, kw
    # (e): condition 4 holds and the absolute bound fails under at least one sensor model
    core, rule = _exp_inputs(bias=((-6.0, 9.0), (1.0, -2.0)))
    assert [x for x in FB.expectations(core, rule, {}, _rd([True] * 4), texts) if x["id"] == "e"][0]["held"] is True
    core, rule = _exp_inputs(bias=((-2.0, 9.0), (1.0, -2.0)))
    assert [x for x in FB.expectations(core, rule, {}, _rd([True] * 4), texts) if x["id"] == "e"][0]["held"] is False         # the bound holds everywhere
    core, rule = _exp_inputs(bias=((-6.0, 3.0), (1.0, -2.0)))
    assert [x for x in FB.expectations(core, rule, {}, _rd([True] * 4), texts) if x["id"] == "e"][0]["held"] is False         # condition 4 fails
    # (f): flat in all, none, some of the four cases
    core, rule = _exp_inputs()
    f = lambda flats: [x for x in FB.expectations(core, rule, {}, _rd(flats), texts) if x["id"] == "f"][0]["held"]       # noqa: E731
    assert f([True] * 4) is True and f([False] * 4) is False and f([True, False, True, True]) == "mixed"


def test_unit_the_decision_block_renders_the_rule_and_the_limit_sentence():
    core, rule = _exp_inputs()
    counts = {k: {"n_seeds": 100, "upper_below_0": 97, "excludes_0": 97, "lower_above_0": 0, "straddles_0": 3, "hi_min": -2.0, "hi_max": 0.4, "lo_min": -5.0, "lo_max": -3.0} for k in ("family", "scene")}
    exps = FB.expectations(core, rule, counts, _rd([True] * 4), {k: f"text {k}" for k in "abcdef"})
    text = FB.render_decision(rule, counts, exps)
    blocks = FB.parse_blocks(text)
    assert set(blocks) == {"decision", "expectations"}
    assert rule["sentence"] in blocks["decision"] and FB.LIMIT_SENTENCE in blocks["decision"] and "97 of 100" in blocks["decision"]
    assert "held" in blocks["expectations"] and "text a" in blocks["expectations"]


def test_unit_q4_readings_label_flat_growing_and_other_cases():
    rows = []
    spec = {("ip", "C2"): ({"<10": 2.0, "10-20": 2.0, "20-40": 2.2, "40-80": 2.4, ">=80": 2.0}, {"10-20": 20.0, "40-80": 10.0}),
            ("ip", "CV"): ({"<10": 2.0, "10-20": 2.0, "20-40": 3.0, "40-80": 4.0, ">=80": 5.0}, {"10-20": 20.0, "40-80": 18.0}),
            ("v3b", "C2"): ({"<10": 2.0, "10-20": 1.0, "20-40": 0.0, "40-80": -1.0, ">=80": -2.0}, {"10-20": 20.0, "40-80": 10.0}),
            ("v3b", "CV"): ({"<10": 2.0, "10-20": 2.0, "20-40": 2.0, "40-80": 2.0, ">=80": 2.0}, {"10-20": 10.0, "40-80": 20.0})}
    for (sen, arm), (d, ape) in spec.items():
        for b, v in d.items():
            rows.append({"sensor": sen, "arm": arm, "dish": "all", "band": b, "d_median_mm": v, "median_ape_pct": ape.get(b, 15.0)})
    rd = FB.q4_readings(pd.DataFrame(rows))
    assert rd["ip/C2"]["reading"] == "H-layer" and rd["ip/CV"]["reading"] == "closer to a factor"
    assert rd["v3b/C2"]["reading"] == "neither reading applies" and rd["v3b/CV"]["reading"] == "neither reading applies"
    assert rd["ip/C2"]["d_by_band"]["<10"] == 2.0
    block_text = FB.render_q4_reading(rd)
    assert "<!-- block: q4_reading -->" in block_text and "H-layer" in block_text


def test_unit_the_rendering_helpers_produce_tables_for_toy_intervals():
    d = toy_fit()
    d = d[(d["capture"] == "T2") & (d["sensor"] == "ip")].reset_index(drop=True)
    d["unit"] = "toy"
    d = FB.add_strata(d.assign(true_vol_ml=d["true_vol_ml"]))
    t = FB.interval_table(d, FB.frame_arms(d), ["unit", "band"], B=30)
    text = FB.render_strata(t, "toy", "band", "toy rows by band")
    assert "median APE (percent)" in text and "C1 minus R0" in text and "signed median (percent)" in text
    w = FB.wide(t, ["unit", "band"], "median_ape", ["R0", "C1"])
    assert list(w.columns) == ["unit", "band", "n", "R0", "C1"] and (w["n"] > 0).all()
    dr = FB.diff_rows(t, ["unit", "band"])
    assert "C1 - R0, family" in dr.columns and "C1 - C2, scene" in dr.columns
    cells = FB.interval_table(d, FB.frame_arms(d), ["unit"], B=30)
    blk = FB.render_cells(cells, ["toy"], "toy cell", "toy_cells")
    assert FB.parse_blocks(blk).keys() == {"toy_cells"} and "share of items with APE up to 10 percent" in blk


def test_unit_append_blocks_keeps_the_existing_blocks_and_refuses_a_clash(tmp_path):
    a, b = FB.block("one", "x"), FB.block("two", "y")
    p = tmp_path / "TABLES.md"
    p.write_text(FB.tables_md({"one": a}))
    before = p.read_text()
    FB.append_blocks(p, {"two": b})
    after = p.read_text()
    assert after.startswith(before.rstrip("\n")) and FB.parse_blocks(after) == {"one": a, "two": b}
    with pytest.raises(ValueError):
        FB.append_blocks(p, {"one": a})


def test_unit_the_hold_stage_refuses_before_the_decision_record_is_committed(tmp_path):
    git = _tmp_repo(tmp_path)
    out = tmp_path / "res"
    out.mkdir()
    doc = tmp_path / "doc.md"
    for n in ("decision.json", "core.json"):
        (out / n).write_text(json.dumps({"carries_over": False}))
    (out / "TABLES.md").write_text("tables")
    doc.write_text("## 3. Decision record\ntext\n")
    with pytest.raises(SystemExit):                                                    # nothing committed
        FB.hold_preconditions(out, tmp_path, doc)
    git("add", "res", "doc.md")
    git("commit", "-q", "-m", "decision")
    FB.hold_preconditions(out, tmp_path, doc)                                         # committed unchanged: allowed
    (out / "decision.json").write_text(json.dumps({"carries_over": True}))
    with pytest.raises(SystemExit):                                                    # changed after the commit
        FB.hold_preconditions(out, tmp_path, doc)
    git("checkout", "--", "res/decision.json")
    doc.write_text("no decision here\n")
    git("add", "doc.md")
    git("commit", "-q", "-m", "doc")
    with pytest.raises(SystemExit):                                                    # no section 3
        FB.hold_preconditions(out, tmp_path, doc)
    doc.write_text("## 3. Decision record\ntext\n")
    git("add", "doc.md")
    git("commit", "-q", "-m", "doc2")
    (out / "hold.json").write_text("{}")
    with pytest.raises(SystemExit):                                                    # the HOLD stage runs once
        FB.hold_preconditions(out, tmp_path, doc)
    (out / "hold.json").unlink()
    (out / "hold_cells.csv").write_text("x")
    with pytest.raises(SystemExit):
        FB.hold_preconditions(out, tmp_path, doc)


def test_unit_hold_blocks_render_from_toy_outputs():
    d = toy_fit()
    d = d[(d["capture"] == "T2")].reset_index(drop=True)
    d["unit"] = "A_T2_ip"
    d["name"] = "x"
    d = FB.add_strata(d)
    arms = FB.frame_arms(d)
    cells = FB.interval_table(d, arms, ["unit"], B=20)
    band = FB.interval_table(d, arms, ["unit", "band"], B=20)
    path = FB.interval_table(d, arms, ["unit", "path"], B=20)
    plates = FB.plates_table(d, arms, B=20)
    plates.insert(0, "unit", "A_T2_ip")
    th = FB.thickness_table(d, arms)
    th.insert(0, "sensor", "ip")
    th2 = th.copy()
    th2["sensor"] = "v3b"
    sb = FB.score_block(toy_fit(), FB.frame_arms(toy_fit()), FB.PAIRS, B=20)
    di = FB.d_item_table(d.iloc[:2].assign(celltag="D_T0_ip"), {a: o[:2] for a, o in arms.items()})
    rec = {"n_hold_items_by_cell": {"A_T2_ip": len(d)}, "n_hold_items_D": 1, "score": sb}
    cc = {"cells": cells, "band": band, "path": path, "plates": plates, "plates_all_items": plates, "thickness": pd.concat([th, th2]), "D_items": di}
    saved = FB.HOLD_CELLS
    try:
        FB.HOLD_CELLS = ("A_T2_ip",)
        blocks = FB.hold_blocks(rec, cc)
    finally:
        FB.HOLD_CELLS = saved
    assert set(blocks) >= {"hold_rows", "hold_cells", "hold_score", "hold_band", "hold_path", "hold_plates", "hold_plates_all_items", "hold_thickness", "hold_D_items"}
    assert "families not used for the decision" in blocks["hold_rows"] and "families not used for the decision" in blocks["hold_cells"]


def test_data_the_identity_record_reproduces_the_declared_numbers():
    j = json.loads((OUT / "identity.json").read_text())
    assert j["all_equal"] is True and j["rows_equal"] is True and j["n_equal_required"] == j["n_numbers_required"] > 0
    assert j["n_equal_2dp_required"] == j["n_numbers_required"] and j["extra_all_equal"] is True
    h = {(r["table"], r["key"], r["column"]): r for r in j["headline"]}
    want = {("validation_overall.csv", "T2/ip/P0", "median_ape"): 9.19, ("validation_overall.csv", "T2/ip/P0", "median_signed"): 2.40, ("validation_overall.csv", "T2/ip/P1", "median_ape"): 9.42,
            ("validation_overall.csv", "T2/ip/P1", "median_signed"): -6.74, ("scores.csv", "P0", "score"): 16.90, ("scores.csv", "P1", "score"): 12.70, ("scores.csv", "P1", "d_P0"): -4.20,
            ("scores.csv", "P1", "d_P0_fam_lo"): -5.74, ("scores.csv", "P1", "d_P0_fam_hi"): -2.20}
    for k, v in want.items():
        assert round(h[k]["published"], 2) == v and round(h[k]["recomputed"], 2) == v and h[k]["equal"], k
    assert all(r["equal"] for r in j["checks"] if r["required"])
    assert j["rows"]["fit_rows_sha256"]["equal"] and j["rows"]["fit_rows_sha256"]["recomputed"].startswith("5792ad2e")
    tables = {r["table"] for r in j["checks"] if r["required"]}
    assert tables == {"validation_overall.csv", "fit_by_band.csv", "scores.csv"}
    assert "floor" in j and isinstance(j["floor"]["changes_any_number"], bool)


def test_unit_the_sources_block_names_the_facts_of_sources_json():
    src = {"sources": {"A.csv": {"rows": 10, "columns": 5, "sha256": "ab" * 32}}, "slim": {"rows": 10, "columns": ["a", "b"], "sha256": "cd" * 32},
           "checks": {"rows": 10, "below_1_ml": {"geom_vol_ml": 1, "dual_v_carve": 2, "dual_v_plane": 3}, "dish_offset_missing": 4, "hold_rows_by_cell": {"A_T2_ip": 5}},
           "hold_families": ["Edamame", "Peach"], "meta_file_comparison": {"rows": 10, "family_differs": 6, "family_differs_by_cell": {"D_T0_ip": 6}, "hold_differs": 2, "hold_differs_by_cell": {"D_T0_ip": 2}}}
    text = FB.render_sources(src)
    assert FB.parse_blocks(text).keys() == {"sources"}
    for token in ("A.csv", "abababababababab", "stock 1, forced carve 2, plane 3", "missing): 4", "A_T2_ip 5", "Edamame, Peach", "differs from the family unit of the committed join: 6", "HOLD flag differs: 2"):
        assert token in text, token


def test_unit_allow_dirty_skips_only_the_commit_checks(tmp_path):
    git = _tmp_repo(tmp_path)
    out = tmp_path / "res"
    out.mkdir()
    (out / "identity.json").write_text(json.dumps({"all_equal": True}))              # written, not committed
    with pytest.raises(SystemExit):
        FB.require_identity(out, tmp_path)
    assert FB.require_identity(out, tmp_path, allow_dirty=True)["all_equal"] is True
    (out / "identity.json").write_text(json.dumps({"all_equal": False}))             # the gate itself is never skipped
    with pytest.raises(SystemExit):
        FB.require_identity(out, tmp_path, allow_dirty=True)
    outside = tmp_path.parent / "outside_identity.json"
    assert FB.uncommitted([outside], tmp_path) == [f"{outside} (outside the repository)"]
    del git


def test_unit_the_declaration_check_needs_the_planners_text_even_when_dirty(tmp_path):
    doc = tmp_path / "doc.md"
    doc.write_text("# t\n\n## 0. Declaration (x)\n\nnot the planner's text\n")
    with pytest.raises(SystemExit):
        FB.require_declaration(tmp_path, doc, allow_dirty=True)
    real = (REPO / "docs/FULL_PLATES.md")
    FB.require_declaration(REPO, real)                                                # the committed document passes


# ------------------------------------------------------------------ the interval tables against a reference bootstrap
def ref_median_draws(values, labels, seed, B):
    """Replicate medians of `values` under cluster draws default_rng(seed).integers(0, n, (B, n)) over the sorted distinct labels (SIZE_POLICY 0.7)."""
    labs = sorted(set(map(str, labels)))
    pos = {x: i for i, x in enumerate(labs)}
    n = len(labs)
    picks = np.random.default_rng(seed).integers(0, n, (B, n))
    li = np.array([pos[str(x)] for x in labels])
    values = np.asarray(values, float)
    return np.array([np.median(np.repeat(values, np.bincount(picks[k], minlength=n)[li])) for k in range(B)])


def test_unit_interval_table_matches_a_reference_bootstrap_with_the_declared_seeds():
    d = toy_fit()
    d = d[(d["capture"] == "T2") & (d["sensor"] == "ip")].reset_index(drop=True)
    d["unit"] = "toy"
    outs = FB.frame_arms(d)
    B = 60
    t = FB.interval_table(d, outs, ["unit"], B=B)
    vt = d["true_vol_ml"].to_numpy(float)
    e = {a: SP.ape(o, vt) for a, o in outs.items()}
    for tag, col, seed in (("scn", "scene", 20261205), ("fam", "family", 20261204)):
        rep = {a: ref_median_draws(e[a], d[col], seed, B) for a in ("R0", "C2", "C1")}
        r = t[t["arm"] == "R0"].iloc[0]
        assert r[f"ape_{tag}_lo"] == pytest.approx(float(np.percentile(rep["R0"], 2.5)), abs=1e-12) and r[f"ape_{tag}_hi"] == pytest.approx(float(np.percentile(rep["R0"], 97.5)), abs=1e-12)
        c = t[t["arm"] == "C1"].iloc[0]
        for ref in ("R0", "C2"):
            dd = rep["C1"] - rep[ref]
            assert c[f"d_{ref}_{tag}_lo"] == pytest.approx(float(np.percentile(dd, 2.5)), abs=1e-12) and c[f"d_{ref}_{tag}_hi"] == pytest.approx(float(np.percentile(dd, 97.5)), abs=1e-12)
            assert c[f"d_{ref}"] == pytest.approx(float(np.median(e["C1"]) - np.median(e[ref])))


def test_unit_plates_table_interval_matches_a_reference_bootstrap_over_plates():
    d = toy_fit()
    d = d[(d["capture"] == "T2") & (d["sensor"] == "ip")].reset_index(drop=True)
    outs = FB.frame_arms(d)
    B = 60
    t = FB.plates_table(d, outs, B=B)
    tot = {a: FB.plate_totals(d["scene"], o, d["true_vol_ml"]) for a, o in outs.items()}
    scenes = tot["R0"]["scene"].to_numpy()
    rep = {a: ref_median_draws(tot[a]["ape"].to_numpy(), scenes, 20261205, B) for a in ("R0", "C2", "C1")}
    r = t[(t["group"] == "all") & (t["arm"] == "R0")].iloc[0]
    assert r["ape_scn_lo"] == pytest.approx(float(np.percentile(rep["R0"], 2.5)), abs=1e-12) and r["ape_scn_hi"] == pytest.approx(float(np.percentile(rep["R0"], 97.5)), abs=1e-12)
    c = t[(t["group"] == "all") & (t["arm"] == "C1")].iloc[0]
    dd = rep["C1"] - rep["C2"]
    assert c["d_C2_scn_lo"] == pytest.approx(float(np.percentile(dd, 2.5)), abs=1e-12) and c["d_C2_scn_hi"] == pytest.approx(float(np.percentile(dd, 97.5)), abs=1e-12)


# ------------------------------------------------------------------ the HOLD stage end to end on hand-made rows (never on the real HOLD items before the decision record is committed)
def test_unit_the_hold_stage_runs_end_to_end_on_toy_rows_and_appends_its_blocks(tmp_path):
    names = ["Edamame", "Sushi", "Peach", "Burrito"]
    cell_of = {("T0", "ip"): "A_T0_ip", ("T2", "ip"): "A_T2_ip", ("T2", "v3b"): "A_T2_v3b"}
    base = toy_fit(n_scenes=8, seed=5)
    base = base[base.apply(lambda r: (r["capture"], r["sensor"]) in cell_of, axis=1)].reset_index(drop=True)
    base["celltag"] = [cell_of[(c, s)] for c, s in zip(base["capture"], base["sensor"])]
    base["set"] = "A"
    base["name"] = "food"
    base["family"] = [names[int(str(x)[1:]) % 4] for x in base["scene"]]
    hold = base.copy()
    fit_like = toy_fit(n_scenes=6, seed=9)
    fit_like = fit_like[fit_like.apply(lambda r: (r["capture"], r["sensor"]) in cell_of, axis=1)].reset_index(drop=True)
    fit_like["celltag"] = [cell_of[(c, s)] for c, s in zip(fit_like["capture"], fit_like["sensor"])]
    fit_like["set"] = "A"
    fit_like["name"] = "other"
    fit_like["scene"] = "z" + fit_like["scene"]
    fit_like["family"] = "Kiwi"
    drow = hold.iloc[[0]].copy()
    drow["set"], drow["celltag"], drow["scene"], drow["family"] = "D", "D_T0_ip", "sd01", "Peach"
    hold = pd.concat([hold, drow], ignore_index=True)
    rows = FB.Rows(FB.add_strata(fit_like), FB.add_strata(hold), {"cells": {}})
    out = tmp_path / "res"
    out.mkdir()
    (out / "identity.json").write_text(json.dumps({"all_equal": True}))
    (out / "decision.json").write_text(json.dumps({"carries_over": True}))
    (out / "core.json").write_text("{}")
    (out / "TABLES.md").write_text(FB.tables_md({"rows": FB.block("rows", "x")}))
    doc = tmp_path / "doc.md"
    real = (REPO / "docs/FULL_PLATES.md").read_text()
    doc.write_text(real.rstrip("\n") + "\n\n## 1. Identity gate\n\ntext\n\n## 3. Decision record\n\ntext\n")
    saved = (FB.HOLD_CELLS, FB.META.hold_list)
    FB.META.hold_list = lambda repo=None, expect=None: names
    try:
        rec = FB.stage_hold(rows, out, 20, allow_dirty=True, repo=tmp_path, doc=doc)
    finally:
        FB.META.hold_list = saved[1]
    assert rec["label"] == "families not used for the decision" and rec["n_hold_items_D"] == 1
    assert rec["n_hold_items_by_cell"] == {c: int((hold["celltag"] == c).sum()) for c in FB.HOLD_CELLS}
    for f in ("hold_cells", "hold_band", "hold_path", "hold_plates", "hold_plates_all_items", "hold_thickness", "hold_D_items"):
        assert (out / f"{f}.csv").exists(), f
    assert (out / "hold.json").exists()
    blocks = FB.parse_blocks((out / "TABLES.md").read_text())
    assert {"rows", "hold_rows", "hold_cells", "hold_score", "hold_band", "hold_path", "hold_plates", "hold_plates_all_items", "hold_thickness", "hold_D_items"} <= set(blocks)
    pa = pd.read_csv(out / "hold_plates_all_items.csv")
    ph = pd.read_csv(out / "hold_plates.csv")
    a2 = pa[(pa["unit"] == "A_T2_ip") & (pa["group"] == "all") & (pa["arm"] == "R0")].iloc[0]
    h2 = ph[(ph["unit"] == "A_T2_ip") & (ph["group"] == "all") & (ph["arm"] == "R0")].iloc[0]
    assert a2["n_items"] > h2["n_items"] and a2["n_plates"] > h2["n_plates"]                   # totals over all items include the FIT items of other plates
    with pytest.raises(SystemExit):                                                              # the HOLD stage runs once
        FB.stage_hold(rows, out, 20, allow_dirty=True, repo=tmp_path, doc=doc)


def test_unit_the_decision_tables_hold_no_pipe_inside_a_cell():
    core, rule = _exp_inputs()
    counts = {k: {"n_seeds": 100, "upper_below_0": 100, "excludes_0": 100, "lower_above_0": 0, "straddles_0": 0, "hi_min": -2.0, "hi_max": -1.0, "lo_min": -5.0, "lo_max": -3.0} for k in ("family", "scene")}
    rd = {"ip/C2": {"flat": False, "all_positive": False, "d": [1.0, 0.5, -0.5], "ratio_max_over_min": float("nan")}, "ip/CV": {"flat": True, "all_positive": True, "d": [2.0, 2.1, 2.2], "ratio_max_over_min": 1.1}}
    exps = FB.expectations(core, rule, counts, rd, {k: f"text {k}" for k in "abcdef"})
    text = FB.render_decision(rule, counts, exps)
    run = []
    for line in text.splitlines() + [""]:
        if line.startswith("|"):
            run.append(line)
        elif run:
            assert len({r.count("|") for r in run}) == 1, run                       # every row of a table has the cells of its header
            run = []
    e = [x for x in exps if x["id"] == "e"][0]
    assert "holds for C1 under both sensor models" in e["came_out"] and "no sensor model" not in e["came_out"]
    f = [e for e in exps if e["id"] == "f"][0]
    assert "max/min not defined" in f["came_out"] and "nan" not in f["came_out"]


# ------------------------------------------------------------------ the committed outputs: consistency of the files, the decision, the document (data tests)
def _git_added(path):
    r = subprocess.run(["git", "-C", str(REPO), "log", "--diff-filter=A", "--format=%H", "--", str(path)], capture_output=True, text=True)
    hs = r.stdout.split()
    return hs[-1] if r.returncode == 0 and hs else None


def _is_ancestor(a, b):
    return subprocess.run(["git", "-C", str(REPO), "merge-base", "--is-ancestor", a, b], capture_output=True).returncode == 0


def test_data_core_json_agrees_with_the_independent_tables():
    core = json.loads((OUT / "core.json").read_text())
    cells, band = pd.read_csv(OUT / "cells.csv"), pd.read_csv(OUT / "strata_band.csv")
    arms = ("R0", "CV", "C2", "C1", "BL25", "BL50")
    for sen in ("ip", "v3b"):
        unit = f"FIT_T2_{sen}"
        for a in arms:
            r = cells[(cells["unit"] == unit) & (cells["arm"] == a)].iloc[0]
            assert r["median_ape"] == pytest.approx(core["score"]["table_medians"][a][f"T2/{sen}"], abs=1e-9)
            assert r["median_signed"] == pytest.approx(core["bias"][sen][a], abs=1e-9) and int(r["n"]) == core["n_t2_rows"][sen]
            for label, store in ((">=80", "big"), ("<10", "small")):
                b = band[(band["unit"] == unit) & (band["band"] == label) & (band["arm"] == a)].iloc[0]
                assert b["median_ape"] == pytest.approx(core[store][sen][a], abs=1e-9) and int(b["n"]) == core[store][sen]["n"]
    for a, v in core["g4"].items():
        r = cells[(cells["unit"] == "C_T2_ip") & (cells["arm"] == a)].iloc[0]
        for k in ("median_ape", "median_signed", "mean_ape", "p90_ape", "share_ape_le_10"):
            assert r[k] == pytest.approx(v[k], abs=1e-9), (a, k)
    p4 = cells[(cells["unit"] == "C_T2_ip") & (cells["arm"] == "P4")].iloc[0]
    pub = pd.read_csv(REPO / "results/sizepolicy/validation_overall.csv")
    pub = pub[(pub["recipe"] == "all") & (pub["policy"] == "P4")].iloc[0]
    assert p4["median_ape"] == pytest.approx(pub["median_ape"], abs=1e-9) and p4["median_signed"] == pytest.approx(pub["median_signed"], abs=1e-9)   # P4 reproduces its published row
    r0 = cells[(cells["unit"] == "C_T2_ip") & (cells["arm"] == "R0")].iloc[0]
    assert r0["median_ape"] == pytest.approx(9.193518150464342, abs=1e-9)                # = the published P0 (the floor does not change this median)
    assert core["fit_rows_sha256"].startswith("5792ad2e") and core["n_fit_rows"] == 3673 and core["B"] == 10000


def test_data_decision_json_is_the_rule_applied_to_core_json():
    dec = json.loads((OUT / "decision.json").read_text())
    core = json.loads((OUT / "core.json").read_text())
    fam = core["score"]["diff"]["family"]["C1-R0"]
    inp = {"g4": {"c1": core["g4"]["C1"]["median_ape"], "r0": core["g4"]["R0"]["median_ape"]}, "cond1": {"diff": fam["diff"], "lo": fam["lo"], "hi": fam["hi"]},
           "big": {s: {"c1": core["big"][s]["C1"], "r0": core["big"][s]["R0"]} for s in ("ip", "v3b")}, "bias": {s: {"c1": core["bias"][s]["C1"], "r0": core["bias"][s]["R0"]} for s in ("ip", "v3b")}}
    rule = json.loads(json.dumps(FB.evaluate_rule(inp)))
    for k in ("q1", "cond1", "cond2", "cond3", "cond4", "carries_over", "failing", "sentence", "consequence", "limit_sentence"):
        assert dec[k] == rule[k], k
    assert dec["inputs"] == json.loads(json.dumps(inp))
    for cl in ("family", "scene"):
        sd = pd.read_csv(OUT / f"seeds_cond1_{cl}.csv")
        assert sd["seed"].tolist() == list(range(20270001, 20270101))
        assert dec["seeds_100"][cl] == json.loads(json.dumps(FB.seed_counts(sd)))
    assert dec["declaration_sha256"] == DECL_SHA and dec["B"] == 10000 and dec["fit_rows_sha256"] == core["fit_rows_sha256"]
    assert dec["limit_sentence"] == FB.LIMIT_SENTENCE and [e["id"] for e in dec["expectations"]] == list("abcdef")
    for f, sha in dec["inputs_sha256"].items():
        assert hashlib.sha256((OUT / f).read_bytes()).hexdigest() == sha, f


def test_data_the_document_contains_every_generated_block_byte_for_byte():
    doc = (REPO / "docs/FULL_PLATES.md").read_text()
    tables = (OUT / "TABLES.md").read_text()
    blocks = FB.parse_blocks(tables)
    assert len(blocks) >= 28
    if (OUT / "ADDENDUM.md").exists():                                                  # the addendum on set D lives in its own generated file
        blocks.update(FB.parse_blocks((OUT / "ADDENDUM.md").read_text()))
    for name, b in blocks.items():
        assert b in doc, name
    assert set(FB.parse_blocks(doc)) == set(blocks)
    assert FB.paste_blocks(doc, blocks) == doc                                          # the document is exactly what the paste stage makes of it


# The planner's verbatim texts in docs/FULL_PLATES.md. Each was pasted from a file of the planner that lives outside the repository (PLANNER_DIR), so the sha256 of the file is pinned here and
# the block of the document, cut from `start` up to (not including) `end`, has to hash to it: the block is the file, byte for byte, and cannot change silently.
# Section 6A of the document is the planner's note followed by one sentence of the worker (it starts with WORKER_6A, is not in the planner's file), so 6A is cut before that sentence.
PLANNER_DIR = Path("/home/nate/data/foodseg_main/fullplates")
WORKER_6A = "\nStage 3 starts here."
PLANNER_PARTS = {
    "0": ("DECL_STAGE1.md", "070a8eed147814fa7fc899805202a5b37baa37098e5a7032e81774a9416c0cbe", "## 0. Declaration", "\n## 1. "),                                         # DECL_STAGE1.md: section 0
    "6A": ("NOTE_INDEP_STAGE1.md", "5170492c913b3a0b262a386e0fc5e4ab64dde7f4f4425cf07114927bbc107ef2", "## 6A. Independent check of stage 1", WORKER_6A),              # NOTE_INDEP_STAGE1.md: 6A
    "7.1-7.8": ("DECL_STAGE3.md", "ea8479f8caca37a18ef5a591814aa3100fab915449cfcf6d56ecee155b85c9d5", "## 7. Stage 3, declaration", "\n### 7.9 "),                        # DECL_STAGE3.md: section 7 up to the end of 7.8
    "7.9": ("AMEND_STAGE3_A1.md", "555c62f8dcc301872df0a7f468a819abde20e74f3d709a1386365d8c863fbaf4", "### 7.9 ", "\n### 7.10 "),                                      # AMEND_STAGE3_A1.md: 7.9
    "7.10": ("NOTE_STAGE3_READINGS.md", "8837129675da3e166cdab755e6400e73e7ee2f8444a65e209815e4229f900e40", "### 7.10 ", "\n## 8. "),                                 # NOTE_STAGE3_READINGS.md: 7.10
}


def planner_block(doc: str, start: str, end: str) -> bytes:
    """The bytes of the document from the heading `start` up to the first `end` after it (the line break that `end` starts with belongs to the next part)."""
    a = doc.index(start)
    return doc[a:doc.index(end, a)].encode("utf-8")


def test_data_the_document_has_no_hand_typed_numbers_outside_section_zero():
    """Stage 1's own text has no number outside a generated block: the lines before section 0, sections 1 to 6 (up to the heading of 6A) and the worker's one sentence at the end of 6A.
    Out of scope, by design: section 0 (the planner's declaration) and everything the document received after section 6 from the planner, i.e. the texts 6A, 7, 7.9 and 7.10
    (pinned byte for byte by the next test), and stage 3's sections 8 to 13 (their own generated blocks, checked by tests/test_fullplates_layer.py)."""
    import re
    doc = (REPO / "docs/FULL_PLATES.md").read_text()
    i, j, k = doc.index("## 0. Declaration"), doc.index("\n## 1. "), doc.index("\n## 6A. ")
    w = doc.index(WORKER_6A, k)
    assert i < j < k < w < doc.index("\n## 7. ", w)
    rest = doc[:i] + doc[j:k] + doc[w:doc.index("\n## 7. ", w)]
    rest = FB.BLOCK_RE.sub("", rest)
    rest = re.sub(r"```.*?```", "", rest, flags=re.S)
    rest = re.sub(r"`[^`\n]*`", "", rest)
    text = "\n".join(line for line in rest.splitlines() if not line.startswith("#"))
    assert re.findall(r"(?<![\w.])\d+(?:[.,]\d+)+(?![\w])|(?<![\w.])\d{2,}(?![\w])", text) == []


def test_data_the_planners_verbatim_blocks_are_pinned_byte_for_byte():
    assert planner_block("## 0. Declaration (x)\n\nbody\n\n## 1. Next\nz\n", "## 0. Declaration", "\n## 1. ") == b"## 0. Declaration (x)\n\nbody\n"        # the cut itself
    with pytest.raises(ValueError):
        planner_block("## 0. Declaration (x)\n\nbody\n", "## 0. Declaration", "\n## 1. ")
    doc = (REPO / "docs/FULL_PLATES.md").read_text()
    assert len({sha for _, sha, _, _ in PLANNER_PARTS.values()}) == len(PLANNER_PARTS) == 5
    for tag, (fname, sha, start, end) in PLANNER_PARTS.items():
        block = planner_block(doc, start, end)
        assert hashlib.sha256(block).hexdigest() == sha, f"{tag}: the block of the document is not {fname} (sha256 {sha[:16]}); do not edit either side, report it"
        if (PLANNER_DIR / fname).exists():                                                  # the files are outside the repository: compared when this machine has them, the pin is checked anyway
            raw = (PLANNER_DIR / fname).read_bytes()
            assert hashlib.sha256(raw).hexdigest() == sha, f"{fname} on this machine is not the file that was pinned"
            assert block == raw, tag
    assert FB.DECL_SHA256 == PLANNER_PARTS["0"][1]                                           # the module's own pin of section 0 is the same hash


def test_data_the_document_has_the_declared_layout_the_result_sentence_and_the_limit_sentence():
    doc = (REPO / "docs/FULL_PLATES.md").read_text()
    dec = json.loads((OUT / "decision.json").read_text())
    heads = [h for h in ("## 0. Declaration", "## 1. Identity gate", "## 2. Results", "## 3. Decision record", "## 4. HOLD items", "## 5. Reproduce", "## 6. Not verified / limits")]
    pos = [doc.index(h) for h in heads]
    assert pos == sorted(pos)
    assert dec["sentence"] in doc and FB.LIMIT_SENTENCE in doc
    assert "families not used for the decision" in doc or "## 4. HOLD items" in doc
    for word in ("significant", "proves", "proven"):
        assert word not in doc[doc.index("\n## 1. "):].lower()


def test_data_the_commits_follow_the_order_of_the_brief():
    doc, ident, core, dec = (_git_added(p) for p in ("docs/FULL_PLATES.md", OUT / "identity.json", OUT / "core.json", OUT / "decision.json"))
    if not all((doc, ident, core, dec)):
        pytest.skip("the files are not committed with history in this checkout")
    assert _is_ancestor(doc, ident) and _is_ancestor(ident, core) and _is_ancestor(core, dec)         # declaration, identity gate, scoring, decision record
    if (OUT / "hold.json").exists():
        hold = _git_added(OUT / "hold.json")
        if hold:
            assert _is_ancestor(dec, hold) and dec != hold                                              # the HOLD items are scored after the decision record is committed


def test_unit_the_surprises_block_states_numbers_from_the_files_only():
    core, rule = _exp_inputs()
    d = toy_fit()
    d = d[(d["capture"] == "T2") & (d["sensor"] == "ip")].reset_index(drop=True)
    d["unit"] = "C_T2_ip"
    cells = FB.interval_table(d, FB.frame_arms(d), ["unit"], B=20)
    sb = FB.score_block(toy_fit(), FB.frame_arms(toy_fit()), FB.PAIRS, B=20)
    core = {**core, "score": sb, "small": {s: {"R0": 140.0, "C1": 150.0} for s in ("ip", "v3b")}, "big": {s: {"R0": 8.0, "C1": 6.0} for s in ("ip", "v3b")}}
    rep = pd.DataFrame({"arm": ["R0", "CV", "C2", "C1"], "median_spread_ln": [0.08, 0.07, 0.03, 0.04]})
    rd = {"ip/C2": {"reading": "neither reading applies"}, "ip/CV": {"reading": "H-layer"}}
    text = FB.render_surprises(core, rule, {"cells": cells, "repeat": rep}, rd)
    assert FB.parse_blocks(text).keys() == {"surprises"}
    low = "C2" if sb["score"]["C2"] < sb["score"]["C1"] else "C1"
    assert f"the lower score is that of {low}" in text and "lidar_v3b R0 140.0, C1 150.0" in text and "iphone_v2 -2.00" in text
    assert "R0 0.0800, CV 0.0700, C2 0.0300, C1 0.0400" in text and "ip/CV H-layer" in text


# ------------------------------------------------------------------ the addendum on the older plates (set D)
def test_unit_d_overlap_facts_count_family_units_not_names_and_split_the_hold_item():
    rows_ = []
    def add(celltag, set_, scene, item, name, family):
        rows_.append({"celltag": celltag, "set": set_, "scene": scene, "item_id": item, "name": name, "family": family})
    for c in ("D_T0_ip", "D_T2_ip"):
        add(c, "D", "d1", 0, "peach", "Peach")                   # HOLD family, shared with the sealed set
        add(c, "D", "d1", 1, "gyoza", "Gyoza")                   # shared with the sealed set, a FIT family
        add(c, "D", "d2", 0, "chicken wings", "Chicken+Wings")   # the unit differs from the name, shared
        add(c, "D", "d2", 1, "apple", "Apple")                   # shared with the train set only
        add(c, "D", "d3", 0, "egg", "Egg")                       # shared with neither
    for fam in ("Peach", "Gyoza", "Chicken+Wings", "Kiwi"):
        add("A_T2_ip", "A", "a1", 0, fam.lower(), fam)
    add("B_T2_ip", "B", "b1", 0, "apple", "Apple")
    raw = pd.DataFrame(rows_)
    core = {"n_fit_rows": 10, "g4": {"R0": {"n": 7}}}
    f = FB.d_overlap_facts(raw, ["Peach"], core)
    c0 = f["cells"]["D_T0_ip"]
    assert c0 == {"collected": 5, "hold_family_items": 1, "in_tables": 4, "in_sealed_units": 3, "in_sealed_units_hold": 1, "in_sealed_units_fit": 2, "in_train_units": 1}
    assert f["cells"]["D_T2_ip"] == c0
    assert f["d_units"] == 5 and f["sealed_units"] == 4
    assert f["shared_sealed_units"] == ["Chicken+Wings", "Gyoza", "Peach"] and f["shared_train_units"] == ["Apple"]
    assert f["names_in_shared_sealed_units"] == ["chicken wings", "gyoza", "peach"]
    assert [h["name"] for h in f["hold_items"]] == ["peach", "peach"]
    assert f["n_fit_rows"] == 10 and f["n_validation_rows"] == 7 and f["fit_sets"] == ["A", "B"] and f["validation_set"] == "C"
    f2 = FB.d_overlap_facts(raw, ["peach"], core)                  # a lower-case name is not the family unit: the HOLD item is not seen
    assert f2["cells"]["D_T0_ip"]["hold_family_items"] == 0
    text = FB.render_addendum_d(f, "STAMP")
    assert FB.parse_blocks(text).keys() == {"addendum_D"} and "STAMP" in text and "Set D enters none" in text and "plate d1, item 0, name peach, family unit Peach" in text


def test_data_the_older_plates_tables_hold_no_hold_family_item_and_enter_no_condition():
    rows = FB.load_rows(OUT / "rows_slim.csv.gz")
    for c in ("D_T0_ip", "D_T2_ip"):
        d = rows.units[c]
        assert len(d) == 65 and "peach" not in set(d["name"]) and "Peach" not in set(d["family"])
        assert rows.summary["cells"][c]["collected"] == 66 and rows.summary["cells"][c]["hold"] == 1
    cells = pd.read_csv(OUT / "cells.csv")
    assert cells[cells["unit"].isin(["D_T0_ip", "D_T2_ip"])]["n"].unique().tolist() == [65]
    assert set(rows.fit["set"]) == {"A", "B"} and set(rows.units["C_T2_ip"]["set"]) == {"C"}                 # the rows of the conditions: FIT rows (A, B) and the validation plates (C)
    core = json.loads((OUT / "core.json").read_text())
    assert core["n_fit_rows"] == len(rows.fit) and core["g4"]["R0"]["n"] == len(rows.units["C_T2_ip"])


def test_data_the_addendum_facts_match_the_rows_and_the_document_carries_them():
    if not (OUT / "addendum_D.json").exists():
        pytest.skip("the addendum has not been written")
    j = json.loads((OUT / "addendum_D.json").read_text())
    raw = FB.read_slim(OUT / "rows_slim.csv.gz")
    core = json.loads((OUT / "core.json").read_text())
    assert j["facts"] == json.loads(json.dumps(FB.d_overlap_facts(raw, META.hold_list(REPO), core)))
    f = j["facts"]
    for c in ("D_T0_ip", "D_T2_ip"):
        v = f["cells"][c]
        assert v["collected"] == 66 and v["hold_family_items"] == 1 and v["in_tables"] == 65 and v["in_sealed_units"] == 18 and v["in_sealed_units_fit"] == 17
    assert len(f["shared_sealed_units"]) == 5 and "Peach" in f["shared_sealed_units"] and f["hold_items"][0]["name"] == "peach"
    blocks = FB.parse_blocks((OUT / "ADDENDUM.md").read_text())
    doc = (REPO / "docs/FULL_PLATES.md").read_text()
    assert set(blocks) == {"addendum_D"} and blocks["addendum_D"] in doc and j["stamp"] in doc
    tables = FB.parse_blocks((OUT / "TABLES.md").read_text())
    assert "addendum_D" not in tables                                                                        # TABLES.md was not touched by the addendum


def test_unit_the_addendum_refuses_before_the_hold_stage_and_runs_once(tmp_path):
    out = tmp_path / "res"
    out.mkdir()
    real = (REPO / "docs/FULL_PLATES.md").read_text()
    doc = tmp_path / "doc.md"
    doc.write_text(real)
    (out / "identity.json").write_text(json.dumps({"all_equal": True}))
    with pytest.raises(SystemExit):                                                    # no decision record, no HOLD output
        FB.stage_addendum(out, doc, allow_dirty=True, repo=tmp_path)
    for n in ("decision.json", "core.json"):
        (out / n).write_text("{}")
    with pytest.raises(SystemExit):                                                    # still no HOLD output
        FB.stage_addendum(out, doc, allow_dirty=True, repo=tmp_path)
    (out / "hold.json").write_text("{}")
    (out / "ADDENDUM.md").write_text("exists")
    with pytest.raises(SystemExit):                                                    # the addendum is written once
        FB.stage_addendum(out, doc, allow_dirty=True, repo=tmp_path)
