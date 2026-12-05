"""eval.mfa_items: the per-item table for PAR/kcal (track MAIN/mf3d-arms).  The rule under test (planner, 2026-12-05): the table carries the true name and the true volume and the chain's own outputs, and NO truth mass
and NO truth kcal (no sheet weight, no kcal truth, no mass or kcal error, nothing derived from them).  Synthetic fixtures only."""
from __future__ import annotations

import csv
import io
import json
import sys
import tarfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import mfa_items as MI  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
SPLIT = [{"category": "apple", "object": "obj_apple_1", "scene_id": "s998000", "split": "DEV"}, {"category": "kiwi", "object": "obj_kiwi_1", "scene_id": "s998001", "split": "DEV"},
         {"category": "egg", "object": "obj_egg_1", "scene_id": "s998003", "split": "TEST"}]
TRUTH_VALUES = {"true_mass_g": "777.123", "true_kcal": "888.456", "true_density_g_ml": "0.777", "true_kcal_per_g": "1.143", "mass_ape": "11.5", "mass_signed": "-11.5", "kcal_ape": "22.25", "kcal_signed": "22.25",
                "kcal_ok": "1", "kcal_pop": "1", "any_mass_suspect": "0", "mass_suspect": "0"}


def _row(scene="s998000", arm="BASE", role="scored", gid="1", item="2", **kw):
    r = {c: "" for c in MI.FROM_KCAL}
    r.update(scene=scene, arm=arm, cap="T0" if arm in ("BASE", "SEG", "GTM_T0", "ORN_T0") else "T2", role=role, gid=gid, pred_item=item, found="1" if item else "0", n_fragments="0", true_name="apple", true_volume_ml="200.0",
             pred_name="apple", pred_name_source="shipped", exact="1", price="1", pred_kind="single", kind_source="name", pred_volume_ml="190.0", volume_envelope_ml="243.2", mass_volume_ml="243.2", footprint_cm2="30.0",
             height_mm="60.0", density_g_per_ml="0.9", density_kind="material", density_source="x", density_conf="high", mass_rule="solid", mass_confidence="0.8", derive_ok="1", pred_mass_g="171.0", pred_kcal="100.0",
             kcal_per_g_used="0.585", nutrition_provenance="table", nutrition_source="row", nutrition_table_row="apple", kcal_per_100g_table="58.5", vol_ape="5.0", vol_signed="-5.0")
    r.update(kw)
    r.update(TRUTH_VALUES)                                     # the collector's truth columns are in the input and must not come out
    r["a5_shortlist"] = "apple:0.5|pear:0.3"                   # other columns of the collector that are not part of the table
    return r


def _write_inputs(tmp: Path, rows: list[dict], scenes: list[dict], with_runs: bool = True):
    kcal = tmp / "kcal_inputs.csv"
    cols = list(rows[0].keys())
    with open(kcal, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    with open(tmp / "rows_scenes.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["arm", "scene", "status", "failure_reason", "carve_used", "tot_k_ape", "kcal_ok"])
        w.writeheader()
        w.writerows(scenes)
    tar = None
    if with_runs:
        tar = tmp / "runs_json.tar.gz"
        with tarfile.open(tar, "w:gz") as tf:
            for arm, scene, carve in (("BASE", "s998000", {"mode": "auto", "used": False, "why": "azimuth gap 230 > 210", "sigma_mm": 1.5, "margin_mm": 3.0}),
                                      ("FROZEN1", "s998000", {"mode": "auto", "used": True, "why": "24 views", "sigma_mm": 1.2, "margin_mm": 2.4})):
                b = json.dumps({"scene": scene, "support": {"carve": carve}}).encode()
                ti = tarfile.TarInfo(f"runs/{arm}/easy/{scene}.json")
                ti.size = len(b)
                tf.addfile(ti, io.BytesIO(b))
    return kcal, tar


def _base_case(tmp: Path):
    rows = [_row(),                                                                                         # BASE, plane closing (gate False): the mass rule read the raw envelope
            _row(arm="FROZEN1", pred_volume_ml="200.0", mass_volume_ml="256.0", pred_mass_g="180.0"),         # FROZEN1, carve path
            _row(arm="CAP", mass_volume_ml="243.2"),                                                         # CAP: no run record, scene row says the gate was on, but the item has the envelope
            _row(arm="SEG", item="", gid="1", pred_volume_ml="", volume_envelope_ml="", mass_volume_ml="", pred_mass_g="", pred_kcal=""),             # missed
            _row(arm="SEG", role="extra", gid="", item="5", true_name="", true_volume_ml=""),
            _row(scene="s998001", arm="BASE", true_name="kiwi", pred_name="kiwi")]
    scenes = [{"arm": "BASE", "scene": "s998000", "status": "ok", "failure_reason": "", "carve_used": "False", "tot_k_ape": "11", "kcal_ok": "1"},
              {"arm": "FROZEN1", "scene": "s998000", "status": "ok", "failure_reason": "", "carve_used": "True"},
              {"arm": "CAP", "scene": "s998000", "status": "ok", "failure_reason": "", "carve_used": "True"},
              {"arm": "SEG", "scene": "s998000", "status": "ok", "failure_reason": "", "carve_used": ""},
              {"arm": "BASE", "scene": "s998001", "status": "ok", "failure_reason": "", "carve_used": "False"}]
    return _write_inputs(tmp, rows, scenes)


# ------------------------------------------------------------------------------------------------------------------------ the rule
def test_the_allow_list_carries_no_forbidden_column_and_keeps_the_true_name_and_volume():
    assert all(MI.bad_column(c) is None for c in MI.OUT_COLS), [c for c in MI.OUT_COLS if MI.bad_column(c)]
    assert "true_name" in MI.OUT_COLS and "true_volume_ml" in MI.OUT_COLS
    for c in ("pred_name", "pred_volume_ml", "volume_envelope_ml", "mass_volume_ml", "gate_used", "pred_mass_g", "pred_kcal", "density_g_per_ml", "object"):
        assert c in MI.OUT_COLS


@pytest.mark.parametrize("name", ["true_mass_g", "true_kcal", "true_density_g_ml", "true_kcal_per_g", "truth_mass", "sheet_weight", "mass_g_sheet", "kcal_sheet", "gt_mass_g", "mass_g_truth", "mass_ape", "mass_signed",
                                  "kcal_ape", "kcal_signed", "k_ape", "tot_k_ape", "tot_k_sgn", "kcal_ok", "kcal_pop", "any_mass_suspect", "mass_suspect", "missed_true_kcal", "True_Mass_G"])
def test_check_columns_refuses_every_truth_mass_and_kcal_name(name):
    assert MI.bad_column(name)
    with pytest.raises(SystemExit, match="no truth mass / kcal column"):
        MI.check_columns([*MI.OUT_COLS, name])


def test_check_columns_refuses_an_unlisted_or_missing_column_and_accepts_the_allow_list():
    MI.check_columns(list(MI.OUT_COLS))
    with pytest.raises(SystemExit, match="allow-list"):
        MI.check_columns([*MI.OUT_COLS, "a5_shortlist"])
    with pytest.raises(SystemExit, match="allow-list"):
        MI.check_columns(MI.OUT_COLS[:-1])


def test_every_truth_column_of_the_collector_and_the_scorer_is_flagged_and_none_is_in_the_table():
    from eval import frozen_score as FS
    from eval import valdev_kcal as VK
    for c in VK.ITEM_COLS + VK.SCENE_COLS + FS.ITEM_FIELDS + FS.SCENE_FIELDS:
        if c in MI.OUT_COLS:
            assert MI.bad_column(c) is None, c
    for c in ("true_mass_g", "true_kcal", "true_density_g_ml", "true_kcal_per_g", "mass_ape", "mass_signed", "kcal_ape", "kcal_signed", "kcal_ok", "kcal_pop", "mass_suspect", "any_mass_suspect", "k_ape", "tot_k_ape",
              "tot_k_sgn", "missed_true_kcal"):
        assert MI.bad_column(c) and c not in MI.OUT_COLS and (c in VK.ITEM_COLS + VK.SCENE_COLS + FS.ITEM_FIELDS + FS.SCENE_FIELDS)


# ------------------------------------------------------------------------------------------------------------------------ the table
def test_build_writes_the_allow_list_only_and_no_truth_value_leaks(tmp_path):
    kcal, tar = _base_case(tmp_path)
    rows = MI.build(kcal, tmp_path, SPLIT, tar)
    out = tmp_path / "dev_items_for_par.csv"
    MI.write_table(out, rows)
    text = out.read_text()
    assert text.splitlines()[0].split(",") == MI.OUT_COLS
    for col, val in TRUTH_VALUES.items():
        assert val not in {c for line in csv.reader(text.splitlines()) for c in line} or val in ("0", "1"), (col, val)    # a distinctive truth value never appears as a cell
    for distinctive in ("777.123", "888.456", "0.777", "1.143", "22.25", "11.5"):
        assert distinctive not in text
    assert MI.check_table(out, SPLIT)["rows"] == 6


def test_gate_path_and_the_volume_columns_make_the_plane_closing_mass_rule_visible(tmp_path):
    kcal, tar = _base_case(tmp_path)
    by = {(r["scene"], r["arm"], r["role"]): r for r in MI.build(kcal, tmp_path, SPLIT, tar)}
    b = by[("s998000", "BASE", "scored")]                               # plane closing: reported 190, the mass rule took the raw envelope 243.2, density x (mass / density = 190): the 'solid' volume
    assert b["gate_used"] == "plane_closing" and b["gate_carve_used"] == "False" and b["mass_vol_is_envelope"] == "1" and b["gate_why"] == "azimuth gap 230 > 210"
    assert float(b["mass_vol_over_reported"]) == pytest.approx(243.2 / 190.0, rel=1e-5) and float(b["solid_ml_in_mass_rule"]) == pytest.approx(190.0) and float(b["reported_over_envelope"]) == pytest.approx(190 / 243.2, rel=1e-5)
    assert (b["pred_volume_ml"], b["volume_envelope_ml"], b["mass_volume_ml"], b["pred_name"], b["true_name"], b["true_volume_ml"]) == ("190.0", "243.2", "243.2", "apple", "apple", "200.0")
    f = by[("s998000", "FROZEN1", "scored")]                            # carve path: the reported volume is the carved one, the mass rule took 1.28 x carved (kind single)
    assert f["gate_used"] == "carve" and f["mass_vol_is_envelope"] == "0" and float(f["mass_vol_over_reported"]) == pytest.approx(1.28) and float(f["solid_over_reported"]) == pytest.approx(0.9 * 0 + 180 / 0.9 / 200)
    assert f["gate_sigma_mm"] == "1.2" and f["gate_margin_mm"] == "2.4"
    c = by[("s998000", "CAP", "scored")]                                # gate on according to the scene row, but the item's mass volume is the envelope
    assert c["gate_used"] == "plane_closing_item_not_carved" and c["gate_carve_used"] == "True"
    m = by[("s998000", "SEG", "scored")]                                # a missed item: nothing derived from the chain's volume
    assert m["found"] == "0" and m["gate_used"] == "" and m["mass_vol_over_reported"] == "" and m["solid_ml_in_mass_rule"] == "" and m["object"] == "obj_apple_1" and m["category"] == "apple"
    e = by[("s998000", "SEG", "extra")]
    assert e["gid"] == "" and e["true_name"] == "" and e["true_volume_ml"] == "" and e["pred_item"] == "5"


def test_rows_are_sorted_by_scene_arm_order_and_role(tmp_path):
    kcal, tar = _base_case(tmp_path)
    keys = [(r["scene"], r["arm"], r["role"]) for r in MI.build(kcal, tmp_path, SPLIT, tar)]
    assert keys == [("s998000", "BASE", "scored"), ("s998000", "CAP", "scored"), ("s998000", "SEG", "scored"), ("s998000", "SEG", "extra"), ("s998000", "FROZEN1", "scored"), ("s998001", "BASE", "scored")]


def test_a_scene_of_a_test_category_or_unknown_scene_is_refused(tmp_path):
    for scene, msg in (("s998003", "TEST category"), ("s998077", "not in the split file")):
        kcal, tar = _write_inputs(tmp_path / scene if (tmp_path / scene).mkdir() is None else tmp_path, [_row(scene=scene)], [{"arm": "BASE", "scene": scene, "status": "ok", "failure_reason": "", "carve_used": "False"}])
        with pytest.raises(SystemExit, match=msg):
            MI.build(kcal, kcal.parent, SPLIT, tar)


def test_check_table_refuses_duplicates_stray_scenes_and_a_truth_column(tmp_path):
    kcal, tar = _base_case(tmp_path)
    rows = MI.build(kcal, tmp_path, SPLIT, tar)
    out = tmp_path / "t.csv"
    MI.write_table(out, rows)
    lines = out.read_text().splitlines()
    (tmp_path / "dup.csv").write_text("\n".join(lines + [lines[1]]) + "\n")
    with pytest.raises(SystemExit, match="duplicate"):
        MI.check_table(tmp_path / "dup.csv", SPLIT)
    (tmp_path / "stray.csv").write_text("\n".join([lines[0]] + [lines[1].replace("s998000", "s998003", 1)]) + "\n")
    with pytest.raises(SystemExit, match="outside the DEV set"):
        MI.check_table(tmp_path / "stray.csv", SPLIT)
    (tmp_path / "bad.csv").write_text(lines[0] + ",true_mass_g\n" + "\n".join(ln + ",1.0" for ln in lines[1:]) + "\n")
    with pytest.raises(SystemExit, match="no truth mass / kcal column"):
        MI.check_table(tmp_path / "bad.csv", SPLIT)


def test_the_gate_path_function():
    assert MI.gate_path(False, 1) == "plane_closing" and MI.gate_path(True, 0) == "carve" and MI.gate_path(True, 1) == "plane_closing_item_not_carved"
    assert MI.gate_path(None, 1) == "unknown" and MI.gate_path(True, None) == "unknown"


def test_the_committed_column_map_is_current():
    p = REPO / "results" / "mf3d" / "arms" / "dev_items_for_par_columns.md"
    if not p.exists():
        pytest.skip("column map not generated yet")
    assert p.read_text() == MI.columns_markdown()
    assert "NO truth mass and NO truth kcal" in p.read_text()


def test_name_pairs_are_unique_ordered_and_names_only(tmp_path):
    rows = tmp_path / "rows_items.csv"
    rows.write_text("arm,scene,gid,true_name,pred_name,true_kcal,V_g\nBASE,s998000,1,apple,apple,100,200\nBASE,s998001,1,kiwi,pear,50,80\nCAP,s998000,1,apple,apple,100,200\nCAP,s998001,1,kiwi,,50,80\nSEG,s998001,1,kiwi,pear,50,80\n")
    assert MI.name_pairs(rows) == [("apple", "apple"), ("kiwi", "pear")]
    out = tmp_path / "pairs.tsv"
    MI.main(["names", "--rows", str(rows), "--out", str(out)])
    assert out.read_text() == "apple\tapple\nkiwi\tpear\n" and "100" not in out.read_text()
