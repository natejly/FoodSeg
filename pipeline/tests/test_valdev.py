"""eval.valdev_prep / eval.valdev_kcal / eval.valdev_table (docs/VAL_DEV_TABLE.md): the frozen arms on the NON-sealed validation plate scenes (development set).
Synthetic fixtures only (no cluster data)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import valdev_prep as VP  # noqa: E402

REPO = Path(__file__).resolve().parents[2]


# ------------------------------------------------------------------------------------------------------------------------ valdev_prep
def _gt(items=None):
    items = items if items is not None else [{"id": 1, "name": "kiwi", "volume_ml": 50.0, "mass_g": 40.0, "kcal": 20.0, "off_container": False},
                                             {"id": 2, "name": "falafel", "volume_ml": 60.0, "mass_g": 55.0, "kcal": 180.0, "off_container": False}]
    return {"items": items, "container": {"kind": "plate"}}


def _scan(d: Path, n: int, gt: dict, masks: bool = True) -> None:
    for sub in ("rgb", "depth", "conf", "smooth_depth"):
        (d / sub).mkdir(parents=True)
        for k in range(n):
            (d / sub / f"{k:06d}.x").write_bytes(b"0")
    (d / "frames.jsonl").write_text("".join(json.dumps({"index": k}) + "\n" for k in range(n)))
    (d / "meta.json").write_text("{}")
    (d / "gt.json").write_text(json.dumps(gt))
    (d / "gt" / "masks").mkdir(parents=True)
    (d / "gt" / "points.npz").write_bytes(b"0")
    if masks:
        for k in range(n):
            (d / "gt" / "masks" / f"{k:06d}.png").write_bytes(b"0")
        (d / "gt" / "masks" / "instances.json").write_text("{}")


def _layout(tmp: Path, sids=("s992200", "s993202"), t2_gt=None):
    for s in sids:
        _scan(tmp / "stock" / s, VP.N_STOCK, _gt())
        _scan(tmp / "t2" / s, VP.N_T2, t2_gt or _gt())
    ids = tmp / "ids.txt"
    ids.write_text("".join(f"{s}\n" for s in sids))
    out = VP.make_lists(sorted(sids), tmp / "stock", tmp / "t2", tmp / "lists")
    meta = {"scenes": {s: {"recipe": "v1"} for s in sids}, "items": {f"{s}:{i}": {"family": "x"} for s in sids for i in (1, 2)}}
    return ids, meta, out


def test_ids_must_be_validation_ids_and_never_a_confirm_scene(tmp_path):
    p = tmp_path / "ids.txt"
    p.write_text("s992200\ns993202\ns992201\n")
    assert VP.read_val_ids(p) == ["s992200", "s992201", "s993202"]
    for bad in ("s990001", "s994000", "s991000", "s930000", "s9922000", "s99220"):
        p.write_text(f"s992200\n{bad}\n")
        with pytest.raises(SystemExit, match="REFUSED"):
            VP.read_val_ids(p)
    p.write_text("s992200\ns992200\n")
    with pytest.raises(ValueError, match="duplicate"):
        VP.read_val_ids(p)


def test_lists_have_the_frz_all_format_and_the_same_scenes_in_the_same_order(tmp_path):
    ids, meta, h = _layout(tmp_path)
    t0 = (tmp_path / "lists" / "T0.txt").read_text().splitlines()
    t2 = (tmp_path / "lists" / "T2.txt").read_text().splitlines()
    assert t0 == [f"val\t{tmp_path}/stock/s992200", f"val\t{tmp_path}/stock/s993202"] and t2 == [f"val\t{tmp_path}/t2/s992200", f"val\t{tmp_path}/t2/s993202"]
    assert h["n"] == 2 and len(h["T0"]) == 64
    from eval import frozen_score as FS
    assert list(FS.read_list(tmp_path / "lists" / "T0.txt")) == ["s992200", "s993202"]            # the scorer reads them


def test_check_passes_on_a_good_layout(tmp_path):
    ids, meta, _ = _layout(tmp_path)
    r = VP.check(VP.read_val_ids(ids), tmp_path / "lists", meta)
    assert r["ok"] and r["n_scored_gt_items"] == 4 and not r["scenes_with_problems"]


def test_check_finds_each_kind_of_problem(tmp_path):
    ids, meta, _ = _layout(tmp_path)
    (tmp_path / "stock" / "s992200" / "rgb" / "000003.x").unlink()                                 # a missing frame
    (tmp_path / "t2" / "s993202" / "gt" / "masks" / "000031.png").unlink()                        # a missing per-frame GT mask (the GTM arms read them)
    r = VP.check(VP.read_val_ids(ids), tmp_path / "lists", meta)
    assert not r["ok"]
    assert any("rgb: 23 files" in p for p in r["scenes_with_problems"]["s992200"])
    assert any("gt/masks holds 31" in p for p in r["scenes_with_problems"]["s993202"])


def test_check_finds_a_different_truth_in_the_two_captures_and_a_missing_metadata_entry(tmp_path):
    other = _gt([{"id": 1, "name": "kiwi", "volume_ml": 51.0, "mass_g": 40.0, "kcal": 20.0, "off_container": False}, {"id": 2, "name": "falafel", "volume_ml": 60.0, "mass_g": 55.0, "kcal": 180.0, "off_container": False}])
    ids, meta, _ = _layout(tmp_path, t2_gt=other)
    r = VP.check(VP.read_val_ids(ids), tmp_path / "lists", meta)
    assert all(any("scored GT items differ" in p for p in v) for v in r["scenes_with_problems"].values())
    ids, meta, _ = _layout(tmp_path / "b")
    del meta["items"]["s992200:2"]
    r = VP.check(VP.read_val_ids(ids), tmp_path / "b" / "lists", meta)
    assert r["scenes_with_problems"]["s992200"] == ["scored GT item s992200:2 has no metadata entry"] and "s993202" not in r["scenes_with_problems"]


def test_check_refuses_lists_that_differ_from_the_ids(tmp_path):
    ids, meta, _ = _layout(tmp_path)
    r = VP.check(["s992200", "s993202", "s992999"], tmp_path / "lists", meta)
    assert not r["ok"] and r["top_level"] and "s992999" in r["scenes_with_problems"]


def test_meta_comes_from_the_val_summary_and_a_confirm_summary_is_refused():
    summ = {"set": "val", "scenes": {"s992200": {"recipe": "v1", "family_status": "seen_only", "any_mass_suspect": False, "any_mesh_in_old_pool": True, "identity_exact": True, "in_both_list": True,
                                                  "items": [{"id": 1, "mesh": "m1", "category": "Kiwi", "family": "Kiwi", "family_fresh": False, "mesh_in_old_pool": False, "mass_suspect": False, "volume_source": "mesh_weld"}]}}}
    m = VP.make_meta(["s992200"], summ)
    assert m["scenes"]["s992200"]["recipe"] == "v1" and m["scenes"]["s992200"]["family_fresh"] is False and m["items"]["s992200:1"]["family"] == "Kiwi" and m["items"]["s992200:1"]["mesh_in_old_pool"] is False
    with pytest.raises(SystemExit, match="REFUSED"):
        VP.make_meta(["s992200"], {**summ, "set": "confirm"})
    with pytest.raises(KeyError):
        VP.make_meta(["s992201"], summ)


def test_the_real_val_summary_and_list_give_a_complete_meta():
    summ_p, ids_p = REPO / "results" / "valcap" / "valcap_summary.json", REPO / "results" / "valcap" / "val_plates_both.txt"
    if not summ_p.exists():
        pytest.skip("results/valcap not present")
    ids = VP.read_val_ids(ids_p)
    meta = VP.make_meta(ids, json.loads(summ_p.read_text()))
    assert len(ids) == 95 and len(meta["scenes"]) == 95 and len(meta["items"]) == 381
    assert all(not v["family_fresh"] for v in meta["scenes"].values())                              # the val split has no fresh family (docs/VAL_CAPTURE.md section 0)


# ------------------------------------------------------------------------------------------------------------------------ valdev_kcal
from eval import valdev_kcal as VK  # noqa: E402


def _png(path: Path, arr) -> None:
    from PIL import Image
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.asarray(arr, np.uint8)).save(path)


def test_pass_a_overlap_expands_the_half_resolution_masks_and_links_by_iou(tmp_path):
    # GT 8 x 8: item 1 = left half (cols 0-3), item 2 = rows 0-1 of the right half, 254 = the rest.  Pass-A 4 x 4: instance "1" (mask ids 7 and 8) covers A columns 0-1 + A row 3 cols 2-3 (= GT item 1 plus 16 px of dish),
    # instance "2" covers A (0, 2:) (= GT item 2 exactly), instance "3" covers A (2, 2) only (dish pixels only)
    G = np.full((8, 8), 254, np.uint8)
    G[:, :4] = 1
    G[:2, 4:] = 2
    A = np.zeros((4, 4), np.uint8)
    A[:, 0] = 7
    A[:, 1] = 8
    A[3, 2:] = 7
    A[0, 2:] = 9
    A[2, 2] = 5
    _png(tmp_path / "gt" / "000000.png", G)
    _png(tmp_path / "a" / "000000.png", A)
    _png(tmp_path / "gt" / "000001.png", G)                                                     # a GT frame without a pass-A frame is skipped
    ov, area_a, area_g = VK.pass_a_overlap(tmp_path / "a", tmp_path / "gt", {"1": [7, 8], "2": [9], "3": [5]}, [1, 2])
    assert area_a == {"1": 40, "2": 8, "3": 4} and area_g == {1: 32, 2: 8}                       # half-resolution masks are expanded by pixel repetition (x 2 per axis)
    assert ov[("1", 1)] == 32 and ov[("1", 2)] == 0 and ov[("2", 2)] == 8 and ov[("2", 1)] == 0 and ov[("3", 1)] == 0
    inst, by_g = VK.link_instances(ov, area_a, area_g, [1, 2])
    assert inst["1"]["gid"] == 1 and abs(inst["1"]["iou"] - 32 / 40) < 1e-12 and abs(inst["1"]["purity"] - 0.8) < 1e-12 and inst["2"]["gid"] == 2 and inst["2"]["iou"] == 1.0 and inst["3"]["iou"] == 0.0
    assert by_g[1]["inst"] == "1" and by_g[2]["inst"] == "2" and by_g[2]["n_inst"] == 1 and by_g[1]["n_inst"] == 1
    # no overlap at all -> no instance is claimed for the GT item
    ov0 = {("1", 5): 0}
    assert VK.link_instances(ov0, {"1": 10}, {5: 10}, [5])[1][5]["inst"] is None


def test_shortlist_stats_ranks(monkeypatch):
    monkeypatch.setattr(VK.CC, "match_level", lambda p, t: {"exact": p == t, "row": p == t, "price": p in (t, "potstickers") and t == "gyoza"})
    st = VK.shortlist_stats("gyoza", ["dumpling", "potstickers", "gyoza", "bun"], "potstickers")
    assert st == {"rank_exact": 3, "rank_price": 2, "chosen_rank": 2, "in_exact": 1, "in_price": 1}
    st = VK.shortlist_stats("kiwi", ["apple", "pear"], None)
    assert st["rank_exact"] is None and st["rank_price"] is None and st["in_exact"] == 0 and st["chosen_rank"] is None
    assert VK.shortlist_stats("kiwi", ["a"] * 9 + ["kiwi", "kiwi"], "kiwi")["rank_exact"] == 10 and VK.shortlist_stats("kiwi", ["a"] * 10 + ["kiwi"], "x")["rank_exact"] is None     # only the top 10 count
    assert VK.compact(["a", "b"], [0.5, 0.25]) == "a:0.5000|b:0.2500" and VK.compact(["a", "b"]) == "a|b"


def test_captured_records_the_scorers_matching_and_restores_the_function():
    orig = VK.KP.assign
    j = {"arm": "BASE", "scene": "s992200", "items": [], "gt_match": {"items": {}, "gt_items": []}}
    with VK.Captured() as cap:
        assert VK.KP.assign is not orig
        VK.KP.assign(j, {}, None)
    assert VK.KP.assign is orig and cap.cells[("BASE", "s992200")]["row"] == {} and cap.cells[("BASE", "s992200")]["j"] is j


def _fake_pricing(monkeypatch):
    monkeypatch.setattr(VK, "derive_mass", lambda it: {"derive_ok": 1, "density_kind": "bulk", "density_source": "exact", "density_conf": 1.0, "mass_rule": "envelope_bulk", "kind_source": "name"})
    monkeypatch.setattr(VK, "derive_nutrition", lambda it: {"nutrition_table_row": it["name"], "kcal_per_100g_table": 60.0})
    monkeypatch.setattr(VK.CC, "match_level", lambda p, t: {"exact": p == t, "row": p == t, "price": p == t})


def _it(i, name, v, m, k, **kw):
    return {"id": i, "name": name, "name_source": "A1", "kind": "single", "volume_ml": v, "volume_pipeline_ml": v, "volume_envelope_ml": v, "mass_volume_ml": v, "footprint_cm2": 10.0, "height_mm": 20.0, "mass_g": m,
            "density_g_per_ml": (m / v if m else None), "kcal": k, "nutrition_source": "local:x", "nutrition_provenance": {"kind": "table"}, **kw}


def test_cell_rows_scored_fragment_extra_and_missed(monkeypatch):
    _fake_pricing(monkeypatch)
    gt = {"container": {"kind": "plate"}, "items": [
        {"id": 1, "name": "kiwi", "category": "Kiwi", "asset_id": "m1", "volume_ml": 50.0, "mass_g": 40.0, "kcal": 24.0},
        {"id": 2, "name": "falafel", "category": "Falafel", "asset_id": "m2", "volume_ml": 60.0, "mass_g": 55.0, "kcal": 180.0},
        {"id": 3, "name": "falafel", "category": "Falafel", "asset_id": "m3", "volume_ml": 40.0, "mass_g": 30.0, "kcal": 100.0},
        {"id": 4, "name": "pea", "volume_ml": 0.5, "mass_g": 1.0, "kcal": 1.0}]}                  # below the scoring floor: not a row
    j = {"arm": "FROZEN1", "scene": "s992200", "status": "ok", "name_counts": {"falafel": 2, "kiwi": 1},
         "items": [_it(1, "kiwi", 55.0, 44.0, 26.4), _it(2, "falafel", 54.0, 50.0, 164.0), _it(7, "falafel", 6.0, 5.0, 16.0), _it(9, "kiwi", 3.0, 2.0, 1.2)]}
    cell = {"j": j, "row": {1: 1, 2: 2}, "frag": {2: [7]}}                                     # GT 3 is missed; item 7 is a fragment of GT 2; item 9 is an extra
    meta = {"scenes": {"s992200": {"recipe": "v1", "volume_source": "mesh_weld", "any_mass_suspect": False}},
            "items": {f"s992200:{g}": {"family": f, "family_fresh": False, "mesh_in_old_pool": g == 1, "mass_suspect": False} for g, f in ((1, "Kiwi"), (2, "Falafel"), (3, "Falafel"))}}
    info = {1: {"a5_inst": "1", "a5_iou": 0.9, "a5_shortlist": "kiwi:0.2|apple:0.1", "a5_rank_exact": 1}}
    rows, sc = VK.cell_rows("auto", "FROZEN1", "T2", "s992200", gt, meta, cell, info, ["kiwi", "falafel"], True, True)
    assert [r["role"] for r in rows] == ["scored", "scored", "fragment", "scored", "extra"] and [r["gid"] for r in rows] == [1, 2, 2, 3, None]
    r1, r2, fr, r3, ex = rows
    assert r1["found"] == 1 and abs(r1["vol_ape"] - 10.0) < 1e-9 and abs(r1["mass_ape"] - 10.0) < 1e-9 and abs(r1["kcal_ape"] - 10.0) < 1e-9 and abs(r1["kcal_signed"] - 10.0) < 1e-9
    assert r1["exact"] == 1 and r1["pred_item"] == 1 and r1["a5_inst"] == "1" and r1["a5_inst_is_pred_item"] == 1 and r1["true_kcal_per_g"] == 24.0 / 40.0 and r1["kcal_per_g_used"] == 26.4 / 44.0
    assert r1["name_set_count"] == 1 and r1["n_pred_same_name"] == 2 and r1["n_gt_same_name"] == 1 and r1["namer8b_has_true_exact"] == 1 and r1["mesh_in_old_pool"] is True
    assert r2["n_fragments"] == 1 and r2["n_gt_same_name"] == 2 and r2["name_set_count"] == 2 and r2["n_pred_same_name"] == 2
    assert fr["found"] == 1 and fr["true_name"] is None and fr["pred_item"] == 7 and fr["gid"] == 2 and fr["pred_kcal"] == 16.0
    assert r3["found"] == 0 and r3.get("pred_item") is None and r3["vol_ape"] == 100.0 and r3["vol_signed"] == -100.0 and r3["kcal_ape"] == 100.0 and r3["mass_ape"] == 100.0 and r3["exact"] == 0
    assert ex["gid"] is None and ex["pred_item"] == 9 and ex["pred_name"] == "kiwi" and ex.get("true_name") is None
    assert sc["n_found"] == 2 and sc["n_fragments"] == 1 and sc["n_extras"] == 1 and sc["n_kept_items"] == 4 and abs(sc["pred_kcal_all"] - (26.4 + 164.0 + 16.0 + 1.2)) < 1e-9
    assert abs(sc["pred_kcal_rows"] - (26.4 + 164.0)) < 1e-9 and sc["pred_kcal_fragments"] == 16.0 and sc["pred_kcal_extras"] == 1.2 and sc["missed_true_kcal"] == 100.0 and sc["true_kcal"] == 304.0


def test_cell_rows_for_a_failed_cell_misses_every_scored_item_and_a_truth_without_mass_has_no_mass_error(monkeypatch):
    _fake_pricing(monkeypatch)
    gt = {"container": {"kind": "plate"}, "items": [{"id": 1, "name": "kiwi", "volume_ml": 50.0, "mass_g": None, "kcal": None}, {"id": 2, "name": "leaf", "volume_ml": 20.0, "mass_g": 10.0, "kcal": 5.0}]}
    rows, sc = VK.cell_rows("auto", "BASE", "T0", "s992201", gt, {}, None, {}, None, False, False, "absent run file")
    assert [r["found"] for r in rows] == [0, 0] and all(r["vol_ape"] == 100.0 and r.get("kcal_ape") is None and r.get("mass_ape") is None for r in rows)
    assert sc["status"] == "pipeline_failure" and sc["failure_reason"] == "absent run file" and sc["n_found"] == 0 and sc["true_kcal"] is None and sc["pred_kcal_all"] == 0.0


def test_merge_concatenates_and_keeps_the_a5_tables_of_the_first_input(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    rows_a = [{"label": "auto", "arm": "BASE", "scene": "s1", "role": "scored", "gid": 1}]
    rows_b = [{"label": "M", "arm": "BASE_M", "scene": "s1", "role": "scored", "gid": 1}]
    VK.FS.write_csv(a / "kcal_inputs.csv", VK.ITEM_COLS, rows_a)
    VK.FS.write_csv(b / "kcal_inputs.csv", VK.ITEM_COLS, rows_b)
    VK.FS.write_csv(a / "kcal_scenes.csv", VK.SCENE_COLS, [{"label": "auto", "arm": "BASE", "scene": "s1"}])
    VK.FS.write_csv(b / "kcal_scenes.csv", VK.SCENE_COLS, [{"label": "M", "arm": "BASE_M", "scene": "s1"}])
    VK.FS.write_csv(a / "a5_instances.csv", VK.INST_COLS, [{"cap": "T0", "scene": "s1", "inst": "1"}])
    n = VK.merge([a, b], tmp_path / "o")
    assert n == {"kcal_inputs.csv": 2, "kcal_scenes.csv": 2}
    got = VK.FS.read_csv(tmp_path / "o" / "kcal_inputs.csv")
    assert [r["arm"] for r in got] == ["BASE", "BASE_M"] and (tmp_path / "o" / "a5_instances.csv").exists() and not (tmp_path / "o" / "a5_candidates.csv").exists()


def test_compare_with_scorer_flags_a_difference(tmp_path):
    items = [{"arm": "BASE", "scene": "s1", "gid": 1, "found": 1, "V_hat": 10.5, "ape": 5.0, "pred_name": "kiwi"}]
    scenes = [{"arm": "BASE", "scene": "s1", "status": "ok", "extras": 0, "tot_k_ape": 12.25}]
    VK.FS.write_csv(tmp_path / "rows_items.csv", VK.FS.ITEM_FIELDS, items)
    VK.FS.write_csv(tmp_path / "rows_scenes.csv", VK.FS.SCENE_FIELDS, scenes)
    ok = VK.compare_with_scorer(items, scenes, tmp_path)
    assert ok["identical"] and ok["items"]["mine"] == 1
    items2 = [dict(items[0], V_hat=10.6)]
    bad = VK.compare_with_scorer(items2, scenes, tmp_path)
    assert not bad["identical"] and bad["items"]["field_differences"] == 1 and bad["items"]["examples"][0][1] == "V_hat"
    assert VK.compare_with_scorer([dict(items[0], V_hat=10.5 + 1e-12)], scenes, tmp_path)["identical"]                  # float round-off is not a difference


# ------------------------------------------------------------------------------------------------------------------------ valdev_table
from eval import valdev_table as VT  # noqa: E402


def _rows(rng, arms=("BASE", "FROZEN1"), n_scenes=8):
    """Synthetic scorer item rows: 2-3 items per scene, the same (scene, gid) keys in every arm."""
    out = []
    for s in range(n_scenes):
        for g in range(1, 2 + (s % 3) + 1):
            for a in arms:
                found = int(rng.random() > 0.1)
                out.append({"arm": a, "scene": f"s99220{s}", "gid": g, "found": found, "ape": 100.0 if not found else float(rng.uniform(1, 40)), "signed": -100.0 if not found else float(rng.uniform(-30, 30)),
                            "exact": int(found and rng.random() > 0.4), "price": int(found and rng.random() > 0.2), "recipe": "v1" if s % 2 == 0 else "v2", "mesh_in_old_pool": str(g == 1), "family_fresh": "False",
                            "family": "Kiwi" if g == 1 else "Falafel"})
    return out


def test_item_stats_equal_the_frozen_scorers_absolute():
    rows = _rows(np.random.default_rng(1))
    sc_rows = [{"arm": a, "scene": f"s99220{s}", "status": "ok", "extras": 0, "missed_share": 0.0, "extra_vol_share": 0.0, "runtime_s": 1.0, "tot_v_ape": 5.0, "tot_k_ape": 10.0, "tot_k_sgn": -3.0, "kcal_pop": 1,
                "kcal_ok": 1} for a in ("BASE", "FROZEN1") for s in range(8)]
    R = VT.FS.Rows(rows, sc_rows)
    ab = VT.FS.absolute(R, "BASE", 200)
    st = VT.item_stats(VT.by_arm(rows)["BASE"], 200)
    for k in ("median_ape", "median_signed_found", "rnri_exact", "rnri_price", "name_acc_found_price"):
        assert np.allclose(st[k], ab[k]), k
    assert st["n_items"] == ab["n_items"] and st["n_scenes"] == ab["n_scenes"] and abs(st["missed_share"] - ab["missed_share_items"]) < 1e-12


def test_by_arm_refuses_arms_with_different_rows():
    rows = _rows(np.random.default_rng(2))
    bad = [r for r in rows if not (r["arm"] == "FROZEN1" and r["scene"] == "s992200" and r["gid"] == 1)]
    with pytest.raises(SystemExit, match="same"):
        VT.by_arm(bad)


def test_splits_use_the_base_rows_for_every_arm_and_pair_against_base():
    rng = np.random.default_rng(3)
    rows = _rows(rng, arms=("BASE", "CAP", "FROZEN1"))
    ib = VT.by_arm(rows)
    scenes = [{"arm": a, "scene": f"s99220{s}", "kcal_pop": 1, "tot_k_ape": 10.0 + s, "tot_k_sgn": -2.0, "tot_v_ape": 4.0} for a in ib for s in range(8)]
    sb = {a: sorted([r for r in scenes if r["arm"] == a], key=lambda r: r["scene"]) for a in ib}
    sp = VT.splits(ib, sb, ("recipe", "mesh_in_old_pool"), ("BASE", "CAP", "FROZEN1"), 100)
    assert set(sp["recipe"]) == {"v1", "v2"} and set(sp["mesh_in_old_pool"]) == {"True", "False"}
    n1 = sum(1 for r in ib["BASE"] if r["recipe"] == "v1")
    assert sp["recipe"]["v1"]["n_items"] == n1 and all(sp["recipe"]["v1"]["arms"][a]["n_items"] == n1 for a in ("BASE", "CAP", "FROZEN1"))
    assert set(sp["recipe"]["v1"]["paired_vs_BASE"]) == {"CAP", "FROZEN1"} and sp["recipe"]["v1"]["paired_vs_BASE"]["CAP"]["median_ape"]["n"] == n1
    assert sp["recipe"]["v1"]["scene_level"]["BASE"]["n_scenes"] == 4 and sp["recipe"]["v1"]["scene_level"]["BASE"]["n_scenes_kcal_pop"] == 4 and "scene_level" not in sp["mesh_in_old_pool"]["True"]
    md = VT.splits_md(sp, ("BASE", "CAP", "FROZEN1"))
    assert "new mesh (not in the old pool)" in md and "mesh from the old 51-mesh pool" in md and "by recipe" in md and "per-plate kcal APE" in md


def test_mass_stats_population_and_pairing():
    def kr(arm, scene, gid, found, mape, msgn, susp=0, kok=1):
        return {"label": "auto", "arm": arm, "scene": scene, "gid": gid, "role": "scored", "found": found, "mass_ape": mape, "mass_signed": msgn, "kcal_ape": mape, "mass_suspect": susp, "kcal_ok": kok}
    rows = []
    for a, off in (("BASE", 0.0), ("CAP", -2.0)):
        for s in range(6):
            for g in (1, 2):
                rows.append(kr(a, f"s99220{s}", g, 1, 10.0 + s + off, 5.0 + off, susp=int(s == 5 and g == 2)))
    rows.append({"label": "M", "arm": "BASE_M", "scene": "s992200", "gid": 1, "role": "scored", "found": 1, "mass_ape": 1, "mass_signed": 1, "kcal_ape": 1, "mass_suspect": 0, "kcal_ok": 1})
    rows.append({"label": "auto", "arm": "BASE", "scene": "s992200", "gid": 1, "role": "extra", "found": 1})                  # not a scored row: ignored
    mb = VT.mass_rows(rows)
    assert sorted(mb) == ["BASE", "CAP"]
    ms = VT.mass_stats(mb, 100, True)
    assert ms["n_items"] == 11 and ms["arms"]["BASE"]["n_items"] == 11                                                          # the suspect item is out for every arm
    assert abs(ms["arms"]["CAP"]["paired_vs_BASE_median_mass_ape"]["point"] + 2.0) < 1e-9 and ms["arms"]["BASE"]["median_mass_ape"][0] == 12.0
    assert VT.mass_stats(mb, 100, False)["n_items"] == 12


def test_dev_vs_val_and_famm_markdown_render_from_the_real_dev_summaries():
    d = REPO / "results" / "frozen" / "dev" / "summary.json"
    f = REPO / "results" / "famm" / "dev" / "famm_dev.json"
    if not (d.exists() and f.exists()):
        pytest.skip("results/frozen/dev or results/famm/dev not present")
    D, F = json.loads(d.read_text()), json.loads(f.read_text())
    md = VT.dev_vs_val_md(D, D, ("BASE", "FROZEN1"))
    assert "DEV (21)" in md and "VAL (95)" in md and "13.3 [9.8, 18.9]" in md and "FROZEN1 - BASE" in md and "-3.3 [-9.3, +1.8]" in md
    fm = VT.famm_md(F)
    assert "BASE_M" not in fm and "M (masks first)" in fm and "2 of 21" in fm


def test_scene_fields_are_joined_and_a_missing_scene_is_an_error(tmp_path):
    tab = tmp_path / "t.tsv"
    tab.write_text("scene\trecipe\tlayout\tstratum\ns992200\tv1\tcrowded\tmixed\ns992201\tv1\tsparse\tsparse\n")
    items = [{"scene": "s992200", "gid": 1}, {"scene": "s992201", "gid": 1}]
    scenes = [{"scene": "s992200"}, {"scene": "s992201"}]
    VT.join_scene_fields(items, scenes, tab)
    assert items[0]["stratum"] == "mixed" and items[1]["layout"] == "sparse" and scenes[1]["stratum"] == "sparse"
    with pytest.raises(SystemExit, match="not in the scene table"):
        VT.join_scene_fields([{"scene": "s992999"}], [], tab)


def test_plate_mass_stats_use_the_kcal_population_and_pair_against_base():
    def sr(arm, scene, true_m, pred_m, pop=1, label="auto"):
        return {"label": label, "arm": arm, "scene": scene, "kcal_pop": pop, "true_mass_g": true_m, "pred_mass_g_all": pred_m}
    rows = []
    for a, f in (("BASE", 1.2), ("CAP", 1.1)):
        for s in range(5):
            rows.append(sr(a, f"s99220{s}", 100.0, 100.0 * f))
        rows.append(sr(a, "s992299", 100.0, 500.0, pop=0))                                       # not in the kcal population
    rows.append(sr("BASE_M", "s992200", 100.0, 100.0, label="M"))                                # another label: ignored
    out = VT.plate_mass_stats(rows, 100)
    assert sorted(out["arms"]) == ["BASE", "CAP"] and out["arms"]["BASE"]["n_scenes"] == 5
    assert abs(out["arms"]["BASE"]["median_plate_mass_ape"][0] - 20.0) < 1e-9 and abs(out["arms"]["CAP"]["median_plate_mass_signed"][0] - 10.0) < 1e-9
    assert abs(out["arms"]["CAP"]["paired_vs_BASE_median_plate_mass_ape"]["point"] + 10.0) < 1e-9


def test_cross_check_kcal_agrees_and_flags_a_difference():
    kc = [{"label": "auto", "arm": "BASE", "scene": "s1", "gid": "1", "role": "scored", "vol_ape": "10.0", "vol_signed": "-10.0", "kcal_ape": "5.5", "exact": "1", "price": "1", "found": "1", "pred_name": "kiwi", "true_kcal": "24.0",
           "pred_kcal": "25.0", "true_name": "kiwi", "true_volume_ml": "50.0"},
          {"label": "auto", "arm": "BASE", "scene": "s1", "gid": "2", "role": "scored", "vol_ape": "100.0", "vol_signed": "-100.0", "kcal_ape": "100.0", "exact": "0", "price": "0", "found": "0", "pred_name": "", "true_kcal": "10.0",
           "pred_kcal": "", "true_name": "egg", "true_volume_ml": "20.0"},
          {"label": "auto", "arm": "BASE", "scene": "s1", "gid": "", "role": "extra"}]
    items = [{"arm": "BASE", "scene": "s1", "gid": "1", "ape": "10.0", "signed": "-10.0", "k_ape": "5.5", "exact": "1", "price": "1", "found": "1", "pred_name": "kiwi", "true_kcal": "24.0", "pred_kcal": "25.0", "true_name": "kiwi", "V_g": "50.0"},
             {"arm": "BASE", "scene": "s1", "gid": "2", "ape": "100.0", "signed": "-100.0", "k_ape": "100.0", "exact": "0", "price": "0", "found": "0", "pred_name": "", "true_kcal": "10.0", "pred_kcal": "0.0", "true_name": "egg", "V_g": "20.0"}]
    assert VT.cross_check_kcal(kc, items)["ok"]
    kc[0]["kcal_ape"] = "6.5"
    out = VT.cross_check_kcal(kc, items)
    assert not out["ok"] and out["mismatches"] == {"kcal_ape": 1}


def test_shortlist_recall_per_capture():
    def kr(arm, cap, scene, gid, inx, inp, rex, rpr, ex, pr, label="auto", role="scored", sl="a:0.2|b:0.1"):
        return {"label": label, "arm": arm, "cap": cap, "scene": scene, "gid": gid, "role": role, "a5_shortlist": sl, "a5_in_shortlist_exact": inx, "a5_in_shortlist_price": inp, "a5_rank_exact": rex, "a5_rank_price": rpr,
                "exact": ex, "price": pr}
    rows = [kr("SEG", "T0", "s1", 1, "1", "1", "1", "1", "1", "1"), kr("SEG", "T0", "s1", 2, "1", "1", "3", "2", "0", "1"), kr("SEG", "T0", "s2", 1, "0", "1", "", "4", "0", "0"), kr("SEG", "T0", "s2", 2, "0", "0", "", "", "0", "0"),
            kr("FROZEN1", "T2", "s1", 1, "1", "1", "2", "1", "1", "1"), kr("BASE", "T0", "s1", 1, "1", "1", "1", "1", "1", "1"), kr("SEG", "T0", "s3", 1, "", "", "", "", "0", "0", sl=""),
            kr("SEG", "T0", "s1", 1, "1", "1", "1", "1", "1", "1", label="M")]
    out = VT.shortlist_recall(rows, 50)
    assert sorted(out) == ["T0", "T2"] and out["T0"]["arm"] == "SEG" and out["T0"]["n_items"] == 4 and out["T2"]["n_items"] == 1
    assert out["T0"]["in_top10_exact"][0] == 0.5 and out["T0"]["in_top10_price"][0] == 0.75 and out["T0"]["top1_exact"][0] == 0.25 and out["T0"]["top1_price"][0] == 0.25 and out["T0"]["final_exact"][0] == 0.25 and out["T0"]["final_price"][0] == 0.5
    md = VT.shortlist_md({"VAL": out})
    assert "T0 (SEG)" in md and "50.0 [" in md


# ------------------------------------------------------------------------------------------------------------------------ valdev_kcal_family
def test_kcal_family_ratios(tmp_path):
    import csv

    from eval import valdev_kcal_family as KF
    cols = ["label", "arm", "scene", "role", "family", "kcal_pop", "true_kcal", "true_kcal_per_g", "pred_kcal", "kcal_per_g_used"]
    rows = []

    def add(label, arm, role, fam, pop, t, tg, p, pg, scene="s1"):
        rows.append(dict(zip(cols, [label, arm, scene, role, fam, pop, t, tg, p, pg])))
    for arm, (pa1, pa2, pb) in {"BASE": (50, 150, 25), "FROZEN1": (100, 100, 100)}.items():
        add("auto", arm, "scored", "A", 1, 100, 2.0, pa1, 1.0)
        add("auto", arm, "scored", "A", 1, 100, 2.0, pa2, 3.0)
        add("auto", arm, "scored", "B", 1, 100, 1.0, pb, 0.25)
    add("auto", "BASE", "extra", "A", 1, 0, "", 999, 1.0)           # an extra item is not a scored item
    add("M", "BASE", "scored", "A", 1, 100, 2.0, 999, 1.0)          # family M is another label
    add("auto", "BASE", "scored", "A", 0, 100, 2.0, 999, 1.0)       # outside the kcal population
    f = tmp_path / "k.csv"
    with open(f, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)
    res = KF.by_family(KF.load(f), ["BASE", "FROZEN1"])
    assert res["population"]["items_per_arm"] == 3
    assert abs(res["families"]["A"]["true_kcal_share"] - 2 / 3) < 1e-12
    assert abs(res["families"]["A"]["arms"]["BASE"]["pred_over_true_kcal"] - 1.0) < 1e-12
    assert abs(res["families"]["B"]["arms"]["BASE"]["pred_over_true_kcal"] - 0.25) < 1e-12
    assert abs(res["overall"]["BASE"] - 0.75) < 1e-12 and abs(res["overall"]["FROZEN1"] - 1.0) < 1e-12
    assert "all families" in KF.to_md(res)
