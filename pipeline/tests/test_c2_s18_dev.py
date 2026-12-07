"""Tests of the S18 development-row builder (pipeline/eval/c2_s18_dev.py) on synthetic tables; every expected number is derived by hand in the comments."""
import numpy as np
import pandas as pd
import pytest

from eval import c2_s18 as S
from eval import c2_s18_dev as D

WHERE = {"label": "auto", "arm": "FROZEN1", "cap": "T2", "role": "scored"}


def kept_table():
    # plate s1: a found apple (gid 10) and a sauce that is no row; plate s2: rice (gid 11), chili (gid 12, chain calories absent) and a stray that is no row
    return pd.DataFrame({
        "scene": ["s1", "s1", "s2", "s2", "s2"], "item": [0, 1, 0, 1, 2], "is_row": [1, 0, 1, 1, 0], "gid": [10, np.nan, 11, 12, np.nan],
        "name": ["apple", "sauce", "rice", "chili, red", "stray"], "kind": ["solid", "pieces", "pile", "pieces", "single"],
        "kcal": [52.0, 30.0, 130.0, np.nan, 5.0], "mass_g": [100.0, 40.0, 100.0, np.nan, 8.0], "mass_volume_ml": [120.0, 40.0, 150.0, 20.0, 9.0],
        "v_stock": [100.0, 40.0, 100.0, 25.0, 8.0], "gate_path": ["carve", "plane", "plane", "carve", "carve"], "true_kcal": [50.0, np.nan, 128.0, 20.0, np.nan]})


VOL_T2C1 = [90.0, 40.0, 110.0, 25.0, 4.0]
K_T2C1 = [46.8, 30.0, 143.0, 0.0, 2.5]        # 52 * 90 / 100 ; sauce unchanged ; 130 * 110 / 100 ; absent chain value counts 0 ; 5 * 4 / 8


def inputs_table():
    rows = [("auto", "FROZEN1", "T2", "scored", "s1", 10, "apple_01", 95.0, 50.0, "False", 0, "apple"),
            ("auto", "FROZEN1", "T2", "scored", "s2", 11, "rice_02", 98.0, 128.0, "False", 0, "rice"),
            ("auto", "FROZEN1", "T2", "scored", "s2", 12, "chili_01", 21.0, 20.0, "True", 1, "chili, red"),
            ("auto", "ORN_T2", "T2", "scored", "s1", 10, "WRONG", 1.0, 1.0, "True", 7, "x"),          # another arm: ignored
            ("auto", "FROZEN1", "T2", "extra", "s2", 99, "EXTRA", 1.0, 1.0, "False", 8, "x"),          # not a scored row: ignored
            ("auto", "FROZEN1", "T2", "scored", "s3", 13, "other_03", 30.0, 60.0, "False", 0, "y")]    # a plate that is not in the kept table: unused
    return pd.DataFrame(rows, columns=["label", "arm", "cap", "role", "scene", "gid", "true_asset", "true_mass_g", "true_kcal", "mass_suspect", "pred_item", "pred_name"])


def built(kept=None, truth=None, **kw):
    kept = kept_table() if kept is None else kept
    t, nd = D.truth_table(inputs_table(), WHERE) if truth is None else truth
    return D.build_items("main", kept, kept["v_stock"], VOL_T2C1, K_T2C1, t, nd, **kw)


def test_truth_table_takes_only_the_scored_rows_of_the_arm():
    t, nd = D.truth_table(inputs_table(), WHERE)
    assert sorted(zip(t["scene"], t["gid"])) == [("s1", 10), ("s2", 11), ("s2", 12), ("s3", 13)] and nd == 0
    assert set(t["true_asset"]) == {"apple_01", "rice_02", "chili_01", "other_03"}                      # neither WRONG (arm ORN_T2) nor EXTRA (role extra)
    assert list(t.set_index("gid").loc[[10, 11, 12], "mass_suspect"]) == [0, 0, 1]
    with pytest.raises(D.BuilderError):
        D.truth_table(inputs_table().drop(columns=["cap"]), WHERE)                                       # a missing filter column stops


def test_truth_table_repeats_and_conflicts():
    d = inputs_table()
    t, nd = D.truth_table(pd.concat([d, d.iloc[[1]]], ignore_index=True), WHERE)                         # an identical repeat is dropped and counted
    assert len(t) == 4 and nd == 1
    conflict = d.iloc[[1]].assign(true_kcal=129.0)
    with pytest.raises(D.BuilderError):
        D.truth_table(pd.concat([d, conflict], ignore_index=True), WHERE)                                # the same (scene, gid) with different truth stops
    for bad in ("maybe", "2"):
        with pytest.raises(D.BuilderError):
            D.truth_table(d.assign(mass_suspect=bad), WHERE)


def test_flag_accepts_bool_numbers_and_strings():
    assert list(D._flag(pd.Series([True, False]))) == [1, 0]
    assert list(D._flag(pd.Series([1.0, 0.0, 1.0]))) == [1, 0, 1]
    assert list(D._flag(pd.Series(["True", "false", " 1 "]))) == [1, 0, 1]


def test_items_join_the_truth_of_found_items_only_and_keep_the_chain_values():
    items, rep = built()
    assert list(items.columns) == D.ITEM_COLS and not any(w in c for c in items.columns for w in ("ape", "err", "signed"))   # no error against the truth is computed here
    assert list(items["object_id"]) == ["apple_01", "", "rice_02", "chili_01", ""]
    assert list(items["true_mass_g"].fillna(-1)) == [95.0, -1, 98.0, 21.0, -1] and list(items["true_kcal"].fillna(-1)) == [50.0, -1, 128.0, 20.0, -1]
    assert list(items["mass_suspect"].fillna(-1).astype(int)) == [0, -1, 0, 1, -1]
    assert list(items["vol_R0"]) == [100.0, 40.0, 100.0, 25.0, 8.0] and list(items["vol_T2C1"]) == VOL_T2C1 and list(items["kcal_K_T2C1"]) == K_T2C1
    assert list(items["name"]) == ["apple", "sauce", "rice", "chili, red", "stray"] and list(items["gate_path"]) == ["carve", "plane", "plane", "carve", "carve"]
    assert items["kcal"].isna().tolist() == [False, False, False, True, False] and items["mass_g"].isna().tolist() == [False, False, False, True, False]
    assert (rep["n_kept"], rep["n_found"], rep["n_non_row"], rep["n_joined"], rep["n_truth_unused"], rep["n_asset_empty"], rep["n_mass_suspect_found"]) == (5, 3, 2, 3, 1, 0, 1)
    assert rep["max_rel_true_kcal"] == 0.0 and rep["n_chain_item_index_agrees"] == 3 and rep["n_final_name_agrees"] == 3


def test_the_join_is_by_key_not_by_position():
    kept = kept_table()
    perm = [3, 0, 4, 2, 1]
    shuffled = kept.iloc[perm].reset_index(drop=True)
    items, _ = D.build_items("main", shuffled, shuffled["v_stock"], np.array(VOL_T2C1)[perm], np.array(K_T2C1)[perm], D.truth_table(inputs_table(), WHERE)[0])
    ref, _ = built()
    pd.testing.assert_frame_equal(items.sort_values(["scene", "item"]).reset_index(drop=True), ref)


def test_a_found_item_without_truth_or_with_a_second_row_stops():
    t, nd = D.truth_table(inputs_table(), WHERE)
    with pytest.raises(D.BuilderError, match="no truth row"):
        built(truth=(t[t["gid"] != 12], 0))
    kept = kept_table()
    kept.loc[3, "gid"] = 11                                                                              # two found items with (s2, 11)
    with pytest.raises(D.BuilderError, match="one-to-one"):
        built(kept=kept)
    kept = kept_table()
    kept.loc[0, "gid"] = np.nan                                                                          # a found item without gid
    with pytest.raises(D.BuilderError, match="no gid"):
        built(kept=kept)


def test_an_empty_asset_is_counted_and_not_hidden():
    d = inputs_table()
    d.loc[1, "true_asset"] = np.nan
    t = D.truth_table(d, WHERE)
    items, rep = built(truth=t)
    assert rep["n_asset_empty"] == 1 and items.loc[2, "object_id"] == ""


def test_the_truth_calories_must_equal_the_kept_tables_to_1e_9():
    kept = kept_table()
    kept.loc[0, "true_kcal"] = 50.0 * (1 + 1e-12)
    assert built(kept=kept)[1]["max_rel_true_kcal"] < 1e-11
    kept.loc[0, "true_kcal"] = 50.0 * (1 + 1e-8)
    with pytest.raises(D.BuilderError, match="true_kcal"):
        built(kept=kept)
    kept.loc[0, "true_kcal"] = np.nan
    with pytest.raises(D.BuilderError, match="true_kcal"):
        built(kept=kept)


def scored_and_plates():
    scored = pd.DataFrame({"scene": ["s1", "s1", "s2", "s2"], "gid": [10, 14, 11, 12], "true_kcal": [50.0, 80.0, 128.0, 20.0], "found": [1, 0, 1, 1]})   # gid 14 of s1 was missed
    return scored, pd.DataFrame({"scene": ["s1", "s2"], "kcal_pop": [1, 0]})


def test_plate_total_includes_the_missed_items():
    scored, plates = scored_and_plates()
    p = D.build_plates("main", scored, plates)
    assert list(p.columns) == D.PLATE_COLS and list(p["T"]) == [130.0, 148.0] and list(p["kcal_pop"]) == [1, 0]        # 50 + 80 (missed one included) ; 128 + 20
    with pytest.raises(D.BuilderError, match="calorie population"):
        D.build_plates("main", scored.assign(true_kcal=[50.0, np.nan, 128.0, 20.0]), plates)             # a scored item without true calories on a plate of the population
    q = D.build_plates("main", scored.assign(true_kcal=[50.0, 80.0, np.nan, 20.0]), plates)              # ... on a plate outside it: T is empty there, nothing is made up
    assert list(q["T"].isna()) == [False, True] and q["T"][0] == 130.0
    with pytest.raises(D.BuilderError):
        D.build_plates("main", scored[scored["scene"] == "s1"], plates)                                  # a plate without scored items


def stage5_tables():
    i5 = pd.DataFrame({"root": ["main", "main", "val", "main"], "scene": ["s1", "s1", "s1", "s1"], "gid": [10, 14, 10, 10], "found": [1, 0, 1, 1],
                       "R0_v": [100.0, 0.0, 5.0, 7.0], "R0_k": [52.0, 0.0, 5.0, 7.0], "T2_C1_v": [90.0, 0.0, 5.0, 7.0], "T2_C1_k": [46.8, 0.0, 5.0, 7.0],
                       "path": ["K", "K", "K", "E"]})           # only the plates of the calorie population (s1); a missed item (found 0) is not compared; the val row and the path E row must not matter
    p5 = pd.DataFrame({"root": ["main", "val", "main"], "scene": ["s1", "s1", "s1"], "T": [130.0, 1.0, 130.0], "R0_P": [82.0, 1.0, 9.0], "T2_C1_P": [76.8, 1.0, 9.0], "path": ["K", "K", "E"]})
    return i5, p5          # plate s1: own = 52 + 30, path K under T2(C1) = 46.8 + 30


def check(i5, p5):
    items, _ = built()
    scored, plates = scored_and_plates()
    return D.check_stage5("main", items, D.build_plates("main", scored, plates), i5, p5)


def test_stage5_identity_passes_and_reports_the_counts():
    res = check(*stage5_tables())
    assert res["ok"] and res["n_found_items"] == 1 and res["n_plates"] == 1 and max(v for k, v in res.items() if k.startswith("max_rel")) < 1e-12


@pytest.mark.parametrize("table,col,factor,stops", [("i5", "T2_C1_v", 1 + 1e-6, True), ("i5", "T2_C1_v", 1 + 1e-12, False), ("i5", "T2_C1_k", 1 + 1e-6, True), ("i5", "R0_v", 1 + 1e-6, True),
                                                    ("i5", "R0_k", 1 + 1e-6, True), ("p5", "T", 1 + 1e-6, True), ("p5", "R0_P", 1 + 1e-6, True), ("p5", "T2_C1_P", 1 + 1e-6, True),
                                                    ("p5", "T2_C1_P", 1 + 1e-12, False)])
def test_stage5_identity_stops_on_a_difference_of_1e_6_and_not_on_1e_12(table, col, factor, stops):
    i5, p5 = stage5_tables()
    t = i5 if table == "i5" else p5
    t.loc[t.index[0], col] = t.loc[t.index[0], col] * factor
    if stops:
        with pytest.raises(D.BuilderError):
            check(i5, p5)
    else:
        assert check(i5, p5)["ok"]


def test_stage5_identity_stops_when_the_sets_differ():
    i5, p5 = stage5_tables()
    extra = i5.iloc[[0]].assign(gid=15)
    with pytest.raises(D.BuilderError, match="found items"):
        check(pd.concat([i5, extra], ignore_index=True), p5)
    with pytest.raises(D.BuilderError, match="plates"):
        check(i5, pd.concat([p5, p5.iloc[[0]].assign(scene="s9")], ignore_index=True))


def test_meta_check():
    items, _ = built()
    ok = {"s1:10": {"mesh": "apple_01"}, "s2:11": {"mesh": "rice_02"}}
    assert D.meta_check(items, ok) == {"n_checked": 2, "n_agree": 2, "n_absent_in_meta": 1}
    with pytest.raises(D.BuilderError, match="META"):
        D.meta_check(items, {"s1:10": {"mesh": "pear_09"}})


def test_tables_round_trip_through_the_scripts_own_loader(tmp_path):
    kept = kept_table()
    kept.loc[0, "v_stock"] = 0.1 + 0.2                                                                   # 0.30000000000000004: written with full precision
    items, _ = D.build_items("main", kept, kept["v_stock"], VOL_T2C1, K_T2C1, D.truth_table(inputs_table(), WHERE)[0])
    scored, plates = scored_and_plates()
    D.write_tables(tmp_path / "main", items, D.build_plates("main", scored, plates))
    back = S.read_items(tmp_path / "main" / "items.csv")                                                 # the script's reader and check_items accept the table
    assert "0.30000000000000004" in (tmp_path / "main" / "items.csv").read_text()                          # the writer keeps 17 significant digits
    assert back["vol_R0"][0] == pytest.approx(0.1 + 0.2, rel=1e-15) and list(back["name"]) == list(items["name"]) and back["object_id"][0] == "apple_01" and back["object_id"].isna().tolist() == [False, True, False, False, True]
    assert back["gid"].isna().tolist() == [False, True, False, False, True] and back["mass_suspect"].isna().tolist() == [False, True, False, False, True]
    assert np.isnan(back["kcal"][3]) and back["kcal"][0] == 52.0 and list(back["is_row"]) == [1, 0, 1, 1, 0]
    pl = S.read_plates(tmp_path / "main" / "plates.csv")
    assert list(pl["T"]) == [130.0, 148.0] and list(pl["kcal_pop"]) == [1, 0]


def test_a_build_goes_into_a_directory_that_does_not_exist(tmp_path):
    d = D.ensure_new_dir(tmp_path / "a" / "b")
    assert d.is_dir()
    with pytest.raises(D.BuilderError, match="exists"):
        D.ensure_new_dir(d)


def test_rel_gap():
    g = D.rel_gap([0.0, 1.0, np.nan, np.nan, 2.0], [0.0, 1.0 + 1e-6, np.nan, 1.0, 2.0])
    assert g[0] == 0.0 and g[1] == pytest.approx(1e-6, rel=1e-3) and g[2] == 0.0 and np.isinf(g[3]) and g[4] == 0.0
