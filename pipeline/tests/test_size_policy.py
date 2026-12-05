"""eval.size_policy (docs/SIZE_POLICY.md 0.5 / 0.6): the policies, the floor and missing-value rules, the grid / bias fit and its tie rules.  Synthetic items with a planted size effect."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import size_policy as SP  # noqa: E402


def planted(n=400, seed=0):
    """Small items (3-18 mL, half of them): carving over-estimates by 40 %, plane closing is exact; large items (40-200 mL): carving exact, plane closing 8 % low.  Stock = carve (gate on)."""
    rng = np.random.default_rng(seed)
    small = rng.random(n) < 0.5
    vt = np.where(small, rng.uniform(3, 18, n), rng.uniform(40, 200, n))
    vc = np.where(small, vt * 1.4, vt) * np.exp(rng.normal(0, 0.02, n))
    vp = np.where(small, vt, vt * 0.92) * np.exp(rng.normal(0, 0.02, n))
    h = np.where(small, rng.uniform(2, 5, n), rng.uniform(12, 40, n))            # thin items are the small ones
    return vt, vc.copy(), vc, vp, h


def test_floor_and_missing_value_rules():
    Vs, Vc, Vp = SP.prepare([0.4, 50.0, 30.0], [np.nan, 60.0, np.inf], [np.nan, np.nan, 20.0])
    assert list(Vs) == [1.0, 50.0, 30.0] and list(Vc) == [1.0, 60.0, 30.0] and list(Vp) == [1.0, 50.0, 20.0]      # vc <- vs, vp <- vs, everything floored at 1 mL
    out = SP.apply("P1", {}, [0.4], [np.nan], [0.2])
    assert out[0] == 1.0                                                                                          # every output is floored
    assert np.isnan(SP.prepare([np.nan], [5.0], [5.0])[0][0])                                                     # a non-finite stock volume stays NaN (the item is dropped from the tables)


def test_p0_p1_p2_and_the_global_bias_is_the_median_log_ratio():
    vt, vs, vc, vp, h = planted()
    assert np.allclose(SP.apply("P0", {}, vs, vc, vp), SP.floor(vs)) and np.allclose(SP.apply("P1", {}, vs, vc, vp), SP.floor(vp))
    f = SP.fit("P2", vs, vc, vp, h, vt)
    assert f["b"] == pytest.approx(float(np.median(np.log(vt / SP.floor(vs)))))
    assert np.allclose(SP.apply("P2", f, vs, vc, vp), SP.floor(vs) * np.exp(f["b"]))
    assert abs(np.median(SP.signed(SP.apply("P2", f, vs, vc, vp), vt))) < 1.0                                    # the bias zeroes the signed median


def test_size_switch_recovers_the_planted_threshold_and_beats_stock_and_the_global_bias():
    vt, vs, vc, vp, h = planted()
    f = SP.fit("P3", vs, vc, vp, h, vt)
    assert f["tau"] in (20.0, 30.0, 40.0) and f["n"] == len(vt)
    e0 = np.median(SP.ape(SP.apply("P0", {}, vs, vc, vp), vt))
    e2 = np.median(SP.ape(SP.apply("P2", SP.fit("P2", vs, vc, vp, h, vt), vs, vc, vp), vt))
    e3 = np.median(SP.ape(SP.apply("P3", f, vs, vc, vp), vt))
    assert e3 < 0.5 * e0 and e3 < 0.5 * e2 and e3 == pytest.approx(f["objective"])
    out = SP.apply("P3", {"tau": 20.0}, vs, vc, vp)
    assert np.allclose(out[vc < 20], SP.floor(vp)[vc < 20]) and np.allclose(out[vc >= 20], SP.floor(vs)[vc >= 20])


def test_blend_weights_limit_cases_and_fit():
    vs = vc = np.array([5.0, 20.0, 400.0])
    vp = np.array([4.0, 16.0, 300.0])
    out = SP.apply("P4", {"tau": 20.0, "k": 8}, vs, vc, vp)
    assert out[0] == pytest.approx(4.0, rel=1e-3) and out[2] == pytest.approx(400.0, rel=1e-3)                    # far below tau: plane, far above: carve
    assert out[1] == pytest.approx(np.sqrt(20.0 * 16.0))                                                            # at s = tau: w = 1/2, the geometric mean
    vt, vs, vc, vp, h = planted()
    f4, f3 = SP.fit("P4", vs, vc, vp, h, vt), SP.fit("P3", vs, vc, vp, h, vt)
    assert f4["tau"] in SP.TAUS and f4["k"] in SP.KS and f4["objective"] <= f3["objective"] + 0.5
    f6 = SP.fit("P6", vs, vc, vp, h, vt)
    base = SP.apply("P4", {"tau": f6["tau"], "k": f6["k"]}, vs, vc, vp)
    assert f6["b"] == pytest.approx(float(np.median(np.log(vt / base))))                                          # b is the median log ratio of the P4 output of the chosen grid point
    assert np.allclose(SP.apply("P6", f6, vs, vc, vp), SP.floor(base * np.exp(f6["b"])))


def test_height_switch_uses_the_median_height_and_keeps_stock_when_it_is_missing():
    vt, vs, vc, vp, h = planted()
    f = SP.fit("P5", vs, vc, vp, h, vt)
    assert f["h"] in (6.0, 8.0, 10.0) and f["objective"] < 0.5 * np.median(SP.ape(vs, vt))                       # thin items (2-5 mm) are the small ones; any h in 5..12 separates them
    h2 = h.copy()
    h2[0] = np.nan
    out = SP.apply("P5", {"h": 8.0}, vs, vc, vp, h2)
    assert out[0] == SP.floor(vs)[0]
    with pytest.raises(ValueError):
        SP.apply("P5", {"h": 8.0}, vs, vc, vp)


def test_ties_go_to_the_earlier_grid_point_and_unknown_policies_raise():
    n = 50
    vt = np.full(n, 100.0)
    vs = vc = np.full(n, 100.0)
    vp = np.full(n, 80.0)
    assert SP.fit("P3", vs, vc, vp, None, vt)["tau"] == SP.TAUS[0]                                                # every item is large: all taus are equal, the first wins
    assert SP.fit("P4", vs, vc, vp, None, vt)["tau"] == SP.TAUS[0] or SP.fit("P4", vs, vc, vp, None, vt)["objective"] <= 20.0 + 1e-9
    with pytest.raises(ValueError):
        SP.apply("P9", {}, vs, vc, vp)
    with pytest.raises(ValueError):
        SP.fit("P3", [np.nan], [1.0], [1.0], None, [5.0])                                                           # no usable training item
    assert SP.N_PARAMS == {"P0": 0, "P1": 0, "P2": 1, "P3": 1, "P4": 2, "P5": 1, "P6": 3}
