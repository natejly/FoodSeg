"""Tests of eval.par_kcal_rows (track PAR/kcal, stage K0b): the TEST-category guard, the held-out blanking of amendment A1, family
labels, the deterministic family bootstrap, the identity with the frozen functions, and the table cells on a tiny synthetic input."""
from __future__ import annotations

import json
import math
import os

import numpy as np
import pandas as pd
import pytest

from eval import par_kcal_rows as K

SENT_TEST = ("777777.125", "555555.5")        # weight / kcal of a TEST-category object: must never appear anywhere
SENT_HELD = ("888888.25", "444444.5")          # weight / kcal of a held-out pool mesh: must never appear anywhere
OBJ_HEADER = ["sid", "object", "category", "raw_category", "source", "split", "volume_ml", "sheet_volume_ml", "mass_g_sheet", "kcal_sheet",
              "truth_mass_source", "mass_suspect", "mass_g_truth"]
OBJ_ROWS = [
    ["1", "obj_apple_1", "apple", "Apple", "metafood3d", "DEV", "200", "200", "191.5", "99.5", "sheet weight", "False", "191.5"],
    ["2", "obj_apple_2", "apple", "Apple", "metafood3d", "DEV", "180", "180", "170.25", "88.5", "sheet weight", "True", "170.25"],
    ["3", "obj_tom_1", "tomato", "Tomato", "metafood3d", "TEST", "100", "100", SENT_TEST[0], SENT_TEST[1], "sheet weight", "False", SENT_TEST[0]],
    ["4", "obj_kiwi_1", "kiwi", "Kiwi", "metafood3d", "DEV", "90", "90", "81.75", "50.0", "sheet weight", "False", "81.75"],
    ["5", "obj_peach_1", "peach", "Peach", "metafood3d", "DEV", "150", "150", SENT_HELD[0], SENT_HELD[1], "sheet weight", "False", SENT_HELD[0]],
    ["6", "obj_lime_1", "lime", "Lime", "openlicence", "DEV", "60", "60", "", "", "none", "False", ""],
]
SPLIT_ROWS = [["apple", "obj_apple_1", "s1", "DEV"], ["apple", "obj_apple_2", "s2", "DEV"], ["tomato", "obj_tom_1", "s3", "TEST"],
              ["kiwi", "obj_kiwi_1", "s4", "DEV"], ["peach", "obj_peach_1", "s5", "DEV"], ["lime", "obj_lime_1", "s6", "DEV"]]
MESHES = [{"id": "obj_apple_1", "split": "train"}, {"id": "obj_apple_2", "split": "val"}, {"id": "obj_kiwi_1", "split": "train"},
          {"id": "obj_peach_1", "split": "test"}, {"id": "obj_tom_1", "split": "test"}]


def _tsv(path, header, rows):
    path.write_text("\n".join("\t".join(r) for r in [header] + rows) + "\n")
    return path


@pytest.fixture()
def files(tmp_path):
    objs = _tsv(tmp_path / "objs.tsv", OBJ_HEADER, OBJ_ROWS)
    split = _tsv(tmp_path / "split.tsv", ["category", "object", "scene_id", "split"], SPLIT_ROWS)
    sj = tmp_path / "split.json"
    sj.write_text(json.dumps({"meshes": MESHES, "families": [["Tomato", "Tomato_slice"], ["Apple", "Kiwi"]]}))
    return objs, split, sj


def test_test_category_guard_and_heldout_blanking(files, capsys):
    objs, split, sj = files
    T = K.load_truth(objs, split, sj, expected_test={"tomato"})
    assert "obj_tom_1" not in T["objs"]
    assert T["counts"]["n_removed_test_category"] == 1
    assert T["counts"]["n_heldout_blanked"] == 1
    text = repr(T)
    for s in SENT_TEST + SENT_HELD:
        assert s not in text and s.split(".")[0] not in text
    assert capsys.readouterr().out == ""                       # the loader prints nothing (the caller prints a count only)
    peach = T["objs"]["obj_peach_1"]
    assert peach["pool_split"] == "test" and peach["mass_g"] is None and peach["kcal"] is None and peach["volume_ml"] == 150.0
    assert T["objs"]["obj_lime_1"]["mass_g"] is None and T["objs"]["obj_lime_1"]["pool_split"] == "not_in_pool"
    assert T["objs"]["obj_apple_1"]["mass_g"] == 191.5 and T["objs"]["obj_apple_1"]["pool_split"] == "train"
    assert T["objs"]["obj_apple_2"]["mass_suspect"] is True
    assert T["counts"]["n_with_mass_truth"] == 3 and T["counts"]["n_with_mass_truth_suspect"] == 1
    with pytest.raises(ValueError):                            # the split file must carry exactly the declared TEST categories
        K.load_truth(objs, split, sj, expected_test={"tomato", "bagel"})


def _rows_df(extra=None):
    base = {"celltag": "c", "scene": "s", "capture": "T2", "sensor": "ip", "rung": "B", "masks": "gt", "knob": "stock", "split": "DEV",
            "item_id": 0, "name": "apple", "true_vol_ml": 200.0, "n_gt": 1, "scored": True, "v_stock": 150.0, "v_carve": 150.0, "v_plane": 160.0,
            "v_env": 190.0, "v_final": 150.0, "gate_used": True, "x_detection_failed": np.nan, "object": "obj_apple_1", "category": "apple"}
    rows = [dict(base)]
    for e in extra or []:
        rows.append({**base, **e})
    return pd.DataFrame(rows)


def test_rows_guard_and_population(files, tmp_path):
    objs, split, sj = files
    T = K.load_truth(objs, split, sj, expected_test={"tomato"})
    ok = _rows_df([{"item_id": 1, "scored": False, "n_gt": 0, "v_env": 0.0},                  # an orphan with a detection failure
                   {"item_id": 2, "rung": "P"}, {"item_id": 3, "object": "obj_peach_1", "category": "peach", "name": "peach"}])
    p = tmp_path / "rows.csv"
    ok.to_csv(p, index=False)
    pop, cnt = K.load_rows(p, T)
    assert cnt["rows_file"] == 4 and cnt["rows_rung_B_stock"] == 3 and cnt["rows_population"] == 2
    assert cnt["rows_left_out_unscored_or_dropped"] == 1 and cnt["rows_left_out_detection_failure"] == 1
    bad = _rows_df([{"item_id": 5, "category": "tomato", "object": "obj_tom_1"}])
    bad.to_csv(p, index=False)
    with pytest.raises(PermissionError):
        K.load_rows(p, T)
    bad2 = _rows_df([{"item_id": 5, "split": "TEST"}])
    bad2.to_csv(p, index=False)
    with pytest.raises(PermissionError):
        K.load_rows(p, T)


def test_family_labels():
    groups = [["A_x", "B y"], ["C"]]
    assert K.family_labels({"A_x", "B y", "D"}, groups) == {"A_x": "A_x+B y", "B y": "A_x+B y", "D": "D"}
    assert K.family_labels({"A_x", "D"}, groups) == {"A_x": "A_x", "D": "D"}       # only the categories present are joined
    assert K.family_labels({"a x", "b_y"}, groups)["a x"] == "a x+b_y"             # the map matches case, space and underscore alike


def test_blend_volume():
    assert K.blend_volume(100.0, 50.0) == pytest.approx(math.exp(0.75 * math.log(100) + 0.25 * math.log(50)))
    assert K.blend_volume(0.2, 0.5) == pytest.approx(1.0)                            # both clamped at 1 mL


def test_bootstrap_matches_brute_force_and_is_deterministic():
    codes = np.array([0, 0, 1, 2, 2, 2])
    x = np.array([3.0, 1.0, 4.0, 1.0, 5.0, 9.0])
    draws = np.random.default_rng(5).integers(0, 3, size=(60, 3))
    W = K.multiplicity(draws, codes, 3)
    st, med = K.boot_stats(W, x), K.boot_median(W, x)
    for b in range(60):
        s = np.concatenate([x[codes == f] for f in draws[b]])
        assert st["median"][b] == pytest.approx(np.median(s), abs=1e-12) and med[b] == pytest.approx(np.median(s), abs=1e-12)
        assert st["mean"][b] == pytest.approx(np.mean(s), abs=1e-12)
        assert st["p90"][b] == pytest.approx(np.percentile(s, 90), abs=1e-9)
    a = K.cell_stats(x + 10, np.full(6, 10.0), codes, K.multiplicity(np.random.default_rng(1).integers(0, 3, size=(200, 3)), codes, 3))
    b = K.cell_stats(x + 10, np.full(6, 10.0), codes, K.multiplicity(np.random.default_rng(1).integers(0, 3, size=(200, 3)), codes, 3))
    assert a == b


def test_cell_and_paired_stats_on_a_tiny_input():
    codes = np.array([0, 0, 1, 1, 2, 2])
    truth = np.full(6, 100.0)
    pred = np.array([110.0, 90.0, 120.0, 80.0, 130.0, 70.0])                          # APE 10 10 20 20 30 30, signed +10 -10 +20 -20 +30 -30
    W = K.multiplicity(np.random.default_rng(3).integers(0, 3, size=(500, 3)), codes, 3)
    s = K.cell_stats(pred, truth, codes, W)
    assert (s["n_items"], s["n_families"]) == (6, 3)
    assert s["median_ape"] == 20.0 and s["mean_ape"] == 20.0 and s["p90_ape"] == 30.0 and s["median_signed"] == 0.0
    assert s["median_ape_lo"] <= 20.0 <= s["median_ape_hi"]
    assert K.cell_stats(np.array([np.nan, 1.0]), np.array([1.0, 0.0]), np.array([0, 1]), W[:, :2]) is None      # nothing valid
    codes5 = np.array([0, 0, 1, 1, 2])
    W5 = K.multiplicity(np.random.default_rng(4).integers(0, 3, size=(300, 3)), codes5, 3)
    truth5 = np.full(5, 100.0)
    ship = 100.0 + np.array([0.0, 0.0, 10.0, 10.0, 10.0])
    refed = 100.0 + np.array([5.0, 5.0, 5.0, 20.0, 20.0])
    p = K.paired_stats(refed, ship, truth5, codes5, W5)
    assert p["diff_of_medians"] == -5.0 and p["median_of_diffs"] == 5.0 and p["flag"] == "DISAGREE"
    q = K.paired_stats(pred, pred, truth, codes, W)                                    # identical lines: zero difference, no flag
    assert q["diff_of_medians"] == 0.0 and q["median_of_diffs"] == 0.0 and q["flag"] == ""


@pytest.fixture(scope="module")
def fz(tmp_path_factory):
    os.environ["OPENAI_BASE_URL"] = "http://127.0.0.1:9/never"
    K.hermetic(tmp_path_factory.mktemp("cache") / "none.json")
    assert "OPENAI_BASE_URL" not in os.environ and not os.path.exists(os.environ["KCAL_FALLBACK_CACHE"])
    return K.Frozen()


@pytest.mark.parametrize("name", ["apple", "broccoli", "chicken breast", "strawberry", "food"])
def test_every_line_equals_a_direct_call_of_the_frozen_functions(fz, name):
    from foodscan.nutrition import generic_per100g, local_per100g
    kind = fz.infer_kind(name, None)[0]
    vols = {"stock": 120.0, "carve": 100.0, "plane": 110.0, "blend": K.blend_volume(110.0, 100.0)}
    v_env, v_true = 140.0, 105.0
    cm = fz.carved_mass_volume

    def direct(mv):
        return fz.estimate_mass(name, None, mv, None, None)["mass_g"]

    r = K.price_lines(fz, name, kind, v_env, v_true, vols, gate_carve=False)
    assert r["mass_ship_carve"] == pytest.approx(direct(cm(100.0, kind)), abs=1e-9)
    assert r["mass_ship_plane"] == pytest.approx(direct(140.0), abs=1e-9)                      # plane path: the RAW envelope
    assert r["mass_ship_gate"] == r["mass_ship_plane"]
    assert r["mass_refed_carve"] == r["mass_ship_carve"]                                        # carve: reported volume = carved volume
    for p in K.PATHS:
        assert r[f"mass_refed_{p}"] == pytest.approx(direct(cm(vols[p], kind)), abs=1e-9)
    assert r["mass_dens_alone"] == pytest.approx(direct(cm(v_true, kind)), abs=1e-9)
    per = generic_per100g() if name == "food" else local_per100g(name)
    if per is not None:
        for key in ("ship_plane", "refed_blend", "dens_alone"):
            assert r[f"kcal_{key}"] == pytest.approx(per["kcal"] * r[f"mass_{key}"] / 100.0, rel=1e-9)
        assert fz.nutri(name)["kcal_per100"] == pytest.approx(per["kcal"], rel=1e-9)
    assert K.price_lines(fz, name, kind, v_env, v_true, vols, gate_carve=True)["mass_ship_gate"] == r["mass_ship_carve"]
    if kind == "single":                                                                          # the interface acts: envelope / 1.28 against the reported volume
        assert r["mass_ship_plane"] == pytest.approx(r["mass_refed_plane"] * (140.0 / 1.28) / 110.0, rel=1e-9)
    else:
        assert r["mass_ship_plane"] == pytest.approx(r["mass_refed_plane"] * 140.0 / 110.0, rel=1e-9)


def test_unpriced_name_gets_the_flagged_generic_median_and_is_counted(fz):
    n = fz.nutri("zzqx unknownfood")
    assert n["kind"] == "generic" and math.isfinite(n["kcal_per100"])
    assert fz.nutri("apple")["kind"] == "table"


def test_hermetic_refuses_an_existing_cache(tmp_path):
    p = tmp_path / "c.json"
    p.write_text("{}")
    with pytest.raises(RuntimeError):
        K.hermetic(p)


def _tiny_items(fz, files, tmp_path):
    objs, split, sj = files
    T = K.load_truth(objs, split, sj, expected_test={"tomato"})
    rows = _rows_df([{"item_id": 1, "object": "obj_apple_2", "name": "apple"},
                     {"item_id": 2, "object": "obj_kiwi_1", "category": "kiwi", "name": "kiwi", "true_vol_ml": 90.0, "v_stock": 80.0, "v_carve": 80.0, "v_plane": 85.0, "v_env": 100.0},
                     {"item_id": 3, "object": "obj_peach_1", "category": "peach", "name": "peach", "true_vol_ml": 150.0, "v_stock": 140.0, "v_carve": 140.0, "v_plane": 145.0, "v_env": 170.0},
                     {"item_id": 4, "object": "obj_lime_1", "category": "lime", "name": "lime", "true_vol_ml": 60.0, "v_stock": 55.0, "v_carve": 55.0, "v_plane": 58.0, "v_env": 70.0}])
    p = tmp_path / "rows.csv"
    rows.to_csv(p, index=False)
    pop, _ = K.load_rows(p, T)
    items, info = K.build_items(pop, T, fz)
    return items, info


def test_items_heldout_and_open_licence_rows_have_volume_lines_only(fz, files, tmp_path):
    items, info = _tiny_items(fz, files, tmp_path)
    assert len(items) == 5 and info["n_rows_priced"] == 3
    held = items[items["pool_split"] == "test"].iloc[0]
    lime = items[items["object"] == "obj_lime_1"].iloc[0]
    for r in (held, lime):
        assert r["in_all"] and not r["in_mass_prim"] and not r["in_mass_incl_suspect"]
        assert np.isnan(r["mass_true_g"]) and np.isnan(r["kcal_true"]) and np.isnan(r["density_true_g_ml"]) and np.isnan(r["mass_ship_gate"])
        assert r["vol_stock"] > 0 and r["vol_blend"] > 0
    flat = items.to_csv()
    for s in SENT_TEST + SENT_HELD:
        assert s not in flat
    prim = items[items["in_mass_prim"]]
    assert set(prim["object"]) == {"obj_apple_1", "obj_kiwi_1"}                           # the suspect apple is out of the primary population
    assert items[items["in_mass_incl_suspect"]]["object"].nunique() == 3
    assert info["n_thin_layer_kind_rows"] == 0 and info["max_abs_refed_minus_ship_carve_g"] == 0.0
    assert info["max_abs_volalone_ape_minus_vol_ape"] < 1e-9                              # volume alone has the volume's error
    a = prim[prim["object"] == "obj_apple_1"].iloc[0]
    assert a["kind"] == "single" and a["density_true_g_ml"] == pytest.approx(191.5 / 200.0)
    assert a["kcal_lookup"] == pytest.approx(a["kcal_per100_shipped"] * 191.5 / 100.0)
    assert info["max_rel_refed_over_densalone_vs_volume_ratio"] < 1e-9                   # re-fed mass = density-alone mass x volume ratio, exactly
    assert a["veff_ship_plane"] == pytest.approx(190.0 / 1.28, rel=1e-9)                  # single kind on the plane path: the rule sees envelope / 1.28
    assert a["veff_ship_gate"] == pytest.approx(150.0, rel=1e-9)                          # gate took the carve path: the carved volume
    assert [ln.id for ln in K.LINES[:4]] == ["vol_stock", "vol_carve", "vol_plane", "vol_blend"]


def test_build_cells_is_deterministic_and_excludes_heldout_from_mass(fz, files, tmp_path):
    items, _ = _tiny_items(fz, files, tmp_path)
    c1, p1 = K.build_cells(items, np.random.default_rng(K.SEED), 50)
    c2, p2 = K.build_cells(items, np.random.default_rng(K.SEED), 50)
    pd.testing.assert_frame_equal(c1, c2)
    pd.testing.assert_frame_equal(p1, p2)
    allv = c1[(c1["population"] == "all_scored") & (c1["line"] == "vol_stock") & (c1["masks"] == "gt") & (c1["capture"] == "T2") & (c1["sensor"] == "ip")]
    assert int(allv["n_items"].iloc[0]) == 5
    mp = c1[(c1["population"] == "mass_prim") & (c1["kind_group"] == "all") & (c1["line"] == "mass_dens_alone")]
    assert int(mp["n_items"].iloc[0]) == 2
    assert set(c1[c1["population"] == "all_scored"]["line"]) == {"vol_stock", "vol_carve", "vol_plane", "vol_blend"}
    pg = p1[(p1["population"] == "mass_prim") & (p1["kind_group"] == "all") & (p1["pair"] == "carve") & (p1["quantity"] == "mass")]
    assert (pg["diff_of_medians"] == 0).all() and (pg["median_of_diffs"] == 0).all()    # identical by construction
    assert not any(p.startswith("mass_ship_blend") or p.startswith("kcal_ship_blend") for p in items.columns)   # no shipped blend line
