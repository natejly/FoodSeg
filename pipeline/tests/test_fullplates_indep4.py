"""Tests of the independent stage-4 tool (pipeline/tools/fullplates_indep4.py): hand-made inputs only, no HOLD row is read."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import fullplates_indep4 as me  # noqa: E402


def ans(sheet=True, air=True, low=1.0, typ=1.5, high=3.0, dim=80.0, ht=15.0, conf=0.9):
    return dict(parsed=True, sheet=sheet, air=air, low=low, typ=typ, high=high, dim=dim, ht=ht, conf=conf)


RD = dict(me.DEFAULT_RD)


def test_class_limits_are_inclusive_or_exclusive_as_read():
    a = ans()
    assert me.classify(a, a, RD, "S") == (True, "in")
    assert me.classify(ans(conf=0.8), ans(conf=0.8), RD, "S")[0]                       # confidence 0.8 inclusive
    assert not me.classify(ans(conf=0.79999), a, RD, "S")[0]
    assert me.classify(ans(typ=8.0, high=3.0), ans(typ=8.0), RD, "S")[0]              # typical 8 inclusive
    assert not me.classify(ans(typ=8.01), ans(typ=8.01), RD, "S")[0]
    assert not me.classify(ans(typ=1.0), ans(typ=2.0), RD, "S")[0]                    # ratio exactly 2 is not less than 2
    assert me.classify(ans(typ=1.0), ans(typ=1.99), RD, "S")[0]
    assert me.classify(ans(typ=1.0), ans(typ=2.0), dict(RD, ratio_incl=True), "S")[0]


def test_s2_adds_the_flat_thin_branch():
    flat = ans(air=False, high=4.0)
    assert not me.classify(flat, flat, RD, "S")[0]
    assert me.classify(flat, flat, RD, "S2")[0]                                       # both high <= 4, inclusive
    assert not me.classify(ans(air=False, high=4.01), flat, RD, "S2")[0]
    assert not me.classify(ans(air=False, high=None), flat, RD, "S2")[0]              # a missing high thickness does not satisfy the clause
    one_air = ans(air=True, high=9.0)
    assert not me.classify(one_air, ans(air=False, high=9.0), RD, "S2")[0]
    assert me.classify(one_air, ans(air=False, high=9.0), dict(RD, s2_air="any_air_or_both_high"), "S2")[0]
    assert not me.classify(ans(conf=0.0), ans(), RD, "S2")[0] and me.classify(ans(conf=0.0), ans(), RD, "Sany")[0]


def test_cap_unit_and_size_conditions():
    tab = pd.DataFrame([dict(name="chip", sources="chain", in_S=True, in_S2=True, in_Sany=True, t=2.0, H=10.0, L=100.0)])
    lk = me.make_lookup(tab, RD)
    V, A, h = np.full(5, 30.0), np.array([20.0, 20.0, 100.0, 20.0, 100.01]), np.array([5.0, 10.0, 5.0, 10.01, 5.0])
    T, aff, inc, sz = me.cap_apply(V, A, h, ["chip"] * 5, lk, "S", RD)
    assert np.allclose(T, [4.0, 4.0, 20.0, 30.0, 30.0])                                 # 20 cm2 x 2 mm = 4 mL; A <= L^2/100 = 100 cm2 inclusive, h <= H = 10 mm inclusive
    assert aff.tolist() == [True, True, True, False, False]
    T2, aff2, _, _ = me.cap_apply(np.array([3.0]), np.array([20.0]), np.array([5.0]), ["chip"], lk, "S", RD)
    assert T2[0] == 3.0 and not aff2[0]                                                 # the prior never raises a volume
    T3, aff3, _, _ = me.cap_apply(V[:1], A[:1], h[:1], ["other"], lk, "S", RD)
    assert T3[0] == 30.0 and not aff3[0] and me.cap_apply(V[:1], A[:1], h[:1], [None], lk, "S", RD)[0][0] == 30.0


def test_weighted_median_against_resampling_and_declared_draws():
    rng = np.random.default_rng(3)
    n, K, B = 30, 5, 40
    cl, vals = rng.integers(0, K, size=n), np.round(rng.normal(size=n) * 4, 1)
    idx = rng.integers(0, K, size=(B, K))
    cnt = np.bincount((idx + np.arange(B)[:, None] * K).ravel(), minlength=B * K).reshape(B, K).astype(np.int32)
    for m in ("linear", "lower", "higher"):
        assert np.allclose(me.wmedian(cnt, cl, vals, m), me.brute_median_draws(idx, cl, vals, m), equal_nan=True)
    c = me.draws(6, 12, 99)
    ref = np.random.default_rng(99).integers(0, 6, size=(12, 6))
    assert all((np.bincount(ref[b], minlength=6) == c[b]).all() for b in range(12))


def test_blend_floor_and_ape():
    assert abs(float(me.blend(0.2, 8.0, 0.75)) - 8.0 ** 0.25) < 1e-12                  # the plane volume is floored at 1 mL inside the blend
    assert np.allclose(me.ape_of([0.0, 50.0], [10.0, 100.0], [0, 1]), [100.0, 50.0])  # a missed item has APE 100
