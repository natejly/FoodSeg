"""Tests of eval.covgap_sim_stats (the analysis of E-sim, docs/COV_GAP.md section 3) on a synthetic world with the columns of the collected items: the cell parsing, the not-scannable rule and its STOP cases, the scores against
independent numpy medians, the paired reference, the worst case, the G* rule, the leave-one-category-out procedure, the guard on E-real, the T0 gap distribution, the bins and the end-to-end tables."""
from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from eval import covgap_sim_stats as T
from eval import voldial_stats as S

N_SCENES, N_CATS = 8, 4
TINY = ("s998000", 180, 2, 2)                      # (scene, gap, placement, kept frames): the one subset that cannot be scanned


def world(carve_bias=0.04, bl_better=False):
    """(items, subsets, split_dev, report) of a synthetic batch: 8 DEV scenes in 4 categories, sensors ip and v3b, rung B at gaps 0 / 60 .. 180 (four placements above 0), rung NP at gaps 0 and 150."""
    scenes = [f"s99800{i}" for i in range(N_SCENES)]
    cat = {s: f"cat{i % N_CATS}" for i, s in enumerate(scenes)}
    truth = {s: 50.0 + 10.0 * i for i, s in enumerate(scenes)}
    sub, items, errors = [], [], {}
    for sensor in T.SENSORS:
        for si, sc in enumerate(scenes):
            for g in T.GAPS:
                for p in (range(1) if g == 0 else range(4)):
                    kept = 24 - int(g / 180 * 12) - p
                    if (sc, g, p) == TINY[:3]:
                        kept = TINY[3]
                    elif g == 180 and p == 3:
                        kept = 6                                    # the '<n> views < 8' branch
                    sub.append({"sensor": sensor, "scene": sc, "gap_deg": g, "placement": p, "n_kept": kept, "actual_gap_deg": float(g + 10 + p)})
                    for rung in ("B", "NP"):
                        if rung == "NP" and g not in (0, 150):
                            continue
                        tag = f"COV_T0_{sensor}_{rung}_gt_stock_g{g:03d}_p{p}"
                        if kept < T.MIN_FRAMES:
                            errors[f"{tag}/{sc}"] = "ValueError('high <= 0')"
                            continue
                        so = 0.002 if sensor == "v3b" else 0.0
                        e_plane = -0.02 - 0.0005 * g + 0.001 * p + 0.002 * si + so
                        e_carve = carve_bias + 0.0002 * g + 0.001 * si + so
                        if bl_better:
                            e_carve += 0.0005 * g
                        t = truth[sc]
                        vp, vc = t * (1 + e_plane), t * (1 + e_carve)
                        rep = g + 13 + p
                        views = kept
                        why = "forced" if rung == "NP" else (f"{views} views < 8" if views < 8 else f"{views} views, azimuth gap {rep} deg, sigma 2.3 mm")
                        items.append({"celltag": tag, "scene": sc, "sensor": sensor, "rung": rung, "split": "DEV", "item_id": 0, "gt_id": 1, "name": "food" if si == 3 else "apple", "category": cat[sc], "true_vol_ml": t, "n_gt": 1,
                                      "scored": True, "v_stock": vp if views < 8 else vc, "v_carve": vc, "v_plane": vp, "v_env": vp * 1.1, "gate_used": views >= 8, "gate_why": why, "sigma_mm": 2.3, "has_run2": True, "n_frames": views})
    split_dev = pd.DataFrame({"category": [cat[s] for s in scenes], "scene_id": scenes, "split": "DEV"})
    return pd.DataFrame(items), pd.DataFrame(sub), split_dev, {"errors": errors}


def frame(**kw):
    items, sub, split, rep = world(**kw)
    d, cnt = T.build_frame(items, sub, split)
    return d, cnt, items, sub, split, rep


# ------------------------------------------------------------------------------------------------------------------------------ loading
def test_parse_cells_and_frame_columns():
    d, cnt, items, sub, split, rep = frame()
    assert len(d) == len(items) and cnt["rows"] == len(items) and cnt["missing_carve"] == 0
    r = d[(d["scene"] == "s998001") & (d["sensor"] == "ip") & (d["rung"] == "B") & (d["gap"] == 120) & (d["placement"] == 2)].iloc[0]
    assert r["celltag"].endswith("g120_p2") and r["n_kept"] == 24 - 8 - 2 and r["reported_gap"] == 120 + 13 + 2 and not r["reported_is_fallback"] and r["actual_gap_deg"] == 132.0
    fb = d[(d["gap"] == 180) & (d["placement"] == 3) & (d["rung"] == "B")].iloc[0]
    assert np.isnan(fb["reported_gap"]) and fb["reported_is_fallback"] and fb["reported_gap_filled"] == fb["actual_gap_deg"]
    assert d[d["rung"] == "NP"]["reported_is_fallback"].all()                         # 'forced': no gap is printed
    assert np.allclose(d["v_bl075"], np.exp(0.75 * np.log(d["v_plane"]) + 0.25 * np.log(d["v_carve"]))) and np.allclose(d["v_bl05"], np.sqrt(d["v_plane"] * d["v_carve"]))
    with pytest.raises(ValueError):
        T.parse_cells(items.assign(celltag="not_a_cell"))
    with pytest.raises(ValueError):
        T.parse_cells(items.assign(sensor="v3b"))                                     # the celltag's sensor must be the row's own


def test_category_must_be_the_scenes_category_and_every_row_needs_a_subset():
    items, sub, split, _ = world()
    bad = items.copy()
    bad.loc[bad["scene"] == "s998002", "category"] = "cat0"
    with pytest.raises(ValueError, match="category"):
        T.build_frame(bad, sub, split)
    with pytest.raises(ValueError, match="not in the split file"):
        T.build_frame(items, sub, split[split["scene_id"] != "s998002"])
    with pytest.raises(ValueError, match="subset record"):
        T.build_frame(items, sub[~((sub["scene"] == "s998001") & (sub["gap_deg"] == 60) & (sub["placement"] == 1))], split)


def test_a_row_without_a_carve_volume_is_left_out_of_the_arms_that_need_it_and_counted():
    items, sub, split, _ = world()
    items.loc[(items["scene"] == "s998001") & (items["rung"] == "B") & (items["celltag"].str.contains("g060_p1")), "v_carve"] = np.nan
    d, cnt = T.build_frame(items, sub, split)
    assert cnt["missing_carve"] == 2 and np.isnan(d["v_bl075"]).sum() == 2 and np.isnan(d["v_carve"]).sum() == 2
    boot = S.Boot(sorted(d["category"].unique()), B=50)
    a, sg, ci, n, nm = T.arrays(d[(d["gap"] == 60) & (d["rung"] == "B") & (d["sensor"] == "ip")], "carve", boot)
    assert nm == 1 and n == (N_SCENES * 4) - 1 and len(a) == n                       # one ip row of gap 60 lost its carve volume: left out of that arm only
    assert T.arrays(d[(d["gap"] == 60) & (d["rung"] == "B") & (d["sensor"] == "ip")], "plane", boot)[4] == 0


# ------------------------------------------------------------------------------------------------------------------------------ the not-scannable rule
def test_not_scannable_list_counts_and_the_stop_cases():
    d, cnt, items, sub, split, rep = frame()
    ns, c = T.not_scannable(rep, sub, d=d)
    assert len(ns) == 2 and set(ns["rung"]) == {"B"} and set(ns["scene"]) == {"s998000"} and set(ns["n_kept"]) == {2} and set(ns["sensor"]) == set(T.SENSORS)
    assert c["error_cells"] == 2 and c["max_kept_among_errors"] == 2 and c["rung_B_subsets_with_at_most_3_frames"] == 2 and c["cells_expected"] == c["cells_present"] == len(d) + 2
    tab = T.ns_count_table(ns, sub)
    assert sum(r["not_scannable"] for r in tab) == 2 and {r["cells"] for r in tab if r["gap"] == 60 and r["rung"] == "B"} == {N_SCENES * 4}
    assert {r["cells"] for r in tab if r["gap"] == 0} == {N_SCENES}
    # STOP: an error on a subset with enough frames
    r2 = {"errors": {**rep["errors"], "COV_T0_ip_B_gt_stock_g060_p0/s998001": "ValueError('high <= 0')"}}
    with pytest.raises(ValueError, match="STOP"):
        T.not_scannable(r2, sub)
    # STOP: another exception on a small subset
    with pytest.raises(ValueError, match="STOP"):
        T.not_scannable({"errors": {k: "KeyError('x')" for k in rep["errors"]}}, sub)
    # STOP: a subset with at most 3 frames that is not an error cell
    with pytest.raises(ValueError, match="STOP"):
        T.not_scannable({"errors": dict(list(rep["errors"].items())[:1])}, sub)
    # STOP: a cell of the manifest that is neither a row nor an error
    with pytest.raises(ValueError, match="missing"):
        T.not_scannable(rep, sub, d=d.iloc[1:])
    with pytest.raises(ValueError, match="unknown tag"):
        T.not_scannable({"errors": {"garbage/s998000": "x"}}, sub)


# ------------------------------------------------------------------------------------------------------------------------------ scores
def _ape(d, rung, gap, sensor, arm):
    D = d[(d["rung"] == rung) & (d["gap"] == gap) & (d["sensor"] == sensor)]
    return 100 * np.abs(D[f"v_{arm}"].to_numpy() - D["truth"].to_numpy()) / D["truth"].to_numpy(), 100 * (D[f"v_{arm}"].to_numpy() - D["truth"].to_numpy()) / D["truth"].to_numpy()


def test_gap_scores_equal_independent_medians_and_the_worse_sensor_is_the_larger():
    d, cnt, items, sub, split, rep = frame()
    ns, _ = T.not_scannable(rep, sub, d=d)
    nsd = {(r["rung"], r["sensor"], r["gap"]): r["not_scannable"] for r in T.ns_count_table(ns, sub)}
    boot = S.Boot(sorted(d["category"].unique()), B=300, seed=1)
    sc = T.gap_scores(d, boot, "B", T.GAPS, nsd)
    for g in (0, 90, 180):
        for arm in T.ARMS:
            ms = {}
            for s in T.SENSORS:
                a, sg = _ape(d, "B", g, s, arm)
                r = sc[(sc["gap"] == g) & (sc["arm"] == arm) & (sc["sensor"] == s)].iloc[0]
                assert r["score"] == pytest.approx(np.median(a)) and r["signed"] == pytest.approx(np.median(sg)) and r["n"] == len(a)
                assert r["score_lo"] <= r["score"] <= r["score_hi"] or r["score_lo"] - 1e-9 <= r["score"] <= r["score_hi"] + 1e-9
                ms[s] = np.median(a)
            w = sc[(sc["gap"] == g) & (sc["arm"] == arm) & (sc["sensor"] == "worse")].iloc[0]
            assert w["score"] == pytest.approx(max(ms.values()))
    assert sc[(sc["gap"] == 180) & (sc["arm"] == "gate") & (sc["sensor"] == "ip")].iloc[0]["n_not_scannable"] == 1
    assert sc[(sc["gap"] == 180) & (sc["arm"] == "gate") & (sc["sensor"] == "worse")].iloc[0]["n_not_scannable"] == 2
    assert sc[(sc["gap"] == 60) & (sc["arm"] == "gate") & (sc["sensor"] == "ip")].iloc[0]["n_not_scannable"] == 0
    assert sc[(sc["gap"] == 0) & (sc["arm"] == "gate") & (sc["sensor"] == "ip")].iloc[0]["n"] == N_SCENES and sc[(sc["gap"] == 120) & (sc["arm"] == "gate") & (sc["sensor"] == "ip")].iloc[0]["n"] == N_SCENES * 4
    assert sc[(sc["gap"] == 180) & (sc["arm"] == "gate") & (sc["sensor"] == "ip")].iloc[0]["n"] == N_SCENES * 4 - 1
    assert (T.gap_scores(d, boot, "B", (0, 60), nsd)["rung"] == "B").all()


def test_the_gate_arm_is_plane_closing_where_it_fell_back():
    d, *_ = frame()
    fb = d[(d["rung"] == "B") & (d["n_kept"] < 8)]
    assert len(fb) and (fb["v_gate"] == fb["v_plane"]).all() and (~fb["gate_used"]).all()
    ok = d[(d["rung"] == "B") & (d["n_kept"] >= 8)]
    assert (ok["v_gate"] == ok["v_carve"]).all()


def test_paired_reference_alignment_and_the_change_against_gap_0():
    d, cnt, items, sub, split, rep = frame()
    boot = S.Boot(sorted(d["category"].unique()), B=300, seed=1)
    R = T.paired_reference(d, "B", 180)
    for r in R.itertuples():
        z = d[(d["rung"] == "B") & (d["gap"] == 0) & (d["scene"] == r.scene) & (d["sensor"] == r.sensor)].iloc[0]
        assert r.ref_v_plane == z["v_plane"] and r.ref_v_gate == z["v_gate"]
    ch = T.gap_changes(d, boot, "B", T.GAPS)
    assert set(ch["gap"]) == {60, 90, 120, 150, 180}
    for g in (60, 180):
        for arm in ("plane", "carve"):
            for s in T.SENSORS:
                a, _ = _ape(d, "B", g, s, arm)
                D = d[(d["rung"] == "B") & (d["gap"] == g) & (d["sensor"] == s)]
                y = [(_ape(d[(d["scene"] == sc)], "B", 0, s, arm)[0])[0] for sc in D["scene"]]
                r = ch[(ch["gap"] == g) & (ch["arm"] == arm) & (ch["sensor"] == s)].iloc[0]
                assert r["n_pairs"] == len(a) and r["score_gap"] == pytest.approx(np.median(a)) and r["score_ref"] == pytest.approx(np.median(y)) and r["change"] == pytest.approx(np.median(a) - np.median(y))
    # a gap-180 cell that could not be scanned removes its gap-0 partner: 31 pairs per sensor, and the reference is the gap-0 score of those 31 pairs
    r = ch[(ch["gap"] == 180) & (ch["arm"] == "plane") & (ch["sensor"] == "ip")].iloc[0]
    assert r["n_pairs"] == N_SCENES * 4 - 1
    w = ch[(ch["gap"] == 180) & (ch["arm"] == "plane") & (ch["sensor"] == "worse")].iloc[0]
    both = ch[(ch["gap"] == 180) & (ch["arm"] == "plane") & (ch["sensor"].isin(T.SENSORS))]
    assert w["score_gap"] == pytest.approx(both["score_gap"].max()) and w["score_ref"] == pytest.approx(both["score_ref"].max()) and w["change"] == pytest.approx(w["score_gap"] - w["score_ref"])
    bad = d[~((d["rung"] == "B") & (d["gap"] == 0) & (d["scene"] == "s998001"))]
    with pytest.raises(ValueError, match="partner"):
        T.paired_reference(bad, "B", 60)


def test_worst_case_counts_not_scannable_cells_as_infinite_error():
    d, cnt, items, sub, split, rep = frame()
    ns, _ = T.not_scannable(rep, sub, d=d)
    cat_of = d.drop_duplicates("scene").set_index("scene")["category"].to_dict()
    boot = S.Boot(sorted(d["category"].unique()), B=300, seed=1)
    wc = T.worst_case(d, ns, cat_of, boot, "B", (60, 180))
    assert set(wc["gap"]) == {180}                                                  # only the gaps that have not-scannable cells
    for s in T.SENSORS:
        a, _ = _ape(d, "B", 180, s, "plane")
        r = wc[(wc["gap"] == 180) & (wc["arm"] == "plane") & (wc["sensor"] == s)].iloc[0]
        assert r["n_scored"] == len(a) and r["n_not_scannable"] == 1
        assert r["score"] == pytest.approx(np.median(np.concatenate([a, [np.inf]]))) and r["median_ape_scannable_only"] == pytest.approx(np.median(a))
        assert r["score"] >= r["median_ape_scannable_only"]


def test_axis_bins_have_closed_right_edges_and_the_fallback_is_counted():
    x = pd.Series([0, 1, 60, 61, 90, 91, 120, 150, 151, 180, 181, 210, 211, 359.9])
    assert list(T.bin_of(x)) == ["0-60", "0-60", "0-60", "61-90", "61-90", "91-120", "91-120", "121-150", "151-180", "151-180", "181-210", "181-210", "211-360", "211-360"]
    d, *_ = frame()
    boot = S.Boot(sorted(d["category"].unique()), B=100, seed=2)
    ax = T.axis_scores(d, boot, "reported_gap_filled")
    assert set(ax["bin"]) <= set(T.BIN_LABELS) and ax[ax["sensor"] == "ip"].groupby(["bin", "arm"])["n"].sum().groupby("bin").sum().sum() == 5 * len(d[(d["rung"] == "B") & (d["sensor"] == "ip")])
    assert ax[(ax["sensor"] == "ip") & (ax["arm"] == "gate")]["n_fallback"].sum() == int(d[(d["rung"] == "B") & (d["sensor"] == "ip")]["reported_is_fallback"].sum())
    ax2 = T.axis_scores(d, boot, "actual_gap_deg")
    assert ax2[(ax2["sensor"] == "ip") & (ax2["arm"] == "gate")]["n"].sum() == len(d[(d["rung"] == "B") & (d["sensor"] == "ip")])


# ------------------------------------------------------------------------------------------------------------------------------ G*
def test_not_worse_run_rule_labels_band_and_ties():
    gaps = T.GAPS
    c = {g: 10.0 for g in gaps}
    assert T.not_worse_run(c, {g: 9.0 for g in gaps})["label"] == "none" and T.not_worse_run(c, {g: 9.0 for g in gaps})["gstar"] is None             # never worse: no guard needed
    r = T.not_worse_run(c, {0: 9, 60: 9.5, 90: 10.0, 120: 10.5, 150: 11, 180: 9})
    assert r["gstar"] == 90 and r["label"] == "90" and r["not_worse"][180] is True                                                                  # the END of the initial run: 180 is not reached
    assert r["ties"] == [90]
    assert T.not_worse_run(c, {0: 10.5, 60: 9, 90: 9, 120: 9, 150: 9, 180: 9})["label"] == "below the grid"                                          # worse already at gap 0
    assert T.not_worse_run(c, {0: 9, 60: 9, 90: 9, 120: 10.2, 150: 9, 180: 9}, band=0.3)["label"] == "none"                                           # inside the 0.3 band at 120
    assert T.not_worse_run(c, {0: 9, 60: 9, 90: 9, 120: 10.2, 150: 9, 180: 9})["gstar"] == 90
    assert T.not_worse_run(c, {0: 9, 60: 9, 90: 9, 120: 9, 150: 9, 180: 10.0001})["gstar"] == 150


def test_loco_procedure_picks_the_carve_inside_the_band_and_the_blend_when_clearly_better():
    d, *_ = frame(bl_better=True)
    for g, expect in ((0, None), (180, None)):
        r = T.loco_procedure(d, "B", g)
        assert r["folds"] == N_CATS and r["folds_won_carve"] + r["folds_won_bl075"] == N_CATS and set(r["per_sensor"]) == set(T.SENSORS)
        assert r["loco_worse_score"] == pytest.approx(max(r["per_sensor"].values()))
    r_big = T.loco_procedure(d, "B", 180, band=0.0)
    assert r_big["folds_won_bl075"] == N_CATS                                        # the carve is much worse at 180 in this world, the blend wins every fold
    r_band = T.loco_procedure(d, "B", 180, band=1e6)
    assert r_band["folds_won_carve"] == N_CATS                                       # an infinite band: the simpler arm always wins
    pooled = np.concatenate([_ape(d, "B", 180, "ip", "bl075")[0]])
    assert r_big["per_sensor"]["ip"] == pytest.approx(np.median(pooled))


def test_guard_on_real_uses_the_reported_gap_with_the_actual_gap_as_fallback():
    real = pd.DataFrame({"reported_gap_deg": [50.0, 100.0, np.nan, 200.0], "actual_gap_deg": [51.0, 101.0, 70.0, 201.0], "err_stock_pct": [1.0, 2.0, 3.0, 4.0], "err_carve_pct": [10.0, 20.0, 30.0, 40.0],
                         "err_plane_pct": [-5.0, 5.0, -5.0, 5.0], "err_bl075_pct": [1.0, -1.0, 2.0, -2.0], "err_bl05_pct": [3.0, 3.0, 3.0, 3.0]})
    g = T.guard_on_real(real, 100, "100")
    assert g["rows_on_blend"] == 3 and g["guarded_mean_abs_error_pct"] == pytest.approx(np.mean([1.0, 1.0, 2.0, 40.0]))     # 50, 100 and the fallback 70 are at most 100; 200 goes to the carve
    assert g["mean_abs_error_pct"]["carve"] == pytest.approx(25.0) and g["mean_abs_error_pct"]["stock"] == pytest.approx(2.5)
    assert "guarded_mean_abs_error_pct" not in T.guard_on_real(real, None, "none")


# ------------------------------------------------------------------------------------------------------------------------------ T0 gaps
def test_t0_distribution_split_at_the_median_and_np_equality():
    d, *_ = frame()
    dist = T.t0_gap_distribution(d)
    g0 = d[(d["rung"] == "B") & (d["gap"] == 0)]
    assert dist["pooled"]["rows"] == len(g0) == 2 * N_SCENES and dist["pooled"]["median"] == float(np.median(g0["reported_gap"]))
    assert dist["pooled"]["above"]["60"] == int((g0["reported_gap"] > 60).sum()) and dist["ip"]["rows"] == N_SCENES and dist["pooled"]["rows_without_reported_gap"] == 0
    boot = S.Boot(sorted(d["category"].unique()), B=100, seed=3)
    sp, med = T.split_at_median(d, boot)
    assert med == dist["pooled"]["median"]
    lo = sp[(sp["half"] == "at or below the median") & (sp["arm"] == "gate") & (sp["sensor"].isin(T.SENSORS))]["n"].sum()
    hi = sp[(sp["half"] == "above the median") & (sp["arm"] == "gate") & (sp["sensor"].isin(T.SENSORS))]["n"].sum()
    assert lo + hi == len(g0) and lo == int((g0["reported_gap"] <= med).sum())


# ------------------------------------------------------------------------------------------------------------------------------ end to end
def test_end_to_end_tables_and_files(tmp_path):
    items, sub, split, rep = world()
    real = pd.DataFrame({"reported_gap_deg": [6.0, 147.0], "actual_gap_deg": [5.0, 147.0], "err_stock_pct": [9.0, -1.0], "err_carve_pct": [9.0, -1.0], "err_plane_pct": [5.0, -11.0], "err_bl075_pct": [6.0, -3.0], "err_bl05_pct": [7.0, -6.0]})
    res = T.run_tables(items, sub, split, rep, real, B=200, seed=5)
    assert res["not_scannable_summary"]["error_cells"] == 2 and res["not_scannable_summary"]["rows"] == len(items)
    assert set(res["gstar"]["s_carve"]) == {str(g) for g in T.GAPS} and res["gstar"]["primary"]["label"] in ("none", "below the grid") + tuple(str(g) for g in T.GAPS[:-1])
    assert res["np_sensor_max_diff_ml"] > 0.0                                      # the synthetic NP volumes of the two sensors differ by construction; the real ones are equal (checked on the real run)
    md = T.to_markdown(res)
    for h in ("Cells that cannot be scanned", "Rung B: score per nominal gap", "worst case", "G* (docs/COV_GAP.md 3.4", "reported and the actual gap", "T0 scans at gap 0", "Rung NP"):
        assert h in md
    width = None
    for line in md.splitlines() + [""]:
        if line.startswith("|"):
            width = line.count("|") if width is None else width
            assert line.count("|") == width, line                                  # no stray pipe inside a cell
        else:
            width = None
    T.write_outputs(res, tmp_path / "out")
    names = {p.name for p in (tmp_path / "out").iterdir()}
    assert {"sim_gap_scores.csv", "sim_gap_changes.csv", "sim_worst_case.csv", "sim_gate_paths.csv", "sim_few_frames.csv", "sim_sigma.csv", "sim_axes.csv", "sim_np.csv", "sim_not_scannable.csv", "sim_t0_split.csv", "sim_t0_gaps.json", "sim_gstar.json", "sim_tables.md", "provenance.json"} <= names
    assert json.loads((tmp_path / "out" / "sim_gstar.json").read_text())["guard_real"]["n_rows"] == 2


def test_export_keeps_the_columns_the_analysis_needs(tmp_path):
    items, *_ = world()
    full = items.assign(extra_column=1, x_other=2.0)
    full.to_csv(tmp_path / "full.csv", index=False)
    assert T.export_slim(tmp_path / "full.csv", tmp_path / "sub" / "slim.csv") == len(items)
    got = pd.read_csv(tmp_path / "sub" / "slim.csv")
    assert list(got.columns) == T.SLIM_COLS and len(got) == len(items)


def test_round1_identity_check_compares_every_number_and_flags_a_difference():
    d, *_ = frame()
    boot = S.Boot(sorted(d["category"].unique()), B=200, seed=7)
    sc = T.gap_scores(d, boot, "B", (0, 60))
    rows = []
    for arm, est in (("gate", "stock"), ("carve", "carve"), ("plane", "plane")):
        for s in T.SENSORS:
            r = sc[(sc["gap"] == 0) & (sc["arm"] == arm) & (sc["sensor"] == s)].iloc[0]
            rows.append({"masks": "gt", "rung": "B", "capture": "T0", "sensor": s, "knob": "stock", "estimator": est, "n": r["n"], "median_ape": r["score"], "med_lo": r["score_lo"], "med_hi": r["score_hi"],
                         "signed_median": r["signed"], "sm_lo": r["signed_lo"], "sm_hi": r["signed_hi"]})
    base = pd.DataFrame(rows + [{"masks": "gt", "rung": "B", "capture": "T2", "sensor": "ip", "knob": "stock", "estimator": "stock", "n": 1, "median_ape": 99.0, "med_lo": 0, "med_hi": 0, "signed_median": 0, "sm_lo": 0, "sm_hi": 0}])
    ok = T.round1_identity(sc, base)
    assert ok["status"] == "PASS" and ok["max_abs_diff"] == 0.0 and len(ok["rows"]) == 6
    bad = base.copy()
    bad.loc[(bad["estimator"] == "plane") & (bad["sensor"] == "v3b") & (bad["capture"] == "T0"), "med_hi"] += 1e-6          # one interval end differs
    r = T.round1_identity(sc, bad)
    assert r["status"] == "STOP" and r["max_abs_diff"] == pytest.approx(1e-6, rel=1e-3)
    assert T.round1_identity(sc, base[base["estimator"] != "carve"])["status"] == "STOP"                                    # a missing row is a stop, not a pass


def test_gate_paths_and_the_cells_with_few_frames():
    assert T.gate_path(True, "24 views, azimuth gap 60 deg, sigma 2.3 mm") == "carve"
    assert T.gate_path(False, "5 views < 8") == "plane: fewer than 8 views"
    assert T.gate_path(False, "largest azimuth gap 271 deg > 210") == "plane: gap above 210"
    assert T.gate_path(False, "depth noise estimate 8.1 outside (0.3, 6.0)") == "plane: noise estimate outside its range"
    assert T.gate_path(False, "forced") == "other"
    d, *_ = frame()
    gp = T.gate_paths(d)
    r = gp[(gp["gap"] == 180) & (gp["sensor"] == "ip")].iloc[0]
    assert r["rows"] == N_SCENES * 4 - 1 and r["plane: fewer than 8 views"] == N_SCENES and r["carve"] == r["rows"] - N_SCENES                    # placement 3 of gap 180 keeps 6 frames in this world
    assert gp[(gp["gap"] == 60) & (gp["sensor"] == "v3b")].iloc[0]["carve"] == N_SCENES * 4
    boot = S.Boot(sorted(d["category"].unique()), B=100, seed=4)
    ff = T.few_frames_scores(d, boot)
    assert set(ff["gap"]) == {180} and set(ff["arm"]) == {"gate", "carve", "plane", "bl075"} and ff["n"].iloc[0] == 2 * N_SCENES and ff["kept_max"].iloc[0] == 6
    g = ff[ff["arm"] == "gate"].iloc[0]
    D = d[(d["rung"] == "B") & (d["n_kept"] >= 4) & (d["n_kept"] <= 7)]
    assert g["score"] == pytest.approx(np.median(100 * np.abs(D["v_gate"] - D["truth"]) / D["truth"])) and (D["v_gate"] == D["v_plane"]).all()   # the gate fell back to plane closing there


def test_markdown_is_a_pure_rendering_of_the_written_files(tmp_path):
    """to_markdown(load_results(out)) must equal the written sim_tables.md: nothing in the tables is typed in or recomputed (synthetic run here; the committed files in the test below)."""
    items, sub, split, rep = world()
    sub_path = tmp_path / "subsets.tsv"
    sub.to_csv(sub_path, sep="\t", index=False)
    real = pd.DataFrame({"reported_gap_deg": [6.0, 147.0], "actual_gap_deg": [5.0, 147.0], "err_stock_pct": [9.0, -1.0], "err_carve_pct": [9.0, -1.0], "err_plane_pct": [5.0, -11.0], "err_bl075_pct": [6.0, -3.0], "err_bl05_pct": [7.0, -6.0]})
    res = T.run_tables(items, sub, split, rep, real, B=200, seed=5)
    T.write_outputs(res, tmp_path / "out")
    again = T.load_results(tmp_path / "out", sub_path)
    assert T.to_markdown(again) == (tmp_path / "out" / "sim_tables.md").read_text()


def test_committed_tables_are_a_pure_rendering_of_the_committed_files():
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    out = root / "results/covgap/sim"
    if not (out / "sim_tables.md").exists():
        pytest.skip("results/covgap/sim not written")
    assert T.to_markdown(T.load_results(out, root / "results/covgap/sim/inputs/subsets.tsv")) == (out / "sim_tables.md").read_text()


def test_sigma_table_is_the_median_of_the_stock_noise_estimate_per_gap_and_sensor():
    d, *_ = frame()
    boot = S.Boot(sorted(d["category"].unique()), B=100, seed=6)
    sg = T.sigma_scores(d, boot)
    assert set(sg["rung"]) == {"B", "NP"} and set(sg[sg["rung"] == "NP"]["gap"]) == {0, 150}
    r = sg[(sg["rung"] == "B") & (sg["gap"] == 60) & (sg["sensor"] == "ip")].iloc[0]
    assert r["n"] == N_SCENES * 4 and r["score"] == pytest.approx(2.3) and r["p25"] == pytest.approx(2.3)                      # the synthetic world has sigma 2.3 everywhere
    d2 = d.copy()
    d2.loc[(d2["rung"] == "B") & (d2["gap"] == 60) & (d2["sensor"] == "v3b"), "sigma_mm"] = np.arange(N_SCENES * 4) / 10.0
    r2 = T.sigma_scores(d2, boot)
    r2 = r2[(r2["rung"] == "B") & (r2["gap"] == 60) & (r2["sensor"] == "v3b")].iloc[0]
    assert r2["score"] == pytest.approx(np.median(np.arange(N_SCENES * 4) / 10.0)) and r2["score_lo"] <= r2["score"] <= r2["score_hi"]
