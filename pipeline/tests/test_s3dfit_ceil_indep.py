"""Tests of the independent re-derivation of the ceilings of docs/S3D_FIT.md section 1 (pipeline/tools/s3dfit_ceil_indep.py).

Synthetic frames pin every definition (APE and signed error, the per-sensor median, signed median and p90, the score, the populations, the clusters of the bootstrap, the weighted
median, the interval, the paired difference, the item values rebuilt from the per-view rows, the extent quantities, the rank correlation, the placement aggregation, the doc
tokeniser); integration tests run the tool on the committed rows and tables (skipped when absent).  The tool's mutation check runs this file against deliberately broken copies of the
tool.  This test file, like the tool, imports none of the track's scorer, rows or placement modules.
"""
from __future__ import annotations

import ast
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from tools import s3dfit_ceil_indep as I

ROOT = Path(__file__).resolve().parents[2]
HAVE_DATA = I.PATHS["item_rows"].exists() and I.PATHS["q1"].exists() and I.PATHS["split"].exists()
needs_data = pytest.mark.skipif(not HAVE_DATA, reason="committed rows and tables not present")


# ------------------------------------------------------------------------------------------------------------------------------ synthetic frames
def synthetic_cell(n=8, seed=0, true=None, cats=None, flagged=()):
    """A cell with the arms plane|stock, blend|w0.75 and 'X' for both sensors; the two sensors differ on purpose."""
    rng = np.random.default_rng(seed)
    true = np.asarray(true if true is not None else rng.uniform(25, 150, n), float)
    n = len(true)
    scenes = np.array([f"s{i:03d}" for i in range(n)])
    cats = np.array(cats if cats is not None else [["A", "B", "C", "D"][i % 4] for i in range(n)])
    vol = {}
    for arm in (I.PLANE, I.BLEND, "X"):
        vol[arm] = {s: true * rng.uniform(0.7, 1.4, n) * (1.0 + 0.1 * j) for j, s in enumerate(I.SENSORS)}
    return dict(masks="gt", rung="B", scenes=scenes, cat=cats, row_cat=cats, true=true, conv=np.full(n, 0.9), flagged=np.array([s in flagged for s in scenes]), row_flag=np.array([s in flagged for s in scenes]),
                vol=vol, kind={I.PLANE: "baseline", I.BLEND: "baseline", "X": "oracle"})


# ------------------------------------------------------------------------------------------------------------------------------ definitions
def test_ape_and_signed_definitions():
    v, t = np.array([110.0, 80.0, 100.0]), np.array([100.0, 100.0, 50.0])
    np.testing.assert_allclose(I.ape(v, t), [10.0, 20.0, 100.0])
    np.testing.assert_allclose(I.signed(v, t), [10.0, -20.0, 100.0])
    np.testing.assert_allclose(I.signed([90.0], [100.0]), [-10.0])


def test_sensor_stats_median_signed_median_and_linear_p90():
    t = np.full(10, 100.0)
    v = 100.0 + np.array([-1, 2, -3, 4, -5, 6, -7, 8, -9, 10.0])           # APE 1..10, signed -1, 2, -3, ...
    st = I.sensor_stats(v, t)
    assert st["median"] == pytest.approx(5.5)
    assert st["signed"] == pytest.approx(np.median([-1, 2, -3, 4, -5, 6, -7, 8, -9, 10]))
    assert st["p90"] == pytest.approx(9.1)                                  # numpy linear interpolation between the 9th and 10th


def test_score_is_the_worse_sensors_median_and_sensors_are_not_swapped():
    cell = synthetic_cell(9, seed=2)
    ctx = I.select_items(cell, "all46", "all", [I.PLANE, I.BLEND, "X"])
    pts = I.q_points(ctx, [I.PLANE, I.BLEND, "X"]).set_index("config")
    for a in (I.PLANE, "X"):
        mi = np.median(I.ape(cell["vol"][a]["ip"], cell["true"]))
        mv = np.median(I.ape(cell["vol"][a]["v3b"], cell["true"]))
        assert pts.loc[a, "median_ip"] == pytest.approx(mi) and pts.loc[a, "median_v3b"] == pytest.approx(mv)
        assert mi != pytest.approx(mv)
        for s in I.SENSORS:                                                   # the signed median and the p90 of each sensor sit under that sensor
            assert pts.loc[a, f"signed_{s}"] == pytest.approx(np.median(I.signed(cell["vol"][a][s], cell["true"])))
            assert pts.loc[a, f"p90_{s}"] == pytest.approx(np.percentile(I.ape(cell["vol"][a][s], cell["true"]), 90))
        assert pts.loc[a, "signed_ip"] != pytest.approx(pts.loc[a, "signed_v3b"]) and pts.loc[a, "p90_ip"] != pytest.approx(pts.loc[a, "p90_v3b"])
        assert pts.loc[a, "score"] == pytest.approx(max(mi, mv))
    assert pts.loc["X", "d_plane"] == pytest.approx(pts.loc["X", "score"] - pts.loc[I.PLANE, "score"])
    assert pts.loc["X", "d_bl75"] == pytest.approx(pts.loc["X", "score"] - pts.loc[I.BLEND, "score"])
    assert pts.loc[I.PLANE, "d_plane"] == 0.0


def test_population_threshold_is_inclusive_and_flagged_scenes_drop_out():
    true = [10.0, 20.0, 20.0000001, 19.9999, 55.0, 80.0]
    cell = synthetic_cell(true=true, flagged=("s004",))
    ge = I.select_items(cell, "all46", "ge20", [I.PLANE])
    assert list(ge["scenes"]) == ["s001", "s002", "s004", "s005"]           # 20.0 is in, 19.9999 is out
    w6 = I.select_items(cell, "without6", "all", [I.PLANE])
    assert "s004" not in list(w6["scenes"]) and len(w6["scenes"]) == 5
    both = I.select_items(cell, "without6", "ge20", [I.PLANE])
    assert list(both["scenes"]) == ["s001", "s002", "s005"]


def test_items_missing_in_an_arm_are_dropped_and_counted():
    cell = synthetic_cell(6)
    cell["vol"]["X"]["ip"][2] = np.nan
    ctx = I.select_items(cell, "all46", "all", [I.PLANE, "X"])
    assert len(ctx["scenes"]) == 5 and ctx["n_dropped"] == 1


# ------------------------------------------------------------------------------------------------------------------------------ the bootstrap
def test_draw_counts_shape_sums_and_determinism():
    C = I.draw_counts(5, 300, 7)
    assert C.shape == (300, 5) and (C.sum(axis=1) == 5).all()
    np.testing.assert_array_equal(C, I.draw_counts(5, 300, 7))
    assert not np.array_equal(C, I.draw_counts(5, 300, 8))
    D = np.random.default_rng(7).integers(0, 5, size=(300, 5))
    np.testing.assert_array_equal(C[0], np.bincount(D[0], minlength=5))


def test_weighted_median_equals_the_naive_expansion():
    rng = np.random.default_rng(3)
    cats = np.array(list("AABBBCDDDDE"))
    vals = rng.uniform(0, 10, len(cats))
    uniq, code = I.category_codes(cats)
    K, B = len(uniq), 60
    D = np.random.default_rng(11).integers(0, K, size=(B, K))
    C = np.bincount((D + K * np.arange(B)[:, None]).ravel(), minlength=B * K).reshape(B, K)
    got = I.weighted_median(vals, I.item_weights(C, code))
    for b in range(B):
        assert got[b] == pytest.approx(I.naive_boot_median(vals, code, D[b]))


def test_weighted_median_even_and_odd_totals():
    vals = np.array([1.0, 2.0, 3.0, 10.0])
    multisets = [[1, 2, 3, 10], [1, 1, 2, 10], [1, 2, 3, 3], [3, 10, 10, 10, 2], [2, 2, 2]]        # even and odd totals, repeated items
    WT = np.array([[m.count(v) for m in multisets] for v in (1, 2, 3, 10)])                       # item x replicate
    got = I.weighted_median(vals, WT)
    for g, m in zip(got, multisets):
        assert g == pytest.approx(np.median(m))
    assert list(got) == [2.5, 1.5, 2.5, 10.0, 2.0]


def test_interval_ends_are_the_2_5_and_97_5_percentiles():
    lo, hi = I.interval_ends(np.arange(1001, dtype=float))
    assert (lo, hi) == (25.0, 975.0)


def test_clusters_are_the_scenes_categories_alphabetical():
    uniq, code = I.category_codes(np.array(["pear", "apple", "pear", "fig"]))
    assert uniq == ["apple", "fig", "pear"] and list(code) == [2, 0, 2, 1]


def test_build_cell_takes_the_category_of_the_scene_not_of_the_row():
    rows = pd.DataFrame([dict(scene=s, sensor=sn, masks="gt", rung="B", arm="plane|stock", kind="baseline", volume_ml=10.0 + i, true_vol_ml=10.0, category=c, object=f"obj{i}", flagged=False, gt_convexity=0.9)
                         for i, (s, c) in enumerate([("s1", "ROWCAT1"), ("s2", "ROWCAT2")]) for sn in I.SENSORS])
    cell = I.build_cell(rows, "gt", "B", {"s1": "apple", "s2": "apple"})
    assert list(cell["cat"]) == ["apple", "apple"] and list(cell["row_cat"]) == ["ROWCAT1", "ROWCAT2"]


def test_replicates_of_the_difference_use_the_same_draws_for_every_arm():
    cell = synthetic_cell(12, seed=5, cats=list("AABBCCDDEEFF"))
    ctx = I.select_items(cell, "all46", "all", [I.PLANE, I.BLEND, "X"])
    uniq, code = I.category_codes(ctx["cat"])
    C = I.draw_counts(len(uniq), 200, 9)
    rep = I.replicate_stats(ctx, [I.PLANE, I.BLEND, "X"], C)
    np.testing.assert_allclose(rep[("X", "d_plane")], rep[("X", "score")] - rep[(I.PLANE, "score")])
    np.testing.assert_allclose(rep[("X", "d_bl75")], rep[("X", "score")] - rep[(I.BLEND, "score")])
    np.testing.assert_allclose(rep[("X", "score")], np.maximum(rep[("X", "ip")], rep[("X", "v3b")]))
    W = I.item_weights(C, code)
    np.testing.assert_allclose(rep[("X", "ip")], I.weighted_median(I.ape(ctx["vol"]["X"]["ip"], ctx["true"]), W))
    assert np.allclose(rep[(I.PLANE, "d_plane")], 0.0)


def test_q_ends_use_the_registered_seed_and_percentiles():
    cell = synthetic_cell(12, seed=6, cats=list("AABBCCDDEEFF"))
    ctx = I.select_items(cell, "all46", "all", [I.PLANE, I.BLEND, "X"])
    e = I.q_ends(ctx, [I.PLANE, I.BLEND, "X"], B=200, seed=123).set_index("config")
    uniq, code = I.category_codes(ctx["cat"])
    D = np.random.default_rng(123).integers(0, len(uniq), size=(200, len(uniq)))
    med = np.array([I.naive_boot_median(I.ape(ctx["vol"]["X"]["ip"], ctx["true"]), code, D[b]) for b in range(200)])
    assert e.loc["X", "lo_ip"] == pytest.approx(np.percentile(med, 2.5)) and e.loc["X", "hi_ip"] == pytest.approx(np.percentile(med, 97.5))
    assert I.B_REG == 10_000 and I.SEED_REG == 20261206


def test_excludes_zero_and_the_robustness_labels():
    assert I.excludes_zero(-5.0, -0.1) == "neg" and I.excludes_zero(0.1, 5.0) == "pos"
    assert I.excludes_zero(-5.0, 0.0) is None and I.excludes_zero(0.0, 5.0) is None and I.excludes_zero(-1.0, 1.0) is None
    assert I.robustness_label(1.0, 0.005) == "robust"
    assert I.robustness_label(1.0, 0.02) == "thin margin"
    assert I.robustness_label(0.95, 0.02) == "seed-sensitive"
    assert I.robustness_label(0.5, 0.02) == "fragile"
    assert I.robustness_label(1.0, 0.04) == "fragile"
    assert I.robustness_label(0.99, 0.01) == "robust"
    assert I.robustness_label(0.95, 0.005) == "seed-sensitive"                      # robust needs 99 % of the seeds
    assert I.robustness_label(0.85, 0.005) == "seed-sensitive" and I.robustness_label(0.79, 0.005) == "fragile"


def test_category_jackknife_drops_one_category_at_a_time():
    cell = synthetic_cell(12, seed=8, cats=list("AABBCCDDEEFF"))
    jk = I.category_jackknife(cell, "X", I.PLANE)
    vals = {}
    for c in sorted(set(cell["cat"])):
        keep = cell["cat"] != c
        sc = lambda arm: max(np.median(I.ape(cell["vol"][arm][s][keep], cell["true"][keep])) for s in I.SENSORS)
        vals[c] = sc("X") - sc(I.PLANE)
    full = max(np.median(I.ape(cell["vol"]["X"][s], cell["true"])) for s in I.SENSORS) - max(np.median(I.ape(cell["vol"][I.PLANE][s], cell["true"])) for s in I.SENSORS)
    assert jk["full"] == pytest.approx(full) and jk["n_categories"] == 6
    assert jk["min"] == pytest.approx(min(vals.values())) and jk["max"] == pytest.approx(max(vals.values()))
    assert jk["min_without"] == min(vals, key=vals.get) and jk["max_without"] == max(vals, key=vals.get)
    assert jk["sign_kept_in"] == sum(np.sign(v) == np.sign(full) for v in vals.values())


def test_a2_pruning_robustness_is_the_share_of_replicates_above_plane_closing():
    class StubNumbers:
        values = {("TRUE|V_close", "score"): 7.0, (I.PLANE, "score"): 7.7, ("TRUE|V_close", "d_plane"): -0.7, ("TRUE|V_tight", "score"): 16.6, ("TRUE|V_tight", "d_plane"): 8.9,
                  ("TRUE|V_mesh", "score"): 0.1, ("TRUE|V_mesh", "d_plane"): -7.5}

        def point(self, ctx, cfg, col):
            return self.values[(cfg, col)]
    rng = np.random.default_rng(1)
    pooled = {(I.GA, "TRUE|V_close", "d_plane"): np.concatenate([np.full(300, 1.0), np.full(700, -1.0)]).astype(np.float32), (I.GA, "TRUE|V_tight", "d_plane"): (rng.uniform(1, 2, 1000)).astype(np.float32),
              (I.GA, "TRUE|V_mesh", "d_plane"): np.concatenate([np.full(999, -3.0), np.zeros(1)]).astype(np.float32)}
    out = {x["composition"]: x for x in I.a2_pruning_robustness({"pooled": pooled}, StubNumbers())}
    assert out["V_close"]["share_of_replicates_above_plane"] == pytest.approx(0.3) and out["V_close"]["point_rule_prunes"] is False
    assert out["V_tight"]["share_of_replicates_above_plane"] == 1.0 and out["V_tight"]["point_rule_prunes"] is True
    assert out["V_mesh"]["share_of_replicates_above_plane"] == 0.0 and out["V_mesh"]["share_of_replicates_at_or_below_plane"] == 1.0          # a replicate at exactly 0 is not above


def test_mc_one_seed_is_deterministic_and_keeps_requested_replicates():
    cell = synthetic_cell(12, seed=6, cats=list("AABBCCDDEEFF"))
    ctx = I.select_items(cell, "all46", "all", [I.PLANE, I.BLEND, "X"])
    I._MC.update(ctxs=[ctx], B=300, keep={(I.ctx_key(ctx), "X", "d_plane")})
    s1, o1, r1 = I.mc_one_seed(5)
    s2, o2, r2 = I.mc_one_seed(5)
    s3, o3, r3 = I.mc_one_seed(6)
    assert o1 == o2 and o1 != o3
    key = (I.ctx_key(ctx), "X", "d_plane")
    assert len(r1[key]) == 300 and r1[key].dtype == np.float32
    lo, hi, below, zero, above = o1[key]
    assert below + zero + above == 300


# ------------------------------------------------------------------------------------------------------------------------------ item values rebuilt from the per-view rows
def synthetic_align():
    recs = []
    for sc, ious, ratios, ratios8 in (("s1", [0.5, 0.9, 0.6], [1.0, 1.0, 4.0], [1.0, 2.0, 3.0]), ("s2", [0.7, 0.3, 0.4, 0.8], [0.9, 1.1, 1.3, 2.0], [1.0, 1.0, 1.0, 1.0])):
        for i, (u, r, r8) in enumerate(zip(ious, ratios, ratios8)):
            recs.append(dict(scene=sc, masks="gt", frame=f"{i:06d}", true_ml=100.0, iou=u, chamfer_mm=1.0 + i, vol_ratio=r, iou8=u + 0.01, chamfer8_mm=0.5 + i, vol_ratio8=r8))
    return pd.DataFrame(recs)


def test_aligned_item_values_use_the_median_over_views_the_best_iou_view_and_the_8_parameter_columns():
    v = I.aligned_item_values(synthetic_align()).set_index(["scene", "arm"])
    assert v.loc[("s1", "SAM|aligned"), "volume_ml"] == pytest.approx(100.0)                   # median of 100, 100, 400 (the mean would be 200)
    assert v.loc[("s1", "SAM|aligned"), "iou"] == pytest.approx(0.6)
    assert v.loc[("s1", "SAM|aligned"), "spread_pct"] == pytest.approx(100.0 * (400 - 100) / 100.0)
    assert v.loc[("s1", "SAMbest|aligned"), "volume_ml"] == pytest.approx(100.0) and v.loc[("s1", "SAMbest|aligned"), "best_frame"] == "000001"
    assert v.loc[("s2", "SAMbest|aligned"), "volume_ml"] == pytest.approx(200.0) and v.loc[("s2", "SAMbest|aligned"), "best_frame"] == "000003"
    assert v.loc[("s1", "SAM8|aligned"), "volume_ml"] == pytest.approx(200.0) and v.loc[("s2", "SAM8|aligned"), "volume_ml"] == pytest.approx(100.0)
    assert v.loc[("s1", "SAM8|aligned"), "iou"] == pytest.approx(0.61) and v.loc[("s1", "SAM|aligned"), "n_meshes"] == 3
    vm = I.aligned_item_values(synthetic_align(), aggregate=np.mean).set_index(["scene", "arm"])
    assert vm.loc[("s1", "SAM|aligned"), "volume_ml"] == pytest.approx(200.0)                  # the mean aggregate differs: a test of a test


# ------------------------------------------------------------------------------------------------------------------------------ the extent quantities
def synthetic_extent():
    recs = []
    for cap, shift in (("T0", 0.0), ("T6", -0.02)):
        for i, sc in enumerate(["s1", "s2", "s3", "s4"]):
            recs.append(dict(capture=cap, celltag=f"c{cap}", scene=sc, sensor="ip", masks="gt", rung="B", category=["A", "A", "B", "C"][i], true_vol_ml=50.0, flagged=False, gt_convexity=0.9,
                             hP=0.09 + 0.01 * i + shift / 10, hM=0.1, LP=0.19 + 0.005 * i, LM=0.2, WP=0.14, WM=0.15, r_h=0, r_L=0, r_W=0, s_ext=0, s_ext_cubed=0, cover_2mm=0.5 + 0.1 * i, az_gap_deg=60.0 - 10 * i if cap == "T0" else 20.0 + i,
                             n_cams=24, n_P=1, n_Pall=1, register_resid_mm=1.0))
    return pd.DataFrame(recs)


def test_extent_derived_formulas():
    d = I.extent_derived(synthetic_extent())
    r = d.iloc[0]
    assert r["r_h"] == pytest.approx(0.9) and r["r_L"] == pytest.approx(0.95) and r["r_W"] == pytest.approx(0.14 / 0.15)
    assert r["s_ext"] == pytest.approx(math.sqrt(0.9 * 0.95)) and r["s_ext_cubed"] == pytest.approx(math.sqrt(0.9 * 0.95) ** 3)
    assert r["height_cube_pct"] == pytest.approx(100 * (0.9 ** 1.5 - 1)) and r["long_cube_pct"] == pytest.approx(100 * (0.95 ** 1.5 - 1))
    assert r["signed_cube_pct"] == pytest.approx(100 * (r["s_ext_cubed"] - 1))


def test_cube_share_summary_is_the_median_of_the_items_values():
    d = I.extent_derived(synthetic_extent())
    cat = {"s1": "A", "s2": "A", "s3": "B", "s4": "C"}
    t = I.doc_extent_table(d)
    g = d[(d["capture"] == "T0")]
    assert t[t["capture"] == "T0"]["height_cube_pct"].iloc[0] == pytest.approx(np.median(100 * (g["r_h"] ** 1.5 - 1)))
    assert np.median(100 * (g["r_h"] ** 1.5 - 1)) != pytest.approx(100 * (np.median(g["r_h"]) ** 1.5 - 1), abs=1e-9)


def test_extent_paired_is_the_median_of_the_per_scene_differences():
    d = I.extent_derived(synthetic_extent())
    cat = {"s1": "A", "s2": "A", "s3": "B", "s4": "C"}
    d = d.copy()
    for sc, v in (("s1", 0.9), ("s2", 0.2), ("s3", 0.75), ("s4", 0.3)):
        d.loc[(d["capture"] == "T6") & (d["scene"] == sc), "cover_2mm"] = v                 # T0 values 0.5, 0.6, 0.7, 0.8
    ep = I.extent_paired_table(d, cat, B=200)
    r = ep[(ep["rung"] == "B") & (ep["sensor"] == "ip") & (ep["quantity"] == "cover_2mm")].iloc[0]
    a = d[d["capture"] == "T0"].set_index("scene")["cover_2mm"]
    b = d[d["capture"] == "T6"].set_index("scene")["cover_2mm"]
    assert r["median_diff"] == pytest.approx(np.median(b - a))
    assert r["median_diff"] != pytest.approx(np.median(b) - np.median(a))
    assert r["median_T0"] == pytest.approx(np.median(a)) and r["median_T6"] == pytest.approx(np.median(b))


def test_rank_average_spearman_and_the_t_distribution():
    np.testing.assert_allclose(I.rank_average([10.0, 20.0, 20.0, 5.0]), [2.0, 3.5, 3.5, 1.0])
    assert I.spearman_rho([1, 2, 3, 4, 5], [1, 4, 9, 16, 25]) == pytest.approx(1.0)        # monotone but not linear: ranks, not values
    assert I.spearman_rho([1, 2, 3, 4, 5], [5, 4, 3, 2, 1]) == pytest.approx(-1.0)
    x, y = [1, 2, 3, 4, 5, 6], [2, 1, 4, 3, 6, 5]
    assert I.spearman_rho(x, y) == pytest.approx(1 - 6 * 6 / (6 * 35))                       # 1 - 6 sum d^2 / (n (n^2 - 1))
    assert I.betainc(1.0, 1.0, 0.3) == pytest.approx(0.3)
    assert I.t_two_sided_p(1.0, 1) == pytest.approx(0.5)                                       # Cauchy: 1 - (2 / pi) atan |t|
    assert I.t_two_sided_p(1.0, 2) == pytest.approx(1 - 1 / math.sqrt(3))                      # nu = 2: 1 - t / sqrt(2 + t^2)
    assert I.spearman_p(0.0, 10) == pytest.approx(1.0)
    n = 46
    r = -0.085291
    t = r * math.sqrt((n - 2) / (1 - r * r))
    assert I.spearman_p(r, n) == pytest.approx(I.t_two_sided_p(t, n - 2)) and I.spearman_p(r, n) == pytest.approx(0.573038, abs=1e-5)


def test_picks_gap_uses_the_dev_scenes_only():
    picks = pd.DataFrame(dict(prefix=["gt", "gt", "gt", "sam"], scene=["s1", "s2", "s9", "s1"], max_az_gap_deg=[10.0, 30.0, 999.0, 5.0], pool_max_az_gap_deg=[11.0, 31.0, 999.0, 6.0]))
    out = I.picks_gap_table(picks, {"s1", "s2"}).set_index("prefix")
    assert out.loc["gt", "median_max_az_gap_deg"] == pytest.approx(20.0) and out.loc["gt", "n"] == 2


# ------------------------------------------------------------------------------------------------------------------------------ placement
def synthetic_placement():
    recs = []
    for sc, cat, vals in (("s1", "A", [1.0, 1.0, 10.0]), ("s2", "A", [2.0]), ("s3", "B", [3.0, 5.0])):
        for i, v in enumerate(vals):
            recs.append(dict(scene=sc, masks="gt", frame=f"{i:06d}", sensor="ip", placement="e0", category=cat, iou=0.5, scale_ratio=v, tilt_deg=v, yaw_signed_deg=-v, yaw_deg=v, shift_inplane_mm=v, shift_vertical_mm=-v,
                             scale_ratio_pose=v, k8=v))
    return pd.DataFrame(recs)


def test_placement_item_level_takes_the_median_over_an_items_views_first():
    pl = synthetic_placement()
    dp = I.doc_placement_table(pl).iloc[0]
    assert dp["median_tilt_deg"] == pytest.approx(np.median([1.0, 2.0, 4.0]))                # items: 1, 2, 4
    assert dp["median_tilt_deg"] != pytest.approx(np.median(pl["tilt_deg"]))                  # the mesh-level median is 2.5 or so
    assert dp["n_items"] == 3
    cat = {"s1": "A", "s2": "A", "s3": "B"}
    ps = I.placement_summary_table(pl, cat, B=100)
    mesh = ps[(ps["level"] == "mesh") & (ps["quantity"] == "tilt_deg")].iloc[0]
    item = ps[(ps["level"] == "item") & (ps["quantity"] == "tilt_deg")].iloc[0]
    assert mesh["n"] == 6 and mesh["median"] == pytest.approx(np.median(pl["tilt_deg"])) and item["n"] == 3
    catrow = ps[(ps["level"] == "category") & (ps["quantity"] == "tilt_deg") & (ps["category"] == "A")].iloc[0]
    assert catrow["median"] == pytest.approx(1.5) and catrow["n"] == 2


# ------------------------------------------------------------------------------------------------------------------------------ the category table pools both sensors
def test_category_rows_pool_the_two_sensors_values():
    cell = synthetic_cell(8, seed=4, cats=list("AABBCCDD"))
    for arm in I.CAT_ARMS:
        cell["vol"].setdefault(arm, cell["vol"]["X"])
    align = pd.DataFrame(dict(scene=cell["scenes"], masks="gt", iou=0.5, chamfer_mm=1.0, vol_ratio=1.0))
    mask = cell["cat"] == "A"
    r = I.group_rows(cell, mask, align, None)
    pooled = np.concatenate([I.ape(cell["vol"]["X"][s][mask], cell["true"][mask]) for s in I.SENSORS])
    assert r["ape_SAM|V_close"] == pytest.approx(np.median(pooled))
    assert r["n_items"] == 2 and r["n_meshes"] == 2


# ------------------------------------------------------------------------------------------------------------------------------ the doc tokeniser and the comparison
def test_numeric_tokens_drop_references_code_spans_and_list_numbers():
    t = I.numeric_tokens("1. At Table 1.2a (section 0.10) `ceil/q1_tables.csv` scores 7.0 [4.3, 12.3] with B = 10 000 and S_mid|w0.75 -0.5 / 2.8e-14 yaw-0")
    assert t == ["7.0", "4.3", "12.3", "10000", "-0.5", "2.8e-14", "0"]


def test_doc_agree_is_half_a_unit_of_the_last_printed_digit():
    assert I.doc_agree("7.0", "1", 6.96) == (True, True)
    assert I.doc_agree("7.0", "1", 7.04) == (True, True)
    assert I.doc_agree("7.0", "1", 7.06)[1] is False and I.doc_agree("7.0", "1", 6.93)[1] is False
    assert I.doc_agree("0.676", "3", 0.6764)[0] is True and I.doc_agree("-0.0", "1", -0.04)[0] is True
    assert I.doc_agree("5.0e-08", "b", 5e-8)[1] is True and I.doc_agree("6.0e-08", "b", 5e-8)[1] is False
    assert I.doc_agree("46", "i", 46.0) == (True, True) and I.doc_agree("46", "i", 45.0)[1] is False


def test_check_paragraph_flags_a_wrong_number_and_a_wrong_count():
    recs = []
    I.check_paragraph(recs, "p", "scores 7.0 [4.3, 12.3]", [("1", 7.0), ("1", 4.3), ("1", 12.4)])
    assert [r["ok"] for r in recs] == [True, True, False]
    recs = []
    I.check_paragraph(recs, "p", "scores 7.0 [4.3, 12.3]", [("1", 7.0), ("1", 4.3)])
    assert recs[0]["kind"] == "count" and not recs[0]["ok"]


def test_ledger_counts_agreements_and_disagreements():
    led = I.Ledger()
    assert led.add(1, "t", "k", "c", 1.0, 1.0 + 1e-12) is True
    assert led.add(1, "t", "k", "c", 1.0, 1.01) is False
    assert led.add(1, "t", "k", "kind", "oracle", "oracle") is True and led.add(1, "t", "k", "kind", "oracle", "S") is False
    s = led.summary()[1]
    assert s["n_compared"] == 4 and s["n_disagreements"] == 2
    a = pd.DataFrame([dict(k="x", v=1.0, w=np.nan)])
    b = pd.DataFrame([dict(k="x", v=1.0, w=np.nan), dict(k="y", v=2.0, w=1.0)])
    led = I.Ledger()
    I.compare_frame(led, 1, "t", a, b, ["k"], ["v", "w"])
    assert led.summary()[1]["n_compared"] == 2 and led.summary()[1]["n_disagreements"] == 1          # v agrees, the row y is missing, the empty w is not counted


# ------------------------------------------------------------------------------------------------------------------------------ integration: the committed rows and tables
def _cells():
    cat = I.load_categories()
    return I.all_cells(I.load_item_rows(), cat), cat


@pytest.fixture(scope="module")
def run():
    """All of my tables from the committed rows at the registered seed, built once for the integration tests that compare them with the committed tables."""
    cat = I.load_categories()
    rows, align, raw, pl = I.load_item_rows(), I.load_align(), I.load_extent(), I.load_placement()
    cells = I.all_cells(rows, cat)
    return dict(cat=cat, rows=rows, align=align, raw=raw, pl=pl, cells=cells, T=I.compute_tables(rows, cat, cells, align, raw, pl))


@needs_data
def test_committed_categories_flags_and_item_counts():
    cells, cat = _cells()
    for c in cells.values():
        assert len(c["scenes"]) == 46 and (c["cat"] == c["row_cat"]).all() and (c["flagged"] == c["row_flag"]).all() and int(c["flagged"].sum()) == 6
        assert len(set(c["cat"])) == 21
    gt = cells[("gt", "B")]
    assert int((gt["true"] >= 20).sum()) == 37 and int((gt["conv"] >= I.CONVEX_MIN).sum()) == 19
    assert I.select_items(gt, "without6", "ge20", [I.PLANE])["scenes"].size == 31


@needs_data
def test_q1_primary_context_reproduces_the_committed_table_points_and_ends():
    cells, cat = _cells()
    com = pd.read_csv(I.PATHS["q1"])
    com = com[(com["masks"] == "gt") & (com["rung"] == "B") & (com["set"] == "all46") & (com["pop"] == "all")].set_index("config")
    ctx = I.q_table_context(cells[("gt", "B")], "all46", "all", "Q1")
    pts = I.q_points(ctx, I.Q1_ARMS).set_index("config")
    ends = I.q_ends(ctx, I.Q1_ARMS).set_index("config")
    assert set(pts.index) == set(com.index)
    for cfg in pts.index:
        for col in I.POINT_COLUMNS:
            assert pts.loc[cfg, col] == pytest.approx(com.loc[cfg, col], abs=1e-9), (cfg, col)
        for lo, hi in I.END_COLUMNS.values():
            assert ends.loc[cfg, lo] == pytest.approx(com.loc[cfg, lo], abs=1e-9) and ends.loc[cfg, hi] == pytest.approx(com.loc[cfg, hi], abs=1e-9), (cfg, lo)
        assert pts.loc[cfg, "kind"] == com.loc[cfg, "kind"]


@needs_data
def test_q2_chain_masks_subset_context_reproduces_points_and_ends():
    cells, cat = _cells()
    com = pd.read_csv(I.PATHS["q2"])
    com = com[(com["masks"] == "sam") & (com["rung"] == "B") & (com["set"] == "without6") & (com["pop"] == "ge20")].set_index("config")
    ctx = I.q_table_context(cells[("sam", "B")], "without6", "ge20", "Q2")
    f = I.q_points(ctx, I.Q2_ARMS).merge(I.q_ends(ctx, I.Q2_ARMS), on="config").set_index("config")
    assert len(f) == len(com) == 20 and (f["n_items"] == 31).all()
    for cfg in f.index:
        for col in I.POINT_COLUMNS + [c for pair in I.END_COLUMNS.values() for c in pair]:
            assert f.loc[cfg, col] == pytest.approx(com.loc[cfg, col], abs=1e-9), (cfg, col)


@needs_data
def test_a_planted_wrong_number_in_a_copy_of_a_committed_table_is_caught(run):
    fr = run["T"]
    com = pd.read_csv(I.PATHS["q1"])
    led = I.Ledger()
    I.compare_frame(led, 1, "q1", fr["Q1"], com, I.Q_KEYS, I.POINT_COLUMNS + ["kind"])
    assert led.summary()[1]["n_disagreements"] == 0 and led.summary()[1]["n_compared"] == 148 * 12
    bad = com.copy()
    bad.loc[bad.index[17], "score"] += 0.01
    led = I.Ledger()
    I.compare_frame(led, 1, "q1", fr["Q1"], bad, I.Q_KEYS, I.POINT_COLUMNS + ["kind"])
    assert led.summary()[1]["n_disagreements"] == 1
    bad2 = com.copy()
    bad2.loc[bad2.index[3], "hi_v3b"] -= 0.02
    led = I.Ledger()
    I.compare_frame(led, 2, "q1", fr["Q1"], bad2, I.Q_KEYS, [c for pair in I.END_COLUMNS.values() for c in pair])
    assert led.summary()[2]["n_disagreements"] == 1
    bad3 = com.copy()
    bad3.loc[bad3.index[5], "kind"] = "S"
    led = I.Ledger()
    I.compare_frame(led, 1, "q1", fr["Q1"], bad3, I.Q_KEYS, ["kind"])
    assert led.summary()[1]["n_disagreements"] == 1


@needs_data
def test_a_swapped_sensor_in_a_copy_of_the_rows_is_caught():
    rows = I.load_item_rows()
    cat = I.load_categories()
    scene = sorted(rows["scene"].unique())[20]
    sel = (rows["scene"] == scene) & (rows["masks"] == "gt") & (rows["rung"] == "B")
    bad = rows.copy()
    bad.loc[sel, "sensor"] = bad.loc[sel, "sensor"].map({"ip": "v3b", "v3b": "ip"})
    com = pd.read_csv(I.PATHS["q1"])
    com = com[(com["masks"] == "gt") & (com["rung"] == "B") & (com["set"] == "all46") & (com["pop"] == "all")].set_index("config")
    for r, expect_equal in ((rows, True), (bad, False)):
        ctx = I.q_table_context(I.build_cell(r, "gt", "B", cat), "all46", "all", "Q1")
        pts = I.q_points(ctx, I.Q1_ARMS).set_index("config")
        same = all(abs(pts.loc[c, col] - com.loc[c, col]) <= 1e-9 for c in pts.index for col in ("median_ip", "median_v3b", "signed_ip", "signed_v3b", "p90_ip", "p90_v3b", "score"))
        assert same is expect_equal


@needs_data
def test_item_values_rebuilt_from_align_rows_match_the_item_rows_and_a_mean_does_not():
    rows, align = I.load_item_rows(), I.load_align()
    led = I.Ledger()
    info = I.rebuild_check(led, rows, align)
    s = led.summary()[1]
    assert s["n_disagreements"] == 0 and s["n_compared"] > 9000 and info["n_aligned_cells"] == 828 and info["max_rel_solid_vs_true"] < 5e-5
    led2 = I.Ledger()
    I.rebuild_check(led2, rows, align, aggregate=np.mean)
    assert led2.summary()[1]["n_disagreements"] > 100


@needs_data
def test_reference_rows_blend_formula_o_ext_and_identities_hold():
    rows = I.load_item_rows()
    extent = I.load_extent()
    ide = pd.read_csv(I.PATHS["identities_csv"])
    earlier = pd.read_csv(I.PATHS["earlier_rows"], dtype={"scene": str})
    led = I.Ledger()
    info = I.reference_checks(led, rows, earlier, extent, ide)
    s = led.summary()[1]
    assert s["n_disagreements"] == 0 and s["n_compared"] > 5000 and info["n_reference_rows_matched_to_earlier"] > 1000


@needs_data
def test_extent_tables_reproduce_the_committed_ones(run):
    T, raw = run["T"], run["raw"]
    led = I.Ledger()
    I.extent_identity_check(led, raw, T["extent_derived"])
    I.compare_frame(led, 4, "doc_extent", T["doc_extent"], pd.read_csv(I.PATHS["doc_extent"]), I.EXTENT_GROUP, I.DOC_EXTENT_COLUMNS + ["n_items"])
    I.compare_frame(led, 4, "extent_paired", T["extent_paired"], pd.read_csv(I.PATHS["extent_paired"]), ["rung", "sensor", "quantity"], ["n", "median_T0", "median_T6", "median_diff", "median_diff_lo", "median_diff_hi"])
    I.compare_frame(led, 4, "extent_corr", T["extent_corr"], pd.read_csv(I.PATHS["extent_corr"]), I.EXTENT_GROUP + ["x", "y"], ["n", "spearman", "p"])
    I.compare_frame(led, 4, "extent_summary", T["extent_summary"], pd.read_csv(I.PATHS["extent_summary"]), ["capture", "masks", "rung", "sensor", "quantity"], ["n", "median", "median_lo", "median_hi", "p10", "p90"])
    I.compare_frame(led, 4, "picks_gap", T["picks_gap"], pd.read_csv(I.PATHS["picks_gap"]), ["prefix"], ["n", "median_max_az_gap_deg", "median_pool_max_az_gap_deg"])
    assert led.summary()[4]["n_disagreements"] == 0 and led.summary()[4]["n_compared"] > 3000


@needs_data
def test_placement_and_category_tables_reproduce_the_committed_ones(run):
    T = run["T"]
    led = I.Ledger()
    cdp = pd.read_csv(I.PATHS["doc_placement"])
    I.compare_frame(led, 5, "doc_placement", T["doc_placement"], cdp, ["placement", "masks", "sensor"], [c for c in cdp.columns if c not in ("placement", "masks", "sensor")])
    cc = pd.read_csv(I.PATHS["doc_placement_category"])
    I.compare_frame(led, 5, "doc_placement_category", T["doc_placement_category"], cc, ["category"], [c for c in cc.columns if c != "category"])
    ps, cps = T["placement_summary"].copy(), pd.read_csv(I.PATHS["placement_summary"])
    ps["category"], cps["category"] = ps["category"].fillna(""), cps["category"].fillna("")
    I.compare_frame(led, 5, "placement_summary", ps, cps, ["level", "placement", "masks", "sensor", "category", "quantity"], ["n", "median", "p90", "median_lo", "median_hi"])
    assert led.summary()[5]["n_disagreements"] == 0 and led.summary()[5]["n_compared"] > 3500
    cb = pd.read_csv(I.PATHS["by_category"])
    cv = pd.read_csv(I.PATHS["by_convexity"])
    a = pd.read_csv(I.PATHS["align_summary"])
    I.compare_frame(led, 3, "by_category", T["by_category"], cb, ["category"], [c for c in cb.columns if c not in ("category", "masks", "rung")])
    I.compare_frame(led, 3, "by_convexity", T["by_convexity"], cv, ["convex"], [c for c in cv.columns if c not in ("convex", "masks", "rung")])
    I.compare_frame(led, 3, "align_summary", T["align_summary"], a, ["level", "masks", "quantity"], ["n", "median", "p10", "p90", "median_lo", "median_hi"])
    assert led.summary()[3]["n_disagreements"] == 0 and led.summary()[3]["n_compared"] > 700


@needs_data
def test_the_doc_numbers_all_agree_and_a_changed_number_is_caught(run):
    T, rows, align, raw, cat, cells = run["T"], run["rows"], run["align"], run["raw"], run["cat"], run["cells"]
    N = I.Numbers(T)
    gates = json.loads(I.PATHS["gates"].read_text())
    F = I.doc_facts(rows, align, raw, pd.read_csv(I.PATHS["identities_csv"]), gates, cat)
    text = I.PATHS["doc"].read_text()
    res = I.doc_check(N, F, text)
    recs = pd.DataFrame(res["records"])
    assert len(recs) > 1500 and bool(recs["ok"].all()) and res["info"]["paragraphs_not_found"] == [] and res["info"]["paragraphs_with_numbers_not_covered"] == []
    bad = text.replace("| TRUE/V_close | oracle | 7.0 [4.3, 11.9] |", "| TRUE/V_close | oracle | 7.1 [4.3, 11.9] |", 1)
    assert bad != text and not pd.DataFrame(I.doc_check(N, F, bad)["records"])["ok"].all()
    bad2 = text.replace("scores 7.0 [4.3, 12.3] (signed medians 1.1 / -2.6)", "scores 7.0 [4.3, 12.4] (signed medians 1.1 / -2.6)", 1)
    assert bad2 != text and not pd.DataFrame(I.doc_check(N, F, bad2)["records"])["ok"].all()
    a2 = pd.DataFrame(I.a2_check(N, text))
    assert len(a2) == 35 and bool(a2["ok"].all())
    bad3 = text.replace("the aligned mesh alone scores 6.8 [4.6, 10.2] as the median over the views, 2.7 [1.6, 6.0]", "the aligned mesh alone scores 6.8 [4.6, 10.2] as the median over the views, 2.8 [1.6, 6.0]", 1)
    assert bad3 != text and not pd.DataFrame(I.a2_check(N, bad3))["ok"].all()
    bad4 = text.replace("V_tight is out (16.6 against 7.7)", "V_tight is out (16.6 against 7.6)", 1)
    assert bad4 != text and not pd.DataFrame(I.a2_check(N, bad4))["ok"].all()
    specs, committed, point = I.vector_specs(I.extent_derived(raw), run["align"], run["pl"], cat)
    vs1 = [k for k in specs if k[0] == "placement_vs_1"]
    assert len(vs1) == 20 and ("placement_vs_1", "e0", "gt", "ip", "k8") in specs
    k8 = specs[("placement_vs_1", "e0", "gt", "ip", "k8")][0]
    assert float(np.median(k8)) + 1.0 == pytest.approx(float(T["doc_placement"].query("placement == 'e0' and masks == 'gt' and sensor == 'ip'")["median_k8"].iloc[0]))
    sents = I.sentence_checks(N, cells, raw, gates, F, None)
    assert len(sents) >= 19 and {x["verdict"] for x in sents} <= {"supported", "supported with qualification", "not supported as written", "not checkable from the rows"}


@needs_data
def test_order_of_events_from_git():
    g = I.git_facts()
    c = g["checks"]
    for k in I.REQUIRED_GIT_CHECKS:
        assert c[k] is True, k
    e = g["events"]
    assert e["declaration"]["short"] == "3a0cc31d" and e["declaration"]["commit_time"][11:19] == "12:06:32"
    assert e["declaration"]["epoch"] < e["reading"]["epoch"] < e["rows"]["epoch"] < e["tables"]["epoch"] < e["amendment_A1"]["epoch"] < e["section_1"]["epoch"]
    assert g["tables_changed_since_tables_commit"] and all(v["numbers_identical_after_rename"] for v in g["header_only_changes"].values())


APPENDED_AFTER_SECTION_1 = (
    "\n## 1A. Independent check of section 1\n\n"
    "Note of 2026-12-06 00:00 CST. Numbers that no table of section 1 holds: 12.5, 99, 3.14 [1.0, 2.0] against 7.7 and 0.02 %.\n\n"
    "* a list line with the number 41.5 and a table below\n\n"
    "| a | b |\n|---|---|\n| 1.5 | 2.5 |\n\n"
    "## 2. A later section\n\n"
    "A paragraph of the later section with the number 42.0, the figure 17 % and the interval 4.5 [1.1, 9.9].\n\n"
    "### 2.0 A sub-heading\n\nThe last line, 0.001.\n"
)


@needs_data
def test_text_appended_after_section_1_changes_neither_the_doc_number_check_nor_the_order_of_events(run, tmp_path, monkeypatch):
    """Section 1 ends at the next '## ' heading: a '## 1A' block and a '## 2' block appended after it (a dated note, a later section) are not read as part of section 1,
    while a number changed inside section 1 is still caught, by the number check and by the comparison with the commit of section 1."""
    T, rows, align, raw, cat = run["T"], run["rows"], run["align"], run["raw"], run["cat"]
    N = I.Numbers(T)
    gates = json.loads(I.PATHS["gates"].read_text())
    F = I.doc_facts(rows, align, raw, pd.read_csv(I.PATHS["identities_csv"]), gates, cat)
    text = I.PATHS["doc"].read_text()
    i0 = text.index("## 1. Ceilings")
    j = text.find("\n## ", i0 + 1)
    base = (text if j < 0 else text[:j]).rstrip("\n") + "\n"                    # section 1 alone: whatever follows it today is cut away
    longer = base + APPENDED_AFTER_SECTION_1
    assert longer != base and longer.count("\n## ") == base.count("\n## ") + 2
    # (a) the document-number check
    a, b = I.doc_check(N, F, base), I.doc_check(N, F, longer)
    assert len(a["records"]) > 1500 and bool(pd.DataFrame(a["records"])["ok"].all())
    assert pd.DataFrame(a["records"]).equals(pd.DataFrame(b["records"]))
    assert json.dumps(a["info"], sort_keys=True, default=str) == json.dumps(b["info"], sort_keys=True, default=str)
    assert b["info"]["paragraphs_with_numbers_not_covered"] == [] and b["info"]["paragraphs_not_found"] == []
    assert pd.DataFrame(I.a2_check(N, base)).equals(pd.DataFrame(I.a2_check(N, longer)))
    bad = longer.replace("| TRUE/V_close | oracle | 7.0 [4.3, 11.9] |", "| TRUE/V_close | oracle | 7.1 [4.3, 11.9] |", 1)
    assert bad != longer and not pd.DataFrame(I.doc_check(N, F, bad)["records"])["ok"].all()
    # (b) the order of events: section 1 against its own commit
    doc_longer = tmp_path / "S3D_FIT_longer.md"
    doc_longer.write_text(longer)
    monkeypatch.setitem(I.PATHS, "doc", doc_longer)
    c = I.git_facts()["checks"]
    assert c["section_1_equals_section_1_commit"] is True
    for k in I.REQUIRED_GIT_CHECKS:
        assert c[k] is True, k
    doc_bad = tmp_path / "S3D_FIT_bad.md"
    doc_bad.write_text(longer.replace("| TRUE/V_close | oracle | 7.0 [4.3, 11.9] |", "| TRUE/V_close | oracle | 7.1 [4.3, 11.9] |", 1))
    monkeypatch.setitem(I.PATHS, "doc", doc_bad)
    assert I.git_facts()["checks"]["section_1_equals_section_1_commit"] is False


@needs_data
def test_a_changed_copy_of_the_planners_files_is_detected(tmp_path, monkeypatch):
    for key in ("planner_section0", "planner_a1"):
        if not I.PATHS[key].exists():
            pytest.skip("the planner's files are not present")
    a1 = tmp_path / "AMEND_A1.md"
    a1.write_text(I.PATHS["planner_a1"].read_text().replace("silhouette", "silhouett", 1))
    s0 = tmp_path / "SECTION0.md"
    s0.write_text(I.PATHS["planner_section0"].read_text().replace("sam3d", "sam3e", 1))
    monkeypatch.setitem(I.PATHS, "planner_a1", a1)
    monkeypatch.setitem(I.PATHS, "planner_section0", s0)
    c = I.git_facts()["checks"]
    assert c["A1_block_equals_planner_file_AMEND_A1"] is False and c["section_0_equals_planner_file_SECTION0"] is False
    assert c["section_0_unchanged_since_declaration_commit"] is True and c["A1_commit_adds_only_the_planner_block"] is False


# ------------------------------------------------------------------------------------------------------------------------------ independence
def test_the_tool_imports_none_of_the_scorer_modules_and_opens_none_of_their_files():
    forbidden = ("s3dfit_ceil_score", "s3dfit_ceil_rows", "s3dfit_ceil_place", "s3deasy_score", "voldial_score", "voldial_stats", "voldial_r2a")
    src = (ROOT / "pipeline/tools/s3dfit_ceil_indep.py").read_text()
    tree = ast.parse(src)
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            mods.add((node.module or "").split(".")[0])
    assert mods <= {"__future__", "argparse", "hashlib", "json", "math", "os", "re", "subprocess", "sys", "tempfile", "time", "pathlib", "numpy", "pandas", "multiprocessing", "pickle", "io", "datetime", "concurrent"}, mods
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            assert not any(f in node.value for f in forbidden) or node.value.lstrip().startswith(("Role", "Independent")) or len(node.value) > 200, node.value[:80]
    assert "eval." not in "".join(ln for ln in src.splitlines() if ln.lstrip().startswith(("import ", "from ")))
    test_src = Path(__file__).read_text()
    assert ("from " + "eval") not in test_src and ("import " + "eval") not in test_src
