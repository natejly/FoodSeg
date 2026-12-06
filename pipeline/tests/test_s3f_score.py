"""Tests of eval.s3f_score (docs/S3D_FIT.md 0.13 (g), (i)) on synthetic rows of known errors: the candidate list of A2 item 5 (18 / 14, plan order, changed constants), the pick rule inside the folds (hand-computed ties),
the verdict of 0.8 (every label and every side condition), the whole analysis on a clear improvement, a null, a worse arm and two failed side conditions, and the matrix of a context against the committed stage-1a tables."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import s3f_testkit as TK  # noqa: E402

from eval import s3f_score as S  # noqa: E402
from eval import voldial_r2a as R  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
PURE = S.pure_names(True)


def arms(err: dict[str, float], default: float = 0.10):
    """{arm: f(true, i, sensor)} with a constant signed error per pure candidate (fraction), `default` for the others."""
    return {n: (lambda true, i, s, e=err.get(n, default): true * (1.0 + e)) for n in PURE}


def rows_for(err, chain_err=None, default=0.10):
    gt = TK.make_rows(arms=arms(err, default))
    sam = TK.make_rows(arms=arms(chain_err if chain_err is not None else err, default), masks="sam")
    return pd.concat([gt, sam], ignore_index=True)


def c1_score(rows):
    """C1 = the log blend of plane closing (0.75) and the forced carve, computed here independently of the scorer: the worse sensor's median APE."""
    d = rows[(rows["masks"] == "gt") & (rows["rung"] == "B")]
    p = d[d["arm"] == "plane|stock"].sort_values(["sensor", "scene"])
    c = d[d["arm"] == "carve|stock"].sort_values(["sensor", "scene"])
    v = np.exp(0.75 * np.log(p["volume_ml"].to_numpy()) + 0.25 * np.log(c["volume_ml"].to_numpy()))
    ape = 100 * np.abs(v - p["true_vol_ml"].to_numpy()) / p["true_vol_ml"].to_numpy()
    return max(float(np.median(ape[(p["sensor"] == s).to_numpy()])) for s in ("ip", "v3b"))


# ------------------------------------------------------------------------------------------------------------------------------ the list
def test_the_candidate_list_of_a2_item_5():
    c18, c14 = S.candidate_list(True), S.candidate_list(False)
    assert (c18["n_candidates"], c14["n_candidates"]) == (18, 14)
    names = [c["name"] for c in c18["candidates"]]
    assert names[:9] == ["E0i|V_close|MED", "R7|V_mesh|MED", "R7|V_mesh|SIL", "R7|V_close|MED", "R7|V_sil|MED", "R8|V_mesh|MED", "R8|V_mesh|SIL", "R8|V_close|MED", "R8|V_sil|MED"]
    assert names[9:] == [n + "|w0.75" for n in names[:9]]
    assert [c["name"] for c in c14["candidates"]] == [n for n in names if "V_sil" not in n]
    assert all(c["changes"] == (1 if c["pure"] else 2) and c["distance"] == 0.0 for c in c18["candidates"]) and [c["plan_order"] for c in c18["candidates"]] == list(range(18))
    assert not any(("V_tight" in n) or ("BEST" in n) or (n.split("|")[1] == "V_close" and n.split("|")[2] == "SIL") or n.startswith("E0|") for n in names)       # the read-outs are never candidates
    assert c18["vsil_is_candidate"] and not c14["vsil_is_candidate"] and any("V_sil" in r for r in c14["readouts"])
    assert S.cand_names(False) == [c["name"] for c in c14["candidates"]]


def test_the_matrix_carries_the_changed_constants_and_the_plan_order():
    M, info = S.context_matrix(rows_for({}), "gt", "B", PURE)
    cand = S.candidate_list(True)["candidates"]
    for c in cand:
        j = M.name_idx[c["name"]]
        assert M.cfgs[j]["changes"] == c["changes"] and M.cfgs[j]["order"] == c["plan_order"] and M.cfgs[j]["dist"] == 0.0
    assert S.cand_mask(M, PURE).sum() == 18 and info["items"] == 20 and info["items_kept"] == 20
    assert M.cfgs[M.name_idx[S.C1]]["changes"] == 2 and M.cfgs[M.name_idx[S.C2]]["changes"] == 1


# ------------------------------------------------------------------------------------------------------------------------------ the pick rule inside the folds (hand-computed)
def test_the_pick_rule_prefers_fewest_changes_then_the_plan_order_within_the_tolerance():
    rows = rows_for({"R8|V_mesh|MED": 0.020, "R7|V_mesh|MED": 0.022})                              # constant signed errors: APE 2.0 and 2.2, everything else 10 or worse
    M, _ = S.context_matrix(rows, "gt", "B", PURE)
    st = R.Stats(M, 200)
    p = S.procedure(M, st, PURE)
    # within 0.3 of the best score 2.0: R8 (2.0) and R7 (2.2); both pure (1 changed constant); the plan order puts R7 first; the blends sit above 6
    assert set(p["chosen_per_fold"].values()) == {"R7|V_mesh|MED"} and p["insample_choice"] == "R7|V_mesh|MED"
    assert p["score"] == pytest.approx(2.2) and p["signed"]["ip"] == pytest.approx(2.2) and p["signed"]["v3b"] == pytest.approx(2.2)
    assert len(p["chosen_per_fold"]) == 10 and p["ref"] == "blend|w0.75" and p["ref_score"] == pytest.approx(c1_score(rows), rel=1e-9)
    rows = rows_for({"R8|V_mesh|MED": 0.020, "R7|V_mesh|MED": 0.0240})                              # a gap of 0.4 > 0.3: the best score wins
    M, _ = S.context_matrix(rows, "gt", "B", PURE)
    p = S.procedure(M, R.Stats(M, 200), PURE)
    assert set(p["chosen_per_fold"].values()) == {"R8|V_mesh|MED"} and p["score"] == pytest.approx(2.0)
    rows = rows_for({"R7|V_close|MED": 0.0200, "R7|V_close|MED|w0.75": 0.0})                      # a name that is not a candidate is ignored
    M, _ = S.context_matrix(rows, "gt", "B", PURE)
    assert S.procedure(M, R.Stats(M, 200), PURE)["insample_choice"] == "R7|V_close|MED"


def test_sil_and_the_blend_enter_the_rule_only_through_their_plan_position():
    rows = rows_for({"R8|V_mesh|SIL": 0.01})                                                          # only R8|V_mesh|SIL is good: it is chosen (a blend with plane closing at 0.75 is worse than 1 %)
    M, _ = S.context_matrix(rows, "gt", "B", PURE)
    assert S.procedure(M, R.Stats(M, 200), PURE)["insample_choice"] == "R8|V_mesh|SIL"


# ------------------------------------------------------------------------------------------------------------------------------ the verdict
def test_the_verdict_labels_and_side_conditions_of_0_8():
    ok = dict(signed={"ip": 1.0, "v3b": -2.0}, chain_diff=0.5)
    assert S.verdict(-1.2, -2.5, -0.4, **ok)["label"] == "CANDIDATE"
    v = S.verdict(-1.2, -2.5, 0.2, **ok)
    assert v["label"] == "NULL" and not v["improves"] and not v["improves_but_side_condition_failed"]
    v = S.verdict(-1.2, -2.5, -0.4, signed={"ip": 3.5, "v3b": 0.0}, chain_diff=0.5)                    # improves, bias fails: NULL by the letter of 0.8, annotated
    assert v["label"] == "NULL" and v["improves_but_side_condition_failed"] and v["improves"] and not v["bias_ok"] and v["chain_ok"] and len(v["failed"]) == 1
    v = S.verdict(-1.2, -2.5, -0.4, signed=ok["signed"], chain_diff=1.5)                               # improves, the chain's masks are worse than C1 by more than 1.0 point
    assert v["label"] == "NULL" and v["improves_but_side_condition_failed"] and not v["chain_ok"]
    assert S.verdict(-1.2, -2.5, -0.4, signed={"ip": 3.0, "v3b": -3.0}, chain_diff=1.0)["label"] == "CANDIDATE"          # the limits are inclusive: +-3 % and 1.0 point
    assert S.verdict(-1.2, -2.5, -0.4, signed={"ip": 3.01, "v3b": 0.0}, chain_diff=1.0)["label"] == "NULL"
    assert S.verdict(-1.2, -2.5, -0.4, signed=ok["signed"], chain_diff=1.01)["label"] == "NULL"
    assert S.verdict(-1.2, -2.5, -0.4, signed=ok["signed"], chain_diff=None)["label"] == "NULL"
    assert S.verdict(0.8, 0.3, 1.4, **ok)["label"] == "WORSE"
    assert S.verdict(0.0, 0.0, 0.0, **ok)["label"] == "NULL" and S.verdict(0.2, -0.1, 0.5, **ok)["label"] == "NULL"
    assert S.verdict(float("nan"), -1.0, 1.0, **ok)["label"] == "UNDEFINED"
    assert S.BIAS_ABS == 3.0 and S.CHAIN_LIMIT == 1.0


# ------------------------------------------------------------------------------------------------------------------------------ the whole analysis
def analyse(rows, vsil_ok=True):
    return S.analyse(rows, vsil_ok, B=200, tables=False)


def test_a_clear_improvement_on_both_mask_sources_is_a_candidate():
    rows = rows_for({"R8|V_mesh|MED": 0.01, "R7|V_mesh|MED": 0.02})
    res = analyse(rows)
    v = res["verdict"]
    assert v["label"] == "CANDIDATE" and v["chosen_on_gt"] == "R8|V_mesh|MED" and v["diff_hi"] < 0 and v["bias_ok"] and v["chain_ok"]       # 1.0 against 2.0: the gap exceeds 0.3, R8 wins
    assert v["c1_score"] == pytest.approx(c1_score(rows), rel=1e-9) and v["score"] == pytest.approx(1.0) and v["diff"] == pytest.approx(1.0 - c1_score(rows))
    assert v["chain"]["diff"] == pytest.approx(1.0 - c1_score(rows), rel=1e-6)
    assert set(res["contexts"]) >= {"gt/B/all46/all", "gt/B/all46/ge20", "gt/B/without6/all", "sam/B/all46/all"} and "gt/NP/all46/all" not in res["contexts"]       # the context without rows is recorded as an error, not as a result
    assert "gt/NP/all46/all" in res["errors"]
    assert S.flat_procedures(res).shape[0] == len(res["contexts"])


def test_a_null_a_worse_arm_and_the_two_failed_side_conditions():
    gt = TK.make_rows()
    d = gt[gt["arm"].isin(["plane|stock", "carve|stock"])].pivot_table(index=["scene", "sensor"], columns="arm", values="volume_ml")
    vol = {(i, s): float(np.exp(0.75 * np.log(d.loc[(sc, s), "plane|stock"]) + 0.25 * np.log(d.loc[(sc, s), "carve|stock"]))) for i, sc in enumerate(sorted(d.index.get_level_values(0).unique())) for s in ("ip", "v3b")}
    fn = {n: (lambda true, i, s: vol[(i, s)]) for n in PURE}
    rows = pd.concat([TK.make_rows(arms=fn), TK.make_rows(arms=fn, masks="sam")], ignore_index=True)
    res = analyse(rows)
    assert res["verdict"]["label"] == "NULL" and res["verdict"]["diff"] == pytest.approx(0.0, abs=1e-9) and not res["verdict"]["improves_but_side_condition_failed"]
    worse = analyse(rows_for({}, default=0.30))
    assert worse["verdict"]["label"] == "WORSE" and worse["verdict"]["diff_lo"] > 0
    bias = analyse(rows_for({"R7|V_mesh|MED": 0.035}))                                                       # APE 3.5 beats C1's 6.15, but the signed median is +3.5 % > 3 %
    assert bias["verdict"]["improves"] and not bias["verdict"]["bias_ok"] and bias["verdict"]["label"] == "NULL" and bias["verdict"]["improves_but_side_condition_failed"]
    chain = analyse(rows_for({"R7|V_mesh|MED": 0.01}, chain_err={"R7|V_mesh|MED": 0.30}))                    # good on the GT masks, 30 % off with the chain's masks
    assert chain["verdict"]["improves"] and not chain["verdict"]["chain_ok"] and chain["verdict"]["chain"]["diff"] > 1.0 and chain["verdict"]["label"] == "NULL"


def test_the_pruned_composition_leaves_the_candidate_set():
    rows = rows_for({})
    res = S.analyse(rows, False, B=200, tables=False)
    assert res["n_candidates"] == 14 and res["verdict"]["context"].startswith("GT masks, rung B")


# ------------------------------------------------------------------------------------------------------------------------------ against the committed stage-1a tables (I5)
def test_the_context_matrix_reproduces_the_committed_q1_rows():
    ceil = REPO / "results" / "s3dfit" / "ceil"
    if not (ceil / "item_rows.csv").exists():
        pytest.skip("committed stage-1a rows not in the tree")
    rows = pd.read_csv(ceil / "item_rows.csv", low_memory=False)
    q1 = pd.read_csv(ceil / "q1_tables.csv", low_memory=False)
    q1 = q1[(q1["masks"] == "gt") & (q1["rung"] == "B") & (q1["set"] == "all46") & (q1["pop"] == "all")].set_index("config")
    from eval import s3dfit_ceil_score as CS
    arms = [a for a in CS.Q1_ARMS if a in set(rows["arm"])]
    M, info = S.context_matrix(rows, "gt", "B", [], extra=arms)
    assert info["items"] == 46 and len(M.meta) == 92
    n = 0
    for a in arms:
        if a not in M.name_idx or a not in q1.index:
            continue
        j = M.name_idx[a]
        tol = 1e-6 if a in ("plane|stock", "blend|w0.75") else 1e-9                                           # the blends are recomputed from v_plane and v_carve (10 significant digits in the rows), as the earlier scorer does
        for s in ("ip", "v3b"):
            assert float(np.median(M.ape[M.sensor == s, j])) == pytest.approx(float(q1.loc[a, f"median_{s}"]), abs=tol)
            assert float(np.median(M.sg[M.sensor == s, j])) == pytest.approx(float(q1.loc[a, f"signed_{s}"]), abs=tol)
        n += 1
    assert n >= 10


# ------------------------------------------------------------------------------------------------------------------------------ A3 item 6: the calibration read-out, A3 item 4: the height read-out
def test_the_calibration_divides_by_the_median_ratio_of_the_other_categories():
    ks = (1.1, 1.2, 1.3)
    rows = TK.make_rows(n_cat=3, per_cat=2, arms={"A|x": lambda true, i, s: true * (ks[i // 2] if s == "ip" else 1.5)})
    M, _ = S.context_matrix(rows, "gt", "B", [], extra=["A|x"])
    Mc, info = S.calibrated_matrix(M)
    j = Mc.name_idx["A|x"]
    for cat, want in (("cat0", abs(1.1 / 1.25 - 1) * 100), ("cat1", 0.0), ("cat2", abs(1.3 / 1.15 - 1) * 100)):         # b of a held-out category = the median over the OTHER categories' items: 1.25, 1.2, 1.15
        m = (M.cat == cat) & (M.sensor == "ip")
        assert np.allclose(Mc.ape[m, j], want, atol=1e-9), cat
    assert np.allclose(Mc.ape[M.sensor == "v3b", j], 0.0, atol=1e-9)                                              # one factor per sensor: 1.5 under v3b is removed exactly
    assert info["factors_all_items"]["ip"]["A|x"] == pytest.approx(1.2) and info["factors_all_items"]["v3b"]["A|x"] == pytest.approx(1.5)
    assert not np.allclose(Mc.ape[(M.cat == "cat0") & (M.sensor == "ip"), j], abs(1.1 / 1.2 - 1) * 100)           # the held-out category is NOT in its own factor (with it b would be 1.2)
    assert np.allclose(Mc.true, M.true) and set(Mc.names) == set(M.names)                                          # the same arms and rows


def test_an_arm_that_is_k_times_the_truth_scores_zero_after_the_calibration():
    rows = TK.make_rows(arms={"A|x": lambda true, i, s: true * 1.3})
    M, _ = S.context_matrix(rows, "gt", "B", [], extra=["A|x"])
    t = S.calibrated_table(M, 200, set())
    r = t[t["config"] == "A|x"].iloc[0]
    assert r["score"] == pytest.approx(0.0, abs=1e-9) and r["median_ip"] == pytest.approx(0.0, abs=1e-9) and r["table"] == "calibrated (read-out)" and r["b_ip"] == pytest.approx(1.3) and r["b_v3b"] == pytest.approx(1.3)
    plain = S.table(M, R.Stats(M, 200), set())
    assert plain[plain["config"] == "A|x"].iloc[0]["score"] == pytest.approx(30.0) and plain["table"].eq("plain").all()


def test_the_plain_tables_are_unchanged_by_the_read_out_and_it_covers_every_arm():
    rows = rows_for({"R8|V_mesh|MED": 0.01})
    M, _ = S.context_matrix(rows, "gt", "B", PURE)
    V0, ape0 = M.V.copy(), M.ape.copy()
    st, cand = R.Stats(M, 200), set(S.cand_names(True))
    t0 = S.table(M, st, cand)
    S.calibrated_table(M, 200, cand)
    pd.testing.assert_frame_equal(t0, S.table(M, st, cand))
    assert np.array_equal(V0, M.V) and np.array_equal(ape0, M.ape)
    res = S.analyse(rows, True, B=200, tables=True)
    assert set(res["tables_calibrated"]) == set(res["tables"]) and all((t["table"] == "calibrated (read-out)").all() for t in res["tables_calibrated"].values())
    tc, tp = res["tables_calibrated"]["gt/B/all46/all"], res["tables"]["gt/B/all46/all"]
    assert set(tc["config"]) == set(tp["config"]) >= {"blend|w0.75", "plane|stock", "stock|stock", "E0i|V_close|MED", "R7|V_mesh|SIL", "R7|V_mesh|SIL|w0.75"}       # C1, C2, R0, E0i, pure and blended arms: all alike
    assert "verdict" in res and res["verdict"]["label"] in ("CANDIDATE", "NULL", "WORSE")                           # the verdict belongs to the plain arms; the read-out has none
    assert tc[tc["config"] == "plane|stock"].iloc[0]["b_ip"] == pytest.approx(1.0, abs=0.1)


def test_the_height_readout_of_the_true_fit():
    rows = []
    for i in range(6):
        for sensor, ratio in (("ip", 0.97), ("v3b", 0.94)):
            for fit in ("R7", "R8"):
                for seed, dr in ((0, -0.01), (1, 0.0), (2, 0.01)):
                    rows.append({"masks": "gt", "rung": "B", "sensor": sensor, "scene": f"s99000{i}", "fit": fit, "seed": seed, "h_ratio": ratio + dr, "h_true_mm": 40.0})
    meta = pd.DataFrame({"scene": [f"s99000{i}" for i in range(6)], "category": [f"cat{i // 2}" for i in range(6)]})
    t = S.height_readout(pd.DataFrame(rows), meta, B=200)
    g = lambda sensor, fit, q: t[(t["sensor"] == sensor) & (t["fit"] == fit) & (t["quantity"] == q)].iloc[0]       # noqa: E731
    assert g("ip", "R8", "diff_pct")["median"] == pytest.approx(-3.0) and g("ip", "R8", "diff_mm")["median"] == pytest.approx(-1.2) and g("ip", "R8", "h_fit_mm")["median"] == pytest.approx(38.8)
    assert g("v3b", "R7", "diff_pct")["median"] == pytest.approx(-6.0) and g("v3b", "R7", "diff_mm")["median"] == pytest.approx(-2.4) and g("v3b", "R7", "h_true_mm")["median"] == pytest.approx(40.0) and g("v3b", "R7", "h_true_mm")["n"] == 6
    assert set(t["fit"]) == {"R7", "R8"} and set(t["quantity"]) == {"h_true_mm", "h_fit_mm", "diff_mm", "diff_pct"} and {"median_lo", "median_hi"} <= set(t.columns)
