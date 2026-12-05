"""tools.confirm_anatomy (docs/CONFIRM_ANATOMY.md): EXPLORATORY, POST HOC, NOT PRE-REGISTERED analysis of the sealed CONFIRM rows.
The engine is checked against the frozen scorer's own loop on random data and against the published intervals of results/confirm/main/summary.json."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import confirm_anatomy as CA  # noqa: E402

REPO = Path(__file__).resolve().parents[2]


def _naive_boot(vals, labels, stat, B):
    """The scorer's boot1 loop (eval.frozen_score), verbatim logic."""
    vals = np.asarray(vals, float)
    labels = np.asarray(labels, object)
    g = [np.flatnonzero(labels == s) for s in sorted(set(labels.tolist()))]
    rng = np.random.default_rng(0)
    d = np.array([stat(np.concatenate([vals[g[i]] for i in rng.integers(0, len(g), len(g))])) for _ in range(B)])
    return float(stat(vals)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5))


def _random_clustered(seed=3, n_scenes=37):
    rng = np.random.default_rng(seed)
    sizes = rng.integers(1, 8, n_scenes)
    labels = np.concatenate([[f"s{k:03d}"] * m for k, m in enumerate(sizes)])
    x = rng.lognormal(3.0, 0.8, len(labels))
    y = x * rng.lognormal(0.0, 0.3, len(labels))
    return x, y, labels


def test_bootstrap_equals_the_scorers_loop_median_mean_and_paired():
    x, y, labels = _random_clustered()
    B = 200
    assert CA.boot_ci(x, labels, "median", B=B) == pytest.approx(_naive_boot(x, labels, np.median, B), rel=0, abs=1e-12)
    assert CA.boot_ci(x, labels, "mean", B=B) == pytest.approx(_naive_boot(x, labels, np.mean, B), rel=1e-12)
    lab = np.asarray(labels, object)
    g = [np.flatnonzero(lab == s) for s in sorted(set(labels.tolist()))]
    rng = np.random.default_rng(0)
    d = np.empty(B)
    for k in range(B):
        idx = np.concatenate([g[i] for i in rng.integers(0, len(g), len(g))])
        d[k] = np.median(y[idx]) - np.median(x[idx])
    exp = (float(np.median(y) - np.median(x)), float(np.percentile(d, 2.5)), float(np.percentile(d, 97.5)))
    assert CA.boot_diff_ci(y, x, labels, "median", B=B) == pytest.approx(exp, abs=1e-12)


def test_weighted_median_with_equal_weights_is_the_median():
    rng = np.random.default_rng(1)
    for n in (7, 8, 31, 40):
        x = np.sort(rng.normal(size=n))
        assert CA._wmedian(x, np.ones((1, n)))[0] == pytest.approx(np.median(x), abs=1e-12)
    x, _, labels = _random_clustered()
    assert CA.boot_ci(x, labels, "median", w=np.ones(len(x)), B=200)[0] == pytest.approx(np.median(x))


def _rows(root: str) -> CA.RowSet:
    return CA.load_rowset(REPO, root, "sealed")


def test_published_intervals_of_the_sealed_run_are_reproduced():
    S = json.load(open(REPO / "results/confirm/main/summary.json"))
    rs = _rows("results/confirm/main")
    for arm in ("BASE", "FROZEN1"):
        I = rs.I[arm]
        assert CA.boot_ci(I["ape"], I["scene"]) == pytest.approx(S["absolute"][arm]["median_ape"], abs=1e-9)
    c1 = S["contrasts"]["C1"]["median_ape"]
    got = CA.boot_diff_ci(rs.I["FROZEN1"]["ape"], rs.I["BASE"]["ape"], rs.I["BASE"]["scene"])
    assert got == pytest.approx((c1["point"], c1["lo"], c1["hi"]), abs=1e-9)
    for arm in ("SEG", "FROZEN1"):
        Sc = rs.S[arm]
        pop = Sc["kcal_pop"] > 0.5
        assert int(pop.sum()) == 98
        assert CA.boot_ci(Sc["tot_k_ape"][pop], Sc["scene"][pop]) == pytest.approx(S["absolute"][arm]["per_plate_kcal_ape"], abs=1e-9)
    cv = rs.I["BASE"]["convex"] < 0.5
    assert CA.boot_ci(rs.I["BASE"]["ape"][cv], rs.I["BASE"]["scene"][cv]) == pytest.approx(S["sensitivity"]["S5_concave"]["BASE_median_ape"], abs=1e-9)


def test_kcal_decomposition_closes_on_the_sealed_rows():
    rs = _rows("results/confirm/main")
    for arm in ("SEG", "FROZEN1"):
        t = CA.kcal_terms(rs, arm)
        assert len(t["e"]) == 98
        assert np.max(np.abs(t["e_check"] - t["e"])) < 1e-6                    # V + R + X + M + E = the scorer's signed per-plate error
        assert np.max(np.abs(np.abs(t["e"]) - t["ape_scorer"])) < 1e-6
    assert float(np.median(np.abs(CA.kcal_terms(rs, "FROZEN1")["e"]))) == pytest.approx(23.35, abs=0.01)


def test_decomposition_on_a_synthetic_plate():
    """One plate, two found items and one missed: the terms add up by hand."""
    items = [dict(arm="A", scene="s1", gid=str(g), true_name="x", V_g=str(vg), convexity="0.9", convex="True", family="f", family_fresh="True", mesh_in_old_pool="False", recipe="v1", variant="v",
                  found=str(f), row_item="1", V_hat=str(vh), ape="0", signed="0", pred_name="x", exact=str(ex), price="1", true_kcal=str(tk), pred_kcal=str(pk), k_ape="0", mass_suspect="0",
                  volume_source="m", identity_exact="True")
             for g, vg, f, vh, ex, tk, pk in ((1, 10.0, 1, 12.0, 1, 20.0, 18.0), (2, 20.0, 1, 18.0, 0, 40.0, 50.0), (3, 5.0, 0, 0.0, 0, 10.0, 0.0))]
    T, P = 70.0, 18.0 + 50.0 + 4.0                                           # 4 kcal of an extra item
    sc = [dict(arm="A", scene="s1", n_scored="3", extras="1", extra_vol_share="", tot_k_ape=str(abs(100 * (P / T - 1))), tot_k_sgn=str(100 * (P / T - 1)), kcal_pop="1", carve_used="True", refine_mode="refine",
               missed_share="0.33")]
    t = CA.kcal_terms(CA.RowSet("sealed", items, sc), "A")
    assert t["M"][0] == pytest.approx(-100 * 10 / 70)
    assert t["E"][0] == pytest.approx(100 * 4 / 70)
    assert t["V"][0] + t["R_exact"][0] + t["R_other"][0] + t["X"][0] + t["M"][0] + t["E"][0] == pytest.approx(100 * (P / T - 1))
    v1, r1 = 1.2, (18 / 12) / (20 / 10)
    assert t["R_exact"][0] == pytest.approx(100 * 20 * (r1 - 1) / 70) and t["X"][0] == pytest.approx(100 * (20 * (v1 - 1) * (r1 - 1) + 40 * (0.9 - 1) * ((50 / 18) / (40 / 20) - 1)) / 70)


def test_standardisation_weights_reproduce_the_target_mix():
    cells = np.array(["a"] * 6 + ["b"] * 2, dtype=object)
    ps, pt = {"a": 6 / 8, "b": 2 / 8}, {"a": 0.5, "b": 0.5}
    w = np.array([pt[c] / ps[c] for c in cells])
    assert w[cells == "a"].sum() == pytest.approx(0.5 * w.sum())
    x = np.array([1.0] * 6 + [100.0] * 2)
    assert CA._wmedian(np.sort(x), np.sort(w)[None, :] * 0 + w[np.argsort(x)][None, :])[0] > 1.0     # half of the mass sits on the large cell: the median moves up


def test_tables_carry_the_label_and_the_sealed_results_are_not_writable(tmp_path):
    tabs = CA.Tables(tmp_path)
    tabs.add("t", "caption", [{"a": 1, "x": 2.0, "x_lo": 1.0, "x_hi": 3.0}])
    tabs.close()
    rows = list(csv.DictReader(open(tmp_path / "t.csv")))
    assert list(rows[0])[0] == "label" and rows[0]["label"] == CA.LABEL == "exploratory, post hoc, not pre-registered"
    assert "[1.0, 3.0]" in (tmp_path / "tables.md").read_text() and CA.LABEL in (tmp_path / "tables.md").read_text()
    with pytest.raises(SystemExit):
        CA.run(REPO, REPO / "results/confirm/anatomy_must_not_exist", boot=10)
    assert not (REPO / "results/confirm/anatomy_must_not_exist").exists()
