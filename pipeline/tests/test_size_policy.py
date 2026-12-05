"""eval.size_policy (docs/SIZE_POLICY.md 0.5 / 0.6, A4 (6), A4 (7)): the policies, the floor and missing-value rules, the grid / bias fit and its tie rules.

The fit is checked against `ref_fit`, a plain-Python implementation written from the text of section 0 (its own grids, its own loops, no call into eval.size_policy), on random items that contain the
awkward values (volumes below 1 mL, a non-finite carve or plane volume, a size exactly at a grid point, a height exactly at a grid point, a non-finite height).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import size_policy as SP  # noqa: E402

REF_TAUS, REF_KS, REF_HS = (10.0, 15.0, 20.0, 30.0, 40.0, 60.0, 80.0), (1, 2, 4, 8), (4.0, 6.0, 8.0, 10.0, 15.0, 20.0)


def planted(n=400, seed=0):
    """Small items (3-18 mL, half of them): carving over-estimates by 40 %, plane closing is exact; large items (40-200 mL): carving exact, plane closing 8 % low.  Stock = carve (gate on)."""
    rng = np.random.default_rng(seed)
    small = rng.random(n) < 0.5
    vt = np.where(small, rng.uniform(3, 18, n), rng.uniform(40, 200, n))
    vc = np.where(small, vt * 1.4, vt) * np.exp(rng.normal(0, 0.02, n))
    vp = np.where(small, vt, vt * 0.92) * np.exp(rng.normal(0, 0.02, n))
    h = np.where(small, rng.uniform(2, 5, n), rng.uniform(12, 40, n))            # thin items are the small ones
    return vt, vc.copy(), vc, vp, h


# ------------------------------------------------------------------ the reference: section 0.5 / 0.2 / 0.6 written out item by item
def F(v):
    return max(v, 1.0)


def ref_output(policy, q, vs, vc, vp, hm):
    if not math.isfinite(vc):
        vc = vs
    if not math.isfinite(vp):
        vp = vs
    Fs, Fc, Fp = F(vs), F(vc), F(vp)
    s = Fc                                                                                 # A4 (6): s is the forced-carve volume floored at 1 mL
    if policy == "P0":
        v = Fs
    elif policy == "P1":
        v = Fp
    elif policy == "P2":
        v = Fs * math.exp(q["b"])
    elif policy == "P3":
        v = Fp if s < q["tau"] else Fs
    elif policy in ("P4", "P6"):
        w = 1.0 / (1.0 + (s / q["tau"]) ** q["k"])
        v = math.exp(w * math.log(Fp) + (1.0 - w) * math.log(Fc))
        if policy == "P6":
            v *= math.exp(q["b"])
    elif policy == "P5":
        v = Fp if (math.isfinite(hm) and hm < q["h"]) else Fs
    else:
        raise AssertionError(policy)
    return F(v)


def ref_median_ape(policy, q, rows):
    return float(np.median([100.0 * abs(ref_output(policy, q, *r[:4]) - r[4]) / r[4] for r in rows]))


def ref_fit(policy, vs, vc, vp, hm, vt):
    rows = [(a, b, c, d, t) for a, b, c, d, t in zip(vs, vc, vp, hm, vt) if math.isfinite(a) and math.isfinite(t) and t > 0]
    if policy == "P2":
        b = float(np.median([math.log(t / F(a)) for a, _, _, _, t in rows]))
        return {"b": b}
    if policy == "P3":
        grid = [{"tau": t} for t in REF_TAUS]
    elif policy == "P4":
        grid = [{"tau": t, "k": k} for t in REF_TAUS for k in REF_KS]
    elif policy == "P5":
        grid = [{"h": h} for h in REF_HS]
    elif policy == "P6":
        grid = []
        for t in REF_TAUS:
            for k in REF_KS:
                b = float(np.median([math.log(tt / ref_output("P4", {"tau": t, "k": k}, a, c, p, h)) for a, c, p, h, tt in rows]))
                grid.append({"tau": t, "k": k, "b": b})
    obj = [ref_median_ape(policy, q, rows) for q in grid]
    low = min(obj)
    for o, q in zip(obj, grid):
        if o <= low + 1e-9:                                                                # the earliest grid point within 1e-9 of the minimum (A4 (7))
            return q


def awkward_items(seed, n=70):
    """Random items: log-uniform true volumes, noisy estimators, and the awkward values on purpose."""
    rng = np.random.default_rng(seed)
    vt = np.exp(rng.uniform(np.log(1.5), np.log(300), n))
    vc = vt * np.exp(rng.normal(0.15, 0.2, n))
    vp = vt * np.exp(rng.normal(-0.05, 0.15, n))
    vs = np.where(rng.random(n) < 0.7, vc, vp)
    hm = rng.uniform(2, 30, n)
    vc[:6] = [10.0, 20.0, 80.0, 15.0, 40.0, 60.0]                                           # a size exactly at a grid point
    hm[6:12] = [4.0, 6.0, 8.0, 10.0, 15.0, 20.0]                                            # a height exactly at a grid point
    vc[12:15], vp[15:18] = np.nan, np.nan                                                  # carving impossible / no plane volume: replaced by the stock volume
    vs[18:21] = [0.4, 0.7, 0.2]                                                            # estimates below the 1 mL floor
    vc[21:23], vp[23:25] = [0.3, 0.9], [0.5, 0.8]
    hm[25:28] = np.nan
    vs[28], vt[28] = np.nan, 10.0                                                          # a non-finite stock volume: the item is not a training item
    return vt, vs, vc, vp, hm


# ------------------------------------------------------------------ constants of the declaration
def test_the_declared_constants():
    assert SP.POLICIES == ("P0", "P1", "P2", "P3", "P4", "P5", "P6")
    assert SP.TAUS == REF_TAUS and SP.KS == REF_KS and SP.HS == REF_HS
    assert SP.N_PARAMS == {"P0": 0, "P1": 0, "P2": 1, "P3": 1, "P4": 2, "P5": 1, "P6": 3}
    assert SP.FLOOR_ML == 1.0 and SP.TIE_PP == 1e-9


def test_floor_and_missing_value_rules():
    Vs, Vc, Vp = SP.prepare([0.4, 50.0, 30.0], [np.nan, 60.0, np.inf], [np.nan, np.nan, 20.0])
    assert list(Vs) == [1.0, 50.0, 30.0] and list(Vc) == [1.0, 60.0, 30.0] and list(Vp) == [1.0, 50.0, 20.0]      # vc <- vs, vp <- vs, everything floored at 1 mL
    out = SP.apply("P1", {}, [0.4], [np.nan], [0.2])
    assert out[0] == 1.0                                                                                          # every output is floored
    assert np.isnan(SP.prepare([np.nan], [5.0], [5.0])[0][0])                                                     # a non-finite stock volume stays NaN (the item is dropped from the tables)


def test_the_global_bias_uses_the_floored_stock_volume_hand_numbers():
    vt = np.full(5, 5.0)
    vs = np.array([0.5, 0.5, 0.5, 2.0, 2.0])                                                                      # F(vs) = 1, 1, 1, 2, 2: log(5 / F) is 1.609 three times and 0.916 twice
    f = SP.fit("P2", vs, vs, vs, None, vt)
    assert f["b"] == pytest.approx(math.log(5.0), rel=1e-12)                                                      # the raw ratios would give log(10) three times
    assert list(SP.apply("P2", {"b": math.log(5.0)}, vs, vs, vs)) == pytest.approx([5.0, 5.0, 5.0, 10.0, 10.0])
    assert f["objective"] == pytest.approx(0.0, abs=1e-9)                                                         # APE (0, 0, 0, 100, 100): median 0


def test_p0_p1_p2_and_the_global_bias_is_the_median_log_ratio():
    vt, vs, vc, vp, h = planted()
    assert np.allclose(SP.apply("P0", {}, vs, vc, vp), SP.floor(vs)) and np.allclose(SP.apply("P1", {}, vs, vc, vp), SP.floor(vp))
    f = SP.fit("P2", vs, vc, vp, h, vt)
    assert f["b"] == pytest.approx(float(np.median(np.log(vt / SP.floor(vs)))))
    assert np.allclose(SP.apply("P2", f, vs, vc, vp), SP.floor(vs) * np.exp(f["b"]))
    assert abs(np.median(SP.signed(SP.apply("P2", f, vs, vc, vp), vt))) < 1.0                                    # the bias zeroes the signed median


# ------------------------------------------------------------------ the policies against the item-by-item reference, boundaries
@pytest.mark.parametrize("policy,q", [("P0", {}), ("P1", {}), ("P2", {"b": -0.2}), ("P3", {"tau": 20.0}), ("P4", {"tau": 20.0, "k": 4}), ("P5", {"h": 8.0}), ("P6", {"tau": 30.0, "k": 2, "b": 0.1})])
def test_every_policy_equals_the_item_by_item_reference(policy, q):
    vt, vs, vc, vp, hm = awkward_items(3)
    got = SP.apply(policy, q, vs, vc, vp, hm)
    want = [ref_output(policy, q, a, b, c, d) for a, b, c, d in zip(vs, vc, vp, hm)]
    assert np.allclose(got, want, rtol=1e-12, equal_nan=True)


def test_size_and_height_switches_keep_the_stock_volume_at_the_limit():
    vs, vc, vp = np.array([100.0, 100.0, 100.0]), np.array([19.999, 20.0, 20.001]), np.array([50.0, 50.0, 50.0])
    assert list(SP.apply("P3", {"tau": 20.0}, vs, vc, vp)) == [50.0, 100.0, 100.0]                                # s < tau: plane; s == tau: stock
    h = np.array([7.999, 8.0, 8.001])
    assert list(SP.apply("P5", {"h": 8.0}, vs, vc, vp, h)) == [50.0, 100.0, 100.0]                                # hmed < h: plane; hmed == h: stock


def test_the_size_s_is_the_forced_carve_volume_floored_at_one_ml():
    """A4 (6): in P4 and P6 the weight is read from F(vc); the raw value 0.5 would give a different volume."""
    out = SP.apply("P4", {"tau": 10.0, "k": 2}, [5.0], [0.5], [5.0])
    w = 1.0 / (1.0 + (1.0 / 10.0) ** 2)                                                                           # s = 1, not 0.5
    assert out[0] == pytest.approx(math.exp(w * math.log(5.0)), rel=1e-12)
    w_raw = 1.0 / (1.0 + (0.5 / 10.0) ** 2)
    assert abs(out[0] - math.exp(w_raw * math.log(5.0) + (1 - w_raw) * math.log(1.0))) > 1e-4                      # the unfloored size would give another number
    p6 = SP.apply("P6", {"tau": 10.0, "k": 2, "b": 0.3}, [5.0], [0.5], [5.0])
    assert p6[0] == pytest.approx(out[0] * math.exp(0.3), rel=1e-12)
    assert SP.apply("P3", {"tau": 10.0}, [100.0], [0.2], [7.0])[0] == 7.0                                         # s = 1 < tau: plane


def test_blend_weights_limit_cases():
    vs = vc = np.array([5.0, 20.0, 400.0])
    vp = np.array([4.0, 16.0, 300.0])
    out = SP.apply("P4", {"tau": 20.0, "k": 8}, vs, vc, vp)
    assert out[0] == pytest.approx(4.0, rel=1e-3) and out[2] == pytest.approx(400.0, rel=1e-3)                    # far below tau: plane, far above: carve
    assert out[1] == pytest.approx(math.sqrt(20.0 * 16.0))                                                          # at s = tau: w = 1/2, the geometric mean


def test_height_switch_keeps_stock_when_the_height_is_missing_and_needs_the_height():
    vt, vs, vc, vp, h = planted()
    h2 = h.copy()
    h2[0] = np.nan
    out = SP.apply("P5", {"h": 8.0}, vs, vc, vp, h2)
    assert out[0] == SP.floor(vs)[0]
    with pytest.raises(ValueError):
        SP.apply("P5", {"h": 8.0}, vs, vc, vp)
    with pytest.raises(ValueError):
        SP.apply("P9", {}, vs, vc, vp)


# ------------------------------------------------------------------ the fit against the reference
@pytest.mark.parametrize("seed", [0, 1, 2, 3, 4])
@pytest.mark.parametrize("policy", ["P2", "P3", "P4", "P5", "P6"])
def test_fit_equals_the_reference_on_awkward_random_items(policy, seed):
    vt, vs, vc, vp, hm = awkward_items(seed)
    got = SP.fit(policy, vs, vc, vp, hm, vt)
    want = ref_fit(policy, vs, vc, vp, hm, vt)
    for k, v in want.items():
        assert got[k] == pytest.approx(v, rel=1e-12), (policy, seed, k, got, want)
    keep = np.isfinite(vs) & np.isfinite(vt) & (vt > 0)
    assert got["n"] == int(keep.sum())
    rows = [(a, b, c, d, t) for a, b, c, d, t in zip(vs, vc, vp, hm, vt) if math.isfinite(a) and math.isfinite(t) and t > 0]
    assert got["objective"] == pytest.approx(ref_median_ape(policy, {k: got[k] for k in want}, rows), rel=1e-12)      # the objective is the median APE of the fitted policy


def test_the_fit_never_reads_an_item_with_a_non_finite_stock_volume():
    vt, vs, vc, vp, hm = awkward_items(1)
    a = SP.fit("P3", vs, vc, vp, hm, vt)
    vt2 = vt.copy()
    vt2[28] = 1e6                                                                                                 # item 28 has no stock volume: its truth must not matter
    assert SP.fit("P3", vs, vc, vp, hm, vt2) == a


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
    f5 = SP.fit("P5", vs, vc, vp, h, vt)
    assert f5["h"] in (6.0, 8.0, 10.0) and f5["objective"] < 0.5 * np.median(SP.ape(vs, vt))                      # thin items (2-5 mm) are the small ones; any h in 5..12 separates them


# ------------------------------------------------------------------ the tie rules (A4 (7))
def test_pick_takes_the_earliest_grid_point_within_the_tolerance_of_the_minimum():
    low = 8.0
    assert SP._pick([(low + 2e-9, "a"), (low + 0.5e-9, "b"), (low, "c")])[1] == "b"                               # the first point within 1e-9 of the minimum
    assert SP._pick([(low + SP.TIE_PP, "a"), (low, "b")])[1] == "a"                                              # exactly at the limit: inclusive
    assert SP._pick([(low + 2 * SP.TIE_PP, "a"), (low, "b")])[1] == "b"                                          # beyond it: no
    assert SP._pick([(10.0, "a"), (10.0 - 6e-10, "b"), (10.0 - 1.2e-9, "c")])[1] == "b"                           # a chain of comparisons with the running best would pick "c"
    assert SP._pick([(5.0, "a"), (5.0, "b")])[1] == "a"


def test_ties_go_to_the_earlier_grid_point_for_every_grid_policy():
    n = 50
    vt = np.full(n, 100.0)
    vs = vc = np.full(n, 100.0)
    vp = np.full(n, 80.0)
    h = np.full(n, 30.0)                                                                                          # every item is large, tall and exact in stock: every grid point is equal
    assert SP.fit("P3", vs, vc, vp, h, vt)["tau"] == SP.TAUS[0]
    f4 = SP.fit("P4", vs, vc, vp, h, vt)
    assert (f4["tau"], f4["k"]) == (10.0, 8)                                                                      # not a tie: the smallest blend weight (tau 10, k 8) is the minimum
    f5 = SP.fit("P5", vs, vc, vp, h, vt)
    assert f5["h"] == SP.HS[0]
    vp2 = vs.copy()                                                                                               # plane == stock: every (tau, k) gives the stock volume, a tie of the whole grid
    f4 = SP.fit("P4", vs, vc, vp2, h, vt)
    assert (f4["tau"], f4["k"]) == (SP.TAUS[0], SP.KS[0]) and f4["objective"] == pytest.approx(0.0)
    f6 = SP.fit("P6", vs, vc, vp2, h, vt)
    assert (f6["tau"], f6["k"]) == (SP.TAUS[0], SP.KS[0]) and f6["b"] == pytest.approx(0.0, abs=1e-12)
    with pytest.raises(ValueError):
        SP.fit("P3", [np.nan], [1.0], [1.0], None, [5.0])                                                           # no usable training item
    with pytest.raises(ValueError):
        SP.fit("P9", vs, vc, vp, h, vt)


def test_p6_grid_point_is_judged_with_its_own_bias_applied():
    """The point of the (tau, k) grid is chosen by the median APE of the BIASED P4 output (0.6): an unbiased judgement would pick another point."""
    vt, vs, vc, vp, h = planted(300, 5)
    vs, vc = vs * 1.3, vc * 1.3                                                                                   # a global over-estimate on top: b matters for every grid point
    f6 = SP.fit("P6", vs, vc, vp, h, vt)
    ref = ref_fit("P6", vs, vc, vp, h, vt)
    assert (f6["tau"], f6["k"]) == (ref["tau"], ref["k"]) and f6["b"] == pytest.approx(ref["b"], rel=1e-12)
    f4 = SP.fit("P4", vs, vc, vp, h, vt)
    assert f6["objective"] < f4["objective"]                                                                      # the bias lowers the objective on these items
    base = SP.apply("P4", {"tau": f6["tau"], "k": f6["k"]}, vs, vc, vp)
    assert f6["b"] == pytest.approx(float(np.median(np.log(vt / base))))                                          # b is the median log ratio of the P4 output of the chosen grid point
    assert np.allclose(SP.apply("P6", f6, vs, vc, vp), SP.floor(base * np.exp(f6["b"])))


def test_the_error_helpers_and_the_policy_formulas_by_hand():
    assert list(SP.ape([110.0, 90.0], [100.0, 100.0])) == [10.0, 10.0] and list(SP.signed([110.0, 90.0], [100.0, 100.0])) == [10.0, -10.0]
    assert SP._median_ape([110.0, 120.0, 200.0], [100.0, 100.0, 100.0]) == 20.0                                  # the median (20), not the mean (43.3)
    vs, vc, vp = np.array([100.0]), np.array([50.0]), np.array([40.0])
    assert SP.apply("P0", {}, vs, vc, vp)[0] == 100.0 and SP.apply("P1", {}, vs, vc, vp)[0] == 40.0
    assert SP.apply("P2", {"b": math.log(2.0)}, vs, vc, vp)[0] == pytest.approx(200.0) and SP.apply("P2", {"b": -math.log(2.0)}, vs, vc, vp)[0] == pytest.approx(50.0)
    assert SP.apply("P3", {"tau": 60.0}, vs, vc, vp)[0] == 40.0 and SP.apply("P3", {"tau": 40.0}, vs, vc, vp)[0] == 100.0                       # s = 50: below 60 -> plane, above 40 -> stock
    w = 1.0 / (1.0 + (50.0 / 40.0) ** 2)
    assert SP.apply("P4", {"tau": 40.0, "k": 2}, vs, vc, vp)[0] == pytest.approx(math.exp(w * math.log(40.0) + (1 - w) * math.log(50.0)), rel=1e-12)   # blend of the PLANE and the FORCED-CARVE volume (not the stock volume)
    assert SP.apply("P6", {"tau": 40.0, "k": 2, "b": 0.25}, vs, vc, vp)[0] == pytest.approx(math.exp(w * math.log(40.0) + (1 - w) * math.log(50.0) + 0.25), rel=1e-12)
    assert SP.floor([0.2, 1.0, 3.0]).tolist() == [1.0, 1.0, 3.0]
