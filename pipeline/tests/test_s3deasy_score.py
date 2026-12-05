"""The scorer of docs/S3D_EASY.md (eval.s3deasy_score) on SYNTHETIC rows whose errors the tests dictate: the verdict of 0.6 at its boundaries, the rule of 0.7 (guards, plan order, leave-one-category-out), the blends
and their 1 mL floor, the worse-sensor score, the pairing of items, the class / category tables, the writers, and the reproduction of the committed stage-1 numbers from the real round-1 rows."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import s3deasy_rows_synth as SR  # noqa: E402

from eval import s3deasy_rows as RW  # noqa: E402
from eval import s3deasy_score as SC  # noqa: E402
from eval import voldial_r2a as R  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
ALT = lambda a, b: (lambda i, s, m: a if i % 2 == 0 else b)                        # noqa: E731  alternating errors: the signed median is the mean of the two (0 for +x / -x)


def prim(rows, B=300):
    return SC.analyse_context(rows, "gt", "B", "all46", "all", B)


# ---------------------------------------------------------------------------------------------------------------- the verdict at its boundaries
@pytest.mark.parametrize("diff,lo,hi,signed,chain,label", [
    (-3.0, -5.0, -0.01, {"ip": 1.9, "v3b": -1.9}, 0.99, "CANDIDATE"),
    (-3.0, -5.0, -1e-12, {"ip": 0.0, "v3b": 0.0}, 0.0, "CANDIDATE"),                  # the upper end just below 0: excludes 0
    (-3.0, -5.0, 0.0, {"ip": 0.0, "v3b": 0.0}, 0.0, "NULL"),                           # the upper end at 0: the interval includes 0
    (3.0, 0.0, 5.0, {"ip": 0.0, "v3b": 0.0}, 0.0, "NULL"),                             # the lower end at 0
    (3.0, 1e-12, 5.0, {"ip": 0.0, "v3b": 0.0}, 0.0, "WORSE"),
    (0.0, -1.0, 1.0, {"ip": 0.0, "v3b": 0.0}, 0.0, "NULL"),
    (-3.0, -5.0, -0.5, {"ip": 2.0, "v3b": -2.0}, 1.0, "CANDIDATE"),                    # the signed median of exactly 2 and the chain difference of exactly 1.0 pass
    (-3.0, -5.0, -0.5, {"ip": 2.0001, "v3b": 0.0}, 0.0, "IMPROVES, NOT A CANDIDATE"),
    (-3.0, -5.0, -0.5, {"ip": 0.0, "v3b": -2.0001}, 0.0, "IMPROVES, NOT A CANDIDATE"),   # either sensor
    (-3.0, -5.0, -0.5, {"ip": 0.0, "v3b": 0.0}, 1.0001, "IMPROVES, NOT A CANDIDATE"),
    (-3.0, -5.0, -0.5, {"ip": 0.0, "v3b": 0.0}, None, "IMPROVES, NOT A CANDIDATE"),    # the chain condition not evaluated
    (3.0, 1.0, 5.0, {"ip": 9.0, "v3b": 0.0}, 9.0, "WORSE"),                            # a failed side condition does not soften WORSE ...
    (0.0, -1.0, 1.0, {"ip": 9.0, "v3b": 0.0}, 9.0, "NULL"),                            # ... or NULL
    (float("nan"), float("nan"), float("nan"), {"ip": 0.0, "v3b": 0.0}, 0.0, "UNDEFINED"),
])
def test_verdict_labels_at_the_boundaries(diff, lo, hi, signed, chain, label):
    v = SC.verdict(diff, lo, hi, signed, chain)
    assert v["label"] == label
    assert v["improves"] == (hi < 0 if np.isfinite(hi) else False) and v["wrong_side"] == (lo > 0 if np.isfinite(lo) else False)


def test_verdict_reports_which_side_condition_failed():
    v = SC.verdict(-3.0, -5.0, -0.5, {"ip": 3.0, "v3b": 0.0}, 2.0)
    assert v["label"] == "IMPROVES, NOT A CANDIDATE" and not v["c2"] and not v["c3"] and len(v["failed"]) == 2
    assert SC.verdict(-3.0, -5.0, -0.5, {"ip": 0.0, "v3b": 0.0}, 0.5)["failed"] == []


# ---------------------------------------------------------------------------------------------------------------- the candidates, the plan order, the blends
def test_sixteen_candidates_in_plan_order_with_changed_constants_one_and_two():
    names = SC.cand_names()
    assert len(names) == 16 and names[:4] == ["S_ext", "S_fuse", "S_mid", "S_hid"]
    assert names[4:8] == ["S_ext|w0.75", "S_fuse|w0.75", "S_mid|w0.75", "S_hid|w0.75"] and names[8:12][0] == "S_ext|w0.5" and names[12:][0] == "S_ext|w0.25"
    M, _ = SC.build_matrix(SR.make_rows(), "gt", "B")
    ch = {c["name"]: (c["changes"], c["dist"], c["order"]) for c in M.cfgs}
    assert all(ch[n][0] == 1 and ch[n][1] == 0 for n in names[:4]) and all(ch[n][0] == 2 and ch[n][1] == 0 for n in names[4:])
    assert [ch[n][2] for n in names] == list(range(16))
    for ref in ("S_raw", "f", "f|w0.75", "f|w0.5", "f|w0.25"):
        assert ref in M.name_idx and ref not in SC.PLAN                                 # references are in the matrix, never candidates
    assert not [n for n in M.name_idx if n.startswith("S_raw|")]                        # no blend of S_raw is formed (0.9.5)
    assert SC.cand_mask(M).sum() == 16


def test_blends_are_the_log_blend_with_the_weight_on_plane_closing_and_the_one_ml_floor():
    rows = SR.make_rows(vols=[100.0] * 32, err={"S_ext": lambda i, s, m: 0.5 / 100.0 - 1.0})        # S_ext = 0.5 mL for every item, plane = 110 mL
    M, _ = SC.build_matrix(rows, "gt", "B")
    plane = M.V[:, M.name_idx["plane|stock"]]
    assert np.allclose(M.V[:, M.name_idx["S_ext"]], 0.5)
    for w in (0.25, 0.5, 0.75):
        expect = np.exp(w * np.log(plane) + (1 - w) * np.log(1.0))                       # the floor lifts 0.5 mL to 1 mL
        assert np.allclose(M.V[:, M.name_idx[f"S_ext|w{w:g}"]], expect, rtol=1e-12)
        assert not np.allclose(M.V[:, M.name_idx[f"S_ext|w{w:g}"]], np.exp(w * np.log(plane) + (1 - w) * np.log(0.5)), rtol=1e-6)
    b = M.V[:, M.name_idx["S_fuse|w0.75"]]
    assert np.allclose(b, np.exp(0.75 * np.log(plane) + 0.25 * np.log(M.V[:, M.name_idx["S_fuse"]])))   # w is the weight on plane closing: w0.75 is closer to plane than to the arm
    assert np.all(np.abs(np.log(b / plane)) < np.abs(np.log(b / M.V[:, M.name_idx["S_fuse"]])) + 1e-12)


def test_the_baselines_are_those_of_the_round_one_rows():
    rows = SR.make_rows()
    M, _ = SC.build_matrix(rows, "gt", "B")
    t = rows[(rows["masks"] == "gt") & (rows["rung"] == "B") & (rows["arm"] == "stock|stock")].sort_values(R.KEY)
    assert np.allclose(M.V[:, M.name_idx["stock|stock"]], t["v_stock"]) and np.allclose(M.V[:, M.name_idx["plane|stock"]], t["v_plane"]) and np.allclose(M.V[:, M.name_idx["carve|stock"]], t["v_carve"])
    assert np.allclose(M.V[:, M.name_idx["blend|w0.75"]], np.exp(0.75 * np.log(t["v_plane"]) + 0.25 * np.log(t["v_carve"])))


# ---------------------------------------------------------------------------------------------------------------- pairing and the score
def test_an_item_missing_one_arm_under_one_sensor_leaves_the_context_under_both_sensors():
    rows = SR.make_rows()
    n0 = len(SC.build_matrix(rows, "gt", "B")[0].true)
    m = (rows["scene"] == "sY010") & (rows["arm"] == "S_hid") & (rows["sensor"] == "v3b") & (rows["masks"] == "gt")
    rows.loc[m, "volume_ml"] = np.nan
    M, info = SC.build_matrix(rows, "gt", "B")
    assert len(M.true) == n0 - 2 and "sY010" not in set(M.meta["scene"]) and info["items"] - info["items_kept"] == 1
    assert len(SC.build_matrix(rows, "sam", "B")[0].true) == n0                      # another context is not touched


def test_the_score_is_the_worse_sensors_median():
    rows = SR.make_rows(err={"S_ext": lambda i, s, m: 0.05 if s == "ip" else 0.09})
    M, _ = SC.build_matrix(rows, "gt", "B")
    st = R.Stats(M, B=200)
    r = R.score_summary(M, st, M.name_idx["S_ext"])
    assert r["median_ip"] == pytest.approx(5.0) and r["median_v3b"] == pytest.approx(9.0) and r["score"] == pytest.approx(9.0)
    t = SC.table(M, st).set_index("config")
    assert t.loc["S_ext", "score"] == pytest.approx(9.0) and t.loc["S_ext", "d_plane"] == pytest.approx(9.0 - 10.0)


# ---------------------------------------------------------------------------------------------------------------- the rule and the verdict end to end
def test_exact_arms_on_both_mask_sources_give_a_candidate_and_the_rule_picks_the_first_of_the_plan():
    res = SC.run(SR.make_rows(), B=300)
    v = res["verdict"]
    assert v["label"] == "CANDIDATE" and v["chosen_on_gt"] == "S_ext" and v["diff"] == pytest.approx(-10.0) and v["diff_hi"] < 0 and v["c1"] and v["c2"] and v["c3"]
    assert v["chain"]["config"] == "S_ext" and v["chain"]["diff"] == pytest.approx(-10.0) and v["folds_no_candidate"] == 0
    assert res["contexts"][SC.PRIMARY]["selection"]["insample_guarded"] == "S_ext"


def test_two_arms_swapped_would_change_the_choice():
    """S_ext is biased by +20 % (signed median 20: it fails G1), S_fuse is exact: the rule picks S_fuse, in sample and in every fold; with the guards off it still does (score 20 against 0)."""
    rows = SR.make_rows(err={"S_ext": lambda i, s, m: 0.20})
    sel = prim(rows)["selection"]
    assert sel["insample_guarded"] == "S_fuse" and sel["insample_unguarded"] == "S_fuse" and "S_ext" not in sel["admissible"]
    assert set(sel["loco"]["chosen"].values()) == {"S_fuse"}


def test_arms_that_equal_plane_closing_give_null():
    rows = SR.make_rows(err={"plane|stock": ALT(0.10, -0.10), **{a: ALT(0.10, -0.10) for a in SR.ARMS_S}})
    v = SC.run(rows, B=300)["verdict"]
    assert v["label"] == "NULL" and v["diff"] == pytest.approx(0.0) and v["diff_lo"] == pytest.approx(0.0) and v["diff_hi"] == pytest.approx(0.0) and v["chosen_on_gt"] == "S_ext"


def test_arms_that_are_worse_than_plane_closing_give_worse_also_through_the_fallback():
    bad = {"plane|stock": ALT(0.05, -0.05), **{a: ALT(0.30, -0.30) for a in SR.ARMS_S}}                  # the arms pass G1 (signed median 0) and are 30 % off; plane closing is 5 % off
    r = SC.run(SR.make_rows(err=bad), B=300)
    assert r["verdict"]["label"] == "WORSE" and r["verdict"]["diff"] > 0 and r["verdict"]["diff_lo"] > 0
    biased = {"plane|stock": ALT(0.05, -0.05), **{a: (lambda i, s, m: 0.30) for a in SR.ARMS_S}}         # biased arms fail G1 in every fold: the shipped gate (+40 %) is applied there, the procedure is worse
    r2 = SC.run(SR.make_rows(err=biased), B=300)
    assert r2["verdict"]["label"] == "WORSE" and r2["verdict"]["folds_no_candidate"] == r2["verdict"]["folds"] == 8
    assert r2["contexts"][SC.PRIMARY]["selection"]["loco_unguarded"]["folds_no_candidate"] == 0       # the read-out with the guards off applies a candidate in every fold


def test_the_chain_mask_condition_decides_between_candidate_and_not_a_candidate():
    err = {a: (lambda i, s, m: 0.0 if m == "gt" else (0.30 if i % 2 == 0 else -0.30)) for a in SR.ARMS_S}
    err["plane|stock"] = lambda i, s, m: 0.10
    v = SC.run(SR.make_rows(err=err), B=300)["verdict"]
    assert v["c1"] and v["c2"] and not v["c3"] and v["label"] == "IMPROVES, NOT A CANDIDATE" and v["chain"]["diff"] == pytest.approx(30.0 - 10.0)


def test_every_context_is_analysed_with_and_without_the_flagged_scenes_and_the_tables_are_written(tmp_path):
    rows = SR.make_rows(flagged=("sY000", "sY010", "sY020"), contexts=(("gt", "B"), ("sam", "B"), ("gt", "P"), ("gt", "NP")))
    res = SC.run(rows, B=200)
    assert {(k[2], k[3]) for k in res["contexts"]} == {("all46", "all"), ("all46", "ge20"), ("without6", "all"), ("without6", "ge20")}
    assert res["contexts"][("gt", "B", "all46", "all")]["n_ip"] == 32 and res["contexts"][("gt", "B", "without6", "all")]["n_ip"] == 29
    assert {"gt/B", "gt/P", "gt/NP", "sam/B"} == set(res["fixed_arm"]) and set(res["class_tables"]) == {"convex", "concave"}
    assert len(res["category_table"]) == 8 and {"plane|stock", "S_ext", "f"} <= set(res["category_table"].columns)
    md = SC.markdown(res)
    assert "## Verdict (0.6)" in md and "**CANDIDATE**" in md and "convex items" in md and "Per category" in md
    rows.to_csv(tmp_path / "rows.csv", index=False)
    assert SC.main(["--rows", str(tmp_path / "rows.csv"), "--out", str(tmp_path / "out"), "--B", "200"]) == 0
    s = json.loads((tmp_path / "out" / "summary.json").read_text())
    assert s["verdict"]["label"] == "CANDIDATE" and (tmp_path / "out" / "tables.csv").exists() and (tmp_path / "out" / "report.md").exists()


# ---------------------------------------------------------------------------------------------------------------- the committed numbers, from the real round-1 rows
def test_the_real_round_one_rows_reproduce_the_committed_baselines_and_oracles():
    items_csv, ceil_csv = REPO / "results/voldial/round1/r1_items.csv", REPO / "results/s3deasy/ceiling/ceiling.csv"
    if not (items_csv.exists() and ceil_csv.exists()):
        pytest.skip("round-1 rows or the committed ceiling are not available")
    items = pd.read_csv(items_csv, low_memory=False)
    split = RW.load_split(REPO / "results/voldial/easy_split_v2.tsv")
    r1 = RW.r1_frame(items)
    assert (r1[(r1["masks"] == "gt") & (r1["rung"] == "B")].groupby("sensor").size() == 46).all() and (r1[(r1["masks"] == "sam") & (r1["rung"] == "B")].groupby("sensor").size() == 46).all()
    rows, checks = RW.build_rows(r1, RW.scene_table(split), [], [], items)
    assert checks["category_mismatch"] == 0 and checks["named_food_rows"] > 0                   # rows named food exist, and every row has its scene's category
    M, info = SC.build_matrix(rows, "gt", "B", need=())
    st = R.Stats(M, B=10_000)
    t = SC.table(M, st).set_index("config")
    ref = pd.read_csv(ceil_csv)
    ref = ref[(ref["capture"] == "T0") & (ref["rung"] == "B") & (ref["set"] == "all46") & (ref["pop"] == "all")].set_index("config")
    for name in ("plane|stock", "blend|w0.75", "stock|stock", "carve|stock", "O_hid1", "O_hid2", "O_plane"):
        for col in ("score", "score_lo", "score_hi", "median_ip", "median_v3b", "signed_ip", "signed_v3b", "d_plane", "d_plane_lo", "d_plane_hi"):
            assert t.loc[name, col] == pytest.approx(ref.loc[name, col], abs=1e-7), (name, col)          # the committed csv has 10 significant digits
    # the category of every SAM-mask row is its scene's, including the rows the pipeline named food
    sam = rows[(rows["masks"] == "sam") & (rows["arm"] == "stock|stock")]
    sc = dict(zip(split["scene_id"], split["category"]))
    assert (sam["category"] == sam["scene"].map(sc)).all() and (sam["category"] != "food").all()


def test_a_read_out_context_that_fails_is_reported_and_the_primary_context_never_is_skipped(monkeypatch):
    real = SC.analyse_context

    def flaky(rows, masks, rung, set_name, pop, B):
        if (masks, rung) == ("gt", "P"):
            raise RuntimeError("boom")
        return real(rows, masks, rung, set_name, pop, B)
    monkeypatch.setattr(SC, "analyse_context", flaky)
    rows = SR.make_rows(contexts=(("gt", "B"), ("sam", "B"), ("gt", "P")))
    res = SC.run(rows, B=100)
    assert set(res["errors"]) == {f"gt/P/{s}/{p}" for s in SC.SETS for p in SC.POPS} and res["verdict"]["label"] == "CANDIDATE"
    assert "could not be analysed" in SC.markdown(res)

    def broken(rows, masks, rung, set_name, pop, B):
        raise RuntimeError("primary")
    monkeypatch.setattr(SC, "analyse_context", broken)
    with pytest.raises(RuntimeError):
        SC.run(rows, B=100)
