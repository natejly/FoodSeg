"""Tests of the independent re-derivation of the DEV scoring and the freeze of the SAM 3D arms (pipeline/tools/s3deasy_dev_indep.py).

Synthetic frames and contexts pin every definition (blend, floor, weight convention, sensors, score, signed error, p90, populations, tie rule, guards, leave-one-category-out, bootstrap,
label); integration tests run the tool on the committed item rows and the committed outputs (skipped when absent).  The tool's mutation check runs this file against deliberately broken
copies of the tool.  This test file, like the tool, imports none of the project's scorer, freeze, statistics or run modules."""
from __future__ import annotations

import ast
import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from tools import s3deasy_dev_indep as I

ROOT = Path(__file__).resolve().parents[2]
ALL = ["S_ext", "S_fuse", "S_mid", "S_hid"]


# ------------------------------------------------------------------------------------------------------------------------------ synthetic frames and contexts
SCENES = [("s998000", "A"), ("s998025", "A"), ("s3", "B"), ("s4", "C"), ("s5", "C"), ("s6", "C"), ("s7", "D")]      # the first two are among the six flagged scenes of 0.9.1


def synthetic_frames(seed=0, scenes=None):
    """sensor -> frame indexed by (scene, gt_id) with the cell columns and one column per arm; categories A (2 scenes), B (1), C (3), D (1)."""
    rng = np.random.default_rng(seed)
    scenes = scenes or SCENES
    out = {}
    base = {}
    for sc, cat in scenes:
        t = float(rng.uniform(25, 150))
        base[sc] = (cat, t)
    for si, s in enumerate(I.SENSORS):
        recs = {}
        for sc, cat in scenes:
            c, t = base[sc]
            rec = dict(item_id=1, category=c, true_vol_ml=t, flagged=sc in I.FLAGGED, gt_convexity=0.9, v_stock=t * rng.uniform(0.7, 1.5), v_carve=t * rng.uniform(0.7, 1.5), v_plane=t * rng.uniform(0.7, 1.5), v_env=t * 1.2, hidden_ml=1.0)
            for a in ALL + ["S_raw", "f", "O_ext", "O_hid1", "O_hid2", "O_plane", "O_hid1c", "O_hid2c"]:
                rec[a] = t * rng.uniform(0.6, 1.6) * (1.0 + 0.05 * si)
            recs[(sc, 1)] = rec
        out[s] = pd.DataFrame.from_dict(recs, orient="index")
        out[s].index = pd.MultiIndex.from_tuples(out[s].index, names=["scene", "gt_id"])
    return out


def hand_context(vols: dict, cats: list[str], true: np.ndarray | None = None) -> dict:
    """A context built by hand: vols = {config: (vector for ip, vector for v3b)} in mL."""
    n = len(cats)
    true = np.full(n, 100.0) if true is None else np.asarray(true, float)
    vol = {s: {k: np.asarray(v[i], float) for k, v in vols.items()} for i, s in enumerate(I.SENSORS)}
    return dict(masks="gt", rung="B", set="all46", pop="all", keys=[(f"s{i}", 1) for i in range(n)], n_offered=n, scene=np.array([f"s{i}" for i in range(n)]), gt_id=np.ones(n, int), cat=np.array(cats), convex=np.full(n, 0.9),
                flagged=np.zeros(n, bool), true={s: true for s in I.SENSORS}, vol=vol, names=list(vols))


# ------------------------------------------------------------------------------------------------------------------------------ definitions
def test_blend_formula_weight_convention_and_floor():
    assert I.blend(100.0, 10.0, 0.75) == pytest.approx(10 ** 1.75)                 # w is the weight on the FIRST argument, plane closing
    assert I.blend(10.0, 100.0, 0.75) == pytest.approx(10 ** 1.25)
    assert I.blend(0.2, 8.0, 0.5) == pytest.approx(math.sqrt(8.0))                 # 0.2 mL is floored to 1 mL
    assert I.blend(5.0, 0.4, 0.25) == pytest.approx(5.0 ** 0.25)                   # the other argument is floored too
    assert I.blend(0.2, 8.0, 0.5, floor=False) == pytest.approx(math.sqrt(1.6))
    assert I.blend(7.0, 7.0, 0.3) == pytest.approx(7.0)
    assert I.FLOOR_ML == 1.0 and I.TOL == 0.3 and I.G1_LIMIT == 2.0 and (I.G2_STOCK_BELOW, I.G2_END_ABOVE) == (10.0, 15.0) and I.SMALL_ML == 20.0 and (I.B_REG, I.SEED_REG) == (10_000, 20261206)
    assert I.FLAGGED == ("s998000", "s998025", "s998048", "s998057", "s998059", "s998061")


def test_config_names_order_and_changed_constants():
    names = I.candidate_names()
    assert len(names) == 16 and names[:4] == ALL and names[4:8] == [f"{a}|w0.75" for a in ALL] and names[8:12] == [f"{a}|w0.5" for a in ALL] and names[12:] == [f"{a}|w0.25" for a in ALL]
    assert I.split_config("S_mid|w0.75") == ("S_mid", 0.75) and I.split_config("S_hid") == ("S_hid", None) and I.split_config("plane|stock") == ("plane|stock", None) and I.split_config("blend|w0.5") == ("blend", 0.5)
    assert [I.changes_of(n) for n in ("stock|stock", "plane|stock", "carve|stock", "blend|w0.25", "S_hid", "S_hid|w0.5", "f", "f|w0.5", "O_ext")] == [0, 1, 1, 2, 1, 2, 1, 2, 1]
    assert [I.kind_of(n) for n in ("plane|stock", "blend|w0.5", "S_ext", "S_hid|w0.25", "S_raw", "f|w0.75", "O_hid1c")] == ["baseline", "baseline", "candidate", "candidate", "reference", "reference", "oracle"]


def test_volume_of_every_configuration_type():
    d = pd.DataFrame({"v_stock": [100.0, 50.0], "v_carve": [120.0, 60.0], "v_plane": [90.0, 40.0], "S_hid": [80.0, 0.5], "S_mid": [70.0, 30.0], "f": [10.0, 20.0], "blend|w0.75": [1.0, 1.0]})
    assert I.volume_of(d, "stock|stock").tolist() == [100.0, 50.0] and I.volume_of(d, "carve|stock").tolist() == [120.0, 60.0] and I.volume_of(d, "plane|stock").tolist() == [90.0, 40.0]
    assert I.volume_of(d, "S_hid").tolist() == [80.0, 0.5]
    v = I.volume_of(d, "S_hid|w0.75")
    assert v[0] == pytest.approx(math.exp(0.75 * math.log(90) + 0.25 * math.log(80))) and v[1] == pytest.approx(math.exp(0.75 * math.log(40) + 0.25 * math.log(1.0)))   # 0.5 mL floored to 1
    v = I.volume_of(d, "blend|w0.25")
    assert v[0] == pytest.approx(math.exp(0.25 * math.log(90) + 0.75 * math.log(120)))                  # the baseline blend: plane closing and the forced carve, w on plane closing
    assert I.volume_of(d, "blend|w0.75")[0] == pytest.approx(math.exp(0.75 * math.log(90) + 0.25 * math.log(120)))     # recomputed from the components, not read from the stored column
    assert I.volume_of(d, "blend|w0.75", dict(I.READING, stored_blend=True)).tolist() == [1.0, 1.0]
    assert I.volume_of(d, "f|w0.5")[0] == pytest.approx(math.sqrt(90 * 10))
    assert I.volume_of(d, "S_fuse") is None and I.volume_of(d, "S_fuse|w0.5") is None            # absent arm
    d2 = d.copy()
    d2.loc[1, "S_mid"] = np.nan
    assert I.volume_of(d2, "S_mid") is None and I.volume_of(d2, "S_mid|w0.5") is None             # a non-finite value removes the configuration


def test_errors_and_point_statistics_per_sensor():
    cats = ["A", "A", "B", "B", "C"]
    ctx = hand_context({"plane|stock": ([110, 90, 100, 130, 100], [150, 100, 100, 100, 100]), "stock|stock": ([100] * 5, [100] * 5)}, cats)
    e = I.errors(ctx, "plane|stock")
    assert e["ip"][0].tolist() == [10, 10, 0, 30, 0] and e["ip"][1].tolist() == [10, -10, 0, 30, 0] and e["v3b"][0].tolist() == [50, 0, 0, 0, 0]
    p = I.point_stats(ctx, "plane|stock")
    assert p["median_ip"] == 10.0 and p["median_v3b"] == 0.0 and p["score"] == 10.0                  # the score is the WORSE sensor's median
    assert p["signed_ip"] == 0.0 and p["signed_v3b"] == 0.0
    assert p["p90_ip"] == pytest.approx(22.0) and p["p90_v3b"] == pytest.approx(30.0)                  # numpy linear interpolation
    ctx2 = hand_context({"X": ([90, 90, 90, 90, 90], [110, 110, 110, 110, 110])}, cats)
    p2 = I.point_stats(ctx2, "X")
    assert p2["signed_ip"] == -10.0 and p2["signed_v3b"] == 10.0 and p2["median_ip"] == p2["median_v3b"] == 10.0   # sign convention (V - V_true) and the right sensor
    # the sensors differ: ip and v3b are not interchangeable
    ctx3 = hand_context({"X": ([100, 100, 100], [150, 150, 150])}, ["A", "B", "C"])
    p3 = I.point_stats(ctx3, "X")
    assert (p3["median_ip"], p3["median_v3b"], p3["signed_ip"], p3["signed_v3b"]) == (0.0, 50.0, 0.0, 50.0)
    assert (I.print_quantum(10.0), I.print_quantum(0.0)) == (pytest.approx(5e-9), 0.0) and I.print_quantum(123.456) == pytest.approx(5e-8)
    assert I.agrees(22.04419996, 22.044199958) and not I.agrees(22.04419997, 22.044199958) and I.agrees(0.0, 0.0) and not I.agrees(2e-9, 0.0)


def test_context_items_sets_and_populations():
    sf = synthetic_frames(1)
    ctx = I.make_context(sf, "gt", "B", "all46", "all")
    assert ctx["keys"] == sorted([(sc, 1) for sc, _ in SCENES]) and ctx["n_offered"] == 7 and set(ctx["cat"]) == {"A", "B", "C", "D"}
    c6 = I.make_context(sf, "gt", "B", "without6", "all")
    assert set(c6["scene"]) == {"s3", "s4", "s5", "s6", "s7"} and len(c6["scene"]) == 5                # the two flagged scenes (named in FLAGGED, 0.9.1) are out
    for sc, t in (("s998000", 20.0), ("s998025", 19.9999), ("s3", 55.0), ("s4", 60.0), ("s5", 70.0), ("s6", 80.0), ("s7", 90.0)):
        sf["ip"].loc[(sc, 1), "true_vol_ml"] = sf["v3b"].loc[(sc, 1), "true_vol_ml"] = t
    g20 = I.make_context(sf, "gt", "B", "all46", "ge20")
    assert "s998000" in set(g20["scene"]) and "s998025" not in set(g20["scene"]) and len(g20["scene"]) == 6          # 20 mL and above is inclusive
    g20_6 = I.make_context(sf, "gt", "B", "without6", "ge20")
    assert set(g20_6["scene"]) == {"s3", "s4", "s5", "s6", "s7"}
    # an item without a finite S arm under one sensor is dropped from the context (both sensors)
    sf3 = synthetic_frames(2)
    sf3["v3b"].loc[("s5", 1), "S_hid"] = np.nan
    c3 = I.make_context(sf3, "gt", "B", "all46", "all")
    assert "s5" not in set(c3["scene"]) and len(c3["scene"]) == 6 and c3["n_offered"] == 6
    # an oracle that is not finite for every item is not a configuration of the context
    sf4 = synthetic_frames(3)
    sf4["ip"].loc[("s3", 1), "O_hid1"] = np.nan
    c4 = I.make_context(sf4, "gt", "B", "all46", "all")
    assert "O_hid1" not in c4["names"] and "O_ext" in c4["names"] and all(n in c4["names"] for n in I.candidate_names())
    # the two sensors keep their own volumes
    assert not np.allclose(c3["vol"]["ip"]["S_ext"], c3["vol"]["v3b"]["S_ext"])


def test_point_table_columns_and_pairing():
    sf = synthetic_frames(4)
    ctx = I.make_context(sf, "gt", "B", "all46", "all")
    t = I.point_table(ctx)
    pl, bl = t[t.config == "plane|stock"].iloc[0], t[t.config == "blend|w0.75"].iloc[0]
    r = t[t.config == "S_mid|w0.5"].iloc[0]
    assert r["d_plane"] == pytest.approx(r["score"] - pl["score"]) and r["d_bl75"] == pytest.approx(r["score"] - bl["score"]) and pl["d_plane"] == 0.0 and bl["d_bl75"] == 0.0
    assert r["changes"] == 2 and r["n_ip"] == r["n_v3b"] == 7 and r["n_scenes"] == 7 and r["n_categories"] == 4 and r["kind"] == "candidate"


# ------------------------------------------------------------------------------------------------------------------------------ the tie rule and the selection rule
def scores_with(d=None):
    s = {n: 20.0 for n in I.candidate_names()}
    s.update(d or {})
    return s


def test_tie_rule_of_a3_item_2():
    t = lambda d: I.t1_choice(scores_with(d))["t1"]
    assert t({"S_mid|w0.75": 5.0}) == "S_mid|w0.75"                                                               # no tie
    assert t({"S_mid|w0.75": 5.0, "S_hid": 5.3}) == "S_hid"                                                       # exactly 0.3 is a tie (inclusive); an arm alone before a blend
    assert t({"S_mid|w0.75": 5.0, "S_hid": 5.31}) == "S_mid|w0.75"                                                # 0.31 is not
    assert t({"S_ext|w0.5": 5.0, "S_hid|w0.75": 5.1, "S_fuse|w0.75": 5.2}) == "S_fuse|w0.75"                      # blends: the larger w first, then the arm order
    assert t({"S_ext|w0.25": 5.0, "S_hid|w0.5": 5.1}) == "S_hid|w0.5"                                             # larger w beats the order of the arms
    assert t({"S_mid": 5.0, "S_fuse": 5.1, "S_hid": 5.2}) == "S_fuse"                                             # arms alone: S_ext, S_fuse, S_mid, S_hid
    assert t({"S_ext|w0.75": 5.0, "S_mid": 5.2}) == "S_mid"                                                       # alone before blend even when the blend is lower
    assert t({"S_mid|w0.75": 5.0, "S_mid|w0.5": 5.2, "S_mid|w0.25": 5.3}) == "S_mid|w0.75"
    assert t({"S_hid|w0.75": 5.0, "S_ext|w0.75": 5.2, "S_ext|w0.5": 5.1}) == "S_ext|w0.75"
    assert I.t1_choice(scores_with({"S_mid|w0.75": 5.0, "S_hid": 5.3}), inclusive=False)["t1"] == "S_mid|w0.75"
    assert I.t1_choice(scores_with({"S_mid|w0.75": 5.0, "S_hid": 5.2}), tol=0.1)["t1"] == "S_mid|w0.75"
    r = I.t1_choice(scores_with({"S_mid|w0.75": 5.0, "S_hid": 5.2}))
    assert r["lowest"] == "S_mid|w0.75" and r["tied"] == ["S_hid", "S_mid|w0.75"] and r["runner_up"] == "S_hid" and r["margin_to_runner_up"] == pytest.approx(0.2)
    with pytest.raises(ValueError):
        I.t1_choice({n: 1.0 for n in I.candidate_names()[:-1]})
    bad = scores_with()
    bad["S_hid"] = float("nan")
    with pytest.raises(ValueError):
        I.t1_choice(bad)


def test_the_a3_tie_rule_and_the_rule_of_0_7_agree_without_guards_on_random_scores():
    rng = np.random.default_rng(7)
    names = I.candidate_names()
    for _ in range(4000):
        v = np.round(rng.uniform(3, 4, 16), 1) if rng.random() < 0.7 else rng.uniform(3, 12, 16)      # many exact ties on a 0.1 grid, within 0.3 of each other
        sc = dict(zip(names, map(float, v)))
        assert I.t1_choice(sc)["t1"] == I.rule07(sc, names), sc


def test_rule_of_0_7_admissible_set_band_changes_and_plan_order():
    names = I.candidate_names()
    sc = {n: 30.0 for n in names}
    sc.update({"S_ext|w0.75": 5.0, "S_hid": 5.25, "S_mid|w0.5": 5.0})
    assert I.rule07(sc, names) == "S_hid"                                                                          # fewest constants within the band
    assert I.rule07(sc, [n for n in names if n != "S_hid"]) == "S_ext|w0.75"                                       # same changes: the plan order (w = 0.75 before w = 0.5)
    sc2 = dict(sc, **{"S_fuse": 4.0})
    assert I.rule07(sc2, [n for n in names if n != "S_fuse"]) == "S_hid"                                           # the band is anchored on the best ADMISSIBLE score
    assert I.rule07(sc2, names) == "S_fuse"
    assert I.rule07(sc, []) is None
    assert I.rule07(sc, names, inclusive=False) == "S_hid" and I.rule07(dict(sc, S_hid=5.3), names) == "S_hid" and I.rule07(dict(sc, S_hid=5.3), names, inclusive=False) == "S_ext|w0.75"
    assert I.PLAN == names and I.PLAN.index("S_ext|w0.75") == 4 and I.PLAN.index("S_hid|w0.25") == 15


# ------------------------------------------------------------------------------------------------------------------------------ guards, folds, the procedure
def g_scenario():
    """5 categories x 3 items, both sensors: stock|stock errs 5 % (so G2 is armed); S_hid +0.7 %; S_mid|w0.75 -0.5 %; S_ext|w0.75 +3 % (fails G1); S_fuse|w0.5 is exact except in
    category C where it is 20 % high (fails G2); every other candidate +30 %."""
    cats = [c for c in "ABCDE" for _ in range(3)]
    n = len(cats)
    v = {nm: np.full(n, 130.0) for nm in I.candidate_names()}
    v["stock|stock"] = np.full(n, 105.0)
    v["S_hid"] = np.full(n, 100.7)
    v["S_mid|w0.75"] = np.full(n, 99.5)
    v["S_ext|w0.75"] = np.full(n, 103.0)
    f = np.full(n, 100.0)
    f[[i for i, c in enumerate(cats) if c == "C"]] = 120.0
    v["S_fuse|w0.5"] = f
    return hand_context({k: (x, x) for k, x in v.items()}, cats)


def test_guards_g1_g2_and_the_admissible_set():
    assert I.g1_ok(2.0, -2.0) and not I.g1_ok(2.001, 0.0) and not I.g1_ok(0.0, -2.001) and not I.g1_ok(2.0, 0.0, inclusive=False)
    sm = {"ip": {"A": 5.0, "B": 9.99, "C": 12.0}, "v3b": {"A": 5.0, "B": 5.0, "C": 5.0}}
    cm = {"ip": {"A": 16.0, "B": 15.0, "C": 20.0}, "v3b": {"A": 1.0, "B": 1.0, "C": 1.0}}
    assert I.g2_violations(sm, cm, ["A", "B", "C"]) == 1                          # A: stock 5 < 10 and 16 > 15; B: 15 is not above 15; C: stock 12 is not below 10
    assert I.g2_violations(sm, cm, ["A", "B", "C"], above_strict=False) == 2
    assert I.g2_violations({"ip": {"A": 10.0}, "v3b": {"A": 5.0}}, {"ip": {"A": 50.0}, "v3b": {"A": 1.0}}, ["A"]) == 0 and I.g2_violations({"ip": {"A": 10.0}, "v3b": {"A": 5.0}}, {"ip": {"A": 50.0}, "v3b": {"A": 1.0}}, ["A"], below_strict=False) == 1
    # per sensor: the stock median < 10 under ip only, the candidate > 15 under v3b only: no violation per sensor, a violation if the category median is the worse sensor's
    sm2, cm2 = {"ip": {"A": 5.0}, "v3b": {"A": 30.0}}, {"ip": {"A": 1.0}, "v3b": {"A": 40.0}}
    assert I.g2_violations(sm2, cm2, ["A"]) == 0 and I.g2_violations(sm2, cm2, ["A"], mode="worst_sensor") == 0
    sm3, cm3 = {"ip": {"A": 5.0}, "v3b": {"A": 5.0}}, {"ip": {"A": 1.0}, "v3b": {"A": 40.0}}
    assert I.g2_violations(sm3, cm3, ["A"]) == 1 and I.g2_violations(sm3, cm3, ["A"], mode="worst_sensor") == 1
    sm4, cm4 = {"ip": {"A": 5.0}, "v3b": {"A": 12.0}}, {"ip": {"A": 20.0}, "v3b": {"A": 1.0}}
    assert I.g2_violations(sm4, cm4, ["A"]) == 1 and I.g2_violations(sm4, cm4, ["A"], mode="worst_sensor") == 0       # the worse-sensor reading differs from the per-sensor reading
    ctx = g_scenario()
    names = I.candidate_names()
    err = {n: I.errors(ctx, n) for n in names + [I.STOCK]}
    cmed = I.category_medians(ctx, names + [I.STOCK])
    allm = np.ones(len(ctx["cat"]), dtype=bool)
    on = I.insample(ctx, names, allm, True, cmed, err)
    assert sorted(on["admissible"]) == ["S_hid", "S_mid|w0.75"] and on["pick"] == "S_hid"          # S_ext|w0.75 fails G1, S_fuse|w0.5 fails G2, the rest fail G1; S_hid within 0.3 of S_mid|w0.75, fewer constants
    assert on["guards"]["S_ext|w0.75"] == dict(g1=False, g2_violations=0) and on["guards"]["S_fuse|w0.5"]["g1"] and on["guards"]["S_fuse|w0.5"]["g2_violations"] == 2
    off = I.insample(ctx, names, allm, False, cmed, err)
    assert off["pick"] == "S_fuse|w0.5" and len(off["admissible"]) == 16
    rf = I.insample(ctx, names, allm, True, cmed, err, dict(I.READING, guard_order="rule_first"))
    assert rf["pick"] == "S_hid"


def test_leave_one_category_out_procedure():
    ctx = g_scenario()
    on = I.loco(ctx, True)
    # in the fold that holds out C the training categories do not contain the G2 violation of S_fuse|w0.5, so it is admissible there and wins on its in-sample score
    assert on["chosen"] == {"A": "S_hid", "B": "S_hid", "C": "S_fuse|w0.5", "D": "S_hid", "E": "S_hid"} and on["folds"] == 5 and on["folds_no_candidate"] == 0
    e = {c: on["ape"]["ip"][ctx["cat"] == c] for c in "ABCDE"}
    assert e["C"].tolist() == [20.0, 20.0, 20.0] and e["A"][0] == pytest.approx(0.7)              # the held-out items are scored with the fold's winner
    assert on["median"]["ip"] == pytest.approx(0.7) and on["score"] == pytest.approx(0.7) and on["g1"]
    assert on["g2_violations"] == 2 and not (on["g2_violations"] == 0)                          # on the pooled held-out predictions category C ends at 20 % (> 15) with a stock median of 5 %
    off = I.loco(ctx, False)
    assert set(off["chosen"].values()) == {"S_fuse|w0.5"} and off["score"] == pytest.approx(0.0, abs=1e-9)
    # no admissible candidate: every candidate +30 % -> G1 fails everywhere -> the shipped gate on every fold
    cats = [c for c in "ABC" for _ in range(2)]
    ctx2 = hand_context({**{n: (np.full(6, 130.0),) * 2 for n in I.candidate_names()}, "stock|stock": (np.full(6, 105.0),) * 2}, cats)
    r = I.loco(ctx2, True)
    assert set(r["chosen"].values()) == {"stock|stock"} and r["folds_no_candidate"] == 3 and r["score"] == pytest.approx(5.0) and r["signed"]["ip"] == pytest.approx(5.0)
    assert I.loco(ctx2, False)["folds_no_candidate"] == 0
    # the held-out category never enters its own fold: X is exact on category A (5 of the 8 items) and 50 % off elsewhere, Y is 3 % off everywhere; with A in the training set X would win
    cats3 = ["A"] * 5 + ["B", "C", "D"]
    base = {n: np.full(8, 130.0) for n in I.candidate_names()}
    base["S_hid"] = np.where(np.array(cats3) == "A", 100.0, 150.0)
    base["S_mid"] = np.full(8, 103.0)
    ctx3 = hand_context({**{k: (v, v) for k, v in base.items()}, "stock|stock": (np.full(8, 105.0),) * 2}, cats3)
    assert I.insample(ctx3, I.candidate_names(), np.ones(8, bool), False, I.category_medians(ctx3, I.candidate_names() + [I.STOCK]))["pick"] == "S_hid"
    assert I.loco(ctx3, False)["chosen"]["A"] == "S_mid"                                              # trained on B, C, D only, where S_hid is 50 % off


def test_registered_readings_are_the_default():
    assert I.READING == dict(floor=True, stored_blend=False, g1_inclusive=True, g2_below_strict=True, g2_above_strict=True, tol_inclusive=True, guard_order="admissible_first", g2_mode="per_sensor")


def test_label_of_the_verdict_of_0_6():
    assert I.label_of(-5.0, -0.1, 1.0, -1.0, 0.5)["label"] == "CANDIDATE"
    assert I.label_of(-5.0, -0.1, 1.0, -1.0, 1.0)["label"] == "CANDIDATE"                      # the 1.0 bound is inclusive
    r = I.label_of(-5.0, -0.1, 1.0, -1.0, 1.01)
    assert r["label"] == "IMPROVES, NOT A CANDIDATE" and r["failed"] == ["chain masks"]
    assert I.label_of(-5.0, -0.1, 2.001, 0.0, 0.0)["label"] == "IMPROVES, NOT A CANDIDATE" and I.label_of(-5.0, -0.1, 2.0, -2.0, 0.0)["label"] == "CANDIDATE"
    r = I.label_of(-5.0, -0.1, 0.0, 0.0, None)
    assert r["label"] == "IMPROVES, NOT A CANDIDATE" and r["failed"] == ["chain not evaluated"] and r["c3"] is None            # no arm chosen on GT: never a CANDIDATE
    assert I.label_of(-5.0, 0.0, 0.0, 0.0, 0.0)["label"] == "NULL"                               # an interval that touches 0 includes it
    assert I.label_of(0.0, 5.0, 0.0, 0.0, 0.0)["label"] == "NULL"
    assert I.label_of(0.0125, 10.9, 5.3, -2.0, None)["label"] == "WORSE" and I.label_of(1e-9, 3.0, 0.0, 0.0, None)["label"] == "WORSE"
    assert I.label_of(-0.0001, 10.9, 5.3, -2.0, None)["label"] == "NULL"


# ------------------------------------------------------------------------------------------------------------------------------ the bootstrap
def brute_median_draws(values, cat_codes, draws):
    out = []
    for d in draws:
        idx = np.concatenate([np.flatnonzero(cat_codes == c) for c in d])
        out.append(np.median(values[idx]))
    return np.array(out)


def test_weighted_median_and_bootstrap_equal_brute_force_resampling():
    rng = np.random.default_rng(5)
    cats = np.array(["a", "a", "b", "c", "c", "c", "d", "e", "e"])
    codes = np.array([0, 0, 1, 2, 2, 2, 3, 4, 4])
    v = rng.uniform(0, 50, 9)
    K, B, seed = 5, 300, 11
    D = np.random.default_rng(seed).integers(0, K, size=(B, K))
    C = I.draw_counts(K, B, seed)
    assert C.sum(axis=1).tolist() == [K] * B and (C == np.stack([np.bincount(d, minlength=K) for d in D])).all()
    W = C[:, codes]
    assert np.allclose(I.weighted_median(v, W), brute_median_draws(v, codes, D), atol=1e-12)
    assert np.array_equal(I.draw_counts(K, B, seed, "per_replicate"), I.draw_counts(K, B, seed, "per_replicate")) and I.draw_counts(K, 50, seed, "choice").shape == (50, K)
    ctx = hand_context({"X": (v, v[::-1].copy()), "plane|stock": (v + 3, v + 1), "blend|w0.75": (v + 4, v)}, list(cats), true=np.full(9, 100.0))
    series = I.series_of(ctx)
    med = I.boot_medians(ctx, series, B, seed)
    ds = I.draw_stats(med, ["X", "plane|stock", "blend|w0.75"])
    e = I.errors(ctx, "X")
    ref_ip, ref_v3b = brute_median_draws(e["ip"][0], codes, D), brute_median_draws(e["v3b"][0], codes, D)
    assert np.allclose(ds[("X", "ip")], ref_ip) and np.allclose(ds[("X", "v3b")], ref_v3b) and np.allclose(ds[("X", "score")], np.maximum(ref_ip, ref_v3b))
    pl = I.errors(ctx, "plane|stock")
    pip, pv3 = brute_median_draws(pl["ip"][0], codes, D), brute_median_draws(pl["v3b"][0], codes, D)
    assert np.allclose(ds[("X", "d_plane")], np.maximum(ref_ip, ref_v3b) - np.maximum(pip, pv3))         # paired: the same draws for every configuration and both sensors
    lo, hi = I.ends(np.arange(1001.0))
    assert (lo, hi) == (25.0, 975.0)
    ie = I.interval_ends(med, ["X", "plane|stock", "blend|w0.75"])
    assert ie["X"]["d_plane_lo"] == pytest.approx(np.percentile(ds[("X", "d_plane")], 2.5)) and ie["plane|stock"]["d_plane_lo"] == 0.0 == ie["plane|stock"]["d_plane_hi"]


def test_the_tool_and_this_file_import_only_numpy_pandas_and_the_standard_library():
    for f in ("pipeline/tools/s3deasy_dev_indep.py",):
        src = (ROOT / f).read_text()
        names = set()
        for node in ast.walk(ast.parse(src)):
            if isinstance(node, ast.Import):
                names |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom) and node.module:
                names.add(node.module.split(".")[0])
        assert names <= set(sys.stdlib_module_names) | {"numpy", "pandas", "__future__"}, names
        assert not (names & {"eval", "tools", "foodscan"})
    tst = ast.parse((ROOT / "pipeline/tests/test_s3deasy_dev_indep.py").read_text())
    mods = set()
    for node in ast.walk(tst):
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            mods.add(node.module.split(".")[0])
    assert mods - set(sys.stdlib_module_names) - {"numpy", "pandas", "pytest", "__future__"} == {"tools"}          # the only project import is the tool under test


def test_monte_carlo_summary_z_scores_flags_and_label_counts():
    B = 10_000
    se = math.sqrt(0.025 * 0.975 / B)
    key = ("gt/B/all46/all", "X", "score", "lo")
    smooth = [float(v) for v in np.linspace(4.9, 5.1, 100)]
    acc = {key: dict(vals=smooth, n_lt=250_000, n_le=250_000, total=10_000_000, committed=5.0, source="tables.csv"),
           ("gt/B/all46/all", "Y", "score", "lo"): dict(vals=smooth, n_lt=200_000, n_le=210_000, total=10_000_000, committed=5.3, source="tables.csv"),            # far from my mean
           ("gt/B/all46/all", "Z", "score", "hi"): dict(vals=[7.0] * 100, n_lt=9_700_000, n_le=9_700_000, total=10_000_000, committed=7.0, source="summary.json"),     # a data value in all seeds, equal
           ("gt/B/all46/all", "W", "score", "hi"): dict(vals=[7.0] * 100, n_lt=9_700_000, n_le=9_700_000, total=10_000_000, committed=7.5, source="summary.json")}   # a data value in all seeds, the committed end differs
    df = I.summarize_seeds(acc, B)
    r = df.set_index("config")
    assert r.loc["X", "z"] == pytest.approx((5.0 - 5.0) / np.std(smooth, ddof=1), abs=1e-9) == 0.0 and r.loc["X", "mc_se"] == pytest.approx(np.std(smooth, ddof=1)) and r.loc["X", "n_seeds"] == 100
    assert r.loc["X", "z_cdf"] == 0.0                                                                    # F(< v) = F(<= v) = 0.025: v is a valid sample quantile
    assert r.loc["Y", "z"] == pytest.approx((5.3 - 5.0) / np.std(smooth, ddof=1)) and r.loc["Y", "z_cdf"] == pytest.approx((0.021 - 0.025) / se)       # F(<= v) = 0.021 < q
    assert r.loc["Z", "z"] == 0.0 and r.loc["Z", "z_cdf"] == pytest.approx((0.97 - 0.975) / se) and r.loc["Z", "n_distinct_ends"] == 1
    assert r.loc["W", "z"] > 1e9 and r.loc["W", "mc_se"] < 1e-9
    assert I.end_tol(10.0, "tables.csv") == pytest.approx(5e-9 * (1 + 1e-6) + 1e-12) and I.end_tol(10.0, "summary.json") == 1e-9
    df["flagged"] = I.flag_ends(df)
    assert df.set_index("config")["flagged"].to_dict() == {"X": False, "Y": True, "Z": True, "W": True}      # Y by the sd (smooth: only 100 distinct values >= 40) and the count z, Z by the count z, W by both
    zero = {("gt/B/all46/all", "loco"): dict(neg=26, eq=0, pos=974, total=1000, los=[0.1, -0.2, 0.3, -0.1], his=[9.0, 10.0, -0.5, 11.0])}
    ls = I.label_stability(zero)
    assert ls["share_at_or_below_0"] == 0.026 and ls["seeds_with_lo_above_0"] == 2 and ls["seeds_with_lo_at_or_below_0"] == 2 and ls["seeds_with_hi_below_0"] == 1 and ls["lo_mean"] == pytest.approx(0.025)
    lc = I.label_counts(zero).iloc[0]
    assert (lc["seeds_worse"], lc["seeds_improves"], lc["seeds_null"]) == (2, 1, 1)


# ------------------------------------------------------------------------------------------------------------------------------ the doc check
def test_numeric_tokens_and_paragraph_check():
    p = "* The rule (`voldial_r2a.loco`, 16 candidates) scores 11.5 [7.1, 22.5] for S_mid|w0.75 against 7.7; difference -1.8 in 10 of 21 folds (sha a24b48726d44, file s3deasy_score)."
    assert I.numeric_tokens(p) == ["16", "11.5", "7.1", "22.5", "7.7", "-1.8", "10", "21"]
    good = [("i", 16), ("1", 11.5), ("1", 7.1), ("1", 22.5), ("1", 7.7), ("1", -1.8), ("i", 10), ("i", 21)]
    rec = []
    I.check_paragraph(rec, "t", "p", p, good)
    assert len(rec) == 8 and all(r["ok"] for r in rec)
    rec = []
    I.check_paragraph(rec, "t", "p", p, [good[0], ("1", 11.6)] + good[2:])
    assert sum(not r["ok"] for r in rec) == 1
    rec = []
    I.check_paragraph(rec, "t", "p", p, good[:5])
    assert rec[0]["kind"] == "count" and not rec[0]["ok"]
    rec = []
    I.check_paragraph(rec, "t", "p", "see section 3.3 and condition 2", [("s", "3.3"), ("s", "2")])
    assert all(r["ok"] and r["kind"] == "structural" for r in rec)
    assert I.doc_config("S_mid/w0.75") == "S_mid|w0.75" and I.parse_pm("5.8 [3.9, 11.1]") == (5.8, 3.9, 11.1) and I.parse_pm("x") is None and I.parse_pair("0.7 / -0.1") == (0.7, -0.1)
    assert I.render("2", 0.0125) == "0.01" and I.render("1", -0.04) == "-0.0" and I.render("i", 10.0) == "10"


# ------------------------------------------------------------------------------------------------------------------------------ the committed files
ROWS_OK = I.PATHS["rows"].exists() and I.PATHS["tables"].exists() and I.PATHS["summary"].exists() and I.PATHS["frozen"].exists()


@pytest.fixture(scope="module")
def rows():
    return I.load_rows()


@pytest.fixture(scope="module")
def prep(rows):
    return I.prepare_contexts(rows)


@pytest.mark.skipif(not ROWS_OK, reason="the committed item rows / outputs are not on this machine")
def test_point_statistics_of_every_configuration_equal_tables_csv(rows, prep):
    tab = pd.read_csv(I.PATHS["tables"])
    mine = pd.concat([I.point_table(pc["ctx"]) for pc in prep], ignore_index=True)
    t, s = I.compare_points(mine, tab)
    assert s["rows_compared"] == 508 and s["rows_only_mine"] == 0 and s["rows_only_committed"] == 0
    assert s["disagreements"] == 0 and s["numbers_compared"] == 7620 and s["point_numbers"] == 4572 and s["max_abs_diff_points"] < 5.0e-9 + 1e-12
    # a planted wrong number in a copy of tables.csv is caught, a change below the print rounding is not
    bad = tab.copy()
    i = bad.index[(bad.config == "S_mid|w0.75") & (bad.masks == "gt") & (bad.rung == "B") & (bad.set == "all46") & (bad["pop"] == "all")][0]
    bad.loc[i, "score"] += 1e-6
    assert I.compare_points(mine, bad)[1]["disagreements"] == 1
    ok = tab.copy()
    ok.loc[i, "score"] += 1e-10
    assert I.compare_points(mine, ok)[1]["disagreements"] == 0


@pytest.mark.skipif(not ROWS_OK, reason="the committed item rows / outputs are not on this machine")
def test_selection_picks_and_loco_results_equal_summary_json(prep):
    summ = json.loads(I.PATHS["summary"].read_text())
    recs = I.selection_compare(prep, summ)
    assert len(recs) == 1184 + 7 * 16 and all(r["ok"] for r in recs)
    bad = json.loads(json.dumps(summ))
    bad["selection"]["gt/B/all46/all"]["loco"]["chosen"]["apple"] = "S_hid"
    assert sum(not r["ok"] for r in I.selection_compare(prep, bad)) == 1


@pytest.mark.skipif(not ROWS_OK, reason="the committed item rows / outputs are not on this machine")
def test_the_freeze_is_reproduced(rows):
    r = I.freeze_check(rows, None)
    assert r["t1_choice_reproduced"] is True and r["frozen_arm_point_scores_reproduced"] is True and r["freeze_file_consistent"] is True
    assert r["t1_recomputed"]["name"] == "S_mid|w0.75" and r["t1_recomputed"]["tied_within_tolerance"] == ["S_mid|w0.75"] and r["t1_recomputed"]["t2"] == "S_hid" and r["t1_recomputed"]["t3"] == "S_mid"
    assert r["t1_recomputed"]["runner_up"] == "S_hid|w0.25" and r["t1_recomputed"]["margin_to_runner_up"] == pytest.approx(0.8506349612, abs=1e-9)
    assert all(v["agrees_tables"] and v["agrees_frozen"] for v in r["scores_16"].values()) and len(r["scores_16"]) == 16
    assert r["scores_16"]["S_mid|w0.75"]["mine"] == pytest.approx(5.829466374194897, abs=1e-12)
    assert r["controls"]["score_of_S_mid_with_w_read_as_weight_on_the_S_arm"] == pytest.approx(8.430403562, abs=1e-8)
    assert r["freeze_file"]["sha256_matches_stated"] and r["freeze_file"]["commit_a3_matches"]


@pytest.mark.skipif(not ROWS_OK, reason="the committed item rows / outputs are not on this machine")
def test_registered_seed_replay_reproduces_committed_interval_ends_and_the_verdict(prep):
    tab, summ = pd.read_csv(I.PATHS["tables"]), json.loads(I.PATHS["summary"].read_text())
    comm = I.committed_intervals(tab, summ)
    pc = next(p for p in prep if p["key"] == "gt/B/all46/all")
    ds = I.draw_stats(I.boot_medians(pc["ctx"], pc["series"], I.B_REG, I.SEED_REG), pc["names"])
    lo, hi = I.ends(ds[("loco", "d_plane")])
    assert lo == pytest.approx(0.01246675261869612, abs=1e-12) and hi == pytest.approx(10.926860643296614, abs=1e-12)        # the full-precision numbers of summary.json
    for (key, n, stat), c in comm.items():
        if key == "gt/B/all46/all" and (n, stat) in ds:
            a, b = I.ends(ds[(n, stat)])
            assert abs(a - c[0]) <= I.end_tol(c[0], c[2]) and abs(b - c[1]) <= I.end_tol(c[1], c[2]), (n, stat)
    # a planted wrong interval end in the committed numbers is not reproduced
    key = ("gt/B/all46/all", "plane|stock", "score")
    assert abs(I.ends(ds[("plane|stock", "score")])[0] - (comm[key][0] + 0.01)) > I.end_tol(comm[key][0], "tables.csv")
    # the registered text does not name the category order: the reverse order does NOT reproduce the committed ends, the alphabetical one does
    K = len(set(pc["ctx"]["cat"]))
    C = I.draw_counts(K, I.B_REG, I.SEED_REG, order=np.arange(K)[::-1])
    d2 = I.draw_stats(I.boot_medians(pc["ctx"], pc["series"], counts=C), pc["names"])
    assert any(abs(I.ends(d2[(n, st)])[0] - c[0]) > 1e-6 for (k, n, st), c in comm.items() if k == "gt/B/all46/all" and (n, st) in d2)


@pytest.mark.skipif(not ROWS_OK, reason="the committed item rows / outputs are not on this machine")
def test_the_registered_verdict_is_reproduced(prep):
    summ = json.loads(I.PATHS["summary"].read_text())
    rec, cmps = I.verdict_report(prep, summ)
    assert all(c["ok"] for c in cmps) and len(cmps) == 87
    p = rec["primary"]
    assert p["label"] == "WORSE" and (p["folds"], p["folds_no_candidate"], p["n_admissible_all_rows"]) == (21, 10, 0) and p["flags"]["c3"] is None
    assert p["score"] == pytest.approx(11.462732289943403, abs=1e-12) and p["diff"] == pytest.approx(3.7955006295101708, abs=1e-12) and p["diff_lo"] == pytest.approx(0.01246675261869612, abs=1e-12)
    assert rec["guards_off"]["label"] == "NULL" and rec["guards_off"]["picks"] == {"S_mid|w0.75": 21}
    assert [rec["populations"][k]["label"] for k in ("all46/ge20", "without6/all", "without6/ge20")] == ["NULL", "WORSE", "WORSE"]
    bad = json.loads(json.dumps(summ))
    bad["verdict"]["label"] = "NULL"
    assert sum(not c["ok"] for c in I.verdict_report(prep, bad)[1]) == 1


@pytest.mark.skipif(not ROWS_OK, reason="the committed item rows / outputs are not on this machine")
def test_the_open_readings_that_matter(rows):
    tab = pd.read_csv(I.PATHS["tables"])
    df, det = I.readings_sensitivity(rows, tab, B=500)
    d = df.set_index("reading")
    assert d.loc["primary", "fold_choices_changed"] == 0 and d.loc["primary", "loco_scores_changed"] == 0
    for k in ("G1: 'within +-2 %' read as strictly inside (|signed median| < 2)", "G2: 'below 10 %' read as at most 10 %", "G2: 'above 15 %' read as at least 15 %", "rule: 'within 0.3 points' read as strictly inside (< 0.3)"):
        assert d.loc[k, "fold_choices_changed"] == 0
    assert d.loc["G2: a category's median read as the worse sensor's median", "fold_choices_changed"] > 100
    assert d.loc["blend without the 1 mL floor", "committed_point_numbers_contradicted"] == 6 and d.loc["baseline blend|w0.75 taken from its stored arm rows", "committed_point_numbers_contradicted"] > 100


@pytest.mark.skipif(not ROWS_OK, reason="the committed item rows / outputs are not on this machine")
def test_the_doc_numbers_of_sections_3_and_4_agree_and_a_planted_change_is_caught(prep):
    N = I.Numbers(prep)
    text = I.PATHS["doc"].read_text()
    r = I.doc_check_main(N, text, ("10", "44", "07"))
    assert (r["n_fail_numbers"], r["n_fail_structural"], r["n_fail_count"], r["n_fail_claims"], r["n_row_set_mismatch"]) == (0, 0, 0, 0, 0)
    assert r["n_numbers"] > 200 and r["n_table_cells"] > 600 and r["n_claims"] >= 15
    for old, new in (("paired difference 3.8 [0.0, 10.9]. The lower end", "paired difference 3.9 [0.0, 10.9]. The lower end"), ("| 7.2 [5.9, 11.4] | 0.7 / -4.3 | S_hid |", "| 7.2 [5.9, 11.4] | 0.7 / -4.4 | S_hid |"),
                     ("S_mid is higher but not distinguishable", "S_mid (n = 12) is higher but not distinguishable")):
        assert old in text
        assert I.doc_check_main(N, text.replace(old, new, 1), ("10", "44", "07"))["n_fail_numbers"] + I.doc_check_main(N, text.replace(old, new, 1), ("10", "44", "07"))["n_fail_count"] >= 1
    assert I.doc_check_main(N, "\n".join(ln for ln in text.split("\n") if not ln.startswith("| S_hid/w0.25 | candidate | 6.7")), ("10", "44", "07"))["n_row_set_mismatch"] == 1


@pytest.mark.skipif(not I.PATHS["real"].exists(), reason="the real-cell table is not on this machine")
def test_real_cells_table_arithmetic_and_cells():
    r = I.real_cells_check(I.PATHS["doc"].read_text())
    assert r["n_comparison_fail"] == 0 and r["n_table_cell_fail"] == 0 and r["reading_tokens_ok"] and r["caption_tokens_ok"] and r["doc_reading_order_ok"]
    assert r["mean_abs"]["R0"] == pytest.approx(3.336321508, abs=1e-8) and r["worst_abs"]["S_raw"] == pytest.approx(55.125217, abs=1e-5) and r["n_comparisons"] == 48


@pytest.mark.skipif(not ROWS_OK, reason="the committed item rows / outputs are not on this machine")
def test_order_of_events_from_git():
    g = I.git_facts(I.PATHS["doc"].read_text())
    assert g["order_by_commit_time"] and g["order_by_ancestry"]
    assert [g["commits"][k]["short"] for k in ("A3", "item_rows", "scoring", "freeze")] == ["37025c9d", "7060348b", "046f465a", "1ec66a28"]
    assert all(v["commits_after_that_event"] == [] and v["last_commit_not_after_event"] and v["diff_to_event_commit_empty"] for v in g["files"].values())
    assert g["frozen_json"]["unchanged_since_freeze"] and g["frozen_json"]["matches_stated"] and all(v["ok"] for v in g["doc_stated_times"].values())
