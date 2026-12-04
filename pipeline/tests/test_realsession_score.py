"""pipeline/eval/realsession_score.py: adapter, matching, plate-clustered statistics, the pre-registered tables, the SAMPLE dry run."""
from __future__ import annotations

import csv
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import realsession_score as S  # noqa: E402
from eval import realsession_sheet as R  # noqa: E402

REPO = Path(__file__).resolve().parents[2]


# ------------------------------------------------------------------------------------------------------------ adapter

def test_adapter_reads_realcheck_json_dir(tmp_path):
    d = tmp_path / "out" / "base"
    d.mkdir(parents=True)
    run = {"scan": "S1", "n": "all", "n_frames": 100, "phase": 0, "tag": "base",
           "items": [{"name": "kiwi", "volume_ml": 80.0, "volume_pipeline_ml": 100.0, "mass_g": 80.0, "kcal": 40.0, "volume_envelope_ml": 120.0}]}
    (d / "S1__nall_p0.json").write_text(json.dumps(run))
    (d / "S1__n48_p0.json").write_text(json.dumps(dict(run, n=48)))        # another frame subset: ignored
    (d / "S2__nall_p0.json").write_text(json.dumps({"scan": "S2", "n": "all", "phase": 0, "error": "boom"}))
    res = S.read_runner_results(tmp_path / "out")
    it = res["S1"]["items"][0]
    assert it["volume_ml"] == 100.0 and it["volume_on_ml"] == 80.0                  # OFF = volume_pipeline_ml, ON = volume_ml
    assert it["mass_g"] == pytest.approx(100.0) and it["mass_on_g"] == 80.0         # mass OFF = mass ON x volume ratio
    assert it["kcal_on"] == 40.0 and it["kcal"] == pytest.approx(50.0)              # kcal is linear in mass
    assert res["S1"]["n_frames"] == 100 and res["S1"]["names_given"] is True
    assert res["S2"]["items"] == [] and res["S2"]["error"] == "boom"


def test_adapter_reads_flat_csv():
    p = REPO / "results" / "realcheck" / "tables_runs.csv"
    if not p.exists():
        pytest.skip("results/realcheck/tables_runs.csv not present")
    res = S.read_runner_results(p)
    assert sorted(res) == ["20261017_212836_scan", "20261017_213105_scan"]
    kiwi = [i for i in res["20261017_212836_scan"]["items"] if i["name"] == "kiwi"][0]
    assert kiwi["volume_ml"] == pytest.approx(98.80084709927085) and kiwi["volume_on_ml"] == pytest.approx(66.92007274261117)
    assert kiwi["kcal"] == pytest.approx(0.61 * kiwi["mass_g"], rel=1e-9)            # 61 kcal / 100 g, the pipeline's own nutrition value


# ------------------------------------------------------------------------------------------------------------ matching

def test_match_by_name_alias_and_plural():
    truth = [{"item_id": "P01a", "food_name": "Kiwi", "name_aliases": ["kiwi fruit", "kiwifruit"], "vol_truth_ml": 90.0},
             {"item_id": "P01b", "food_name": "sweet potato", "name_aliases": [], "vol_truth_ml": 250.0}]
    pred = [{"name": "sweet potatoes", "volume_ml": 240.0}, {"name": "kiwifruit", "volume_ml": 95.0}]
    m = S.match_items(truth, pred, "name")
    assert m["P01a"]["volume_ml"] == 95.0 and m["P01b"]["volume_ml"] == 240.0
    assert S.match_items(truth, [{"name": "apple", "volume_ml": 90.0}], "name") == {"P01a": None, "P01b": None}


def test_match_by_assignment_minimises_log_ratio_and_handles_missing():
    truth = [{"item_id": "a", "food_name": "x", "vol_truth_ml": 100.0}, {"item_id": "b", "food_name": "y", "vol_truth_ml": 300.0}]
    pred = [{"name": "?", "volume_ml": 280.0}, {"name": "?", "volume_ml": 110.0}]
    m = S.match_items(truth, pred, "assign")
    assert m["a"]["volume_ml"] == 110.0 and m["b"]["volume_ml"] == 280.0
    m1 = S.match_items(truth, [{"name": "?", "volume_ml": 290.0}], "assign")
    assert m1["b"]["volume_ml"] == 290.0 and m1["a"] is None
    with pytest.raises(ValueError):
        S.match_items(truth, pred, "nonsense")


# ------------------------------------------------------------------------------------------------------------ statistics

def test_cluster_bootstrap_basic_and_clustering_matters():
    vals = [1.0, 2.0, 3.0, 4.0, 5.0, 6.0]
    ci = S.cluster_bootstrap(vals, ["a", "a", "b", "b", "c", "c"], B=2000, seed=1)
    assert ci["est"] == pytest.approx(3.5) and ci["lo"] < 3.5 < ci["hi"] and ci["n_clusters"] == 3 and not ci["reliable"]
    assert S.cluster_bootstrap(vals, ["a", "a", "b", "b", "c", "c"], B=2000, seed=1) == ci        # deterministic
    one = S.cluster_bootstrap(vals, ["a"] * 6)
    assert one["lo"] is None and one["est"] == pytest.approx(3.5)
    assert S.cluster_bootstrap([], [])["est"] is None
    # strongly clustered data: the clustered interval is wider than the one that treats items as independent
    rng = np.random.default_rng(3)
    plate_effect = rng.normal(0, 5, 12)
    x = np.repeat(plate_effect, 2) + rng.normal(0, 0.5, 24)
    clustered = S.cluster_bootstrap(list(x), [f"p{i // 2}" for i in range(24)], B=3000, seed=2)
    naive = S.cluster_bootstrap(list(x), [f"i{i}" for i in range(24)], B=3000, seed=2)
    assert (clustered["hi"] - clustered["lo"]) > 1.2 * (naive["hi"] - naive["lo"])
    med = S.cluster_bootstrap(vals, ["a", "a", "b", "b", "c", "c"], np.median, B=500, seed=1)
    assert med["est"] == pytest.approx(3.5)


def test_cluster_t_equals_t_interval_of_plate_means_for_balanced_clusters():
    from scipy import stats
    rng = np.random.default_rng(5)
    x = rng.normal(1.0, 4.0, 24)
    cl = [f"p{i // 2}" for i in range(24)]
    ci = S.cluster_t(list(x), cl)
    means = x.reshape(12, 2).mean(1)
    half = stats.t.ppf(0.975, 11) * means.std(ddof=1) / math.sqrt(12)
    assert ci["est"] == pytest.approx(means.mean()) and ci["lo"] == pytest.approx(means.mean() - half) and ci["hi"] == pytest.approx(means.mean() + half)
    assert S.cluster_t([1.0, 2.0], ["a", "a"])["lo"] is None


def test_verdict_rule():
    v = S.verdict_within
    assert v({"lo": -1.0, "hi": 2.0}).startswith("CONFIRMED")
    assert v({"lo": -3.0, "hi": 2.0}).startswith("NOT DECIDED")          # touching the bound is not inside
    assert v({"lo": 0.0, "hi": 3.5}).startswith("NOT DECIDED")
    assert v({"lo": 3.2, "hi": 6.0}).startswith("REFUTED") and v({"lo": -7.0, "hi": -3.0}).startswith("REFUTED")
    assert v({"lo": None, "hi": None}).startswith("NOT ESTIMABLE")


def test_power_simulation_sanity():
    sure = S.simulate_power(12, 2, 0.5, 0.0, 0.0, sims=100, B=100, seed=1)
    assert sure["p_confirm"] == 1.0 and sure["p_refute"] == 0.0
    biased = S.simulate_power(12, 2, 0.5, 5.0, 0.0, sims=100, B=100, seed=1)
    assert biased["p_refute"] == 1.0 and biased["p_confirm"] == 0.0
    cov = S.simulate_power(12, 2, 4.8, 0.0, 0.3, sims=400, B=100, seed=2)
    assert 0.90 <= cov["coverage_of_true_bias"] <= 0.99
    assert S.simulate_power(12, 2, 4.8, 0.0, 0.3, sims=50, B=50, seed=3) == S.simulate_power(12, 2, 4.8, 0.0, 0.3, sims=50, B=50, seed=3)
    p = REPO / "results" / "realsession" / "power_sim.json"
    if p.exists():
        cells = json.loads(p.read_text())["cells"]
        best = [c for c in cells if c["n_plates"] == S.MIN_PLATES and c["bias_pct"] == 0.0 and c["rho"] == 0.3 and c["scenario"].startswith("best case")]
        assert best and best[0]["p_confirm"] >= 0.9, "MIN_PLATES is the smallest design confirming an unbiased best case >= 90 % of the time"
        smaller = [c for c in cells if c["n_plates"] == 9 and c["bias_pct"] == 0.0 and c["rho"] == 0.3 and c["scenario"].startswith("best case")]
        assert smaller and smaller[0]["p_confirm"] < 0.9


def test_power_grid_option(tmp_path, monkeypatch):
    designs = ((12, 2), (24, 2), (12, 3))
    g = S.power_grid(sims=60, B=50, designs=designs, biases=(0.0, 3.0))
    assert len(g["cells"]) == len(designs) * 3 * 2 * 2                           # designs x SDs x biases x bands
    assert {c["margin_pct"] for c in g["cells"]} == {3.0, 5.0}
    assert all(c["rho"] == 0.3 and c["sims"] == 60 for c in g["cells"])

    def cell(plates, ipp, margin, sd_idx, bias):
        sd = g["scenarios"][sd_idx]["sd"]
        return next(c for c in g["cells"] if (c["n_plates"], c["items_per_plate"], c["margin_pct"], c["bias_pct"]) == (plates, ipp, margin, bias)
                    and c["sd_pct"] == sd)

    for plates, ipp in designs:
        for sd_idx in range(3):
            for bias in (0.0, 3.0):
                c3, c5 = cell(plates, ipp, 3.0, sd_idx, bias), cell(plates, ipp, 5.0, sd_idx, bias)
                assert c3["seed"] == c5["seed"] and c3["expected_halfwidth_pct"] == c5["expected_halfwidth_pct"]
                assert c5["p_confirm"] >= c3["p_confirm"] and c5["p_refute"] <= c3["p_refute"]    # same sessions, wider band
                assert 0.0 <= c3["p_confirm"] + c3["p_refute"] <= 1.0
    # more plates or more items per plate narrow the interval (expected half-width, analytic)
    assert cell(24, 2, 3.0, 1, 0.0)["expected_halfwidth_pct"] < cell(12, 2, 3.0, 1, 0.0)["expected_halfwidth_pct"]
    assert cell(12, 3, 3.0, 1, 0.0)["expected_halfwidth_pct"] < cell(12, 2, 3.0, 1, 0.0)["expected_halfwidth_pct"]
    # a (12, 2) cell is the cell of the section 7 table for the same seed (the grid changes the design list, not the model)
    ref = S.simulate_power(12, 2, g["scenarios"][1]["sd"], 0.0, 0.3, sims=60, B=50, seed=cell(12, 2, 3.0, 1, 0.0)["seed"])
    assert ref == {k: v for k, v in cell(12, 2, 3.0, 1, 0.0).items() if k in ref}
    assert S.power_grid(sims=20, B=20, designs=((12, 2),), biases=(0.0,)) == S.power_grid(sims=20, B=20, designs=((12, 2),), biases=(0.0,))
    md = S.power_grid_markdown(g)
    assert "Claim band +-3 %" in md and "Claim band +-5 %" in md and "| 12 x 3 |" in md

    # CLI: --grid writes the json and the .md next to it; without --grid the section 7 table is produced as before
    called = []
    monkeypatch.setattr(S, "power_table", lambda sizing=None: called.append(sizing) or {"cells": []})
    out = tmp_path / "pg.json"
    assert S.main(["power", "--grid", "--sims", "20", "--out", str(out)]) == 0
    r = json.loads(out.read_text())
    assert not called and r["sims"] == 20 and r["designs"] == [list(d) for d in S.GRID_DESIGNS] and len(r["cells"]) == 5 * 3 * 5 * 2
    assert out.with_suffix(".md").read_text().startswith("# Design options")
    out2 = tmp_path / "ps.json"
    assert S.main(["power", "--out", str(out2)]) == 0
    assert called and json.loads(out2.read_text()) == {"cells": []} and not out2.with_suffix(".md").exists()


def test_power_grid_reproduces_section7_cell():
    """With sims = 1000, B = 1000 the (12, 2) cell at +-3 % is the cell of results/realsession/power_sim.json (same seed, same random stream)."""
    p = REPO / "results" / "realsession" / "power_sim.json"
    if not p.exists():
        pytest.skip("power_sim.json not present")
    old = next(c for c in json.loads(p.read_text())["cells"] if c["n_plates"] == 12 and c["rho"] == 0.3 and c["bias_pct"] == 0.0
               and c["scenario"].startswith("best case"))
    g = S.power_grid(sims=1000, B=1000, designs=((12, 2),), margins=(3.0,), biases=(0.0,))
    new = next(c for c in g["cells"] if c["scenario"].startswith("best case"))
    assert (new["p_confirm"], new["p_refute"], new["coverage_of_true_bias"]) == (old["p_confirm"], old["p_refute"], old["coverage_of_true_bias"])

# ------------------------------------------------------------------------------------------------------------ end to end (synthetic)

def _write(path, columns, rows):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    return path


def synthetic_session(tmp_path, g_err=1.0, f_err=5.0, plates=12, lose=None):
    """12 plates x 2 items (distinct foods), guided repeats with errors g_err +- 1 %, one free scan with f_err; learned ON = -25 %.
    Returns (items csv, scans csv, results csv)."""
    items, scans, rows = [], [], []
    foods = [("kiwi", 90.0, 95.0), ("potato", 250.0, 270.0)]
    for p in range(1, plates + 1):
        pid = f"P{p:02d}"
        for k, (name, vol, mass) in enumerate(foods):
            vol_p = vol * (1 + 0.05 * (p % 3))
            g = round(vol_p * R.water_density_g_ml(20.0), 5)
            items.append(dict(plate_id=pid, item_id=f"{pid}{'ab'[k]}", kind="food", food_name=f"{name}{p % 4}", shape_class=["round", "pile", "thin", "undercut"][p % 4],
                              bagged="no", mass_before_g=mass * vol_p / vol, mass_after_g=mass * vol_p / vol, disp_1_g=g, disp_2_g=g, disp_3_g=g, holder_blank_g=0, water_temp_c=20.0,
                              kcal_per_100g=100))
        for slot, mode, rep in (("g1", "guided", 1), ("g2", "guided", 2), ("g3", "guided", 3), ("f", "free", 1)):
            folder = f"20261204_{p:02d}{rep}000_{pid.lower()}_{slot if mode == 'guided' else 'f1'}"
            scans.append(dict(scan_folder=folder, plate_id=pid, mode=mode, repeat=rep, stop_reason="free" if mode == "free" else "covered", scan_valid="yes"))
            for k, (name, vol, mass) in enumerate(foods):
                if lose and (pid, mode, rep, k) in lose:
                    continue
                vol_p = vol * (1 + 0.05 * (p % 3))
                e = f_err if mode == "free" else g_err + (rep - 2) * 1.0
                v = vol_p * (1 + e / 100)
                rows.append(dict(tag="base", scan=folder, n="all", phase=0, n_frames=300, name=f"{name}{p % 4}", raw=v, corr=v * 0.75,
                                 mass_raw=v * mass / vol, mass_corr=v * 0.75 * mass / vol, kcal_corr=v * 0.75 * mass / vol))
    ip = _write(tmp_path / "items.csv", R.ITEM_COLUMNS, items)
    sp = _write(tmp_path / "scans.csv", R.SCAN_COLUMNS, scans)
    rp = _write(tmp_path / "results.csv", ["tag", "scan", "n", "phase", "n_frames", "name", "raw", "corr", "mass_raw", "mass_corr", "kcal_corr"], rows)
    return ip, sp, rp


def score(ip, sp, rp, tmp_path, **kw):
    session = R.validate_session(ip, sp)
    assert session["errors"] == []
    results = S.read_runner_results(rp)
    rows = S.build_rows(session, results)
    return session, rows, S.tables(session, rows, B=500, seed=1)


def test_tables_on_a_synthetic_session(tmp_path):
    ip, sp, rp = synthetic_session(tmp_path)
    session, rows, T = score(ip, sp, rp, tmp_path)
    assert T["status"]["valid_volume_food_items"] == 24 and T["status"]["primary_claim_allowed"]
    p1 = T["P1"]
    assert p1["n_items"] == 24 and p1["n_plates"] == 12
    assert p1["ci"]["est"] == pytest.approx(1.0, abs=1e-3)                   # repeats average to g_err
    assert p1["ci"]["lo"] is not None and p1["verdict"].startswith(("CONFIRMED", "NOT DECIDED"))
    # per-scan absolute error: errors are 0, 1, 2 % around the 1 % bias -> |0|, |1|, |2| ... exact values 0 / 1 / 2 are errors of +0, +1, +2
    assert T["P2"]["n_scans"] == 72 and T["P2"]["scan_level_abs_mean"]["est"] == pytest.approx(1.0, abs=1e-3)
    s1 = T["S1"]
    assert s1["n_items"] == 24 and s1["abs_error_free_minus_guided"]["est"] == pytest.approx(5.0 - 1.0, abs=1e-3)
    assert s1["signed_free_minus_guided"]["est"] == pytest.approx(4.0, abs=1e-3)
    s4 = T["S4"]
    assert s4["n_items"] == 24 and s4["cv_median"]["est"] > 0
    s2 = T["S2"]
    assert s2["mass"]["signed"]["est"] == pytest.approx(1.0, abs=1e-3) and s2["kcal"]["n_items"] == 24
    assert T["S5"]["n_items"] == 24 and T["S5"]["abs_error_on_minus_off"]["est"] == pytest.approx(24.0 - 1.0 + 0.0, abs=1.5)
    assert T["S3"]["n_items"] == 0 and "oracle" in T["S3"]["status"]
    assert set(T["strata_shape"]) == {"round", "pile", "thin", "undercut"}
    md = S.write_markdown(T, session, "synthetic")
    assert "primary claim allowed" in md and "S1. Guided vs free" in md and "S0. Per scan and item" in md


def test_missing_items_and_failures_are_counted_not_excluded(tmp_path):
    lose = {("P01", "guided", 1, 0), ("P01", "guided", 2, 0), ("P01", "guided", 3, 0)}          # item P01a never found
    ip, sp, rp = synthetic_session(tmp_path, g_err=0.0, lose=lose)
    session, rows, T = score(ip, sp, rp, tmp_path)
    assert T["status"]["items_not_found"] == 3
    assert T["P1"]["n_items"] == 23                                         # the lost item has no error to average
    sens = T["P1_missing_as_minus100"]
    assert sens["n"] == 24 and sens["est"] == pytest.approx(-100.0 / 24, abs=1e-3)
    # a scan without any result: every item of the plate is 'no result' (a failure, not an exclusion)
    res = S.read_runner_results(rp)
    res.pop(session["scans"][0]["scan_folder"])
    rows2 = S.build_rows(session, res)
    assert sum(1 for r in rows2 if r["status"] == "no result") == 2


def test_below_minimum_is_flagged(tmp_path):
    ip, sp, rp = synthetic_session(tmp_path, plates=6)
    _, _, T = score(ip, sp, rp, tmp_path)
    assert not T["status"]["primary_claim_allowed"]
    assert "BELOW THE MINIMUM" in S.write_markdown(T, R.validate_session(ip, sp), "x")


def test_invalid_scans_and_items_are_excluded_by_sheet_rules_only(tmp_path):
    ip, sp, rp = synthetic_session(tmp_path, g_err=0.0)
    scans = list(csv.DictReader(sp.open()))
    scans[0].update(scan_valid="no", invalid_reason="plate bumped")
    _write(sp, R.SCAN_COLUMNS, scans)
    items = list(csv.DictReader(ip.open()))
    items[0].update(disp_2_g="")                                            # a missing displacement reading: the item is not scored for volume
    _write(ip, R.ITEM_COLUMNS, items)
    session = R.validate_session(ip, sp)
    rows = S.build_rows(session, S.read_runner_results(rp))
    T = S.tables(session, rows, B=200, seed=1)
    assert T["status"]["valid_volume_food_items"] == 23
    assert T["P1"]["n_items"] == 23
    first = session["scans"][0]["scan_folder"]
    assert all(r["err_vol_pct"] is not None for r in rows if r["scan_folder"] == first and r["item_id"] != "P01a")
    assert T["P2"]["n_scans"] == 72 - 2 - 2                                 # first scan (2 items) and the unscorable item's two other guided rows


def test_controls_and_calibration(tmp_path):
    ip, sp, rp = synthetic_session(tmp_path, plates=12)
    items = list(csv.DictReader(ip.open()))
    items.append(dict(plate_id="C01", item_id="C01a", kind="calibration", food_name="ball", shape_class="round", bagged="no", mass_before_g=150, mass_after_g=150,
                      disp_1_g=round(180 * R.water_density_g_ml(20.0), 4), disp_2_g=round(180 * R.water_density_g_ml(20.0), 4),
                      disp_3_g=round(180 * R.water_density_g_ml(20.0), 4), holder_blank_g=0, water_temp_c=20.0, known_volume_ml=181.0))
    _write(ip, R.ITEM_COLUMNS, items)
    scans = list(csv.DictReader(sp.open()))
    scans += [dict(scan_folder="20261204_990000_c01_g1", plate_id="C01", mode="guided", repeat=1, stop_reason="covered", scan_valid="yes"),
              dict(scan_folder="20261204_991000_e01_g1", plate_id="E01", mode="guided", repeat=1, stop_reason="covered", scan_valid="yes"),
              dict(scan_folder="20261204_992000_e02_g1", plate_id="E02", mode="guided", repeat=1, stop_reason="covered", scan_valid="yes")]
    _write(sp, R.SCAN_COLUMNS, scans)
    res = list(csv.DictReader(rp.open()))
    res += [dict(tag="base", scan="20261204_990000_c01_g1", n="all", phase=0, n_frames=300, name="ball", raw=183.6, corr=150, mass_raw=150, mass_corr=150, kcal_corr=0),
            dict(tag="base", scan="20261204_991000_e01_g1", n="all", phase=0, n_frames=300, name="blob", raw=12.0, corr=10, mass_raw=12, mass_corr=10, kcal_corr=5)]
    _write(rp, ["tag", "scan", "n", "phase", "n_frames", "name", "raw", "corr", "mass_raw", "mass_corr", "kcal_corr"], res)
    session = R.validate_session(ip, sp)
    rows = S.build_rows(session, S.read_runner_results(rp))
    T = S.tables(session, rows, B=200, seed=1)
    assert T["controls"]["scans"] == 2 and T["controls"]["scans_without_result"] == 1
    assert T["controls"]["scans_with_false_items"] == 1 and T["controls"]["false_items"] == 1
    assert T["controls"]["false_volume_ml"][0] == 12.0
    assert T["calibration"]["n_scans"] == 1 and T["calibration"]["signed_err_pct"] == [pytest.approx(2.0, abs=0.01)]
    assert T["P1"]["procedure_gate"] == "PASS"                              # displacement 180 mL vs geometry 181 mL: -0.55 %
    assert T["P1"]["n_items"] == 24, "calibration object and controls are not part of the primary food items"


# ------------------------------------------------------------------------------------------------------------ SAMPLE dry run

def test_sample_session_matches_realcheck_T2(tmp_path):
    d = REPO / "data" / "real_session" / "sample"
    runs, t2 = REPO / "results" / "realcheck" / "tables_runs.csv", REPO / "results" / "realcheck" / "tables.json"
    if not (d / "items_sample.csv").exists() or not runs.exists():
        pytest.skip("sample or realcheck results not present")
    session = R.validate_session(d / "items_sample.csv", d / "scans_sample.csv")
    assert session["errors"] == []
    rows = S.build_rows(session, S.read_runner_results(runs))
    c = S.compare_with_realcheck_t2(rows, t2)
    assert c["match"] and c["n_compared"] == 4
    T = S.tables(session, rows, B=200, seed=1)
    errs = sorted(round(r["err_vol_pct"], 1) for r in T["S0"])
    assert errs == [-1.3, -0.5, 2.4, 9.2]                                      # T2 of docs/REAL_CHECK.md, raw volume error %
    assert T["P2"]["scan_level_abs_median"]["est"] == pytest.approx(1.8, abs=0.05)      # "median 1.8 %" of docs/REAL_CHECK.md section 2.1
    assert T["P2"]["scan_level_abs_mean"]["est"] == pytest.approx(3.3, abs=0.05)
    assert not T["status"]["primary_claim_allowed"] and T["P1"]["ci"]["lo"] is None      # one plate: no interval
    on = sorted(round(r["err_vol_on_pct"], 1) for r in T["S0"])
    assert on == [-30.6, -26.1, -22.4, -20.8]


def test_procedure_gate_blocks_a_confirmation(tmp_path):
    ip, sp, rp = synthetic_session(tmp_path, g_err=0.0)
    items = list(csv.DictReader(ip.open()))
    g = round(180 * R.water_density_g_ml(20.0), 4)
    items.append(dict(plate_id="C01", item_id="C01a", kind="calibration", food_name="ball", shape_class="round", bagged="no", mass_before_g=150, mass_after_g=150,
                      disp_1_g=g, disp_2_g=g, disp_3_g=g, holder_blank_g=0, water_temp_c=20.0, known_volume_ml=200.0))     # geometry says 200 mL: 10 % off
    _write(ip, R.ITEM_COLUMNS, items)
    session = R.validate_session(ip, sp)
    rows = S.build_rows(session, S.read_runner_results(rp))
    T = S.tables(session, rows, B=100, seed=1)
    assert T["P1"]["procedure_gate"] == "FAIL"
    assert T["P1"]["verdict"].startswith("NOT CONFIRMABLE")
    sub = tmp_path / "ok"
    sub.mkdir()
    ip2, sp2, rp2 = synthetic_session(sub, g_err=0.0)
    _, _, T2 = score(ip2, sp2, rp2, sub)
    assert T2["P1"]["procedure_gate"] == "NOT RUN" and T2["P1"]["verdict"].startswith("CONFIRMED")


# ------------------------------------------------------------------------------------------------------------ FROZEN-1 layout, per-mode arms, hybrid matching

def write_frozen_layout(root: Path, results_csv: Path, rename=None, failed=None):
    """The results of `synthetic_session` in the layout of eval.frozen_run (`runs/<arm>/<set>/<scan>.json`): guided scans under FROZEN1, free scans under SEG."""
    rename = rename or {}
    by: dict[str, list[dict]] = {}
    for r in csv.DictReader(results_csv.open()):
        by.setdefault(r["scan"], []).append(r)
    for scan, rs in by.items():
        arm = "SEG" if scan.endswith("_f1") else "FROZEN1"
        f = root / "runs" / arm / "real" / f"{scan}.json"
        f.parent.mkdir(parents=True, exist_ok=True)
        if failed and scan in failed:
            f.write_text(json.dumps({"scan": scan, "status": "naming_failed", "items": [], "warnings": ["no A5 names"]}))
            continue
        items = [{"id": k, "name": rename.get((scan, r["name"]), r["name"]), "volume_ml": float(r["raw"]), "volume_pipeline_ml": float(r["raw"]),
                  "mass_g": float(r["mass_raw"]), "kcal": float(r["mass_raw"])} for k, r in enumerate(rs)]
        f.write_text(json.dumps({"scan": scan, "status": "ok", "items": items, "arm": arm}))
        (root / "runs" / arm / "real" / f"{scan}.lift.npz").write_bytes(b"")          # lift files sit next to the results: must be ignored


def test_hybrid_matching_names_first_then_volume_for_the_leftovers():
    truth = [{"item_id": "a", "food_name": "kiwi", "name_aliases": [], "vol_truth_ml": 100.0},
             {"item_id": "b", "food_name": "potato", "name_aliases": [], "vol_truth_ml": 300.0},
             {"item_id": "c", "food_name": "egg", "name_aliases": [], "vol_truth_ml": 55.0}]
    pred = [{"name": "kiwi", "volume_ml": 98.0}, {"name": "banana", "volume_ml": 290.0}, {"name": "ham", "volume_ml": 60.0}]
    m = S.match_items(truth, pred, "hybrid")
    assert m["a"]["name"] == "kiwi" and m["b"]["name"] == "banana" and m["c"]["name"] == "ham"      # kiwi by name, the rest by volume
    assert S.match_items(truth, pred, "name")["b"] is None
    only_name = S.match_items(truth, [{"name": "kiwi", "volume_ml": 98.0}], "hybrid")
    assert only_name["a"]["name"] == "kiwi" and only_name["b"] is None and only_name["c"] is None


def test_frozen_layout_arms_per_mode_and_end_to_end_names(tmp_path):
    ip, sp, rp = synthetic_session(tmp_path, g_err=1.0, f_err=5.0)
    root = tmp_path / "frozen_root"
    first_guided = [r["scan"] for r in csv.DictReader(rp.open()) if r["scan"].endswith("_g1")][0]
    wrong = {(first_guided, "kiwi1"): "apple", (first_guided, "potato1"): "pear"}               # two naming errors in one scan (plate P01 is p % 4 == 1)
    write_frozen_layout(root, rp, rename=wrong)
    session = R.validate_session(ip, sp)
    res = S.read_session_results(root, session, arm_guided="FROZEN1", arm_free="SEG")
    assert len(res) == 48 and all(v["names_given"] is False for v in res.values())
    assert res[first_guided]["items"][0]["name"] == "apple" and res[first_guided]["items"][0]["kcal_on"] is None
    rows = S.build_rows(session, res, "hybrid")
    T = S.tables(session, rows, B=200, seed=1, results_meta={"names_given": False})
    p1 = T["P1"]
    assert p1["n_items"] == 24 and p1["ci"]["est"] == pytest.approx(1.0, abs=1e-3)           # the misnamed pair is still matched, by volume
    assert T["S1"]["abs_error_free_minus_guided"]["est"] == pytest.approx(4.0, abs=1e-3)
    s3 = T["S3"]
    assert s3["status"] == "ok" and s3["n_items"] == 72 and s3["accuracy"] == pytest.approx(70 / 72)
    assert T["S5"]["n_items"] == 0                                                          # FROZEN-1 reports no learned-ON value
    # a failed scan and a missing scan are failures, not exclusions
    write_frozen_layout(root, rp, failed={first_guided})
    res2 = S.read_session_results(root, session, arm_guided="FROZEN1", arm_free="SEG")
    assert res2[first_guided]["items"] == [] and "naming_failed" in res2[first_guided]["error"]
    rows2 = S.build_rows(session, res2, "hybrid")
    assert sum(1 for r in rows2 if r["status"].startswith("runner error")) == 2


def test_cli_end_to_end_with_frozen_layout(tmp_path, capsys):
    ip, sp, rp = synthetic_session(tmp_path)
    root = tmp_path / "frozen_root"
    write_frozen_layout(root, rp)
    out = tmp_path / "out"
    rc = S.main(["score", "--items", str(ip), "--scans", str(sp), "--results", str(root), "--arm-guided", "FROZEN1", "--arm-free", "SEG",
                 "--out", str(out), "--boot", "200"])
    assert rc == 0
    T = json.loads((out / "tables.json").read_text())
    assert T["P1"]["n_items"] == 24 and (out / "tables.md").exists()
    assert "S3. Naming accuracy" in (out / "tables.md").read_text()
    # sheet errors stop the scoring before any table is made
    bad = list(csv.DictReader(ip.open()))
    bad[0]["mass_before_g"] = "95 g"
    _write(ip, R.ITEM_COLUMNS, bad)
    assert S.main(["score", "--items", str(ip), "--scans", str(sp), "--results", str(root), "--arm-guided", "FROZEN1", "--out", str(tmp_path / "o2")]) == 2
