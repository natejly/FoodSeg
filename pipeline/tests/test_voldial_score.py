"""The statistics and the scorer of the volume-dial study (docs/VOL_DIAL.md 0.4 to 0.7) on SYNTHETIC rows only: the cluster bootstrap against a naive resampling, band edges, the selection rule, nested leave-one-category-out,
the guards, the round-1 tables, the mechanical plan of stage 2b, the TEST gate."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import voldial_knobs as K  # noqa: E402
from eval import voldial_score as SC  # noqa: E402
from eval import voldial_stats as S  # noqa: E402


# ------------------------------------------------------------------ the bootstrap
def test_boot_statistics_equal_a_naive_resampling_with_the_same_draws():
    rng = np.random.default_rng(1)
    cats = np.array(list("aabbbccddddeff"))
    x = rng.normal(5, 2, len(cats))
    y = rng.normal(0, 1, len(cats))
    b = S.Boot(sorted(set(cats)), B=60, seed=7)
    ci = b.index(cats)
    med, mean, sl, ols = b.median(x, ci), b.mean(x, ci), b.slope_origin(x, y, ci), b.slope_ols(x, y, ci)
    for r in range(b.B):
        idx = np.repeat(np.arange(len(cats)), b.M[r][ci])
        assert med[r] == pytest.approx(np.median(x[idx]), abs=1e-12)
        assert mean[r] == pytest.approx(x[idx].mean(), abs=1e-12)
        assert sl[r] == pytest.approx((x[idx] * y[idx]).sum() / (x[idx] ** 2).sum(), abs=1e-12)
        assert ols[r] == pytest.approx(np.polyfit(x[idx], y[idx], 1)[0], abs=1e-9)
    assert b.M.sum(axis=1).tolist() == [len(set(cats))] * b.B                       # every replicate draws as many clusters as there are
    b2 = S.Boot(sorted(set(cats)), B=60, seed=7)
    assert (b.M == b2.M).all()                                                        # seeded
    assert not (S.Boot(sorted(set(cats)), B=60, seed=8).M == b.M).all()


def test_paired_difference_uses_the_same_draws():
    rng = np.random.default_rng(2)
    cats = np.array(list("aabbccddee"))
    x = rng.normal(5, 2, len(cats))
    b = S.Boot(sorted(set(cats)), B=200)
    ci = b.index(cats)
    d, lo, hi = S.diff_median_ci(b, x + 1.5, x, ci)
    assert d == pytest.approx(1.5) and lo == pytest.approx(1.5) and hi == pytest.approx(1.5)         # a constant shift has no sampling noise in a PAIRED difference
    d0, lo0, hi0 = S.diff_median_ci(b, x, x, ci)
    assert (d0, lo0, hi0) == (0.0, 0.0, 0.0)


def test_interval_default_is_the_declared_one_and_covers_the_truth():
    assert S.SEED == 20261206 and S.B_DEFAULT == 10_000
    rng = np.random.default_rng(3)
    cats = np.repeat(np.arange(40), 5).astype(str)
    x = rng.normal(8.0, 1.0, len(cats)) + np.repeat(rng.normal(0, 0.5, 40), 5)
    b = S.Boot(sorted(set(cats)), B=1000)
    m, lo, hi = S.median_ci(b, x, b.index(cats))
    assert lo < m < hi and lo < 8.2 and hi > 7.8


def test_ape_signed_bands():
    assert S.ape(110.0, 100.0) == pytest.approx(10.0) and S.signed(90.0, 100.0) == pytest.approx(-10.0)
    v = np.array([0.5, 9.99, 10.0, 19.99, 20.0, 39.99, 40.0, 79.99, 80.0, 159.99, 160.0, 500.0])
    lab = S.band_label(v)
    assert list(lab) == ["[0,10)", "[0,10)", "[10,20)", "[10,20)", "[20,40)", "[20,40)", "[40,80)", "[40,80)", "[80,160)", "[80,160)", "[160,inf)", "[160,inf)"]


def test_r2_origin():
    x = np.array([1.0, 2.0, 3.0])
    assert S.r2_origin(x, 2.0 * x) == pytest.approx(1.0)
    assert S.r2_origin(np.zeros(3), x) == 0.0


# ------------------------------------------------------------------ synthetic items
CATS = ["apple", "egg", "bread", "pear", "carrot", "plum"]


def make_items(effects=None, seed=0, caps=("T2", "T6"), sensors=("ip", "v3b"), objs=4, base_bias=0.10, noise=0.05, with_budget=False, knobs=None):
    """One row per (object, capture, sensor, knob).  effects: {knob: bias shift}; the stock bias is `base_bias` (+0.01 for v3b)."""
    rng = np.random.default_rng(seed)
    knobs = knobs or {"stock": {}}
    effects = effects or {}
    rows = []
    n = 0
    for ci, cat in enumerate(CATS):
        for o in range(objs):
            true = float(np.exp(rng.normal(math.log(60), 0.7)))
            for cap in caps:
                for sen in sensors:
                    e0 = rng.normal(0, noise)
                    n += 1
                    for knob, over in knobs.items():
                        res = K.resolve(over, "gt", "B")
                        bias = base_bias + (0.01 if sen == "v3b" else 0.0) + effects.get(knob, 0.0) + e0
                        v = true * (1 + bias)
                        r = {"celltag": f"EASY_{cap}_{sen}_B_gt_{knob}", "set": "EASY", "scene": f"s99{n:05d}", "capture": cap, "sensor": sen, "rung": "B", "masks": "gt", "knob": knob,
                             "knob_hash": K.knob_hash(res), "split": "DEV", "item_id": 1, "object": f"{cat}{o}", "category": cat, "true_vol_ml": true, "n_gt": 1, "scored": True, "v_stock": v,
                             "v_carve": v * 1.05, "v_plane": v * 0.95, "v_env": v, "gate_used": True, "x_height_med_mm": 20.0, **{f"k_{k}": val for k, val in res.items()}}
                        if with_budget:
                            tot = v - true
                            area = 4.8 * true ** (2 / 3)
                            comps = {"support": 0.0, "top": -0.2 * tot, "side": 0.1 * tot, "bottom_vis": 0.0, "hidden": 1.2 * tot, "neighbour": 0.0, "far": 0.3 * tot, "deep": 0.0, "shell": 0.1 * tot,
                                     "mesh_closing": 0.0, "hidden_model": -0.5 * tot}
                            comps["residual"] = tot - sum(comps.values())
                            r.update({"b_total_ml": tot, "b_area_cm2": area, "b_v_final_ml": v, **{f"b_{c}": val for c, val in comps.items()}})
                        rows.append(r)
    return pd.DataFrame(rows)


def prep(d):
    d, _ = SC.prepare(d, "DEV")
    return d


def boot_for(d, B=300):
    return S.Boot(sorted(d["category"].unique()), B=B)


def test_prepare_filters_and_requires_categories():
    d = make_items()
    d.loc[0, "scored"] = False
    d.loc[1, "n_gt"] = 2
    d.loc[2, "v_stock"] = np.nan
    out, cnt = SC.prepare(d, "DEV")
    assert len(out) == len(d) - 3 and cnt["rows_unscored_or_dropped"] == 3
    with pytest.raises(ValueError):
        SC.prepare(d.drop(columns="category"), "DEV")


def test_test_rows_need_the_frozen_file(tmp_path):
    d = make_items()
    d.loc[0, "split"] = "TEST"
    p = tmp_path / "items.csv"
    d.to_csv(p, index=False)
    with pytest.raises(PermissionError):
        SC.load_items(p)
    fz = tmp_path / "frozen.json"
    fz.write_text(json.dumps({"frozen": True, "configs": [{"name": "stock"}]}))
    assert len(SC.load_items(p, fz)) == len(d)


# ------------------------------------------------------------------ the rule, the guards, LOCO
class _Stub:
    def __init__(self, cfgs):
        self.cfgs = cfgs


def test_pick_rule_fewest_changes_within_the_tolerance_then_distance_then_order():
    cfgs = [{"changes": 0, "dist": 0.0, "order": 0}, {"changes": 2, "dist": 1.0, "order": 1}, {"changes": 1, "dist": 0.5, "order": 2}, {"changes": 1, "dist": 0.25, "order": 3}, {"changes": 1, "dist": 0.25, "order": 4}]
    M = _Stub(cfgs)
    allowed = np.ones(5, bool)
    # best 9.0 (config 1, two changes); within 0.3: 9.2 (config 2), 9.25 (config 3); 9.25 (config 4); stock 10 is outside -> fewest changes among the three, then the smaller distance, then the order
    sc = np.array([10.0, 9.0, 9.2, 9.25, 9.25])
    assert SC.pick(sc, M, allowed) == 3
    sc = np.array([9.2, 9.0, 9.9, 9.9, 9.9])                  # stock is within the tolerance of the best: zero changes wins
    assert SC.pick(sc, M, allowed) == 0
    sc = np.array([10.0, 9.0, 9.9, 9.9, 9.9])
    assert SC.pick(sc, M, allowed) == 1                       # only config 1 is within 0.3 of the best
    assert SC.pick(sc, M, np.array([1, 0, 1, 1, 1], bool)) == 0       # config 1 not allowed: the best left is 9.9 and stock (10.0) is within 0.3 of it
    assert SC.pick(sc, M, np.array([0, 0, 1, 1, 1], bool)) == 3       # stock not allowed either: one change each, the smallest distance (0.25) and the earlier order win
    assert SC.pick(sc, M, np.zeros(5, bool)) is None


KNOBS3 = {"stock": {}, "hs0.5": {"hidden_scale": 0.5}, "ss2": {"shell_scale": 2.0}}


def test_matrix_columns_changes_and_the_plan_order():
    d = prep(make_items(knobs=KNOBS3))
    M = SC.Matrix(d, "T2")
    names = [c["name"] for c in M.cfgs]
    assert "stock|stock" in names and "plane|stock" in names and "carve|hs0.5" in names and len(names) == 9
    by = {c["name"]: c for c in M.cfgs}
    assert by["stock|stock"]["changes"] == 0 and by["stock|hs0.5"]["changes"] == 1 and by["plane|hs0.5"]["changes"] == 2 and by["plane|stock"]["changes"] == 1
    assert by["plane|stock"]["dist"] == 0.0 and by["stock|hs0.5"]["dist"] == pytest.approx(0.5) and by["plane|hs0.5"]["dist"] == pytest.approx(0.5)     # the estimator is a change, not a distance
    assert by["stock|hs0.5"]["family"] == "F3" and by["plane|stock"]["family"] == "F2" and by["plane|hs0.5"]["family"] == "combined"
    assert by["stock|stock"]["order"] < by["plane|stock"]["order"] < by["stock|hs0.5"]["order"] < by["stock|ss2"]["order"]      # F2, F3, F4, ... in the plan order
    assert M.ape.shape == (len(M.cat), 9) and M.dropped == 0


def test_matrix_keeps_only_items_present_in_every_configuration():
    d = make_items(knobs=KNOBS3)
    victim = d[(d["knob"] == "ss2") & (d["capture"] == "T2")].index[0]
    d = d.drop(index=victim)
    M = SC.Matrix(prep(d), "T2")
    assert M.dropped == 1 and len(M.cat) == len(d[(d["knob"] == "stock") & (d["capture"] == "T2")]) - 1


def test_loco_procedure_chooses_the_planted_improvement_in_every_fold():
    d = prep(make_items({"hs0.5": -0.10}, knobs=KNOBS3, noise=0.01))                     # stock: signed median +10 % (fails G1), hs0.5: about 0 / +1 % (passes)
    M = SC.Matrix(d, "T2", estimators=("stock",))
    lo = SC.loco(M)
    assert set(lo["chosen"].values()) == {"stock|hs0.5"}
    stock_j = M.stock_idx
    assert lo["score"] < float(np.median(M.ape[:, stock_j])) - 3.0                      # the planted -10 points of bias is a real improvement, held-out
    assert lo["g1"] is True and lo["g2"] is True and lo["folds_no_candidate"] == 0
    assert lo["score_candidate_folds"] == pytest.approx(lo["score"]) and all(v["n_candidate_folds"] == v["n"] for v in lo["sensors"].values())
    assert lo["sensors"]["ip"]["n"] + lo["sensors"]["v3b"]["n"] == len(M.cat)


def test_loco_falls_back_to_stock_and_says_so_when_no_candidate_passes_the_guards():
    d = prep(make_items({"hs0.5": -0.07}, knobs=KNOBS3, noise=0.02))                     # every configuration keeps a signed median above 2 %: nothing passes G1
    M = SC.Matrix(d, "T2", estimators=("stock",))
    lo = SC.loco(M)
    assert all(v == "stock|stock (no candidate passed)" for v in lo["chosen"].values()) and lo["folds_no_candidate"] == len(CATS)
    assert np.isnan(lo["score_candidate_folds"]) and all(v["n_candidate_folds"] == 0 for v in lo["sensors"].values())
    assert lo["score"] == pytest.approx(max(float(np.median(M.ape[M.sensor == s, M.stock_idx])) for s in M.sensors()))
    assert SC.rank_candidates(M, np.ones(len(M.cat), bool), n=3) == [] or all(not c["g1_g2"] for c in SC.rank_candidates(M, np.ones(len(M.cat), bool), n=3))


def test_loco_never_uses_the_held_out_category_to_choose():
    """A knob set that is excellent for ONE category only: when that category is held out the choice cannot know."""
    d = make_items(knobs={"stock": {}, "hs0.5": {"hidden_scale": 0.5}}, noise=0.01)
    mask = (d["knob"] == "hs0.5")
    d.loc[mask & (d["category"] == "apple"), "v_stock"] = d.loc[mask & (d["category"] == "apple"), "true_vol_ml"] * 1.00      # apple only: error 0 instead of 10 %
    d.loc[mask & (d["category"] != "apple"), "v_stock"] *= 1.12                                                                   # worse everywhere else
    M = SC.Matrix(prep(d), "T2", estimators=("stock",))
    lo = SC.loco(M, use_guards=False)
    assert lo["chosen"]["apple"] == "stock|stock"                                       # with apple held out the other categories say: stay at stock
    # the in-sample rule (apple included, 1 of 6 categories) does not pick it either: the pooled median is worse
    assert SC.rank_candidates(M, np.ones(len(M.cat), bool), n=1, use_guards=False)[0]["config"] == "stock|stock"


def test_guards_g1_signed_median_and_g2_category_ceiling():
    d = make_items({"hs0.5": -0.14}, knobs={"stock": {}, "hs0.5": {"hidden_scale": 0.5}}, noise=0.01, base_bias=0.10)    # hs0.5 over-corrects to a signed median of about -4 %
    M = SC.Matrix(prep(d), "T2", estimators=("stock",))
    allrows = np.ones(len(M.cat), bool)
    assert SC.rank_candidates(M, allrows, n=2) == []                                      # stock (+10 %) and hs0.5 (about -4 %) both fail G1: no admissible candidate
    names = {c["config"]: c for c in SC.rank_candidates(M, allrows, n=2, use_guards=False)}
    assert names["stock|hs0.5"]["g1_g2"] is False and names["stock|hs0.5"]["signed_ip"] < -2.0         # G1: |signed median| > 2
    d2 = make_items({"hs0.5": -0.095}, knobs={"stock": {}, "hs0.5": {"hidden_scale": 0.5}}, noise=0.005, base_bias=0.10)      # stock median ~10 % (not below 10), nothing flagged by G2
    M2 = SC.Matrix(prep(d2), "T2", estimators=("stock",))
    sc, sg, cm = SC.scores(M2, np.ones(len(M2.cat), bool))
    assert SC.guard_g1_g2(M2, sg, cm)[M2.name_idx["stock|hs0.5"]]
    # G2: stock median of the apples below 10 %, the candidate pushes the apples to 20 %
    d3 = make_items({"hs0.5": 0.0}, knobs={"stock": {}, "hs0.5": {"hidden_scale": 0.5}}, noise=0.005, base_bias=0.0)     # stock: signed median ~0, every category's median APE below 10 %
    m = (d3["knob"] == "hs0.5") & (d3["category"] == "apple")
    d3.loc[m, "v_stock"] = d3.loc[m, "true_vol_ml"] * 1.20
    M3 = SC.Matrix(prep(d3), "T2", estimators=("stock",))
    sc, sg, cm = SC.scores(M3, np.ones(len(M3.cat), bool))
    assert not SC.guard_g1_g2(M3, sg, cm)[M3.name_idx["stock|hs0.5"]] and SC.guard_g1_g2(M3, sg, cm)[M3.stock_idx]


# ------------------------------------------------------------------ round 2a
KNOBS_R2 = {"stock": {}, "hs0.5": {"hidden_scale": 0.5}, "hs1.5": {"hidden_scale": 1.5}, "ss0": {"shell_scale": 0.0}, "mk0.75": {"margin_k": 0.75}, "vf0.1": {"vote_frac": 0.1}, "ro-other": {"refine_order": "other"}}


def test_best_per_family_and_the_mechanical_2b_plan():
    eff = {"hs0.5": -0.05, "mk0.75": -0.02, "ss0": +0.01, "vf0.1": -0.001, "ro-other": 0.0, "hs1.5": +0.05}
    d = prep(make_items(eff, knobs=KNOBS_R2, noise=0.02, caps=("T2",)))
    M = SC.Matrix(d, "T2", estimators=("stock", "carve", "plane"))
    best = SC.best_per_family(M)
    assert best["F3"]["config"] == "stock|hs0.5" and best["F3"]["kept"] is True
    assert best["F5"]["config"] == "stock|mk0.75" and best["F5"]["kept"] is True
    assert best["F4"]["kept"] is False and best["F6"]["kept"] is False
    assert best["F2"]["config"] == "plane|stock" and best["F2"]["kept"] is True        # plane = 0.95 x stock: 10 % -> 4.5 % bias
    ks = SC.combined_knobsets(M, best)
    assert list(ks) == ["hs0.5_mk0.75"] and ks["hs0.5_mk0.75"] == {"hidden_scale": 0.5, "margin_k": 0.75}


def test_round2a_tables_and_the_loco_per_family():
    eff = {"hs0.5": -0.05, "mk0.75": -0.02}
    d = prep(make_items(eff, knobs=KNOBS_R2, noise=0.02))
    res = SC.round2a(d, boot_for(d, 200))
    ft = res["family_table"]
    row = ft[(ft["capture"] == "T2") & (ft["config"] == "stock|hs0.5")].iloc[0]
    assert row["family"] == "F3" and row["delta_vs_stock"] < -3.0 and row["delta_hi"] < 0                # the planted -5 points show up with an interval below 0
    assert "g1_g2_pass" in ft.columns and set(ft["family"]) == {"F2", "F3", "F4", "F5", "F6"} and (ft[ft["config"] == "stock|stock"]["delta_vs_stock"] == 0).all()
    lt = res["loco_table"]
    r3 = lt[(lt["capture"] == "T2") & (lt["family"] == "F3")].iloc[0]
    assert r3["loco_score"] < r3["stock_score"] - 3.0 and r3["folds_not_stock"] == len(CATS)
    r4 = lt[(lt["capture"] == "T2") & (lt["family"] == "F4")].iloc[0]
    assert abs(r4["loco_score"] - r4["stock_score"]) < 0.5


def test_select_with_and_without_the_real_cell_guard(tmp_path):
    d = prep(make_items({"hs0.5": -0.05}, knobs=KNOBS3, noise=0.02))
    res = SC.select(d, boot_for(d), "T2")
    assert res["candidates"][0]["config"] != "stock|stock" and res["frozen"] is None and "G3" in res["frozen_note"]
    # four real cells: stock has errors of 1 and 2 %, the candidate hs0.5 is 1 point worse on one cell (passes) or 3 points worse (fails)
    cells = pd.DataFrame({"scan": ["a", "a", "b", "b"], "n": ["all"] * 4, "item": ["kiwi", "potato", "kiwi", "potato"], "truth_ml": [100.0, 200.0, 100.0, 200.0]})
    cells.to_csv(tmp_path / "real_cells.csv", index=False)
    runs = tmp_path / "runs"
    runs.mkdir()

    def write(knob, ratio):
        for (scan, item, truth), r in zip([("a", "kiwi", 100.0), ("a", "potato", 200.0), ("b", "kiwi", 100.0), ("b", "potato", 200.0)], ratio):
            for mode in ("auto", "carve"):
                (runs / f"{scan}_scan__nall_p0_{mode}__{knob}.json").parent.mkdir(exist_ok=True)      # the files carry the scan directory name, the cells table the short id
                j = {"items": []}
                f = runs / f"{scan}_scan__nall_p0_{mode}__{knob}.json"
                if f.exists():
                    j = json.loads(f.read_text())
                j["items"].append({"name": item, "volume_ml": truth * r, "volume_plane_ml": truth * r})
                f.write_text(json.dumps(j))
    write("stock", [1.01, 1.02, 0.99, 1.00])
    write("hs0.5", [1.02, 1.04, 1.00, 0.99])
    g = SC.guard_g3(runs, tmp_path / "real_cells.csv", "hs0.5", "stock")
    assert g["evaluated"] and g["pass"] is True and g["max_worse_points"] == pytest.approx(2.0, abs=1e-9) or g["pass"] is True
    for f in runs.glob("*__hs0.5.json"):
        f.unlink()
    write("hs0.5", [1.05, 1.04, 1.00, 0.99])                                               # first cell: 5 % against 1 %: 4 points worse
    assert SC.guard_g3(runs, tmp_path / "real_cells.csv", "hs0.5", "stock")["pass"] is False
    assert SC.guard_g3(runs, tmp_path / "real_cells.csv", "ss2", "stock")["evaluated"] is False                       # no runs for that knob set
    res2 = SC.select(d, boot_for(d), "T2", real_runs=runs, real_cells=tmp_path / "real_cells.csv")
    top = res2["candidates"][0]
    assert top["g3"]["evaluated"] and top["g3"]["pass"] is False and res2["frozen"] != top["config"]


def test_g4_reads_only_the_validation_plates_t2_iphone():
    v = make_items(knobs={"stock": {}, "hs0.5": {"hidden_scale": 0.5}}, caps=("T2", "T6"), sensors=("ip", "v3b"), noise=0.01)
    v["split"] = "VAL"
    m = (v["knob"] == "hs0.5")
    v.loc[m, "v_stock"] = v.loc[m, "true_vol_ml"] * 1.10
    elsewhere = m & ((v["capture"] == "T6") | (v["sensor"] == "v3b"))
    v.loc[elsewhere, "v_stock"] = v.loc[elsewhere, "true_vol_ml"] * 1.90                       # wildly wrong rows that are NOT validation plates at T2 / iphone: must not be read
    g = SC.guard_g4(v, "hs0.5", "stock")
    assert g["evaluated"] and g["label"] == "ok" and g["worse_points"] == pytest.approx(0.0, abs=1.0)
    v.loc[v["capture"] == "T2", "split"] = "DEV"                                                # no validation plate left
    assert SC.guard_g4(v, "hs0.5", "stock")["evaluated"] is False


def test_g4_label_single_food_mode_only():
    v = make_items(knobs={"stock": {}, "hs0.5": {"hidden_scale": 0.5}}, caps=("T2",), sensors=("ip",), noise=0.01)
    v["split"] = "VAL"
    m = v["knob"] == "hs0.5"
    v.loc[m, "v_stock"] = v.loc[m, "true_vol_ml"] * 1.2                                         # the candidate is 10 points worse on the validation plates
    g = SC.guard_g4(v, "hs0.5", "stock")
    assert g["evaluated"] and g["label"] == "single-food mode only" and g["worse_points"] > 1.0
    v.loc[m, "v_stock"] = v.loc[m, "true_vol_ml"] * 1.10
    assert SC.guard_g4(v, "hs0.5", "stock")["label"] == "ok"


# ------------------------------------------------------------------ round 1
def test_round1_budget_shares_offsets_and_trigger():
    d = prep(make_items(with_budget=True, noise=0.03))
    boot = boot_for(d)
    bt = SC.budget_table(d, boot)
    g = bt[(bt["capture"] == "T2") & (bt["sensor"] == "ip")]
    comps = g[g["component"] != "total"]
    assert comps["mse_share"].sum() == pytest.approx(1.0, abs=1e-9)                       # the components sum to the error: the shares sum to one
    hid = g[g["component"] == "hidden"].iloc[0]
    assert hid["mse_share"] == pytest.approx(1.2, abs=1e-9) and g[g["component"] == "hidden_model"].iloc[0]["mse_share"] == pytest.approx(-0.5, abs=1e-9)
    tot = g[g["component"] == "total"].iloc[0]
    sub = d[(d["capture"] == "T2") & (d["sensor"] == "ip")]
    assert tot["median_offset_mm"] == pytest.approx(np.median(10.0 * sub["b_total_ml"] / sub["b_area_cm2"]), abs=1e-9)
    car = SC.carriers_table(bt)
    assert car[(car["capture"] == "T2") & (car["sensor"] == "ip")].iloc[0]["component"] == "hidden"
    trig = SC.f7_trigger(d)
    assert set(trig["capture"]) == {"T2", "T6"} and trig["trigger"].all()                 # |hidden + hidden_model| = 0.7 x the error (about 10 %): well above 1 %
    d0 = d.copy()
    for c in ("b_side", "b_hidden", "b_hidden_model"):
        d0[c] = d0[c] * 0.001
    assert not SC.f7_trigger(d0)["trigger"].any()


def test_offset_law_recovers_a_constant_offset_and_tells_it_from_a_percentage_bias():
    rng = np.random.default_rng(5)
    d = make_items(base_bias=0.0, noise=0.0, caps=("T2",), sensors=("ip",), objs=8)
    r = 10.0 * (3.0 * d["true_vol_ml"] / (4 * math.pi)) ** (1 / 3)
    d["v_stock"] = d["true_vol_ml"] * (1 + 3 * 0.5 / r)                                       # a uniform 0.5 mm layer
    dd = prep(d)
    ol = SC.offset_law(dd, boot_for(dd))
    row = ol.iloc[0]
    assert row["d_star_mm"] == pytest.approx(0.5, rel=1e-6) and row["r2_offset_law"] > 0.999 and row["r2_offset_law"] > row["r2_const_bias"]
    assert row["d_lo"] <= 0.5 + 1e-9 <= row["d_hi"] + 1e-9
    d["v_stock"] = d["true_vol_ml"] * (1 + 0.06)                                              # a percentage bias
    dd = prep(d)
    row = SC.offset_law(dd, boot_for(dd)).iloc[0]
    assert row["r2_const_bias"] > 0.999 and row["r2_const_bias"] > row["r2_offset_law"]
    assert row["loglog_slope"] == pytest.approx(1.0, abs=1e-6)


def test_capture_table_pairs_by_object_and_estimator_table():
    eff_t0 = pd.concat([make_items(caps=("T2",), sensors=("ip",), noise=0.01, base_bias=0.10, seed=4),
                        make_items(caps=("T2",), sensors=("ip",), noise=0.01, base_bias=0.10, seed=4).assign(capture="T0", scene=lambda x: "t0" + x["scene"],
                                   celltag=lambda x: x["celltag"].str.replace("T2", "T0"))])
    m = (eff_t0["capture"] == "T0")
    eff_t0.loc[m, "v_stock"] = eff_t0.loc[m, "true_vol_ml"] * 1.15                              # T0 is 5 points worse than T2 on the SAME objects
    dd = prep(eff_t0)
    ct = SC.capture_table(dd, boot_for(dd))
    r = ct.iloc[0]
    assert r["T2-T0"] < -3.0 and r["T2-T0_hi"] < 0 and r["T2-T0_n"] == m.sum()
    et = SC.estimator_table(prep(make_items(noise=0.01)), boot_for(prep(make_items(noise=0.01))))
    plane = et[(et["estimator"] == "plane") & (et["capture"] == "T2") & (et["sensor"] == "ip")].iloc[0]
    assert plane["minus_stock"] < -4.0                                                         # plane = 0.95 x stock
    assert (et["estimator"].isin(["carve", "plane"])).all()


def test_baseline_table_and_by_band_and_sam_recall():
    d = make_items(noise=0.03, with_budget=True)
    sam = d[(d["capture"] == "T2")].copy()
    sam["masks"] = "sam"
    sam["gt_id"] = sam["item_id"]                                                         # the ground-truth owner of the SAM item ...
    sam["item_id"] = 9                                                                    # ... which is NOT its pipeline id
    sam = sam.iloc[: int(0.8 * len(sam))]
    d = pd.concat([d, sam])
    dd = prep(d)
    bt = SC.baseline_table(dd, boot_for(dd))
    r = bt[(bt["masks"] == "gt") & (bt["capture"] == "T2") & (bt["sensor"] == "ip") & (bt["estimator"] == "stock")].iloc[0]
    sub = dd[(dd["masks"] == "gt") & (dd["capture"] == "T2") & (dd["sensor"] == "ip")]
    a = 100 * np.abs(sub["v_stock"] - sub["true_vol_ml"]) / sub["true_vol_ml"]
    assert r["median_ape"] == pytest.approx(np.median(a)) and r["n"] == len(sub) and r["med_lo"] <= r["median_ape"] <= r["med_hi"] and r["p90_ape"] == pytest.approx(np.percentile(a, 90))
    bands = SC.band_table(dd)
    assert set(bands["band"]) <= set(S.BAND_LABELS) and bands["n"].sum() == len(dd[dd["knob"] == "stock"])
    rec = SC.sam_recall(dd)
    assert (rec["recall"] < 1.0).all() and (rec["recall"] > 0.5).all() and (rec["gt_items_found"] <= rec["gt_items"]).all() and (rec["sam_items_per_found_gt_item"] == 1.0).all()
    assert (bt[(bt["masks"] == "gt") & (bt["estimator"] == "stock")]["n_imputed_with_stock"] == 0).all()
    ro = SC.required_offset_bands(dd)
    assert np.allclose(ro["d_required_mm"], 0.05 * ro["median_r_eq_mm"] / 3.0) and set(ro["band"]) <= set(S.BAND_LABELS)


def test_test_once_scores_stock_and_each_frozen_configuration_on_its_capture(tmp_path):
    d = make_items({"hs0.5": -0.10}, knobs=KNOBS3, noise=0.01, caps=("T2", "T6"))
    d["split"] = "TEST"
    fz = {"frozen": True, "configs": [{"name": "T2_hs", "capture": "T2", "knob": "hs0.5", "knobs": {"hidden_scale": 0.5}, "estimator": "stock"},
                                      {"name": "T6_plane", "capture": "T6", "knob": "stock", "knobs": {}, "estimator": "plane"}]}
    dd, _ = SC.prepare(d, "TEST")
    res = SC.test_once(d, fz, boot_for(dd))
    t = res["table"]
    assert set(t["config"]) == {"stock", "T2_hs", "T6_plane"}                                 # ss2 is not part of the frozen choice: not scored
    assert set(t[t["config"] == "T2_hs"]["capture"]) == {"T2"} and set(t[t["config"] == "T6_plane"]["capture"]) == {"T6"}
    assert set(t[t["config"] == "stock"]["capture"]) == {"T2", "T6"}                          # the stock baseline is always there, with the stock estimator, even next to a frozen configuration with stock knobs
    stock_t6 = t[(t["config"] == "stock") & (t["capture"] == "T6") & (t["sensor"] == "ip")].iloc[0]
    plane_t6 = t[(t["config"] == "T6_plane") & (t["sensor"] == "ip")].iloc[0]
    assert plane_t6["estimator"] == "plane" and plane_t6["median_ape"] < stock_t6["median_ape"] - 3.0
    hs = t[(t["config"] == "T2_hs") & (t["sensor"] == "ip")].iloc[0]
    assert hs["median_ape"] < t[(t["config"] == "stock") & (t["capture"] == "T2") & (t["sensor"] == "ip")].iloc[0]["median_ape"] - 3.0
    v = res["verdict"]
    row = v[v["config"] == "T2_hs"].iloc[0]
    assert row["both_sensors"] and row["met"] and row["worst_median_ape"] <= 5.0                # bias about 0 / 1 %, noise 1 %
    assert not v[(v["config"] == "stock")].iloc[0]["met"]                                       # stock: +10 %
    # one sensor only: no verdict "met"
    one = d[d["sensor"] == "ip"]
    dd1, _ = SC.prepare(one, "TEST")
    v1 = SC.test_once(one, fz, boot_for(dd1))["verdict"]
    assert not v1["both_sensors"].any() and not v1["met"].any()
    # a frozen size rule is applied with its published parameters
    fz2 = {"frozen": True, "configs": [{"name": "T2_rule", "capture": "T2", "knob": "stock", "knobs": {}, "estimator": "size_rule", "size_rule": {"policy": "P1", "params": {}}}]}
    t2 = SC.test_once(d, fz2, boot_for(dd))["table"]
    assert set(t2[t2["config"] == "T2_rule"]["estimator"]) == {"size_rule"}


def test_cli_smoke_round1_and_round2a(tmp_path):
    d = make_items({"hs0.5": -0.05, "mk0.75": -0.02}, knobs=KNOBS_R2, noise=0.02, with_budget=True)
    p = tmp_path / "items.csv"
    d.to_csv(p, index=False)
    SC.main(["round1", "--items", str(p), "--out", str(tmp_path / "r1"), "--boot", "100", "--no-report"])
    assert (tmp_path / "r1" / "round1.md").exists() and (tmp_path / "r1" / "round1_baseline.csv").exists() and (tmp_path / "r1" / "round1_budget.csv").exists()
    SC.main(["round2a", "--items", str(p), "--out", str(tmp_path / "r2"), "--boot", "100", "--no-report"])
    plan = json.loads((tmp_path / "r2" / "plan_2b.json").read_text())
    knobs = json.loads((tmp_path / "r2" / "knobs_2b.json").read_text())
    assert knobs["stock"] == {} and {g["captures"][0] for g in plan["groups"]} == {"T2", "T6"}
    assert "hs0.5_mk0.75" in knobs
    SC.main(["select", "--items", str(p), "--capture", "T2", "--out", str(tmp_path / "sel"), "--boot", "100", "--no-report"])
    assert json.loads((tmp_path / "sel" / "select_T2.json").read_text())["candidates"]


def test_group_table_and_rung_gap_table():
    d = make_items(noise=0.03, with_budget=True, caps=("T2",), sensors=("ip",))
    d2 = d.copy()
    d2["rung"] = "P"
    d2["v_stock"] = d2["true_vol_ml"] * 1.04                                                       # P is 6 points better than B on the SAME items
    d2["scene"] = d2["scene"]                                                                      # (the rung pivot is by object and item)
    dd = prep(pd.concat([d, d2], ignore_index=True))
    boot = boot_for(dd)
    gt = SC.group_table(dd, boot)
    r = gt[(gt["rung"] == "B") & (gt["group"] == "unseen")].iloc[0]
    sub = dd[dd["rung"] == "B"]
    assert r["median_pct"] == pytest.approx(np.median(100 * (sub["b_hidden"] + sub["b_far"]) / sub["true_vol_ml"]), abs=1e-9)         # H2's quantity: hidden + far
    h = gt[(gt["rung"] == "B") & (gt["group"] == "hidden_net")].iloc[0]
    assert h["median_pct"] == pytest.approx(np.median(100 * (sub["b_hidden"] + sub["b_hidden_model"]) / sub["true_vol_ml"]), abs=1e-9)
    rg = SC.rung_gap_table(dd, boot)
    row = rg.iloc[0]
    assert row["B-P"] > 4.0 and row["B-P_hi"] > 0 and row["B-P_n"] == len(sub) and row["B_n"] == len(sub)


def test_fix_label_needs_two_rungs_and_calls_a_b_only_gain_a_compensation():
    eff = {"hs0.5": -0.05}
    base = make_items(eff, knobs=KNOBS3, noise=0.02, caps=("T2",), sensors=("ip",))
    frames = []
    for rung in ("B", "P", "NP"):
        f = base.copy()
        f["rung"] = rung
        frames.append(f)
    d = pd.concat(frames, ignore_index=True)
    dd = prep(d)
    boot = boot_for(dd)
    lab = SC.fix_label(dd, boot, "hs0.5", "T2", "ip")
    assert lab["label"] == "FIX" and all(v["improves"] for v in lab["rungs"].values())                 # the planted -5 points are there at all three rungs
    m = (d["rung"] != "B") & (d["knob"] == "hs0.5")
    d2 = d.copy()
    d2.loc[m, "v_stock"] = d2.loc[m, "true_vol_ml"] * 1.10 + 0.0                                         # at P and NP the knob set is no better than stock (10 % bias)
    d2.loc[(d2["rung"] != "B") & (d2["knob"] == "stock"), "v_stock"] = d2.loc[(d2["rung"] != "B") & (d2["knob"] == "stock"), "true_vol_ml"] * 1.10
    dd2 = prep(d2)
    assert SC.fix_label(dd2, boot_for(dd2), "hs0.5", "T2", "ip")["label"] == "COMPENSATION"           # helps at B only
    assert SC.fix_label(prep(base), boot_for(prep(base)), "hs0.5", "T2", "ip")["label"].startswith("not evaluable")


def test_the_scorer_stops_on_error_groups_and_needs_a_report_or_an_explicit_no_report(tmp_path):
    d = make_items(noise=0.02)
    p = tmp_path / "items.csv"
    d.to_csv(p, index=False)
    with pytest.raises(SystemExit):                                                             # neither --report nor --no-report
        SC.main(["round1", "--items", str(p), "--out", str(tmp_path / "o"), "--boot", "50"])
    rep = tmp_path / "report.json"
    rep.write_text(json.dumps({"error_groups": [{"group": "T6|ip|B|gt|stock", "ok": 40, "error": 5, "error_fraction": 0.11}]}))
    with pytest.raises(SystemExit) as e:
        SC.main(["round1", "--items", str(p), "--out", str(tmp_path / "o"), "--boot", "50", "--report", str(rep)])
    assert e.value.code == 2 and not (tmp_path / "o" / "round1.md").exists()
    SC.main(["round1", "--items", str(p), "--out", str(tmp_path / "o"), "--boot", "50", "--report", str(rep), "--allow-error-groups"])
    assert (tmp_path / "o" / "round1.md").exists()
    rep.write_text(json.dumps({"error_groups": []}))
    SC.main(["round1", "--items", str(p), "--out", str(tmp_path / "o2"), "--boot", "50", "--report", str(rep)])
    assert (tmp_path / "o2" / "round1.md").exists()


# ------------------------------------------------------------------ amendment A3 item 5: strata, items below / above 20 mL, the target, the gate path, the worst categories
STRATA = {"apple": "produce", "pear": "produce", "carrot": "produce", "plum": "produce", "egg": "bread_egg", "bread": "bread_egg"}


def _shrink(d, objects, factor=0.1):
    """Make the given objects small (true volume and every volume scaled together: the APE does not change)."""
    d = d.copy()
    m = d["object"].isin(objects)
    for c in ("true_vol_ml", "v_stock", "v_carve", "v_plane", "v_env"):
        d.loc[m, c] = d.loc[m, c] * factor
    return d


def test_strata_file_attach_and_the_size_subsets(tmp_path):
    f = tmp_path / "strata.tsv"
    f.write_text("category\tstratum\n" + "".join(f"{c}\t{s}\n" for c, s in STRATA.items()))
    assert SC.load_strata(f) == STRATA
    (tmp_path / "bad.tsv").write_text("category\tstratum\napple\tproduce\napple\tmeat\n")
    with pytest.raises(ValueError):
        SC.load_strata(tmp_path / "bad.tsv")
    (tmp_path / "empty.tsv").write_text("category\tstratum\napple\t\n")
    with pytest.raises(ValueError):
        SC.load_strata(tmp_path / "empty.tsv")
    d = prep(_shrink(make_items(caps=("T0", "T2", "T6")), ["apple0", "egg0"]))
    with pytest.raises(ValueError):
        SC.attach_strata(d, {k: v for k, v in STRATA.items() if k != "plum"})
    d = SC.attach_strata(d, STRATA)
    sub = SC.stratum_subsets(d)
    assert set(sub) == {"all", "ge20", "lt20", "stratum:produce", "stratum:bread_egg"}
    assert len(sub["ge20"]) + len(sub["lt20"]) == len(sub["all"]) and (sub["lt20"]["true_vol_ml"] < 20).all() and (sub["ge20"]["true_vol_ml"] >= 20).all()
    assert len(sub["stratum:produce"]) + len(sub["stratum:bread_egg"]) == len(sub["all"]) and set(sub["lt20"]["object"]) == {"apple0", "egg0"}
    assert "stratum" not in SC.stratum_subsets(prep(make_items()))["all"].columns and set(SC.stratum_subsets(prep(make_items()))) <= {"all", "ge20", "lt20"}


def test_strata_table_all_equals_the_baseline_and_the_target_table_reads_both_sensors():
    d = make_items(caps=("T0", "T2"), base_bias=0.005, noise=0.002)
    dd = SC.attach_strata(prep(_shrink(d, ["apple0", "egg0"])), STRATA)
    boot = boot_for(dd)
    st, bt = SC.strata_table(dd, boot), SC.baseline_table(dd, boot)
    a = st[st["subset"] == "all"].drop(columns="subset").reset_index(drop=True)
    assert np.allclose(a["median_ape"], bt["median_ape"]) and (a["n"] == bt["n"]).all()
    ge = st[(st["subset"] == "ge20") & (st["estimator"] == "stock") & (st["capture"] == "T2") & (st["sensor"] == "ip")].iloc[0]
    sub = dd[(dd["true_vol_ml"] >= 20) & (dd["capture"] == "T2") & (dd["sensor"] == "ip")]
    assert ge["n"] == len(sub) and ge["median_ape"] == pytest.approx(np.median(S.ape(sub["v_stock"], sub["true_vol_ml"])))
    tt = SC.target_table(st)
    assert set(tt["subset"]) == {"all", "ge20"} and (tt["rank"] >= 1).all()
    r = tt[(tt["subset"] == "all") & (tt["capture"] == "T2") & (tt["estimator"] == "stock")].iloc[0]
    assert r["worst_median_ape"] == pytest.approx(max(r["median_ape_ip"], r["median_ape_v3b"])) and r["gap_to_5"] == pytest.approx(r["worst_median_ape"] - 5.0)
    assert r["meets_target"] and r["meets_stretch"] and r["max_abs_signed"] <= 2.0
    # the rank is by the worse sensor within (subset, masks, rung)
    for _, g in tt.groupby(["subset", "masks", "rung"]):
        assert list(g.sort_values("rank")["worst_median_ape"]) == sorted(g["worst_median_ape"])
    # a 10 % bias fails the target, and a bias that is within the median band but not the signed-median band fails too
    bad = SC.attach_strata(prep(make_items(caps=("T2",), base_bias=0.10, noise=0.01)), STRATA)
    tb = SC.target_table(SC.strata_table(bad, boot_for(bad)))
    assert not tb["meets_target"].any() and (tb["gap_to_5"] > 0).all()
    biased = SC.attach_strata(prep(make_items(caps=("T2",), base_bias=0.035, noise=0.001)), STRATA)
    tbi = SC.target_table(SC.strata_table(biased, boot_for(biased)))
    r2 = tbi[(tbi["subset"] == "all") & (tbi["estimator"] == "stock")].iloc[0]
    assert r2["worst_median_ape"] < 5.0 and r2["max_abs_signed"] > 2.0 and not r2["meets_target"]


def test_target_table_needs_both_sensors():
    d = SC.attach_strata(prep(make_items(caps=("T2",), sensors=("ip",), base_bias=0.01, noise=0.002)), STRATA)
    st = SC.strata_table(d, boot_for(d))
    assert len(SC.target_table(st)) == 0


def test_paths_table_counts_the_plane_closing_items_and_scenes():
    d = make_items(caps=("T0", "T2"), noise=0.03)
    d.loc[d["category"].isin(["egg", "pear"]) & (d["capture"] == "T2") & (d["sensor"] == "ip"), "gate_used"] = False
    dd = prep(d)
    pt = SC.paths_table(dd)
    r = pt[(pt["capture"] == "T2") & (pt["sensor"] == "ip")].iloc[0]
    sub = dd[(dd["capture"] == "T2") & (dd["sensor"] == "ip") & (dd["knob"] == "stock")]
    assert r["n_plane_path"] == int((~sub["gate_used"]).sum()) == 8 and r["n_carve_path"] == len(sub) - 8 and r["n_plane_path"] + r["n_carve_path"] == r["n_items"]
    assert r["n_scenes_with_plane_item"] == 8 and r["plane_share"] == pytest.approx(8 / len(sub))
    assert (pt[(pt["capture"] == "T0")]["n_plane_path"] == 0).all()


def test_worst_categories_are_the_five_largest_median_apes_with_ties_by_name():
    d = make_items(caps=("T2",), noise=0.001, base_bias=0.02)
    d.loc[d["category"] == "pear", ["v_stock"]] = d.loc[d["category"] == "pear", "true_vol_ml"].values[:, None] * 1.5
    d.loc[d["category"] == "egg", ["v_stock"]] = d.loc[d["category"] == "egg", "true_vol_ml"].values[:, None] * 1.3
    dd = SC.attach_strata(prep(d), STRATA)
    ct = SC.category_table(dd)
    assert "stratum" in ct.columns
    w = SC.worst_categories(ct)
    g = w[(w["capture"] == "T2") & (w["sensor"] == "ip")]
    assert list(g["rank"]) == [1, 2, 3, 4, 5] and list(g["category"])[:2] == ["pear", "egg"] and len(g) == 5 and (np.diff(g["median_ape"]) <= 0).all()
    assert len(SC.worst_categories(ct, k=2)[lambda x: (x["capture"] == "T2") & (x["sensor"] == "ip")]) == 2


def test_cli_round1_with_strata_writes_the_new_tables(tmp_path):
    d = _shrink(make_items(caps=("T0", "T2", "T6"), with_budget=True, noise=0.02), ["apple0", "egg0"])
    p = tmp_path / "items.csv"
    d.to_csv(p, index=False)
    s = tmp_path / "strata.tsv"
    s.write_text("category\tstratum\n" + "".join(f"{c}\t{v}\n" for c, v in STRATA.items()))
    SC.main(["round1", "--items", str(p), "--out", str(tmp_path / "r1"), "--boot", "60", "--no-report", "--strata", str(s)])
    for t in ("strata", "target", "paths", "worst_categories", "categories", "baseline"):
        assert (tmp_path / "r1" / f"round1_{t}.csv").exists(), t
    st = pd.read_csv(tmp_path / "r1" / "round1_strata.csv")
    assert {"all", "ge20", "lt20", "stratum:produce", "stratum:bread_egg"} <= set(st["subset"]) and "strata" in (tmp_path / "r1" / "round1.md").read_text()
    SC.main(["round1", "--items", str(p), "--out", str(tmp_path / "r1b"), "--boot", "60", "--no-report"])
    assert set(pd.read_csv(tmp_path / "r1b" / "round1_strata.csv")["subset"]) <= {"all", "ge20", "lt20"}


def test_per_item_table_has_identity_volumes_errors_path_and_noise_columns(tmp_path):
    d = make_items(caps=("T2",), noise=0.02, with_budget=True)
    d["gate_why"], d["sigma_mm"], d["margin_mm"], d["refine_mode"], d["refine_gain_all"], d["n_frames"], d["b_support_err_mm"] = "fit", 1.2, 1.2, "masks_first", 0.1, 32, 0.3
    d.loc[d.index[0], "v_plane"] = np.nan                                              # a missing plane volume stays empty
    dd = SC.attach_strata(prep(d), STRATA)
    it = SC.per_item_table(dd)
    assert len(it) == len(dd[dd["knob"] == "stock"]) and it["v_plane_ml"].isna().sum() == 1
    assert {"scene", "object", "category", "stratum", "true_vol_ml", "err_stock_ml", "ape_stock", "signed_stock", "gate_used", "sigma_mm", "refine_mode", "b_support_err_mm", "ape_carve", "ape_plane"} <= set(it.columns)
    assert np.allclose(it["err_stock_ml"], it["v_stock_ml"] - it["true_vol_ml"]) and np.allclose(it["ape_stock"], np.abs(it["signed_stock"]))
    p = tmp_path / "items.csv"
    d.to_csv(p, index=False)
    SC.main(["round1", "--items", str(p), "--out", str(tmp_path / "r1"), "--boot", "60", "--no-report"])
    assert (tmp_path / "r1" / "round1_items.csv").exists() and "round1_items.csv" in (tmp_path / "r1" / "round1.md").read_text()
