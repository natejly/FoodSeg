"""Tests of pipeline/eval/c2_s18_adapt.py (the adapter from the arm scorer's joined rows to the input tables of eval.c2_s18).  Synthetic joined rows with the columns of the arm scorer; every expected
cell is written by hand.  The module under test is loaded from C2S18_ADAPT_MODULE when set (the defect runner uses that)."""
import importlib.util
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))
_spec = importlib.util.spec_from_file_location("c2_s18_adapt_under_test", os.environ.get("C2S18_ADAPT_MODULE", str(ROOT / "pipeline/eval/c2_s18_adapt.py")))
A = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(A)
from eval import c2_s18 as S  # noqa: E402

ITEMS = ["scene", "gid", "found", "row_item", "item_name", "kind", "gate_path", "v_stock", "V_R0", "V_T2_C1", "mass_volume_ml", "chain_mass_g", "chain_kcal", "kcal_K_T2_C1", "asset_id", "true_mass_g", "true_kcal", "mass_suspect"]
# s1: gid 1 found (item 11, apple, row), gid 2 found (item 12, rice, shipped), gid 3 MISSED (100 kcal); s2: gid 1 found (item 21, empty name), plate s2 has no calories for a scored item (gid 2 missed, true_kcal empty)
ROWS = [["s1", "1", "1", "11", "apple", "pieces", "carve", "99", "100", "80", "100", "50", "26", "26", "A1", "80", "41.6", "0"],
        ["s1", "2", "1", "12", "rice", "pile", "carve", "98", "200", "150", "200", "140", "182", "136.5", "B1", "150", "195", "0"],
        ["s1", "3", "0", "", "", "", "", "", "", "", "", "", "", "", "", "70", "100", "0"],
        ["s2", "1", "1", "21", "", "pile", "plane", "97", "30", "30", "30", "20", "", "10", "D1", "25", "12", "1"],
        ["s2", "2", "0", "", "", "", "", "", "", "", "", "", "", "", "", "20", "", ""]]
NONROW = pd.DataFrame([["s1", "13", "apple", "pieces", "carve", "10", "2.6", "True", "10", "8", "2.08"]], columns=["scene", "chain_item_id", "item_name", "kind", "gate_path", "v_stock", "chain_kcal", "served", "V_R0", "V_T2_C1", "kcal_K_T2_C1"])
PLATES = pd.DataFrame({"scene": ["s1", "s2"], "kcal_pop": [1, 0], "true_total": [999.0, 999.0]})                        # true_total is a VOLUME total in the arm scorer's file


def write(tmp_path, items=None, nonrow=None, plates=None, root="main"):
    d = tmp_path / "joined"
    d.mkdir(parents=True, exist_ok=True)
    (pd.DataFrame(ROWS, columns=ITEMS) if items is None else items).to_csv(d / f"items_{root}.csv", index=False)
    (NONROW if nonrow is None else nonrow).to_csv(d / f"nonrow_{root}.csv", index=False)
    (PLATES if plates is None else plates).to_csv(d / f"plates_{root}.csv", index=False)
    return d


def run(tmp_path, **kw):
    d = write(tmp_path, **kw)
    out = tmp_path / "out"
    rec = A.adapt(d, "main", out, log=lambda *_: None)
    return rec, pd.read_csv(out / "items.csv", dtype=str, keep_default_na=False), pd.read_csv(out / "plates.csv"), out


def test_found_rows_map_to_the_script_columns_with_the_published_volume_and_not_the_replays(tmp_path):
    rec, it, pl, out = run(tmp_path)
    r = it[(it["scene"] == "s1") & (it["item"] == "11")].iloc[0]
    assert (r["root"], float(r["is_row"]), float(r["gid"]), r["name"], r["kind"], r["gate_path"], r["object_id"]) == ("main", 1.0, 1.0, "apple", "pieces", "carve", "A1")
    assert (float(r["vol_R0"]), float(r["vol_T2C1"]), float(r["mass_volume_ml"]), float(r["mass_g"]), float(r["kcal"]), float(r["kcal_K_T2C1"])) == (100.0, 80.0, 100.0, 50.0, 26.0, 26.0)
    assert (float(r["true_mass_g"]), float(r["true_kcal"]), float(r["mass_suspect"])) == (80.0, 41.6, 0.0)
    r2 = it[it["item"] == "12"].iloc[0]
    assert float(r2["vol_R0"]) == 200.0 and float(r2["vol_T2C1"]) == 150.0               # V_R0 (99, 98, 97 are the replay's own v_stock and appear nowhere)
    assert not any(v in set(it["vol_R0"]) for v in ("99", "98", "97", "99.0", "98.0", "97.0"))


def test_kept_items_that_are_no_row_come_from_the_nonrow_file_and_missed_items_are_no_item(tmp_path):
    rec, it, pl, out = run(tmp_path)
    assert list(zip(it["scene"], it["item"], it["is_row"])) == [("s1", "11", "1"), ("s1", "12", "1"), ("s1", "13", "0"), ("s2", "21", "1")]      # sorted, the missed gid 3 and gid 2 are not kept items
    n = it[it["item"] == "13"].iloc[0]
    assert (n["name"], n["kind"], n["gate_path"], n["object_id"], n["gid"], n["mass_g"], n["true_kcal"]) == ("apple", "pieces", "carve", "", "", "", "")
    assert (float(n["vol_R0"]), float(n["vol_T2C1"]), float(n["kcal"]), float(n["kcal_K_T2C1"])) == (10.0, 8.0, 2.6, 2.08)
    assert rec["n_scored_items"] == 5 and rec["n_found"] == 3 and rec["n_kept_non_rows"] == 1


def test_plate_total_is_the_sum_of_true_calories_over_all_scored_items_missed_included_and_empty_where_one_is_missing(tmp_path):
    rec, it, pl, out = run(tmp_path)
    assert list(pl["scene"]) == ["s1", "s2"] and list(pl["kcal_pop"]) == [1, 0] and list(pl["root"]) == ["main", "main"]
    assert pl["T"].iloc[0] == pytest.approx(41.6 + 195.0 + 100.0)                       # not true_total (999, a volume) and not the found items alone (236.6)
    assert np.isnan(pl["T"].iloc[1])                                                    # s2's second scored item has no true calories


def test_the_tables_pass_the_scripts_own_readers(tmp_path):
    rec, it, pl, out = run(tmp_path)
    items = S.check_items(S.read_items(out / "items.csv"))
    plates = S.read_plates(out / "plates.csv")
    assert len(S.found_rows(items)) == 3 and len(plates) == 2


@pytest.mark.parametrize("col", sorted(set(A.FOUND_MAP.values()) | {"found"}))
def test_a_missing_column_of_the_items_file_stops_and_is_named(tmp_path, col):
    df = pd.DataFrame(ROWS, columns=ITEMS).drop(columns=[col])
    with pytest.raises(A.AdapterError, match=col):
        run(tmp_path, items=df)


def test_missing_columns_of_the_other_two_files_stop(tmp_path):
    with pytest.raises(A.AdapterError, match="V_T2_C1"):
        run(tmp_path, nonrow=NONROW.drop(columns=["V_T2_C1"]))
    with pytest.raises(A.AdapterError, match="kcal_pop"):
        run(tmp_path / "b", plates=PLATES.drop(columns=["kcal_pop"]))


def test_no_scene_list_means_empty_object_ids_and_true_masses_and_the_adapter_names_both(tmp_path):
    df = pd.DataFrame(ROWS, columns=ITEMS)
    df["asset_id"], df["true_mass_g"] = "", ""
    with pytest.raises(A.AdapterError) as e:
        run(tmp_path, items=df)
    assert "'asset_id' is empty on every found item" in str(e.value) and "'true_mass_g' is empty on every found item" in str(e.value)
    assert not (tmp_path / "out").exists()


def test_no_run_json_means_empty_kind_chain_mass_calories_and_path_k_and_the_adapter_names_them(tmp_path):
    df = pd.DataFrame(ROWS, columns=ITEMS)
    for c in ("kind", "chain_mass_g", "chain_kcal", "mass_volume_ml", "kcal_K_T2_C1"):
        df[c] = ""
    with pytest.raises(A.AdapterError) as e:
        run(tmp_path, items=df)
    for c in ("kind", "chain_mass_g", "chain_kcal", "mass_volume_ml", "kcal_K_T2_C1"):
        assert f"'{c}' is empty on every found item" in str(e.value)


def test_one_found_item_without_an_object_id_stops_but_one_without_chain_calories_passes_and_is_counted(tmp_path):
    df = pd.DataFrame(ROWS, columns=ITEMS)
    df.loc[1, "asset_id"] = ""
    with pytest.raises(A.AdapterError, match="'asset_id' is empty on 1 of 3 found items"):
        run(tmp_path, items=df)
    rec, it, pl, out = run(tmp_path / "ok")                                              # row 3 of ROWS (s2 item 21) has an empty chain_kcal
    assert rec["empty_cells_on_found_items_by_arm_scorer_column"]["chain_kcal"] == 1 and it[it["item"] == "21"].iloc[0]["kcal"] == ""


def test_an_existing_output_directory_is_refused_and_nothing_is_written(tmp_path):
    d = write(tmp_path)
    out = tmp_path / "out"
    out.mkdir()
    with pytest.raises(A.AdapterError, match="exists"):
        A.adapt(d, "main", out, log=lambda *_: None)
    assert list(out.iterdir()) == []


def test_the_record_holds_the_hashes_of_inputs_and_outputs_and_main_returns_3_on_a_stop(tmp_path, capsys):
    rec, it, pl, out = run(tmp_path)
    j = json.loads((out / "adapter.json").read_text())
    assert j["outputs_sha256"]["items"] == A.sha256_file(out / "items.csv") and set(j["inputs_sha256"]) == {"items", "nonrow", "plates"}
    assert A.main(["--joined", str(tmp_path / "joined"), "--root", "main", "--out", str(tmp_path / "again")]) == 0
    assert A.main(["--joined", str(tmp_path / "joined"), "--root", "nosuch", "--out", str(tmp_path / "x")]) == 3
    assert "ADAPTER STOPPED" in capsys.readouterr().err
