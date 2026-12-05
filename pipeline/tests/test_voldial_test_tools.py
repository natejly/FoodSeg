"""Tests of the small tools around the A7 scorer: the real-cell table (voldial_test_real), the identity check of the restricted F7 spec (voldial_test_idcheck) and the dry check of the TEST / new-DEV cells files (voldial_test_inputs).
Synthetic data except for the committed inputs of results/voldial/test/inputs (skipped when absent)."""
from __future__ import annotations

import copy
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from eval import voldial_test as VT
from tools import voldial_test_idcheck as IDC
from tools import voldial_test_inputs as INP
from tools import voldial_test_real as REAL

ROOT = Path(__file__).resolve().parents[2]
FROZEN = ROOT / "results" / "voldial" / "frozen.json"


def test_real_arms_follow_the_frozen_definitions():
    frozen = VT.load_frozen(FROZEN)
    fr = pd.DataFrame({"true_vol_ml": [100.0, 200.0], "v_stock": [110.0, 190.0], "v_carve": [110.0, 190.0], "v_plane": [90.0, 220.0], "h_on_carve_d8m8_ml": [95.0, 205.0], "h_only_d2m1_ml": [80.0, 230.0]})
    out = REAL.arms_on_real(fr, frozen)
    assert set(out) == {"C1", "C2", "C3", "C4", "C5", "R0", "R1"}
    assert out["R0"]["signed_pct"] == pytest.approx([10.0, -5.0])
    assert out["C2"]["signed_pct"] == pytest.approx([-10.0, 10.0])
    assert out["C3"]["volume_ml"] == pytest.approx([np.sqrt(90 * 110), np.sqrt(220 * 190)])
    assert out["C1"]["volume_ml"] == pytest.approx([np.exp(0.75 * np.log(90) + 0.25 * np.log(110)), np.exp(0.75 * np.log(220) + 0.25 * np.log(190))])
    assert out["C4"]["volume_ml"] == pytest.approx([np.exp(0.75 * np.log(90) + 0.25 * np.log(95)), np.exp(0.75 * np.log(220) + 0.25 * np.log(205))])
    assert out["C5"]["volume_ml"] == pytest.approx([np.exp(0.75 * np.log(90) + 0.25 * np.log(80)), np.exp(0.75 * np.log(220) + 0.25 * np.log(230))])
    gate = np.array(out["R0"]["ape_pct"])
    for aid, o in out.items():
        assert o["worst_excess_over_gate_points"] == pytest.approx(float((np.array(o["ape_pct"]) - gate).max()))
        assert o["g3_pass"] == (o["worst_excess_over_gate_points"] <= REAL.G3_POINTS + 1e-12)
        assert o["worst_ape_pct"] == pytest.approx(max(o["ape_pct"])) and o["mean_ape_pct"] == pytest.approx(np.mean(o["ape_pct"]))
    assert out["R0"]["g3_pass"] and out["R0"]["worst_excess_over_gate_points"] == 0.0


def test_real_arms_missing_f7_column_is_an_error():
    frozen = VT.load_frozen(FROZEN)
    fr = pd.DataFrame({"true_vol_ml": [100.0], "v_stock": [110.0], "v_carve": [110.0], "v_plane": [90.0]})
    with pytest.raises(KeyError):
        REAL.arms_on_real(fr, frozen)


def _rows(n=4, shift=0.0):
    return pd.DataFrame({"celltag": ["c1"] * n, "scene": [f"s{i}" for i in range(n)], "item_id": list(range(n)), "true_vol_ml": [10.0 + i for i in range(n)], "v_stock": [11.0 + i + shift for i in range(n)], "v_carve": [11.0 + i for i in range(n)],
                         "v_plane": [9.0 + i for i in range(n)], "h_on_carve_d8m8_ml": [10.0 + i for i in range(n)], "h_only_d2m1_ml": [9.5 + i for i in range(n)], "gate_used": [True] * n, "scored": [True] * n, "n_gt": [1] * n,
                         "name": ["a"] * n, "gt_id": list(range(n)), "split": ["DEV"] * n, "category": ["x"] * n})


def test_idcheck_passes_on_identical_rows_and_fails_on_a_drift():
    a = _rows()
    assert IDC.compare(a, a.copy(), 1e-6)["pass"]
    b = _rows(shift=1e-3)
    r = IDC.compare(b, a, 1e-6)
    assert not r["pass"] and any("v_stock" in p for p in r["problems"])
    assert IDC.compare(b, a, 1e-2)["pass"]


def test_idcheck_fails_on_missing_rows_and_missing_columns():
    a = _rows(4)
    a["scene"] = "s0"                                       # one cell, four items: dropping an item of a present cell is found
    r = IDC.compare(a.iloc[:3].copy(), a, 1e-6)
    assert not r["pass"] and r["only_old"] == 1
    b = _rows(4)                                            # four cells: a cell that is absent from the new rows is found through the expected-cell list
    r = IDC.compare(b.iloc[:3].copy(), b, 1e-6, expected_cells=[f"c1/s{i}" for i in range(4)])
    assert not r["pass"] and r["cells_missing"] == ["c1/s3"]
    r = IDC.compare(a.drop(columns=["h_only_d2m1_ml"]), a, 1e-6)
    assert not r["pass"] and any("h_only_d2m1_ml" in p for p in r["problems"])


@pytest.mark.skipif(not (ROOT / "results/voldial/test/inputs/cells_tst_gt.tsv").exists(), reason="inputs not built")
def test_dry_check_of_the_committed_inputs_and_its_failure_modes(tmp_path):
    import shutil
    d = ROOT / "results/voldial/test/inputs"
    work = tmp_path / "inputs"
    shutil.copytree(d, work)                                # check() writes inputs_check.json: never into the committed directory
    res = INP.check(work)
    assert res["ok"] and res["test_scenes"] == 28 and res["test_categories"] == 11 and res["tst_cells_total"] == 672
    assert res["files"]["tst_gt"]["cells_per_scene"] == {18: 28} and res["files"]["tst_sam"]["cells_per_scene"] == {6: 28}
    assert res["no_dev_scene_in_a_test_file"] and res["no_test_scene_in_a_dev_file"]
    # a DEV scene smuggled into a TEST cells file is found
    lines = (work / "cells_tst_gt.tsv").read_text().splitlines()
    dev_line = (d / "cells_idk_gt.tsv").read_text().splitlines()[0]
    (work / "cells_tst_gt.tsv").write_text("\n".join(lines + [dev_line]) + "\n")
    bad = INP.check(work)
    assert not bad["ok"] and not bad["no_dev_scene_in_a_test_file"]


def test_idcheck_numeric_flags_compare_as_numbers_not_as_text():
    a = _rows()
    b = a.copy()
    b["gt_id"] = b["gt_id"].astype(float)                    # 1 and 1.0 are the same id (the committed SAM rows hold floats)
    assert IDC.compare(a, b, 1e-6)["pass"]
    c = a.copy()
    c.loc[0, "gt_id"] = 99
    r = IDC.compare(c, a, 1e-6)
    assert not r["pass"] and any("gt_id" in p for p in r["problems"])


# ------------------------------------------------------------------------------------------------------------------------------ the category of a row is its scene's category, never its pipeline name
def _split_table():
    return pd.DataFrame({"category": ["apple", "apple", "kiwi"], "object": ["a1", "a2", "k1"], "scene_id": ["s1", "s2", "s3"], "split": ["DEV", "DEV", "TEST"]})


def test_check_scene_categories_accepts_rows_named_food_and_refuses_a_wrong_category():
    sp = _split_table()
    d = pd.DataFrame({"scene": ["s1", "s2"], "category": ["apple", "apple"], "name": ["food", "apple"]})      # the chain named a SAM-mask item `food`: the row is still that scene's item
    out = VT.check_scene_categories(d, sp, "DEV")
    assert out["scenes"] == 2 and out["categories"] == 1 and out["rows_named_food"] == 1
    bad = d.copy()
    bad.loc[0, "category"] = "food"
    with pytest.raises(ValueError, match="category"):
        VT.check_scene_categories(bad, sp, "DEV")
    with pytest.raises(ValueError, match="not in the split file"):
        VT.check_scene_categories(pd.DataFrame({"scene": ["s9"], "category": ["apple"], "name": ["apple"]}), sp, "DEV")
    with pytest.raises(ValueError, match="another split"):
        VT.check_scene_categories(d, sp, "TEST")


SAM_DEV = ROOT / "results/voldial/round2b/r2b_sam_items.csv"


@pytest.mark.skipif(not SAM_DEV.exists(), reason="committed DEV SAM rows absent")
def test_scorer_clusters_sam_rows_by_scene_category_not_by_name():
    frozen = VT.load_frozen(FROZEN)
    sp = VT.load_split_table(frozen["set"]["split_file"])
    rows = pd.read_csv(SAM_DEV, low_memory=False)
    assert (rows["name"].astype(str) == "food").sum() > 0                    # the committed SAM rows do contain items named `food`
    res = VT.score_items(rows, frozen, "DEV", B=200, pops=["all"], split_table=sp)
    ctx = next(c for c in res["contexts"] if (c["masks"], c["rung"], c["capture"], c["pop"]) == ("sam", "B", "T0", "all"))
    true_cats = rows[(rows["masks"] == "sam") & (rows["rung"] == "B") & (rows["capture"] == "T0") & (rows["scored"].astype(bool)) & (rows["n_gt"] == 1)]["category"].nunique()
    assert ctx["n_categories"] == true_cats and "food" not in set(rows["category"])
    assert res["counts"]["category_check"]["rows_named_food"] > 0
    bad = rows.copy()
    bad.loc[bad.index[0], "category"] = "food"
    with pytest.raises(ValueError, match="category"):
        VT.score_items(bad, frozen, "DEV", B=200, pops=["all"], split_table=sp)


def test_a7_numbers_check_tool_finds_no_mismatch_in_the_committed_files():
    from tools import voldial_a7_check as A7
    res = A7.check(ROOT)
    assert res["n_checks"] >= 64 and res["n_mismatch"] == 0, res["mismatches"]
    t2 = res["procedure_t2_t6"]["T2|all"]
    assert t2["ranked_all_rows_passing_g1_in_sample"] == 0 and t2["rule_with_guards_first_candidates_ranked_csv"] == []


# ------------------------------------------------------------------------------------------------------------------------------ the per-item export of the arm volumes (fixed schema, identical for DEV and TEST)
from tools import voldial_test_run as RUN  # noqa: E402


def _export_rows():
    recs = []
    for scene, vp, vc, vs, truth, hc, ho, name in (("s1", 90.0, 0.5, 110.0, 100.0, 95.0, 80.0, "food"), ("s2", 40.0, 44.0, 50.0, 42.0, 41.0, np.nan, "apple"), ("s3", 0.4, 0.2, 2.0, 1.5, 0.3, 0.9, "kiwi")):
        for cap in ("T0", "T2"):
            for sensor in ("ip", "v3b"):
                recs.append({"scene": scene, "capture": cap, "sensor": sensor, "rung": "B", "masks": "sam" if scene == "s1" else "gt", "knob": "stock", "split": "DEV", "scored": True, "n_gt": 1, "item_id": 7, "gt_id": 1,
                             "true_vol_ml": truth, "v_stock": vs, "v_carve": vc, "v_plane": vp, "h_on_carve_d8m8_ml": hc, "h_only_d2m1_ml": ho, "name": name,
                             "category": {"s1": "apple", "s2": "apple", "s3": "kiwi"}[scene]})
    return pd.DataFrame(recs)


def _export_split():
    return pd.DataFrame({"category": ["apple", "apple", "kiwi"], "object": ["mesh_a1", "mesh_a2", "mesh_k1"], "scene_id": ["s1", "s2", "s3"], "split": ["DEV", "DEV", "DEV"]})


def test_export_header_is_fixed_and_the_c1_column_is_the_blend_formula():
    frozen = VT.load_frozen(FROZEN)
    t = RUN.arm_volumes_table(_export_rows(), frozen, "DEV", _export_split())
    head = "scene,object,category,split,item_id,gt_id,capture,sensor,rung,masks,true_vol_ml,C1,C2,C3,C4,C5,R0,R1,RO_plane,RO_BL075,v_plane,v_carve,v_stock,item_name"
    assert ",".join(t.columns) == head == ",".join(RUN.export_columns(frozen))
    t0 = t[t["capture"] == "T0"]
    for _, r in t0.iterrows():
        assert r["C1"] == pytest.approx(np.exp(0.75 * np.log(max(r["v_plane"], 1.0)) + 0.25 * np.log(max(r["v_carve"], 1.0))), rel=1e-12, abs=0)
        assert r["C3"] == pytest.approx(np.exp(0.5 * np.log(max(r["v_plane"], 1.0)) + 0.5 * np.log(max(r["v_carve"], 1.0))), rel=1e-12, abs=0)
        assert r["C2"] == r["v_plane"] and r["R0"] == r["v_stock"] and r["R1"] == r["v_carve"]
    low = t0[t0["scene"] == "s3"].iloc[0]                                        # volumes below 1 mL are floored inside the blend
    assert low["C1"] == pytest.approx(np.exp(0.75 * np.log(1.0) + 0.25 * np.log(1.0)))


def test_export_arms_are_empty_where_not_defined_or_not_scorable_and_category_comes_from_the_scene():
    frozen = VT.load_frozen(FROZEN)
    t = RUN.arm_volumes_table(_export_rows(), frozen, "DEV", _export_split())
    t2 = t[t["capture"] == "T2"]
    assert t2[["C1", "C2", "C3", "C4", "C5", "R1"]].isna().all().all() and t2["R0"].notna().all() and t2["RO_plane"].notna().all() and t2["RO_BL075"].notna().all()
    t0 = t[t["capture"] == "T0"]
    assert t0[["RO_plane", "RO_BL075"]].isna().all().all()
    s2 = t0[t0["scene"] == "s2"]                                                 # no H_only volume: C5 is empty, the other arms of the item are kept
    assert s2["C5"].isna().all() and s2["C4"].notna().all() and s2["C1"].notna().all()
    s1 = t0[t0["scene"] == "s1"].iloc[0]                                         # the chain named the item `food`: category and object come from the scene
    assert s1["item_name"] == "food" and s1["category"] == "apple" and s1["object"] == "mesh_a1" and s1["split"] == "DEV" and s1["masks"] == "sam"
    bad = _export_rows()
    bad.loc[0, "category"] = "food"                                              # a row whose category is not its scene's category stops the export
    with pytest.raises(ValueError, match="category"):
        RUN.arm_volumes_table(bad, frozen, "DEV", _export_split())


DEV_PER_ITEM = ROOT / "results/voldial/test/dev_frozen_arms/per_item.csv"
DEV_EXPORT = ROOT / "results/voldial/test/dev_arm_volumes.csv"


@pytest.mark.skipif(not (DEV_PER_ITEM.exists() and DEV_EXPORT.exists()), reason="DEV files absent")
def test_committed_dev_export_agrees_with_the_scorers_per_item_table_and_the_objects_table():
    frozen = VT.load_frozen(FROZEN)
    ex = pd.read_csv(DEV_EXPORT)
    assert ",".join(ex.columns) == ",".join(RUN.export_columns(frozen)) and ex["scene"].nunique() == 46 and set(ex["split"]) == {"DEV"} and len(ex) == 46 * 24
    pi = pd.read_csv(DEV_PER_ITEM)
    pi = pi[(pi["pop"] == "all")]
    for (masks, rung, cap), g in pi.groupby(["masks", "rung", "capture"]):
        e = ex[(ex["masks"] == masks) & (ex["rung"] == rung) & (ex["capture"] == cap)].set_index(["sensor", "scene"])
        g = g.set_index(["sensor", "scene"])
        for aid in frozen["arms"]:
            if f"v_{aid}" in g.columns and g[f"v_{aid}"].notna().all():
                assert np.allclose(e.loc[g.index, aid].to_numpy(float), g[f"v_{aid}"].to_numpy(float), rtol=0, atol=1e-9), (masks, rung, cap, aid)
    eo = pd.read_csv(ROOT / "results/mf3d/easy_objects.tsv", sep="\t").set_index("sid")
    assert (ex["object"].to_numpy() == eo.loc[ex["scene"], "object"].to_numpy()).all() and (ex["category"].to_numpy() == eo.loc[ex["scene"], "category"].to_numpy()).all()
