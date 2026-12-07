"""Tests of eval.par_rc_moment_score (stage 3c of track PAR/recon: the scoring of the per-cell run) on a MADE-UP study: 12 scenes of 6 categories, three contexts, two sensors, five views per cell, made-up truth,
made-up rows of MAIN and a made-up stage 2a table.  No real file is read.

What is checked: the arms of one cell against hand computation (P_env, P_rho0, P_rho, P_ext, P_ext3, PB075, the repaired arms, the sensitivity blocks); unusable views and the view minimum; the fusion arms and
their units (mL against m^3); the log-blend form against MAIN's blend; kappa and delta leave-one-category-out against direct medians; the pair rule and its 0.3 tie; the arm table (counts, names, the oracle arm
and the fixed pairs); the leak gates G4 (i) and (ii) pass on a clean pipeline and FAIL on planted leaks; the paired words and the booleans of T9; the tables and the long form; G3's plumbing against a printed
table made from the same rows; the digest of the cell files (clock removed); the files of a complete run and their byte identity in a second run (G5).
"""
from __future__ import annotations

import copy
import csv
import json
import math
from pathlib import Path

import numpy as np
import pytest

from eval import par_rc_moment as M
from eval import par_rc_moment_score as S

X = S.X
CATS = ["apple", "bread", "cake", "donut", "egg", "fig"]
SENS = ("ip", "v3b")
CTXS = (("gt", "B"), ("sam", "B"), ("gt", "NP"))
G = {"a": 1.0, "b": 1.0, "c": 1.06, "d": 1.12}                    # mesh-side ratio factor per pair
RT = {"a": 0.76, "b": 0.77, "c": 0.78, "d": 0.79}               # true shape's fullness per pair


# ------------------------------------------------------------------------------------------------------------------------------ made-up cells, rows, stage 2a table
def env(v, A=None, h99=0.04, L=0.09, W=0.07):
    return dict(A=v / 0.03 if A is None else A, V_env=v, h99=h99, L=L, W=W, n_cells=1000, n_empty=0)


def stat(vol, rho, scale=1.0):
    ve = vol / rho
    return dict(rho=rho, V_env=ve, A=ve / 0.03, h99=0.04 * scale, L=0.09 * scale, W=0.07 * scale, m=4000, n_cells=900, n_draws=16, n_empty=0, n_pool=200000, n_vis=80000)


def make_cell(scene, sensor, masks, rung, true_ml, rng, nviews=5, blobs=("aaa", "bbb", "ccc")):
    true_m3 = true_ml * 1e-6
    base = true_m3 * 1.3 * (1 + 0.04 * rng.standard_normal())
    scan = {"bmax_2": env(base), "max_2": env(base * 0.95), "mean_2": env(base * 0.9), "bmax_1.5": env(base * 1.01), "bmax_3": env(base * 0.99)}
    views = {}
    for j in range(nviews):
        vol = true_m3 * (1 + 0.08 * rng.standard_normal())
        r0 = 0.70 + 0.05 * rng.standard_normal()
        r1 = r0 + 0.03
        views[f"{j:06d}"] = dict(
            vol_m3=vol, s0=1.0, conv=0,
            raw=dict(angle_deg=0.0, reused=False, vis_share=0.4, stats={p: stat(vol, r0 * G[p]) for p in S.PAIRS}, sens={k: stat(vol, r0) for k in S.SENS_KEYS}),
            largest=dict(angle_deg=5.0 + j, reused=False, vis_share=0.4, level=dict(levelled=(j % 2 == 0), reason="ok"), stats={p: stat(vol, r1 * G[p], 1.02) for p in S.PAIRS},
                         sens={k: stat(vol, r1, 1.02) for k in S.SENS_KEYS}),
            nearest=dict(angle_deg=7.0, reused=False, vis_share=0.4, level=dict(levelled=True, reason="ok"), stats={"a": stat(vol, r1 * 1.01, 1.02)}))
    oracle = dict(stats={p: env(true_m3 / RT[p]) for p in S.PAIRS}, sens={k: env(true_m3 / 0.75) for k in S.SENS_KEYS})
    fusion = dict(PF0=dict(ml=true_ml * 0.70, count=10), PF1=dict(v1_ml=true_ml * 0.65, count=9), PF_med=dict(v1_ml=true_ml * 0.62, count=9), PF_maj=dict(v1_ml=true_ml * 0.60, count=9))
    if rung == "B":
        fusion["PF_lev"] = {p: dict(n_views=nviews, v1_ml=true_ml * (0.95 + 0.01 * i), column=dict(V_env_m3=true_m3 * 1.25, A_m2=0.01, n_cols=100)) for i, p in enumerate(("a", "b"))}
    return dict(schema="par_rc_moment_run/1", cell=dict(celltag=f"EASY_T0_{sensor}_{rung}_{masks}_stock", scene=scene, sensor=sensor, rung=rung, masks=masks), scan=scan, views=views, oracle_true=oracle,
                fusion=fusion, identity=dict(ok=True, diff_ml=dict(S_raw=1e-9, S_ext=-2e-9, S_fuse=3e-12)), receipts=dict(leak=dict(ok=True), code=dict(blobs=dict(zip(("par_rc_moment.py", "par_rc_moment_io.py", "par_rc_moment_run.py"), blobs)), dirty=[]),
                versions=dict(numpy="x", python="y")), clock=dict(seconds=dict(total=12.5), started="t"))


def log_blend_ml(pl, ca):
    return math.exp(0.75 * math.log(max(pl, 1.0)) + 0.25 * math.log(max(ca, 1.0)))


def make_study(n_cat=6, per=2, seed=3):
    """cells {key: cell}, rows (list of dict of strings), r2a (list of dict), truth {scene: ml}, cat {scene: category}."""
    rng = np.random.default_rng(seed)
    scenes, cat, truth = [], {}, {}
    for ci in range(n_cat):
        for k in range(per):
            sc = f"s{len(scenes):03d}"
            scenes.append(sc)
            cat[sc] = CATS[ci]
            truth[sc] = float(rng.uniform(40, 300))
    cells, rows, r2a = {}, [], []
    for sc in scenes:
        for masks, rung in CTXS:
            ip = make_cell(sc, "ip", masks, rung, truth[sc], rng)
            for sensor in SENS:
                c = ip if sensor == "ip" else (copy.deepcopy(ip) if rung == "NP" else make_cell(sc, sensor, masks, rung, truth[sc], rng))
                c = copy.deepcopy(c)
                c["cell"].update(sensor=sensor, celltag=f"EASY_T0_{sensor}_{rung}_{masks}_stock")
                cells[(sc, sensor, masks, rung)] = c
                t = truth[sc]
                plane, carve = t * rng.uniform(0.9, 1.15), t * rng.uniform(0.6, 0.9)
                arms = {"plane|stock": plane, "carve|stock": carve, "blend|w0.75": log_blend_ml(plane, carve), "stock|stock": t * 1.3, "S_raw": t * 0.8, "S_ext": t * rng.uniform(0.7, 1.4), "S_fuse": t * 0.75,
                        "S_mid": t * 0.85, "S_hid": t * rng.uniform(0.9, 1.1)}
                for arm, v in arms.items():
                    rows.append(dict(scene=sc, gt_id="g1", item_id="i1", category=cat[sc], object="obj", sensor=sensor, masks=masks, rung=rung, arm=arm, kind="x", volume_ml=repr(v), true_vol_ml=repr(t), n_meshes="12",
                                     n_views="12", frames_used="24", fallback="", note="", flagged="False", gt_convexity="0.9", v_stock=repr(t * 1.3), v_carve=repr(carve), v_plane=repr(plane), v_env=repr(plane / 0.8),
                                     hidden_ml="1.0", celltag=c["cell"]["celltag"]))
                r2a.append(dict(category=cat[sc], flagged="False", scene=sc, celltag=c["cell"]["celltag"], sensor=sensor, masks=masks, rung=rung, capture="T0",
                                T3_mm=repr(0.6 + 0.1 * CATS.index(cat[sc]) + (0.5 if sensor == "v3b" else 0.0)), sd_top_med_mm=repr(0.1 * CATS.index(cat[sc]) - (0.3 if sensor == "v3b" else 0.0))))
    return cells, rows, r2a, truth, cat


@pytest.fixture(scope="module")
def study():
    cells, rows, r2a, truth, cat = make_study()
    R = S.Rows(rows)
    r2 = dict(key=[(r["scene"], r["sensor"], r["masks"], r["rung"]) for r in r2a], cat=np.array([r["category"] for r in r2a], dtype=str),
              group=np.array([S.ctx_group(r["sensor"], r["rung"], r["masks"]) for r in r2a], dtype=str), t3=np.array([float(r["T3_mm"]) for r in r2a]), sd=np.array([float(r["sd_top_med_mm"]) for r in r2a]))
    ctxs = S.make_contexts(cells, R)
    oracle = S.read_oracle(ctxs)
    truth_all = dict(R.truth)
    consts = S.fold_constants(ctxs, oracle, truth_all, r2)
    arms = S.compose(ctxs, consts, truth_all, oracle, R)
    return dict(cells=cells, rows=rows, r2a_rows=r2a, R=R, r2=r2, ctxs=ctxs, oracle=oracle, truth=truth_all, consts=consts, arms=arms, scene_truth=truth, cat=cat)


# ------------------------------------------------------------------------------------------------------------------------------ one cell, by hand
def hand_cell(n_usable=5, extra_errors=0):
    vol = [100e-6, 110e-6, 90e-6, 120e-6, 105e-6][:n_usable]
    venv0 = [150e-6, 160e-6, 140e-6, 190e-6, 150e-6][:n_usable]
    venv = [130e-6, 135e-6, 115e-6, 150e-6, 140e-6][:n_usable]
    h = [0.040, 0.042, 0.038, 0.044, 0.041][:n_usable]
    L = [0.090, 0.095, 0.085, 0.100, 0.092][:n_usable]
    W = [0.070, 0.072, 0.066, 0.075, 0.071][:n_usable]
    views = {}
    for i in range(n_usable):
        views[f"{i:06d}"] = dict(vol_m3=vol[i], raw=dict(stats={"a": dict(V_env=venv0[i], rho=vol[i] / venv0[i])}),
                                 largest=dict(stats={"a": dict(V_env=venv[i], h99=h[i], L=L[i], W=W[i], rho=vol[i] / venv[i])}, sens={"1.5": dict(V_env=venv[i] * 1.1, h99=h[i], L=L[i], W=W[i]), "3": dict(V_env=venv[i] * 0.9, h99=h[i], L=L[i], W=W[i])}),
                                 nearest=dict(stats={"a": dict(V_env=venv[i] * 1.2, h99=h[i], L=L[i], W=W[i])}))
        views[f"{i:06d}"]["raw"]["sens"] = {"1.5": dict(V_env=venv0[i] * 1.1), "3": dict(V_env=venv0[i] * 0.9)}
    for j in range(extra_errors):
        views[f"e{j:05d}"] = dict(error="boom")
    scan = {"bmax_2": dict(V_env=200e-6, h99=0.040, L=0.090, W=0.070, A=0.004), "bmax_1.5": dict(V_env=210e-6, h99=0.040, L=0.090, W=0.070, A=0.004), "bmax_3": dict(V_env=190e-6, h99=0.040, L=0.090, W=0.070, A=0.004)}
    return dict(cell=dict(scene="s0", sensor="ip", masks="gt", rung="B"), scan=scan, views=views), dict(vol=vol, venv0=venv0, venv=venv, h=h, L=L, W=W)


def test_pair_arms_equal_hand_computation_and_repair():
    cell, d = hand_cell()
    vol, v0, v1, h, L, W = (np.array(d[k]) for k in ("vol", "venv0", "venv", "h", "L", "W"))
    a = S.pair_arms(cell, "a", 70e-6, 0.001)
    assert a["P_env"] == pytest.approx(200e-6)
    assert a["P_rho0"] == pytest.approx(200e-6 * np.median(vol / v0))
    assert a["P_rho"] == pytest.approx(200e-6 * np.median(vol / v1))
    assert a["P_ext"] == pytest.approx(np.median(vol * ((0.040 / h) * (0.090 / L)) ** 1.5))
    assert a["P_ext3"] == pytest.approx(np.median(vol * (0.090 / L) * (0.070 / W) * (0.040 / h)))
    assert a["PB075"] * 1e6 == pytest.approx(math.exp(0.75 * math.log(a["P_rho"] * 1e6) + 0.25 * math.log(70.0)))
    ped = 200e-6 + 0.001 * 0.004
    assert a["P_env_d"] == pytest.approx(ped)
    assert a["P_rho_d"] == pytest.approx(ped * np.median(vol / v1))
    assert a["P_ext_d"] == pytest.approx(np.median(vol * (((0.040 + 0.001) / h) * (0.090 / L)) ** 1.5))
    assert a["PB075_d"] * 1e6 == pytest.approx(math.exp(0.75 * math.log(a["P_rho_d"] * 1e6) + 0.25 * math.log(70.0)))
    # without delta no repaired arm; without carve no blend
    b = S.pair_arms(cell, "a")
    assert "P_env_d" not in b and math.isnan(b["PB075"])
    # sensitivity: the scan side is scan.bmax_<c>, the mesh side the sens blocks (pair a)
    s15 = S.pair_arms(cell, "a", None, None, sens="1.5")
    assert s15["P_env"] == pytest.approx(210e-6) and s15["P_rho"] == pytest.approx(210e-6 * np.median(vol / (v1 * 1.1)))
    s3 = S.pair_arms(cell, "a", None, None, sens="3")
    assert s3["P_rho0"] == pytest.approx(190e-6 * np.median(vol / (v0 * 0.9)))
    # nearest facet: the nearest block replaces the largest one
    n = S.pair_arms(cell, "a", None, None, lev="nearest")
    assert n["P_rho"] == pytest.approx(200e-6 * np.median(vol / (v1 * 1.2)))


def test_unusable_views_are_skipped_and_the_view_minimum_gives_nan():
    cell, d = hand_cell(5, extra_errors=3)
    assert len(S.usable(cell)) == 5
    full = S.pair_arms(cell, "a")
    cell5, _ = hand_cell(5)
    assert full["P_rho"] == S.pair_arms(cell5, "a")["P_rho"]
    c3, _ = hand_cell(3)
    assert math.isfinite(S.pair_arms(c3, "a")["P_rho"]) and S.pair_arms(c3, "a")["n_P_rho"] == 3
    c2, _ = hand_cell(2)
    a2 = S.pair_arms(c2, "a")
    assert math.isnan(a2["P_rho"]) and math.isnan(a2["P_rho0"]) and math.isnan(a2["P_ext"]) and math.isfinite(a2["P_env"])
    # a view whose block is missing counts as unusable for that arm only
    c5, _ = hand_cell(5)
    del c5["views"]["000000"]["largest"]
    assert S.pair_arms(c5, "a")["n_P_rho"] == 4 and S.pair_arms(c5, "a")["n_P_rho0"] == 5


def test_fusion_arms_units_and_missing_keys():
    cell = dict(scan={"bmax_2": dict(V_env=1.0e-4, A=0.01, h99=0.04, L=0.09, W=0.07)},
                fusion=dict(PF0=dict(ml=50.0), PF1=dict(v1_ml=45.0), PF_med=dict(v1_ml=40.0), PF_maj=dict(v1_ml=35.0),
                            PF_lev=dict(a=dict(n_views=12, v1_ml=80.0, column=dict(V_env_m3=1.2e-4)), b=dict(n_views=2))))
    f = S.fusion_arms(cell)
    assert (f["PF0"], f["PF1"], f["PF_med"], f["PF_maj"]) == (50.0, 45.0, 40.0, 35.0)
    assert f["PF_lev@a"] == 80.0
    # P_env 1e-4 m^3 x rho of the fused set (80e-6 m^3 / 1.2e-4 m^3 = 0.6667) = 66.67e-6 m^3 = 66.67 mL
    assert f["P_rho_f@a"] == pytest.approx(1.0e-4 * 80.0 / 1.2e-4)
    assert math.isnan(f["PF_lev@b"]) and math.isnan(f["P_rho_f@b"])
    assert all(math.isnan(v) for v in S.fusion_arms(dict(scan=cell["scan"])).values())


def test_oracle_envelope_is_the_core_envelope_and_missing_block_is_nan():
    cell = dict(oracle_true=dict(stats={"a": dict(A=0.01, V_env=3e-4, h99=0.04, L=0.1, W=0.08, n_cells=5.0, n_empty=0.0)}, sens={"3": dict(V_env=2e-4)}))
    e = S.oracle_env(cell, "a")
    assert isinstance(e, M.Envelope) and e.V_env == 3e-4 and e.n_cells == 5
    assert S.oracle_env(cell, "a", "3").V_env == 2e-4
    assert math.isnan(S.oracle_env(cell, "b").V_env) and math.isnan(S.oracle_env({}, "a").V_env)


def test_word_rule_and_expectation_readings():
    assert S.word(-3.0, -0.1) == "better" and S.word(0.1, 3.0) == "worse" and S.word(-1.0, 2.0) == "no difference" and S.word(float("nan"), 1.0) == "n/a"
    assert S.word(-1.0, 0.0) == "no difference" and S.word(0.0, 1.0) == "no difference"
    assert S.inside(5.0, (4.0, 8.0)) == "inside" and S.inside(8.0, (4.0, 8.0)) == "inside" and S.inside(8.1, (4.0, 8.0)) == "outside"
    assert S.inside_close(7.0, 7.9) == "inside" and S.inside_close(7.0, 8.1) == "outside"


def test_blend_form_gate_is_mains_log_blend():
    rows = [dict(scene="s", gt_id="", item_id="", category="c", object="", sensor="ip", masks="gt", rung="B", arm=a, kind="", volume_ml=repr(v), true_vol_ml="10", n_meshes="12", n_views="12", frames_used="", fallback="",
                 note="", flagged="False", gt_convexity="1", v_stock="1", v_carve="5", v_plane="9", v_env="10", hidden_ml="1", celltag="t")
            for a, v in (("plane|stock", 9.0), ("carve|stock", 0.4), ("blend|w0.75", log_blend_ml(9.0, 0.4)))]       # carve below the 1 mL floor
    g = S.gate_blend_form(S.Rows(rows))
    assert g["passed"] and g["max_abs_diff_ml"] < 1e-12 and g["n_rows"] == 1
    rows[2]["volume_ml"] = repr(log_blend_ml(9.0, 0.4) + 1e-3)
    assert not S.gate_blend_form(S.Rows(rows))["passed"]
    # the linear form is a different number
    assert abs(0.75 * 9.0 + 0.25 * 1.0 - log_blend_ml(9.0, 0.4)) > 0.01


# ------------------------------------------------------------------------------------------------------------------------------ the constants and the pair rule
def test_kappa_and_delta_equal_direct_leave_one_out_medians(study):
    cs, ctx = study["consts"], study["ctxs"]["C1"]
    true = ctx.true(study["truth"]) * 1e-6                                           # m^3, like V_env: kappa is dimensionless
    p = "a"
    for c in sorted(set(ctx.cat.tolist())):
        for s in SENS:
            m = (ctx.cat != c) & (ctx.sensor == s)
            assert cs["kappa"]["C1"][p][(c, s)] == pytest.approx(np.median(true[m] / ctx.scan_V[p][m]))
            # repaired kappa: the training envelopes carry THIS fold's delta
            d = cs["delta"][(c, S.ctx_group(s, "B", "gt"))]
            mm = (study["r2"]["cat"] != c) & (study["r2"]["group"] == S.ctx_group(s, "B", "gt"))
            assert d == pytest.approx(np.median(study["r2"]["t3"][mm] - study["r2"]["sd"][mm]) * 1e-3)
            drow = np.where(ctx.sensor == s, d, 0.0)
            venv_d = ctx.scan_V[p] + drow * ctx.scan_A[p]
            assert cs["kappa_d"]["C1"][p][(c, s)] == pytest.approx(np.median(true[m] / venv_d[m]))
    assert set(cs["pairmap"].values()) <= {"a", "b"} and set(cs["pairmap"]) == set(CATS)
    # units: kappa is a pure number near 1 / 1.3 (the made-up scan envelope is 1.3 x the true volume), and P_envk is in mL near the true volume
    ks = [v for t in cs["kappa"].values() for p_ in ("a", "b") for v in t[p_].values()]
    assert all(0.6 < k < 0.95 for k in ks)
    a = study["arms"]["C1"]
    assert 0.8 < np.median(a["P_envk@a"] / ctx.true(study["truth"])) < 1.2 and 0.8 < np.median(a["PO_rho@a"] / ctx.true(study["truth"])) < 1.25


def planted_pair_study(err_a, err_b):
    """Every PO_rho of pair a has the absolute percentage error err_a and of pair b err_b on every item: the score of a pair over any set of categories is that number."""
    cells, rows, r2a, truth, cat = make_study(seed=5)
    R = S.Rows(rows)
    ctxs = S.make_contexts(cells, R)
    oracle = S.read_oracle(ctxs)
    for n, ctx in ctxs.items():
        for p, e in (("a", err_a), ("b", err_b)):
            for i in range(len(ctx.keys)):
                oracle[n][p][i] = oracle[n][p][i]._replace(V_env=ctx.scan_V[p][i] / (1.0 + e / 100.0))
    r2 = dict(key=[], cat=np.array([], dtype=str), group=np.array([], dtype=str), t3=np.array([]), sd=np.array([]))
    return ctxs, oracle, R, r2


@pytest.mark.parametrize("err_a,err_b,expected", [(5.0, 4.8, "a"), (5.0, 4.5, "b"), (4.5, 5.0, "a"), (5.0, 5.0, "a"), (6.0, 5.75, "a"), (6.0, 5.65, "b")])
def test_pair_rule_takes_the_earliest_pair_within_0_3_points(err_a, err_b, expected):
    ctxs, oracle, R, r2 = planted_pair_study(err_a, err_b)
    consts = S.fold_constants(ctxs, oracle, dict(R.truth), r2)
    assert set(consts["pairmap"].values()) == {expected}
    for c, sc in consts["po_scores"].items():
        assert sc["a"] == pytest.approx(err_a) and sc["b"] == pytest.approx(err_b)


def test_arm_table_names_counts_and_oracle_arm(study):
    arms, ctxs, cs = study["arms"], study["ctxs"], study["consts"]
    for n, ctx in ctxs.items():
        a = arms[n]
        assert len(ctx.keys) == 24 and all(len(v) == 24 for v in a.values())
        for p in S.PAIRS:
            for k in S.ALL_PAIR_ARMS:
                assert f"{k}@{p}" in a
        for k in S.ALL_PAIR_ARMS + ("PF0", "PF1", "PF_med", "PF_maj", "PF_lev", "P_rho_f") + S.SENS_ARMS + ("ref:plane", "ref:BL", "ref:S_ext", "ref:S_fuse"):
            assert k in a, k
        # the chosen-pair arm is the fixed-pair arm of the item's pair
        for i, c in enumerate(ctx.cat):
            p = cs["pairmap"][str(c)]
            assert a["P_rho"][i] == a[f"P_rho@{p}"][i] and a["PO_rho"][i] == a[f"PO_rho@{p}"][i]
        # PO_rho = P_env x true / V_env(true) and kappa x P_env
        tr = ctx.true(study["truth"])
        for p in ("a", "b"):
            oe = S.venv_array(study["oracle"][n][p])
            assert np.allclose(a[f"PO_rho@{p}"], ctx.scan_V[p] * tr / oe * 1.0)
            assert np.allclose(a[f"P_envk@{p}"], [cs["kappa"][n][p][(str(c), str(s))] * v * 1e6 for c, s, v in zip(ctx.cat, ctx.sensor, ctx.scan_V[p])])
    c3 = arms["C3"]
    assert np.isnan(c3["PF_lev"]).all() and np.isnan(c3["P_rho_f"]).all()               # rung NP: no PF_lev
    assert np.isfinite(arms["C1"]["PF_lev"]).all() and np.isfinite(arms["C2"]["P_rho_f"]).all()
    # the NP v3b cell is a copy of the ip cell: identical arms
    ip, v3 = ctxs["C3"].sensor == "ip", ctxs["C3"].sensor == "v3b"
    assert np.array_equal(c3["P_rho@a"][ip], c3["P_rho@a"][v3])


def test_fusion_chosen_arm_follows_the_pair_of_the_category(study):
    ctx, a, cs = study["ctxs"]["C1"], study["arms"]["C1"], study["consts"]
    for i, c in enumerate(ctx.cat):
        p = cs["pairmap"][str(c)]
        assert a["PF_lev"][i] == a[f"PF_lev@{p}"][i] and a["P_rho_f"][i] == a[f"P_rho_f@{p}"][i]


def test_missing_arm_rule_scores_only_complete_arms_and_lists_the_rest(study):
    ctx = study["ctxs"]["C1"]
    arms = {k: v.copy() for k, v in study["arms"]["C1"].items()}
    arms["P_rho"][3] = float("nan")
    arms["PF_lev"][:] = float("nan")
    res = S.score_context(ctx, arms, ctx.true(study["truth"]), 200)
    assert "P_rho" not in res["S"] and res["missing"]["P_rho"] == 1 and "PF_lev" in res["undefined"] and "P_rho0" in res["S"]
    assert ("P_rho", "ref:BL") not in res["D"] and ("P_rho0", "ref:BL") in res["D"] and ("P_rho", "P_rho0") not in res["D"]


def test_scores_pairs_and_steps_use_the_stage_1_scorer(study):
    ctx = study["ctxs"]["C1"]
    true = ctx.true(study["truth"])
    res = S.score_context(ctx, study["arms"]["C1"], true, 300)
    sc = X.Scorer(ctx.sensor, ctx.cat, true, 300)
    sc.add("P_rho", study["arms"]["C1"]["P_rho"])
    sc.add("ref:BL", study["arms"]["C1"]["ref:BL"])
    assert res["S"]["P_rho"] == sc.summary("P_rho") or res["S"]["P_rho"]["score"] == sc.summary("P_rho")["score"]
    assert res["D"][("P_rho", "ref:BL")] == sc.delta("P_rho", "ref:BL")
    ape = lambda k: 100 * np.abs(study["arms"]["C1"][k] - true) / true
    exp = max(np.median(ape("P_rho")[ctx.sensor == s]) for s in SENS)
    assert res["S"]["P_rho"]["score"] == pytest.approx(exp)
    for st_ in S.STEPS:
        if st_[0] in res["S"] and st_[1] in res["S"]:
            assert st_ in res["D"]


# ------------------------------------------------------------------------------------------------------------------------------ leak gates, with teeth
def test_g4_passes_on_the_clean_pipeline(study):
    gi = S.gate_g4_i(study["ctxs"], study["oracle"], study["R"], study["r2"], study["arms"])
    assert gi["passed"] and gi["n_arms_compared"] > 0 and gi["changed"] == [] and all(gi["teeth_arms_changed_in_C1"].values())
    gii = S.gate_g4_ii(study["ctxs"], study["oracle"], study["truth"], study["r2"], study["consts"])
    assert gii["passed"] and gii["own_constants_moved"] == [] and gii["other_kappa_moved"] > 0 and gii["other_delta_moved"] > 0


def test_g4_i_fails_when_a_truth_free_arm_depends_on_the_truth(study, monkeypatch):
    real = S.compose

    def leaky(ctxs, consts, truth, oracle, rows):
        out = real(ctxs, consts, truth, oracle, rows)
        out["C1"]["PF1"] = out["C1"]["PF1"] + 1e-3 * sum(truth.values())                       # a fusion arm that reads the truth
        return out

    base = real(study["ctxs"], study["consts"], study["truth"], study["oracle"], study["R"])
    base["C1"]["PF1"] = base["C1"]["PF1"] + 1e-3 * sum(study["truth"].values())
    monkeypatch.setattr(S, "compose", leaky)
    gi = S.gate_g4_i(study["ctxs"], study["oracle"], study["R"], study["r2"], base)
    assert not gi["passed"] and "C1:PF1" in gi["changed"]


def test_g4_ii_fails_when_kappa_includes_the_held_out_category(study, monkeypatch):
    real = M.loco_kappa
    monkeypatch.setattr(M, "loco_kappa", lambda true, venv, cat, sensor, held: real(true, venv, cat, sensor, "__nobody__"))
    base = S.fold_constants(study["ctxs"], study["oracle"], study["truth"], study["r2"])
    gii = S.gate_g4_ii(study["ctxs"], study["oracle"], study["truth"], study["r2"], base)
    assert not gii["passed"] and any(x.startswith("kappa") for x in gii["own_constants_moved"])


def test_g4_ii_fails_when_delta_includes_the_held_out_category(study, monkeypatch):
    real = M.loco_delta
    monkeypatch.setattr(M, "loco_delta", lambda t3, sd, cat, group, held: real(t3, sd, cat, group, "__nobody__"))
    base = S.fold_constants(study["ctxs"], study["oracle"], study["truth"], study["r2"])
    gii = S.gate_g4_ii(study["ctxs"], study["oracle"], study["truth"], study["r2"], base)
    assert not gii["passed"] and any(x.startswith("delta") for x in gii["own_constants_moved"])


# ------------------------------------------------------------------------------------------------------------------------------ states, hashes, T9, tables
def test_gate_state_and_the_code_blob_sets(study):
    cells = copy.deepcopy(study["cells"])
    st = S.gate_state(cells, expected=len(cells))
    assert st["passed_g1"] and st["code_state_single"] and st["n_dirty"] == 0 and st["identity_largest_abs_diff_ml"] == pytest.approx(2e-9)
    k0 = sorted(cells)[0]
    cells[k0]["receipts"]["code"]["blobs"]["par_rc_moment.py"] = "zzz"
    cells[k0]["receipts"]["code"]["dirty"] = ["par_rc_moment_run.py"]
    st2 = S.gate_state(cells, expected=len(cells))
    assert not st2["code_state_single"] and st2["blob_sets"][0]["n_cells"] == len(cells) - 1 and st2["blob_sets"][1]["n_cells"] == 1 and st2["n_dirty"] == 1
    cells[k0]["identity"]["ok"] = False
    assert not S.gate_state(cells)["passed_g1"] and S.gate_state(cells)["identity_not_ok"]
    cells = copy.deepcopy(study["cells"])
    cells[k0]["receipts"]["leak"]["ok"] = False
    assert not S.gate_state(cells)["passed_g1"]


def test_cell_hash_ignores_the_clock_and_the_digest_ignores_order():
    c = dict(a=1, b=[1, 2], clock=dict(t=1))
    d = dict(c, clock=dict(t=99, extra=2))
    assert S.cell_hash(c) == S.cell_hash(d)
    assert S.cell_hash(c) != S.cell_hash(dict(c, a=2))
    assert S.digest_of(["x", "y", "z"]) == S.digest_of(["z", "x", "y"]) and S.digest_of(["x", "y"]) != S.digest_of(["x", "z"])


def test_t9_booleans_follow_the_rules_by_hand(study):
    ctxs = study["ctxs"]
    results = {n: S.score_context(ctxs[n], study["arms"][n], ctxs[n].true(study["truth"]), 300) for n in ("C1", "C2", "C3")}
    b = S.t9_booleans(results)
    assert b["PO_rho_below_7"] == bool(results["C1"]["S"]["PO_rho"]["score"] < 7.0)
    for arm in S.HOLDS_ARMS:
        for c in ("C1", "C2"):
            res = results[c]
            at_most = res["S"][arm]["score"] <= res["S"]["ref:plane"]["score"]
            lo, hi = res["D"][(arm, "ref:BL")][1:]
            not_worse = not (lo > 0)
            assert b[f"{arm}|{c}"] == dict(score_at_most_plane=bool(at_most), difference_to_blend_not_worse=bool(not_worse), holds=bool(at_most and not_worse))


def test_tables_have_every_section_and_every_table_number_is_in_the_long_form(study):
    ctxs = study["ctxs"]
    B = 200
    results = {n: S.score_context(ctxs[n], study["arms"][n], ctxs[n].true(study["truth"]), B) for n in ("C1", "C2", "C3")}
    st = S.gate_state(study["cells"], expected=len(study["cells"]))
    rec = S.Rec()
    md = S.build_tables_md(rec, st, ctxs, results, study["consts"], study["cells"], [], study["arms"], study["oracle"], study["R"], study["truth"], B)
    for head in ("### T0 receipts", "### T1 operator choice", "### T2 the ladder, C1", "### T3 the ladder, C2", "### T4 the ladder, C3", "### T5 levelling", "### T6 ratios", "### T7 fusion, C1", "### T7 fusion, C3",
                 "### T8 sensitivity, C1", "### T9 the rules", "delta table", "kappa table"):
        assert head in md, head
    assert "inside" in md or "outside" in md
    # every markdown table is rectangular: no cell holds a '|' of its own
    block = []
    for ln in md.splitlines() + [""]:
        if ln.startswith("|"):
            block.append(ln)
        elif block:
            assert len({b.count("|") for b in block}) == 1, block[0][:80]
            block = []
    # the ladder rows of C1 carry the score of the Stage 1 scorer, and the long form has the same number
    s = results["C1"]["S"]["P_rho"]
    sc_rows = [r for r in rec.rows if (r["table"], r["context"], r["arm"], r["statistic"]) == ("score", "C1", "P_rho", "score_pct")]
    assert len(sc_rows) == 1 and sc_rows[0]["value"] == s["score"] and (sc_rows[0]["lo"], sc_rows[0]["hi"]) == (s["score_lo"], s["score_hi"])
    assert X.fci(s["score"], s["score_lo"], s["score_hi"]) in md
    d = results["C1"]["D"][("P_rho", "ref:BL")]
    pr = [r for r in rec.rows if (r["table"], r["context"], r["arm"], r["ref"]) == ("paired", "C1", "P_rho", "ref:BL")]
    assert len(pr) == 1 and (pr[0]["value"], pr[0]["lo"], pr[0]["hi"]) == d and pr[0]["word"] == S.word(d[1], d[2])
    # T1: the number of categories that chose a and b
    na = [r["value"] for r in rec.rows if r["statistic"] == "n_categories_chose_a"][0]
    nb = [r["value"] for r in rec.rows if r["statistic"] == "n_categories_chose_b"][0]
    assert na + nb == len(CATS)
    # C3 has no PF_lev: its row says so; the missing-cell note appears when cells are missing
    assert "not defined in this context" in md
    md2 = S.build_tables_md(S.Rec(), st, ctxs, results, study["consts"], study["cells"], [("sx", "ip", "gt", "B")], study["arms"], study["oracle"], study["R"], study["truth"], B)
    assert md2.startswith("<!--") and "Cells expected and not found (1)" in md2


def test_pf1_over_pf0_line_and_the_item_csv_rows(study):
    ctxs, arms, cs, R = study["ctxs"], study["arms"], study["consts"], study["R"]
    ch = 100.0 * (arms["C1"]["PF1"] / arms["C1"]["PF0"] - 1.0)
    assert np.allclose(ch, 100.0 * (0.65 / 0.70 - 1.0))
    rows = S.items_rows(ctxs, arms, R, cs, study["truth"])
    assert len(rows) == sum(len(ctxs[n].keys) * len(arms[n]) for n in ctxs)
    r = next(x for x in rows if x["arm"] == "P_rho" and x["context"] == "C1")
    assert r["pair"] == cs["pairmap"][r["category"]] and r["n_views"] == 5 and set(S.ITEM_FIELDS) <= set(r)
    assert next(x for x in rows if x["arm"] == "P_rho@b")["pair"] == "b" and next(x for x in rows if x["arm"] == "P_rho@a:c3mm")["pair"] == "a" and next(x for x in rows if x["arm"] == "PF0")["pair"] == ""
    vr = S.views_rows(study["cells"])
    assert len(vr) == 24 * 3 * 5 * 9 and {x["variant"] for x in vr} == {"raw", "largest", "nearest"}
    lr = S.loco_rows(ctxs, cs)
    assert {x["quantity"] for x in lr} == {"kappa", "kappa_d", "delta", "chosen_pair", "po_rho_score_other_categories"}
    assert sum(1 for x in lr if x["quantity"] == "chosen_pair") == len(CATS)


# ------------------------------------------------------------------------------------------------------------------------------ G3 plumbing, a complete run, G5
def make_doc(R, scenes, B):
    scenes_by = {s: scenes for s in SENS}
    cfg = X.main_table_configs(R.items, scenes_by)
    sens = np.concatenate([[s] * len(scenes) for s in SENS])
    cat = np.concatenate([[R.meta((sc, s, "gt", "B"))["category"] for sc in scenes] for s in SENS])
    true = np.concatenate([[R.meta((sc, s, "gt", "B"))["true"] for sc in scenes] for s in SENS])
    sc = X.Scorer(sens, cat, true, B)
    for k, v in cfg.items():
        sc.add(k, v)
    lines = ["### 3.3 The arms against plane closing", "", "| config | kind | median ip | median v3b | score | signed | p90 | d plane | d blend |", "|---|---|---|---|---|---|---|---|---|"]
    for label in ("plane/stock", "blend/w0.75", "stock/stock", "carve/stock", "S_ext", "S_fuse"):
        s = sc.summary(label)
        dp, db = sc.delta(label, "plane/stock"), sc.delta(label, "blend/w0.75")
        lines.append(f"| {label} | kind | {X.fci(s['median_ip'], s['lo_ip'], s['hi_ip'])} | {X.fci(s['median_v3b'], s['lo_v3b'], s['hi_v3b'])} | {X.fci(s['score'], s['score_lo'], s['score_hi'])} | "
                     f"{X.f1(s['signed_ip'])} / {X.f1(s['signed_v3b'])} | {X.f1(s['p90_ip'])} / {X.f1(s['p90_v3b'])} | {X.fci(*dp)} | {X.fci(*db)} |")
    return "\n".join(lines) + "\n"


def test_gate_g3_plumbing_reproduces_a_printed_table_and_catches_a_wrong_number(study):
    scenes = sorted(study["scene_truth"])
    doc = make_doc(study["R"], scenes, 200)
    g = S.gate_g3(study["R"], scenes, doc, 200)
    assert g["passed"] and g["rows_compared"] == 6 and g["point_values_mismatching"] == 0 and g["interval_values_mismatching"] == 0
    lines = doc.splitlines()
    i = next(k for k, ln in enumerate(lines) if ln.startswith("| S_ext |"))
    cells_ = lines[i].split("|")
    cells_[3] = " 99.9 [1.0, 2.0] "                                                     # the printed median of ip
    lines[i] = "|".join(cells_)
    bad = S.gate_g3(study["R"], scenes, "\n".join(lines) + "\n", 200)
    assert not bad["passed"] and bad["point_values_mismatching"] >= 1 and "S_ext" in bad["mismatching_rows"]


def write_study(tmp: Path, cells, rows, r2a):
    for k, c in cells.items():
        d = tmp / "cells" / c["cell"]["celltag"]
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{k[0]}.json").write_text(json.dumps(c, sort_keys=True))
    with open(tmp / "rows.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with open(tmp / "r2a.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(r2a[0]))
        w.writeheader()
        w.writerows(r2a)


def test_complete_run_writes_the_seven_files_and_a_second_run_is_byte_identical(study, tmp_path):
    write_study(tmp_path, study["cells"], study["rows"], study["r2a_rows"])
    scenes = sorted(study["scene_truth"])
    (tmp_path / "doc.md").write_text(make_doc(study["R"], scenes, 100))
    args = lambda out: (str(tmp_path / "cells"), str(tmp_path / "rows.csv"), str(tmp_path / "r2a.csv"), str(tmp_path / "doc.md"), str(out))
    # this study has 12 scenes x 6 cells = 72 cells; the expected set is derived from the rows file (the real run: 46 scenes, 276 cells)
    assert S.run_all(*args(tmp_path / "out1"), B=100) == 0
    assert S.run_all(*args(tmp_path / "out2"), B=100) == 0
    for f in ("items.csv", "views.csv", "loco.csv", "cells.csv", "tables.md", "gates.json", "inputs.json"):
        assert (tmp_path / "out1" / f).exists() and (tmp_path / "out1" / f).stat().st_size > 0, f
    g5 = S.gate_g5(tmp_path / "out1", tmp_path / "out2")
    assert g5["passed"] and all(g5["files"].values())
    gates = json.loads((tmp_path / "out1" / "gates.json").read_text())
    assert gates["all_pass"] and gates["G1"]["passed"] and gates["G3"]["passed"] and gates["blend_form"]["passed"] and gates["G4"]["i"]["passed"] and gates["G4"]["ii"]["passed"]
    assert gates["code_state"]["passed"] and set(gates["T9"]) >= {"PO_rho_below_7", "P_rho|C1", "PB075_d|C2"}
    inp = json.loads((tmp_path / "out1" / "inputs.json").read_text())
    assert inp["n_cell_files"] == 72 and len(inp["cell_files_digest_sha256"]) == 64 and inp["rows_file"]["sha256"] == X.sha256_file(tmp_path / "rows.csv")
    # the CLI wrapper of the byte comparison writes the G5 line into the first run's gates.json
    assert S.main(["g5", "--a", str(tmp_path / "out1"), "--b", str(tmp_path / "out2")]) == 0
    assert json.loads((tmp_path / "out1" / "gates.json").read_text())["G5"]["passed"] is True
    # a changed byte in one file is caught
    (tmp_path / "out2" / "loco.csv").write_text((tmp_path / "out2" / "loco.csv").read_text() + " ")
    assert not S.gate_g5(tmp_path / "out1", tmp_path / "out2")["passed"]
    md = (tmp_path / "out1" / "tables.md").read_text()
    assert "72 of 72 expected" in md and "T9 the rules" in md and "Cells expected and not found" not in md


def test_run_stops_when_a_gate_fails_and_writes_no_table(study, tmp_path):
    cells = copy.deepcopy(study["cells"])
    cells[sorted(cells)[5]]["identity"]["ok"] = False
    write_study(tmp_path, cells, study["rows"], study["r2a_rows"])
    (tmp_path / "doc.md").write_text(make_doc(study["R"], sorted(study["scene_truth"]), 100))
    rc = S.run_all(str(tmp_path / "cells"), str(tmp_path / "rows.csv"), str(tmp_path / "r2a.csv"), str(tmp_path / "doc.md"), str(tmp_path / "out"), B=100)
    assert rc == 2 and not (tmp_path / "out" / "tables.md").exists()
    assert json.loads((tmp_path / "out" / "gates.json").read_text())["all_pass"] is False
    cells = copy.deepcopy(study["cells"])
    cells[sorted(cells)[7]]["receipts"]["code"]["blobs"]["par_rc_moment_run.py"] = "other"
    (tmp_path / "x").mkdir()
    write_study(tmp_path / "x", cells, study["rows"], study["r2a_rows"])
    rc = S.run_all(str(tmp_path / "x" / "cells"), str(tmp_path / "rows.csv"), str(tmp_path / "r2a.csv"), str(tmp_path / "doc.md"), str(tmp_path / "out_x"), B=100)
    assert rc == 2 and json.loads((tmp_path / "out_x" / "gates.json").read_text())["stopped"].startswith("code state")


def test_consistency_checks_report_rho_and_row_agreement(study):
    ck = S.consistency_checks(study["cells"], study["R"], study["r2"], study["ctxs"])
    assert ck["rho_recorded_vs_vol_over_venv_max_rel"] < 1e-12 and ck["n_rho_compared"] > 0
    assert ck["plane_vs_v_plane_max_rel"] < 1e-12 and ck["carve_vs_v_carve_max_rel"] < 1e-12 and ck["celltag_mismatches"] == 0 and ck["cells_without_r2a_row"] == [] and ck["r2a_category_mismatches"] == 0


def test_load_r2a_keeps_capture_t0_and_refuses_duplicates(tmp_path):
    rows = [dict(category="c", scene="s1", sensor="ip", masks="gt", rung="B", capture="T0", T3_mm="1.0", sd_top_med_mm="0.2"),
            dict(category="c", scene="s1", sensor="ip", masks="gt", rung="B", capture="T6", T3_mm="9.0", sd_top_med_mm="0.2")]
    p = tmp_path / "r2a.csv"
    with open(p, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    r = S.load_r2a(p)
    assert len(r["key"]) == 1 and r["t3"][0] == 1.0 and r["group"][0] == "ip|B|gt"
    rows[1]["capture"] = "T0"
    with open(p, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    with pytest.raises(ValueError):
        S.load_r2a(p)
