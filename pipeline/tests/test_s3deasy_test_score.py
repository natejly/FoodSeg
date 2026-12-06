"""The scorer of the second TEST event (eval.s3deasy_test_score): the arms of the freeze and the read-outs of A4 from the columns, the contexts (mask source, population threshold, the loss rule), the statistics by the
first event's engine over the category-cluster bootstrap, the paired differences and their sign, the statement, the groups, the join of the truth, the single-use and independent-check refusals, and the two IDENTITY GATES
on committed data: G-dev (the DEV rows reproduce the committed DEV table of T1, T2, T3, the read-outs and the references) and G-first (the first event's file alone reproduces C1, C2, R0 and three comparisons of the first
event, to 1e-9)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import s3deasy_test_score as SC  # noqa: E402
from eval import voldial_r2a as R  # noqa: E402
from eval import voldial_stats as S  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
FREEZE = SC.load_freeze(REPO / "results/s3deasy/frozen_s3d.json")
B_SMALL = 300


def make_frame(cats=("avocado", "bagel", "cabbage"), n_per_cat=2, seed=5) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for ci, cat in enumerate(cats):
        for k in range(n_per_cat):
            scene = f"s99800{ci}{k}"
            true = 40.0 + 25.0 * ci + 7.0 * k
            for masks in SC.MASKS:
                for sensor in SC.SENSORS:
                    m = {a: float(np.exp(rng.normal(0.0, 0.25))) for a in ("C1", "C2", "R0", "S_fuse", "f", "S_hid")}
                    r = {"scene": scene, "gt_id": 1, "item_id": 1, "sensor": sensor, "masks": masks, "category": cat, "true_vol_ml": true}
                    r.update({a: true * v for a, v in m.items()})
                    r["S_mid"] = (r["S_fuse"] + r["f"]) / 2.0
                    rows.append(r)
    return pd.DataFrame(rows)


def ctx_arm(res, arm, masks="gt", pop="all", group="all", basis="event", sensor=None):
    t = SC.arms_table(res)
    t = t[(t.group == group) & (t.basis == basis) & (t.masks == masks) & (t["pop"] == pop) & (t.arm == arm)]
    return t if sensor is None else t[t.sensor == sensor].iloc[0]


def ctx_cmp(res, a, b, masks="gt", pop="all", group="all", basis="event"):
    t = SC.comparisons_table(res)
    t = t[(t.group == group) & (t.basis == basis) & (t.masks == masks) & (t["pop"] == pop) & (t.a == a) & (t.b == b)]
    assert len(t) == 1, (a, b)
    return t.iloc[0]


def ape(v, t):
    return 100.0 * np.abs(np.asarray(v) - np.asarray(t)) / np.asarray(t)


# ---------------------------------------------------------------------------------------------------------------- the arms
def test_the_arms_are_formed_from_the_columns_by_the_definitions_of_the_freeze_and_a4():
    fr = make_frame()
    V = SC.arm_volumes(fr, FREEZE)
    c2, smid, fuse, f, hid = (fr[c].to_numpy() for c in ("C2", "S_mid", "S_fuse", "f", "S_hid"))
    assert set(V) == {"C1", "C2", "R0", "T1", "T2", "T3", "RO_f", "RO_fuse", "RO_f075", "RO_fuse075"}
    assert np.array_equal(V["C1"], fr["C1"].to_numpy()) and np.array_equal(V["C2"], c2) and np.array_equal(V["R0"], fr["R0"].to_numpy())
    assert np.allclose(V["T1"], np.exp(0.75 * np.log(np.maximum(c2, 1)) + 0.25 * np.log(np.maximum(smid, 1))), rtol=1e-13, atol=0)
    assert np.array_equal(V["T2"], hid) and np.array_equal(V["T3"], smid) and np.array_equal(V["RO_f"], f) and np.array_equal(V["RO_fuse"], fuse)
    assert np.allclose(V["RO_f075"], np.exp(0.75 * np.log(np.maximum(c2, 1)) + 0.25 * np.log(np.maximum(f, 1))), rtol=1e-13, atol=0)
    assert np.allclose(V["RO_fuse075"], np.exp(0.75 * np.log(np.maximum(c2, 1)) + 0.25 * np.log(np.maximum(fuse, 1))), rtol=1e-13, atol=0)
    assert SC.W_RO == FREEZE["arms"]["T1"]["blend_w_plane"] == 0.75
    assert set(SC.arm_volumes(fr.drop(columns=["S_fuse", "f", "S_hid", "S_mid"]), FREEZE)) == {"C1", "C2", "R0"}                 # no S column: the three references only (gate G-first)


def test_the_blend_has_a_one_ml_floor_and_the_weight_on_plane_closing():
    fr = make_frame()
    fr["C2"], fr["S_mid"] = 0.2, 400.0
    V = SC.arm_volumes(fr, FREEZE)
    assert np.allclose(V["T1"], np.exp(0.75 * np.log(1.0) + 0.25 * np.log(400.0)))                                                 # plane closing counts as 1 mL, with the weight 0.75
    assert np.allclose(V["RO_f075"], np.exp(0.75 * np.log(1.0) + 0.25 * np.log(np.maximum(fr["f"].to_numpy(), 1.0))))


# ---------------------------------------------------------------------------------------------------------------- the statistics
def test_the_statistics_are_those_of_the_rows_of_the_right_arm_sensor_and_mask_source():
    fr = make_frame()
    res = SC.score_frame(fr, FREEZE, B=B_SMALL, groups=False)
    for masks in SC.MASKS:
        d = fr[fr.masks == masks]
        V = SC.arm_volumes(d, FREEZE)
        for arm in ("C1", "T2", "T3", "RO_f075"):
            for sensor in SC.SENSORS:
                m = (d.sensor == sensor).to_numpy()
                a = ape(V[arm][m], d.true_vol_ml[m])
                sg = 100 * (V[arm][m] - d.true_vol_ml[m].to_numpy()) / d.true_vol_ml[m].to_numpy()
                r = ctx_arm(res, arm, masks=masks, sensor=sensor)
                assert r.n == m.sum() and r.median_ape == pytest.approx(np.median(a), rel=1e-12) and r.signed_median == pytest.approx(np.median(sg), rel=1e-12)
                assert r.p90_ape == pytest.approx(np.percentile(a, 90), rel=1e-12) and r.mean_ape == pytest.approx(np.mean(a), rel=1e-12)
            sc = max(np.median(ape(V[arm][(d.sensor == s).to_numpy()], d.true_vol_ml[(d.sensor == s).to_numpy()])) for s in SC.SENSORS)
            assert ctx_arm(res, arm, masks=masks, sensor="ip").score == pytest.approx(sc, rel=1e-12)                              # the score is the WORSE sensor's median


def test_the_score_is_the_worse_sensors_median():
    fr = make_frame()
    fr.loc[fr.sensor == "v3b", "C1"] = fr.loc[fr.sensor == "v3b", "true_vol_ml"] * 1.5               # 50 % error under v3b only
    fr.loc[fr.sensor == "ip", "C1"] = fr.loc[fr.sensor == "ip", "true_vol_ml"] * 1.1                 # 10 % under ip
    res = SC.score_frame(fr, FREEZE, B=B_SMALL, groups=False)
    r = ctx_arm(res, "C1", sensor="ip")
    assert r.score == pytest.approx(50.0) and ctx_arm(res, "C1", sensor="v3b").median_ape == pytest.approx(50.0) and r.median_ape == pytest.approx(10.0)


def test_intervals_are_the_category_cluster_percentile_intervals_of_the_engine_with_the_same_draws():
    fr = make_frame(cats=("avocado", "bagel", "cabbage", "egg"), n_per_cat=3)
    B, seed = 400, 20261206
    res = SC.score_frame(fr, FREEZE, B=B, groups=False)
    d = fr[(fr.masks == "gt")].reset_index(drop=True)
    V = SC.arm_volumes(d, FREEZE)
    boot = S.Boot(sorted(set(d.category)), B=B, seed=seed)
    reps = {(a, s): boot.median(ape(V[a][(d.sensor == s).to_numpy()], d.true_vol_ml[(d.sensor == s).to_numpy()]), boot.index(d.category[(d.sensor == s).to_numpy()])) for a in ("C1", "T2") for s in SC.SENSORS}
    for a in ("C1", "T2"):
        for s in SC.SENSORS:
            lo, hi = S.interval(reps[(a, s)])
            r = ctx_arm(res, a, sensor=s)
            assert r.median_ape_lo == pytest.approx(lo, rel=1e-12) and r.median_ape_hi == pytest.approx(hi, rel=1e-12)
        lo, hi = S.interval(np.max(np.stack([reps[(a, "ip")], reps[(a, "v3b")]]), axis=0))
        assert ctx_arm(res, a, sensor="ip").score_lo == pytest.approx(lo, rel=1e-12) and ctx_arm(res, a, sensor="ip").score_hi == pytest.approx(hi, rel=1e-12)
    dl, dh = S.interval(np.max(np.stack([reps[("T2", "ip")], reps[("T2", "v3b")]]), axis=0) - np.max(np.stack([reps[("C1", "ip")], reps[("C1", "v3b")]]), axis=0))
    c = ctx_cmp(res, "T2", "C1")
    assert (c.lo, c.hi) == pytest.approx((dl, dh), rel=1e-12) and c["diff"] == pytest.approx(ctx_arm(res, "T2", sensor="ip").score - ctx_arm(res, "C1", sensor="ip").score, rel=1e-12)


def test_the_paired_difference_is_first_minus_second_and_zero_for_identical_arms():
    fr = make_frame()
    fr["S_hid"] = fr["C2"]                                                                                 # T2 = C2 exactly
    res = SC.score_frame(fr, FREEZE, B=B_SMALL, groups=False)
    c = ctx_cmp(res, "T2", "C2")
    assert c["diff"] == 0 and c.lo == 0 and c.hi == 0 and c.diff_ip == 0 and c.diff_v3b == 0
    a, b = ctx_cmp(res, "T3", "C1"), ctx_cmp(res, "C1", "R0")
    assert a["diff"] == pytest.approx(ctx_arm(res, "T3", sensor="ip").score - ctx_arm(res, "C1", sensor="ip").score)
    assert b["diff"] == pytest.approx(ctx_arm(res, "C1", sensor="ip").score - ctx_arm(res, "R0", sensor="ip").score)
    assert a.diff_ip == pytest.approx(ctx_arm(res, "T3", sensor="ip").median_ape - ctx_arm(res, "C1", sensor="ip").median_ape)
    assert a.diff_v3b == pytest.approx(ctx_arm(res, "T3", sensor="v3b").median_ape - ctx_arm(res, "C1", sensor="v3b").median_ape)


def test_the_comparisons_are_the_ones_of_a3_and_a4():
    res = SC.score_frame(make_frame(), FREEZE, B=B_SMALL, groups=False)
    names = {(c["kind"], c["name"]) for c in res["comparisons"] if c["group"] == "all" and c["basis"] == "event" and c["masks"] == "gt" and c["pop"] == "all"}
    want = {("first", n) for n in ("C1-R0", "C1-C2", "C2-R0")} | {("T", f"{t}-{r}") for t in SC.T_ARMS for r in SC.REFS} | {("readout", f"{ro}-{b}") for ro in SC.READOUTS for b in ("C1", "C2", "T1")}
    assert names == want and len(want) == 3 + 9 + 12


# ---------------------------------------------------------------------------------------------------------------- the contexts
def test_populations_all_and_twenty_ml_and_above_with_the_threshold_inclusive():
    fr = make_frame(n_per_cat=2)
    fr["true_vol_ml"] = fr["true_vol_ml"].round()
    true = fr.groupby("scene").true_vol_ml.first()
    fr.loc[fr.scene == true.index[0], "true_vol_ml"] = 19.99
    fr.loc[fr.scene == true.index[1], "true_vol_ml"] = 20.0
    res = SC.score_frame(fr, FREEZE, B=B_SMALL, groups=False)
    n_all = ctx_arm(res, "C1", pop="all", sensor="ip").n
    n_ge = ctx_arm(res, "C1", pop="ge20", sensor="ip").n
    assert n_all == 6 and n_ge == 5 and SC.SMALL_ML == 20.0
    info = {(c["masks"], c["pop"]): c for c in res["contexts"] if c["group"] == "all" and c["basis"] == "event"}
    assert info[("gt", "all")]["n_items"] == 6 and info[("gt", "ge20")]["n_items"] == 5 and info[("sam", "ge20")]["n_items"] == 5


def test_mask_sources_are_separate_contexts():
    fr = make_frame()
    fr.loc[fr.masks == "sam", "C1"] = fr.loc[fr.masks == "sam", "true_vol_ml"] * 2.0                    # 100 % error with the chain's masks only
    res = SC.score_frame(fr, FREEZE, B=B_SMALL, groups=False)
    assert ctx_arm(res, "C1", masks="sam", sensor="ip").median_ape == pytest.approx(100.0) and ctx_arm(res, "C1", masks="gt", sensor="ip").median_ape < 60.0


def test_an_item_without_an_s_value_under_one_sensor_leaves_every_arm_of_every_context_but_stays_in_the_first_event_rows():
    fr = make_frame()
    bad = fr.index[(fr.scene == "s9980001") & (fr.masks == "gt") & (fr.sensor == "ip")][0]
    for c in ("S_hid", "T2"):
        if c in fr.columns:
            fr.loc[bad, c] = np.nan
    res = SC.score_frame(fr, FREEZE, B=B_SMALL, groups=False)
    gt_all = next(c for c in res["contexts"] if (c["group"], c["basis"], c["masks"], c["pop"]) == ("all", "event", "gt", "all"))
    assert gt_all["n_items"] == 5 and gt_all["n_items_dropped"] == 1 and gt_all["missing"] == {"S_hid/ip": 1}
    for arm in ("C1", "C2", "R0", "T1", "T2", "T3", "RO_f"):
        assert (ctx_arm(res, arm, sensor="ip").n, ctx_arm(res, arm, sensor="v3b").n) == (5, 5), arm                                  # dropped under BOTH sensors, from the references too
    assert ctx_arm(res, "C1", masks="sam", sensor="ip").n == 6                                                                         # the chain's masks context has its own rows
    full = ctx_arm(res, "C1", basis="first_all", sensor="ip")
    assert full.n == 6 and ctx_arm(res, "R0", basis="first_all", sensor="v3b").n == 6 and set(SC.arms_table(res)[SC.arms_table(res).basis == "first_all"].arm) == {"C1", "C2", "R0"}
    d = fr[fr.masks == "gt"]
    keep = (d.scene != "s9980001").to_numpy()
    expect = np.median(ape(d.C1[keep & (d.sensor == "ip").to_numpy()], d.true_vol_ml[keep & (d.sensor == "ip").to_numpy()]))
    assert ctx_arm(res, "C1", sensor="ip").median_ape == pytest.approx(expect, rel=1e-12)                                              # the references are scored on the kept items
    assert ctx_arm(res, "C1", basis="first_all", sensor="ip").median_ape == pytest.approx(np.median(ape(d.C1[(d.sensor == "ip").to_numpy()], d.true_vol_ml[(d.sensor == "ip").to_numpy()])), rel=1e-12)


def test_every_needed_quantity_must_be_finite_f_and_s_fuse_too():
    for col in ("f", "S_fuse", "S_mid"):
        fr = make_frame()
        fr.loc[fr.index[(fr.scene == "s9980010") & (fr.masks == "gt") & (fr.sensor == "v3b")][0], col] = np.nan
        res = SC.score_frame(fr, FREEZE, B=B_SMALL, groups=False)
        gt_all = next(c for c in res["contexts"] if (c["group"], c["basis"], c["masks"], c["pop"]) == ("all", "event", "gt", "all"))
        assert gt_all["n_items"] == 5 and gt_all["missing"] == {f"{col}/v3b": 1}, col


def test_an_empty_context_is_reported_empty_and_the_other_contexts_run():
    fr = make_frame()
    fr["true_vol_ml"] = 10.0
    fr["C1"], fr["C2"], fr["R0"] = 11.0, 12.0, 13.0
    res = SC.score_frame(fr, FREEZE, B=B_SMALL, groups=False)
    assert any(c["pop"] == "ge20" and c["n_rows"] == 0 for c in res["contexts"]) and ctx_arm(res, "C1", pop="all", sensor="ip").n == 6


# ---------------------------------------------------------------------------------------------------------------- statements and groups
def test_the_statement_rule():
    assert SC.statement(-5.0, -0.001).startswith("holds")
    assert SC.statement(-5.0, 0.0).startswith("does not hold") and "includes 0" in SC.statement(-5.0, 0.0)
    assert "includes 0" in SC.statement(0.0, 3.0) and "includes 0" in SC.statement(-1.0, 1.0)
    assert "worsening" in SC.statement(0.001, 3.0)
    assert SC.statement(float("nan"), 1.0).startswith("undefined")
    assert SC.STMT_TEXT == FREEZE["statement"]["text"] == "T_k is better than the owner's blend on held-out foods"


def statement_frame() -> pd.DataFrame:
    fr = make_frame(cats=("avocado", "bagel", "cabbage", "egg"), n_per_cat=2)
    t = fr["true_vol_ml"].to_numpy()
    fr["C2"], fr["S_fuse"], fr["f"], fr["S_hid"] = 1.2 * t, 1.5 * t, 1.5 * t, 1.01 * t
    fr["S_mid"] = (fr["S_fuse"] + fr["f"]) / 2.0
    fr["C1"] = np.exp(0.75 * np.log(1.2 * t) + 0.25 * np.log(1.5 * t))                                  # C1 = T1 exactly
    fr["R0"] = 1.1 * t
    return fr


def test_the_statements_per_t_arm_and_that_only_gt_all_decides():
    res = SC.score_frame(statement_frame(), FREEZE, B=B_SMALL, groups=False)
    st = {(s["arm"], s["masks"]): s for s in res["statements"]}
    assert set(st) == {(a, m) for a in SC.T_ARMS for m in SC.MASKS} and all(s["pop"] == "all" for s in res["statements"])
    assert st[("T1", "gt")]["verdict"].startswith("does not hold") and "includes 0" in st[("T1", "gt")]["verdict"]                      # T1 = C1: the interval is [0, 0]
    assert st[("T2", "gt")]["verdict"].startswith("holds") and st[("T2", "gt")]["hi"] < 0
    assert "worsening" in st[("T3", "gt")]["verdict"] and st[("T3", "gt")]["lo"] > 0
    assert st[("T2", "gt")]["decides"] is True and st[("T2", "sam")]["decides"] is False and st[("T2", "gt")]["scorer_name"] == "S_hid" and st[("T1", "gt")]["scorer_name"] == "S_mid|w0.75"
    assert abs(st[("T1", "gt")]["diff"]) < 1e-9


def test_the_groups_are_the_categories_of_a3_item_3_with_their_own_clusters():
    cats = ("cabbage", "shrimp", "avocado", "tomato", "pizza")                                         # I, I, II, II, and a category in neither group
    fr = make_frame(cats=cats, n_per_cat=2)
    res = SC.score_frame(fr, FREEZE, B=B_SMALL)
    info = {(c["group"], c["basis"], c["masks"], c["pop"]): c for c in res["contexts"] if c.get("n_rows")}
    assert info[("all", "event", "gt", "all")]["n_items"] == 10 and info[("I", "event", "gt", "all")]["n_items"] == 4 and info[("II", "event", "gt", "all")]["n_items"] == 4
    assert info[("I", "event", "gt", "all")]["n_categories"] == 2 and info[("II", "event", "sam", "all")]["n_categories"] == 2
    d = fr[(fr.masks == "gt") & fr.category.isin(["cabbage", "shrimp"])]
    V = SC.arm_volumes(d, FREEZE)
    m = (d.sensor == "ip").to_numpy()
    assert ctx_arm(res, "C1", group="I", sensor="ip").median_ape == pytest.approx(np.median(ape(V["C1"][m], d.true_vol_ml[m])), rel=1e-12)
    assert ctx_arm(res, "C1", group="I", sensor="ip").n == 4 and ("I", "first_all") not in {(g, b) for g, b, _, _ in info}
    g = FREEZE["groups"]
    assert set(g["I_hollow_or_irregular"]) == {"bell pepper", "cabbage", "cauliflower", "chicken wings", "shrimp"} and set(g["II_compact"]) == {"avocado", "bagel", "baked potato", "egg", "lychee", "tomato"}


# ---------------------------------------------------------------------------------------------------------------- frames and the truth join
def truth_and_rows(fr: pd.DataFrame, shuffle=True):
    truth = fr[["scene", "gt_id", "item_id", "sensor", "masks", "category", "true_vol_ml", "C1", "C2", "R0"]].copy()
    truth["capture"], truth["rung"] = "T0", "B"
    other = truth.copy()
    other["capture"], other["rung"] = "T2", "B"                                                           # rows of other captures are ignored
    other["C1"] = 1.0
    rows = fr.drop(columns=["true_vol_ml"]).copy()
    if shuffle:
        rows = rows.sample(frac=1.0, random_state=1).reset_index(drop=True)
    return pd.concat([truth, other], ignore_index=True), rows


def test_the_truth_enters_by_the_key_and_nothing_else_of_the_first_events_file_is_used():
    fr = make_frame()
    truth, rows = truth_and_rows(fr)
    out = SC.event_frame(rows, truth)
    ref = fr.sort_values(SC.KEY).reset_index(drop=True)
    got = out.sort_values(SC.KEY).reset_index(drop=True)
    assert np.array_equal(got["true_vol_ml"].to_numpy(), ref["true_vol_ml"].to_numpy()) and np.array_equal(got["S_hid"].to_numpy(), ref["S_hid"].to_numpy())
    assert "S_raw" not in out.columns and "S_ext" not in out.columns


def test_the_truth_join_refuses_what_does_not_match():
    fr = make_frame()
    truth, rows = truth_and_rows(fr)
    r2 = rows.copy()
    r2["true_vol_ml"] = 1.0
    with pytest.raises(ValueError):
        SC.event_frame(r2, truth)                                                                         # a true volume in the rows
    r2 = rows.copy()
    r2.loc[r2.index[0], "C1"] *= 1.001
    with pytest.raises(ValueError):
        SC.event_frame(r2, truth)                                                                         # C1 differs from the first event's file
    r2 = rows.copy()
    r2.loc[r2.index[0], "category"] = "food"
    with pytest.raises(ValueError):
        SC.event_frame(r2, truth)
    r2 = rows.copy()
    r2.loc[r2.index[0], "item_id"] = 9
    with pytest.raises(ValueError):
        SC.event_frame(r2, truth)
    with pytest.raises(ValueError):
        SC.event_frame(rows.iloc[1:], truth)                                                              # a first-event row without a row
    with pytest.raises(ValueError):
        SC.event_frame(pd.concat([rows, rows.iloc[:1]]), truth)                                           # duplicates


def test_the_scorer_never_reads_s_raw_or_s_ext():
    fr = make_frame()
    a = SC.score_frame(fr, FREEZE, B=B_SMALL, groups=False)
    fr2 = fr.copy()
    fr2["S_raw"], fr2["S_ext"] = 1e9, np.nan
    b = SC.score_frame(fr2, FREEZE, B=B_SMALL, groups=False)
    assert SC.arms_table(a).equals(SC.arms_table(b)) and SC.comparisons_table(a).equals(SC.comparisons_table(b))
    assert "S_raw" not in SC.NEEDED and "S_ext" not in SC.NEEDED


def test_the_dev_frame_forms_the_references_like_the_dev_scorer():
    meta = {"scene": "s998001", "gt_id": 1, "item_id": 1, "category": "apple", "sensor": "ip", "masks": "gt", "rung": "B", "true_vol_ml": 100.0, "v_stock": 120.0, "v_carve": np.nan, "v_plane": 90.0}
    rows = []
    for arm, v in (("stock|stock", 120.0), ("S_fuse", 80.0), ("f", 130.0), ("S_hid", 99.0), ("S_mid", 105.0), ("S_ext", 7.0), ("S_raw", 3.0)):
        rows.append({**meta, "arm": arm, "volume_ml": v})
    rows.append({**meta, "rung": "P", "arm": "stock|stock", "volume_ml": 1.0})
    fr = SC.dev_frame(pd.DataFrame(rows))
    assert len(fr) == 1 and fr.C2[0] == 90.0 and fr.R0[0] == 120.0 and fr.C1[0] == pytest.approx(float(R.log_blend(np.array([90.0]), np.array([120.0]), 0.75)[0]), rel=1e-14)   # a missing carve volume is the stock volume
    assert (fr.S_fuse[0], fr.f[0], fr.S_hid[0], fr.S_mid[0]) == (80.0, 130.0, 99.0, 105.0) and "S_ext" not in fr.columns


# ---------------------------------------------------------------------------------------------------------------- the run: refusals and the single use
def write_event_inputs(tmp: Path, fr: pd.DataFrame, check_ok=True):
    truth, rows = truth_and_rows(fr)
    truth.to_csv(tmp / "truth.csv", index=False)
    rows.to_csv(tmp / "rows.csv", index=False, float_format="%.17g")
    chk = tmp / "freeze_check.json"
    if check_ok is not None:
        chk.write_text(json.dumps({"t1_choice_reproduced": check_ok, "frozen_arm_point_scores_reproduced": check_ok}))
    return ["event", "--rows", str(tmp / "rows.csv"), "--truth", str(tmp / "truth.csv"), "--freeze", str(REPO / "results/s3deasy/frozen_s3d.json"), "--out", str(tmp / "out"), "--B", str(B_SMALL), "--require-check", str(chk)]


def test_the_event_is_refused_without_the_independent_check_and_after_it_was_scored(tmp_path, capsys):
    fr = make_frame(cats=("avocado", "bagel", "cabbage", "egg"))
    args = write_event_inputs(tmp_path, fr, check_ok=None)
    assert SC.main(args) == 3 and not (tmp_path / "out").exists()                                       # the check file does not exist
    args = write_event_inputs(tmp_path, fr, check_ok=False)
    assert SC.main(args) == 3 and not (tmp_path / "out").exists()                                       # a key is not true
    (tmp_path / "freeze_check.json").write_text(json.dumps({"t1_choice_reproduced": True}))
    assert SC.main(args) == 3 and not (tmp_path / "out").exists()                                       # one key missing
    (tmp_path / "freeze_check.json").write_text(json.dumps({"t1_choice_reproduced": True, "frozen_arm_point_scores_reproduced": True}))
    assert SC.main(args) == 0
    out = tmp_path / "out"
    assert {p.name for p in out.iterdir()} == {"tables.csv", "comparisons.csv", "report.md", "summary.json"}
    summ = json.loads((out / "summary.json").read_text())
    assert summ["label"] == "second TEST event (SAM 3D arms)" and summ["inputs_sha256"]["freeze"] == FREEZE["sha256"] and summ["B"] == B_SMALL and summ["seed"] == 20261206
    rep = (out / "report.md").read_text()
    assert "second TEST event (SAM 3D arms)" in rep and "T_k is better than the owner's blend on held-out foods" in rep and "component read-out (A4)" in rep and "Group I" in rep and "Group II" in rep
    t = pd.read_csv(out / "tables.csv")                                                                  # tables.csv is the wide table (one row per context and arm), comparisons.csv the long one
    assert {"median_ip", "lo_ip", "hi_ip", "median_v3b", "signed_ip", "p90_ip", "score", "score_lo", "d_c1", "d_c1_lo", "d_c1_hi", "d_c2", "d_r0", "d_t1"} <= set(t.columns) and "sensor" not in t.columns
    assert len(t[(t.group == "all") & (t.basis == "event") & (t.masks == "gt") & (t["pop"] == "all")]) == 10 and set(t.group) == {"all", "I", "II"} and set(t.basis) == {"event", "first_all"}
    c = pd.read_csv(out / "comparisons.csv")
    assert {"name", "kind", "diff", "lo", "hi", "diff_ip", "diff_v3b_hi"} <= set(c.columns) and len(c[(c.group == "all") & (c.basis == "event") & (c.masks == "gt") & (c["pop"] == "all")]) == 24
    t0 = (out / "summary.json").stat().st_mtime_ns
    assert SC.main(args) == 3 and (out / "summary.json").stat().st_mtime_ns == t0                       # scored once


def test_a_crash_before_the_summary_leaves_no_summary_so_a_code_fix_can_rerun(tmp_path, monkeypatch):
    fr = make_frame(cats=("avocado", "bagel", "cabbage", "egg"))
    args = write_event_inputs(tmp_path, fr)
    monkeypatch.setattr(SC, "to_markdown", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom")))
    with pytest.raises(RuntimeError):
        SC.main(args)
    assert not (tmp_path / "out" / "summary.json").exists()
    monkeypatch.undo()
    assert SC.main(args) == 0


def test_the_independent_check_gate():
    assert SC.check_independent("/nonexistent/x.json")["ok"] is False


# ---------------------------------------------------------------------------------------------------------------- the identity gates on committed data
def test_gate_first_the_first_events_file_alone_reproduces_c1_c2_r0_and_three_comparisons():
    truth = pd.read_csv(REPO / "results/voldial/test/test_arm_volumes.csv")
    g, res = SC.gate_first(truth, pd.read_csv(REPO / "results/voldial/test/arms.csv"), pd.read_csv(REPO / "results/voldial/test/comparisons.csv"))
    assert g["passed"] and g["n_mismatches"] == 0 and g["max_abs_diff"] <= 1e-9 and g["arm_rows_compared"] == 24 and g["comparison_rows_compared"] == 12 and g["numbers_compared"] >= 500
    assert {(c["masks"], c["pop"], c["n_items"]) for c in res["contexts"]} == {("gt", "all", 28), ("gt", "ge20", 24), ("sam", "all", 28), ("sam", "ge20", 24)}


def test_gate_first_notices_a_changed_number():
    truth = pd.read_csv(REPO / "results/voldial/test/test_arm_volumes.csv")
    arms, cmp_ = pd.read_csv(REPO / "results/voldial/test/arms.csv"), pd.read_csv(REPO / "results/voldial/test/comparisons.csv")
    t2 = truth.copy()
    i = t2.index[(t2.capture == "T0") & (t2.rung == "B") & (t2.masks == "gt") & (t2.sensor == "ip")][0]
    t2.loc[i, "C1"] *= 1.001
    assert SC.gate_first(t2, arms, cmp_)[0]["passed"] is False
    a2 = arms.copy()
    j = a2.index[(a2.arm == "C2") & (a2.masks == "sam") & (a2["pop"] == "ge20") & (a2.sensor == "v3b") & (a2.capture == "T0") & (a2.rung == "B")][0]
    a2.loc[j, "median_ape_hi"] += 1e-6
    assert SC.gate_first(truth, a2, cmp_)[0]["passed"] is False
    c2 = cmp_.copy()
    k = c2.index[(c2.name == "C1-C2") & (c2.capture == "T0") & (c2.rung == "B") & (c2.masks == "gt") & (c2["pop"] == "all")][0]
    c2.loc[k, "lo"] += 1e-6
    assert SC.gate_first(truth, arms, c2)[0]["passed"] is False


def test_gate_dev_the_dev_rows_reproduce_the_committed_dev_table():
    rows = pd.read_csv(REPO / "results/s3deasy/item_rows.csv", low_memory=False)
    tables = pd.read_csv(REPO / "results/s3deasy/score/tables.csv")
    g, res = SC.gate_dev(rows, tables, FREEZE)
    assert g["passed"] and g["n_mismatches"] == 0 and g["table_rows_compared"] == 40 and g["numbers_compared"] >= 900 and g["max_rel_diff"] <= 1e-9
    assert {(m, p, n) for m, p, n in g["contexts"]} == {("gt", "all", 46), ("gt", "ge20", 37), ("sam", "all", 46), ("sam", "ge20", 37)}
    t1 = ctx_arm(res, "T1", sensor="ip")
    assert float(f"{t1.score:.10g}") == tables[(tables.masks == "gt") & (tables.rung == "B") & (tables.set == "all46") & (tables["pop"] == "all") & (tables.config == "S_mid|w0.75")].score.iloc[0]


def test_gate_dev_notices_a_changed_number():
    rows = pd.read_csv(REPO / "results/s3deasy/item_rows.csv", low_memory=False)
    tables = pd.read_csv(REPO / "results/s3deasy/score/tables.csv")
    r2 = rows.copy()
    i = r2.index[(r2.arm == "S_hid") & (r2.masks == "gt") & (r2.rung == "B") & (r2.sensor == "ip")][0]
    r2.loc[i, "volume_ml"] *= 1.2
    assert SC.gate_dev(r2, tables, FREEZE)[0]["passed"] is False
    t2 = tables.copy()
    j = t2.index[(t2.config == "S_mid|w0.75") & (t2.masks == "gt") & (t2.rung == "B") & (t2.set == "all46") & (t2["pop"] == "all")][0]
    t2.loc[j, "d_bl75_hi"] += 1e-7
    assert SC.gate_dev(rows, t2, FREEZE)[0]["passed"] is False
    t3 = tables.copy()
    t3.loc[j, "score"] += 1e-9                                                                          # one unit of the 10th significant digit of 5.829466374: below the relative tolerance, but not the committed number
    assert SC.gate_dev(rows, t3, FREEZE)[0]["passed"] is False
    assert SC._close_committed(5.829466374, 5.8294663742, 1e-9) and not SC._close_committed(5.829466375, 5.8294663742, 1e-9)
    r3 = rows.copy()
    k = r3.index[(r3.arm == "stock|stock") & (r3.masks == "sam") & (r3.rung == "B")][0]
    r3.loc[k, "v_plane"] += 0.01
    assert SC.gate_dev(r3, tables, FREEZE)[0]["passed"] is False


def test_the_wide_table_has_the_layout_and_the_numbers_of_the_dev_table():
    rows = pd.read_csv(REPO / "results/s3deasy/item_rows.csv", low_memory=False)
    tables = pd.read_csv(REPO / "results/s3deasy/score/tables.csv")
    g, res = SC.gate_dev(rows, tables, FREEZE)
    w = SC.wide_table(res)
    assert g["passed"] and len(w) == len(SC.arms_table(res)) // 2
    dev = tables[(tables.rung == "B") & (tables.set == "all46")]
    n = 0
    for masks in SC.MASKS:
        for pop in SC.POPS:
            for arm, cfg in SC.DEV_MAP.items():
                r = w[(w.group == "all") & (w.basis == "event") & (w.masks == masks) & (w["pop"] == pop) & (w.arm == arm)]
                d = dev[(dev.masks == masks) & (dev["pop"] == pop) & (dev.config == cfg)]
                assert len(r) == 1 and len(d) == 1
                r, d = r.iloc[0], d.iloc[0]
                for col in ("median_ip", "lo_ip", "hi_ip", "signed_ip", "p90_ip", "median_v3b", "lo_v3b", "hi_v3b", "signed_v3b", "p90_v3b", "score", "score_lo", "score_hi", "n_ip", "n_v3b"):
                    assert SC._close_committed(d[col], r[col], 1e-9), (masks, pop, arm, col)
                    n += 1
                for mine, theirs in (("d_c2", "d_plane"), ("d_c1", "d_bl75")):
                    if arm not in ("C1", "C2", "R0") or not np.isnan(r[mine]):
                        for suf in ("", "_lo", "_hi"):
                            if not np.isnan(r[mine + suf]):
                                assert SC._close_committed(d[theirs + suf], r[mine + suf], 1e-9), (masks, pop, arm, mine, suf)
                                n += 1
    assert n > 500
    cols = list(w.columns)
    assert cols[:12] == ["group", "basis", "masks", "rung", "capture", "pop", "arm", "label", "role", "n_items", "n_scenes", "n_categories"] and {"d_c1", "d_c1_lo", "d_c1_hi", "d_c2", "d_r0", "d_t1", "d_t1_hi", "signed_ip_lo", "p90_v3b_hi"} <= set(cols)
    t2 = w[(w.group == "all") & (w.basis == "event") & (w.masks == "gt") & (w["pop"] == "all") & (w.arm == "T2")].iloc[0]
    c = ctx_cmp(res, "T2", "C1")
    assert (t2.d_c1, t2.d_c1_lo, t2.d_c1_hi) == (c["diff"], c.lo, c.hi) and np.isnan(t2.d_t1) and np.isnan(w[(w.arm == "C1") & (w.group == "all")].d_c1).all()
    ro = w[(w.group == "all") & (w.basis == "event") & (w.masks == "gt") & (w["pop"] == "all") & (w.arm == "RO_f")].iloc[0]
    assert not np.isnan(ro.d_t1) and not np.isnan(ro.d_c1) and not np.isnan(ro.d_c2) and np.isnan(ro.d_r0)


def test_the_committed_gate_files_say_passed_for_the_committed_inputs():
    d = REPO / "results/s3deasy/checks"
    for name, ins in (("gate_dev.json", {"rows": "results/s3deasy/item_rows.csv", "tables": "results/s3deasy/score/tables.csv", "freeze": "results/s3deasy/frozen_s3d.json"}),
                      ("gate_first.json", {"truth": "results/voldial/test/test_arm_volumes.csv", "arms": "results/voldial/test/arms.csv", "comparisons": "results/voldial/test/comparisons.csv"})):
        j = json.loads((d / name).read_text())
        assert j["passed"] is True and j["n_mismatches"] == 0
        for k, p in ins.items():
            assert j["inputs_sha256"][k] == SC.sha256_file(REPO / p), (name, k)
