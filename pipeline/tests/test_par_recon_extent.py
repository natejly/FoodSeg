"""Tests of pipeline/eval/par_recon_extent.py (track PAR/recon, stage 1: arithmetic on MAIN's committed extent rows)."""
import importlib.util
import math
import pathlib
import sys

import numpy as np
import pytest

REPO = pathlib.Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("par_recon_extent", REPO / "pipeline" / "eval" / "par_recon_extent.py")
pr = importlib.util.module_from_spec(_spec)
sys.modules["par_recon_extent"] = pr
_spec.loader.exec_module(pr)


def synth(n_cat=6, per=3, seed=7):
    """Extent rows (metres), MAIN-style item rows and ceiling rows of one context (T0, true masks, rung B), two sensors."""
    rng = np.random.default_rng(seed)
    ext_rows, item_rows, ceil_rows = [], [], []
    sid = 0
    for ci in range(n_cat):
        for _ in range(per):
            scene = f"s{sid:03d}"
            sid += 1
            true = float(rng.uniform(10, 200))
            hM, LM, WM = rng.uniform(0.02, 0.06), rng.uniform(0.05, 0.12), rng.uniform(0.04, 0.09)
            for sensor in ("ip", "v3b"):
                off = 0.003 if sensor == "ip" else 0.005
                hP, LP, WP = hM - off + rng.normal(0, 0.0004), LM * 0.97 + rng.normal(0, 0.0005), WM * 0.97 + rng.normal(0, 0.0005)
                rh, rL, rW = hP / hM, LP / LM, WP / WM
                s = math.sqrt(rh * rL)
                ext_rows.append(dict(capture="T0", celltag="x", scene=scene, sensor=sensor, masks="gt", rung="B", category=f"c{ci}", true_vol_ml=true, flagged="False", gt_convexity=0.8, hP=hP, hM=hM,
                                     LP=LP, LM=LM, WP=WP, WM=WM, r_h=rh, r_L=rL, r_W=rW, s_ext=s, s_ext_cubed=s ** 3, cover_2mm=0.5, az_gap_deg=30.0, n_cams=24, n_P=1000, n_Pall=1000,
                                     register_resid_mm=1.0))
                v_plane = true * rng.uniform(0.8, 1.2)
                meta = dict(scene=scene, category=f"c{ci}", sensor=sensor, masks="gt", rung="B", true_vol_ml=true, n_meshes="12", flagged="False", gt_convexity=0.8, v_stock=true, v_carve=true,
                            v_plane=v_plane)
                arms = {"plane|stock": v_plane, "blend|w0.75": true * rng.uniform(0.8, 1.2), "stock|stock": true * rng.uniform(0.8, 1.2), "S_raw": true * rng.uniform(0.5, 1.5),
                        "S_ext": true * rng.uniform(0.6, 1.0), "S_fuse": true * rng.uniform(0.6, 1.0), "S_mid": true * rng.uniform(0.8, 1.2), "S_hid": true * rng.uniform(0.8, 1.2), "O_ext": true * s ** 3}
                item_rows += [dict(meta, arm=a, volume_ml=v) for a, v in arms.items()]
                ceil_rows += [dict(meta, arm=a, volume_ml=true * 1.02) for a in ("SAM|aligned", "SAMbest|aligned", "SAM8|aligned")]
    return ext_rows, item_rows, ceil_rows


def ctx_arrays(ext, sensor="ip"):
    idx = pr.ctx_index(ext, "T0", "gt", "B", sensor)
    return pr.pick(ext.P, idx), pr.pick(ext.M, idx), ext.category[idx]


def test_theil_sen_exact_line_with_outlier_and_ties():
    x = np.arange(1.0, 21.0)
    y = 2.0 + 0.5 * x
    y[3] = 100.0
    a, b = pr.theil_sen(x, y)
    assert b == pytest.approx(0.5) and a == pytest.approx(2.0)
    a2, b2 = pr.theil_sen(np.array([1.0, 1.0, 2.0, 3.0]), np.array([5.0, 7.0, 6.0, 7.0]))   # the pair with equal x is skipped
    assert np.isfinite(a2) and np.isfinite(b2)
    with pytest.raises(ValueError):
        pr.theil_sen(np.ones(4), np.arange(4.0))


def test_fit_height_variants():
    M = np.array([20.0, 30.0, 40.0, 50.0, 60.0])
    assert pr.fit_height("const", M, M - 3.0) == pytest.approx((-3.0, 1.0))
    assert pr.fit_height("ratio", M, 0.9 * M) == pytest.approx((0.0, 0.9))
    a, b = pr.fit_height("line", M, 1.0 + 0.8 * M)
    assert (a, b) == pytest.approx((1.0, 0.8))


def test_estimator_formulas_and_identical_extents_give_scale_one():
    P = {"h": np.array([9.0]), "L": np.array([8.0]), "W": np.array([7.0])}
    M = {"h": np.array([10.0]), "L": np.array([10.0]), "W": np.array([10.0])}
    assert pr.scale("E0", P, M)[0] == pytest.approx(math.sqrt(0.9 * 0.8))
    assert pr.scale("EL", P, M)[0] == pytest.approx(0.8)
    assert pr.scale("ELW", P, M)[0] == pytest.approx(math.sqrt(0.8 * 0.7))
    assert pr.scale("E3", P, M)[0] == pytest.approx((0.9 * 0.8 * 0.7) ** (1 / 3))
    assert pr.scale("Eh", P, M, (1.0, 0.5))[0] == pytest.approx(math.sqrt(((9.0 - 1.0) / 0.5 / 10.0) * 0.8))
    same = {"h": np.array([12.0, 30.0]), "L": np.array([50.0, 70.0]), "W": np.array([40.0, 60.0])}
    for est in ("E0", "EL", "ELW", "E3"):
        assert pr.scale(est, same, same) == pytest.approx(1.0)
    for est in ("Eh", "Eh_c", "Eh_r"):                       # fitted on identical extents: offset 0 / ratio 1 / line y = x
        fit = pr.fit_height(pr.HFIT[est], same["h"], same["h"])
        assert pr.scale(est, same, same, fit) == pytest.approx(1.0)


def test_e0_with_identical_extents_through_loco_returns_scale_one_and_unit_calibration():
    rows, _, _ = synth()
    for r in rows:                                            # P = M everywhere
        r.update(hP=r["hM"], LP=r["LM"], WP=r["WM"], r_h=1.0, r_L=1.0, r_W=1.0, s_ext=1.0, s_ext_cubed=1.0)
    ext = pr.Ext(rows)
    P, M, cats = ctx_arrays(ext)
    for est in pr.EST_ALL:
        lf = pr.loco_fit(est, P, M, cats)
        assert lf["s3"] == pytest.approx(1.0) and lf["m"] == pytest.approx(1.0)


def test_loco_constants_never_see_the_scored_category_planted_effect():
    rows, _, _ = synth()
    ext = pr.Ext(rows)
    P, M, cats = ctx_arrays(ext)
    te = cats == "c2"
    base = {est: pr.loco_fit(est, P, M, cats) for est in pr.EST_ALL}
    seen = {est: False for est in pr.EST_ALL}
    for hp_mul, hp_add, l_mul, w_mul in ((1.0, 50.0, 3.0, 0.2), (0.2, 0.0, 0.2, 5.0)):      # a huge category effect planted in c2, in both directions
        P2, M2 = {k: v.copy() for k, v in P.items()}, {k: v.copy() for k, v in M.items()}
        P2["h"][te] = P2["h"][te] * hp_mul + hp_add
        P2["L"][te] *= l_mul
        M2["W"][te] *= w_mul
        for est in pr.EST_ALL:
            pl = pr.loco_fit(est, P2, M2, cats)
            for k in ("a", "b", "m"):
                assert np.array_equal(base[est][k][te], pl[k][te], equal_nan=True), (est, k)      # the constants applied to c2 do not move
            seen[est] |= any(not np.array_equal(base[est][k][~te], pl[k][~te], equal_nan=True) for k in ("a", "b", "m"))
    assert all(seen.values())                                  # the planted effect did reach the other categories' constants: the test has teeth
    fit = pr.fit_height("line", M["h"][~te], P["h"][~te])      # and they are exactly the fit on the other categories
    assert (base["Eh"]["a"][te][0], base["Eh"]["b"][te][0]) == pytest.approx(fit)
    s_tr = pr.scale("Eh", pr.pick(P, ~te), pr.pick(M, ~te), fit) ** 3
    assert base["Eh"]["m"][te][0] == pytest.approx(float(np.median(s_tr)))


def test_boot_median_equals_numpy_median_of_resampled_sample():
    cats = ["a", "a", "b", "c", "c", "c", "d"]
    bt = pr.Boot(cats, B=60, seed=3)
    x = np.array([5.0, 1.0, 4.0, 9.0, 2.0, 7.0, 3.0])
    ci = bt.index(cats)
    got = bt.median(x, ci)
    for r in range(60):
        pooled = np.concatenate([x[ci == c].repeat(bt.M[r, c]) for c in range(len(bt.cats))])
        assert got[r] == pytest.approx(np.median(pooled))
    rng = np.random.default_rng(3)
    draws = rng.integers(0, 4, size=(60, 4))
    assert [int((draws[0] == c).sum()) for c in range(4)] == list(bt.M[0])        # the scheme: default_rng(seed).integers(0, C, (B, C))


def test_theil_sen_boot_equals_theil_sen_of_the_resampled_rows():
    rng = np.random.default_rng(5)
    cats = np.array(list("aabbbccddde"))
    x = rng.uniform(10, 60, len(cats))
    y = 1.0 + 0.8 * x + rng.normal(0, 2, len(cats))
    bt = pr.Boot(cats, B=40, seed=11)
    ci = bt.index(cats)
    sl, ic = pr.theil_sen_boot(x, y, ci, bt)
    for r in range(40):
        rows = np.concatenate([np.where(ci == c)[0].repeat(bt.M[r, c]) for c in range(len(bt.cats))])
        a, b = pr.theil_sen(x[rows], y[rows])
        assert (ic[r], sl[r]) == pytest.approx((a, b))


def test_rank_avg_and_spearman_point():
    assert list(pr.rank_avg([10.0, 20.0, 20.0, 30.0])) == [1.0, 2.5, 2.5, 4.0]
    rng = np.random.default_rng(2)
    cats = np.array(list("aabbccddeeff"))
    u, v = rng.normal(size=12), rng.normal(size=12)
    bt = pr.Boot(cats, B=50, seed=1)
    rho, lo, hi = pr.spearman_boot(u, v, bt.index(cats), bt)
    assert rho == pytest.approx(np.corrcoef(pr.rank_avg(u), pr.rank_avg(v))[0, 1]) and lo <= hi


def test_log_blend_floor_and_weights():
    assert pr.log_blend(np.array([0.5]), np.array([100.0]), 0.5)[0] == pytest.approx(math.sqrt(1.0 * 100.0))
    assert pr.log_blend(np.array([8.0]), np.array([2.0]), 1.0)[0] == 8.0 and pr.log_blend(np.array([8.0]), np.array([2.0]), 0.0)[0] == 2.0
    assert pr.log_blend(np.array([16.0]), np.array([1.0]), 0.75)[0] == pytest.approx(16.0 ** 0.75)


def test_scorer_median_signed_p90_score_is_worse_sensor_and_paired_delta():
    sensor = ["ip"] * 4 + ["v3b"] * 4
    cat = list("abcd") * 2
    true = np.full(8, 100.0)
    sc = pr.Scorer(sensor, cat, true, B=200)
    sc.add("A", [90, 110, 105, 80, 150, 60, 110, 100])         # ip APE 10 10 5 20 -> median 10; v3b 50 40 10 0 -> median 25
    sc.add("B", [100] * 8)
    s = sc.summary("A")
    assert s["median_ip"] == pytest.approx(10.0) and s["median_v3b"] == pytest.approx(25.0) and s["score"] == pytest.approx(25.0)
    assert s["signed_ip"] == pytest.approx(-2.5) and s["p90_ip"] == pytest.approx(np.percentile([10, 10, 5, 20], 90))
    d, lo, hi = sc.delta("A", "B")
    assert d == pytest.approx(25.0) and lo <= d <= hi + 1e-9
    assert sc.delta("A", "A") == (0.0, 0.0, 0.0)


def test_qc_repair_factor_is_scan_side_only():
    """S_ext_new = S_ext x (s_new / s_E0)^3: the mesh's own extents cancel, whatever they are."""
    rng = np.random.default_rng(9)
    for _ in range(20):
        hP, LP = rng.uniform(10, 60), rng.uniform(40, 120)
        hm, Lm = rng.uniform(5, 30), rng.uniform(5, 30)              # the SAM 3D mesh's extents, unrelated to the truth
        a, b = rng.uniform(-4, 1), rng.uniform(0.8, 1.1)
        s_old = math.sqrt((hP / hm) * (LP / Lm))
        s_new = math.sqrt((((hP - a) / b) / hm) * (LP / Lm))
        assert (s_new / s_old) ** 3 == pytest.approx((((hP - a) / b) / hP) ** 1.5)


def test_context_matrix_identities_e0_equals_o_ext_and_qc_formulas():
    erows, irows, crows = synth()
    ext, items, ceil = pr.Ext(erows), pr.Items(irows), pr.Items(crows)
    ctx = pr.context_matrix(ext, items, ceil, "T0", "gt", "B")
    vols = {k: v[1] for k, v in ctx["vols"].items()}
    assert np.allclose(vols["E0|raw"], vols["ref:O_ext"], rtol=1e-12, atol=0)                  # gate 1's identity: E0 with the true shape = O_ext
    assert ctx["ident"]["qc_factor_identity_max_rel"] < 1e-12
    fac = {(r["sensor"], r["scene"], r["rep"]): r for r in ctx["factors"]}
    for k in range(len(ctx["scene"])):
        f = fac[(ctx["sensor"][k], ctx["scene"][k], "Eh_c")]
        assert vols["S_ext[Eh_c|raw]"][k] == pytest.approx(vols["ref:S_ext"][k] * f["factor_raw"])
        assert vols["S_fuse[Eh_c|cal]"][k] == pytest.approx(vols["ref:S_fuse"][k] * f["factor_cal"])
        assert vols["S_ext[Eh_c|raw]/w0.75"][k] == pytest.approx(float(pr.log_blend(np.array([vols["ref:plane|stock"][k]]), np.array([vols["S_ext[Eh_c|raw]"][k]]), 0.75)[0]))
    assert np.allclose(vols["S_ext[E0|raw]"], vols["ref:S_ext"])
    assert set(ctx["vols"]).issuperset({f"{e}|{v}" for e in pr.EST_ALL for v in ("raw", "cal")})


def test_cells_pair_s_fuse_with_s_ext_and_the_rule_reads_the_main_context():
    erows, irows, crows = synth()
    ext, items, ceil = pr.Ext(erows), pr.Items(irows), pr.Items(crows)
    ctx = pr.context_matrix(ext, items, ceil, "T0", "gt", "B")
    cells = pr.cells_for_context(ctx, 60)
    by = {(c["set"], c["pop"], c["config"]): c for c in cells}
    fu, ex = by[("all46", "all", "S_fuse[Eh_c|raw]")], by[("all46", "all", "S_ext[Eh_c|raw]")]
    assert math.isfinite(fu["d_vs_ext"]) and not math.isfinite(ex["d_vs_ext"])
    assert fu["d_vs_ext"] == pytest.approx(fu["score"] - ex["score"])
    assert by[("all46", "all", "ref:plane|stock")]["d_plane"] == 0.0
    rule = pr.rule_of_08(cells)
    assert rule["n_candidates_qb"] == 14 and rule["n_candidates_qc"] == 28
    assert rule["stage2_opened"] == bool(rule["condition_i_configs"] or rule["condition_ii_configs"])
    assert all(score <= 5.0 for _, score, _, _ in rule["condition_i_configs"])


def test_loaders_check_their_inputs():
    erows, irows, _ = synth(n_cat=3, per=2)
    bad = [dict(r) for r in erows]
    bad[0]["r_h"] = bad[0]["r_h"] * 1.01
    with pytest.raises(ValueError):
        pr.Ext(bad)
    dup = erows + [dict(erows[0])]
    with pytest.raises(ValueError):
        pr.Ext(dup)
    miss = [{k: v for k, v in r.items() if k != "hM"} for r in erows]
    with pytest.raises(ValueError):
        pr.Ext(miss)
    with pytest.raises(ValueError):
        pr.Items(irows + [dict(irows[0])])


def leaky_fit(est, P, M, cats):
    """The error gate 4 guards against: constants fitted on ALL rows, the scored category included."""
    n = len(cats)
    fit = pr.fit_height(pr.HFIT[est], M["h"], P["h"]) if est in pr.HFIT else None
    s3 = pr.scale(est, P, M, fit) ** 3
    return {"s3": s3, "m": np.full(n, float(np.median(s3))), "a": np.full(n, np.nan if fit is None else fit[0]), "b": np.full(n, np.nan if fit is None else fit[1])}


def test_leak_probe_passes_the_loco_fit_and_detects_a_fit_that_includes_the_scored_category():
    rows, _, _ = synth()
    ext = pr.Ext(rows)
    P, M, cats = ctx_arrays(ext)
    for est in ("Eh", "Eh_c", "Eh_r", "E3"):
        clean = pr.leak_probe(pr.loco_fit, est, P, M, cats)
        assert not any(own for own, _ in clean.values()) and any(seen for _, seen in clean.values())
        leaky = pr.leak_probe(leaky_fit, est, P, M, cats)
        assert sum(own for own, _ in leaky.values()) >= len(leaky) // 2, est


def test_parse_main_table_reads_printed_cells():
    md = ("### 3.3 The arms against plane closing (tables)\n\n| config | kind | median ip [95 %] | median v3b [95 %] | score [95 %] | signed ip / v3b | p90 ip / v3b | d plane | d blend |\n|---|---|---|---|---|---|---|---|---|\n"
          "| S_ext | candidate | 12.6 [5.5, 24.8] | 20.4 [10.0, 32.0] | 20.4 [10.0, 32.0] | -9.7 / -20.4 | 39.1 / 52.0 | 12.7 [2.0, 25.0] | 13.4 [2.0, 24.6] |\n\nnext\n")
    t = pr.parse_main_table(md)
    assert t["S_ext"]["score"] == ("20.4", "10.0", "32.0") and t["S_ext"]["signed"] == ("-9.7", "-20.4") and t["S_ext"]["d_bl"][2] == "24.6"
    assert pr._same1(12.5557, "12.6") and not pr._same1(12.9, "12.6")
