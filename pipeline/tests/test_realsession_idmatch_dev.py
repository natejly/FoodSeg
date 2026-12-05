"""pipeline/eval/realsession_idmatch_dev.py: the development comparison of the identities R (registered matcher), G (geometry) and Z (region) on the validation plates (amendment A5, point 9 (1)).
Synthetic scenes, ground-truth masks, label maps, published rows and run files only."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from eval import realsession_idmatch as I  # noqa: E402
from eval import realsession_idmatch_dev as V  # noqa: E402
from test_realsession_idmatch import _write_frames  # noqa: E402

W, H, MW, MH = 192, 144, 96, 72
ELEV = [50, 60, 70, 65, 55, 45, 62, 58, 61, 59, 66, 67]            # the most overhead of the first ten: frame 2, then 3, 6, 8 ...


def _gt_map(regions: dict[int, tuple[int, int, int, int]]) -> np.ndarray:
    m = np.zeros((H, W), np.uint8)
    for gid, (r0, r1, c0, c1) in regions.items():
        m[r0:r1, c0:c1] = gid
    return m


def _lm(regions: dict[int, tuple[int, int, int, int]]) -> np.ndarray:
    m = np.zeros((MH, MW), np.uint8)
    for lab, (r0, r1, c0, c1) in regions.items():
        m[r0:r1, c0:c1] = lab
    return m


GT_APPLE_BREAD = {1: (20, 60, 20, 60), 2: (80, 120, 120, 160)}              # 40 x 40 = 1600 pixels each
LM_APPLE_BREAD = {1: (10, 30, 10, 30), 2: (40, 60, 60, 80)}                  # the same regions at half resolution


def make_cache(cache: Path, scene: str, gt_by_frame: dict[int, np.ndarray], lm_by_frame: dict[int, np.ndarray], ids=(1, 2)) -> None:
    sd = cache / "scans" / "valcap" / "T2" / "scans" / scene
    _write_frames(sd, ELEV)
    (sd / "gt" / "masks").mkdir(parents=True, exist_ok=True)
    (sd / "gt" / "masks" / "instances.json").write_text(json.dumps({str(i): {"name": f"food{i}"} for i in ids} | {"254": {"name": "container"}}))
    for fr, m in gt_by_frame.items():
        Image.fromarray(m).save(sd / "gt" / "masks" / f"{fr:06d}.png")
    ld = cache / "scans" / "valdev" / "main" / "runs" / "FROZEN1" / "val" / f"{scene}.masks"
    ld.mkdir(parents=True, exist_ok=True)
    for fr, m in lm_by_frame.items():
        Image.fromarray(m).save(ld / f"{fr:06d}.png")


ALL_FRAMES = list(range(10))


# ------------------------------------------------------------------------------------------------------------ the clicks

def test_clicks_are_the_centroid_of_the_ground_truth_mask_in_the_most_overhead_frame_in_which_all_foods_are_visible(tmp_path):
    cache = tmp_path / "cache"
    make_cache(cache, "s1", {f: _gt_map(GT_APPLE_BREAD) for f in ALL_FRAMES}, {f: _lm(LM_APPLE_BREAD) for f in ALL_FRAMES})
    c = V.scene_clicks(cache, "s1", [1, 2])
    assert c["annotated"] and c["frame"] == 2 and c["rank"] == 0 and (c["w"], c["h"]) == (W, H)
    assert c["points"] == {1: (40.5, 40.5), 2: (140.5, 100.5)}                 # centroid (40.0, 40.0) lies in pixel (40, 40): its centre


def test_a_food_that_is_not_visible_in_the_best_frame_sends_the_scene_to_the_next_ranked_frame(tmp_path):
    cache = tmp_path / "cache"
    tiny = {1: (20, 60, 20 + 0, 20 + 12), 2: (80, 120, 120, 160)}                # food 1 has only 40 x 12 = 480 pixels in frame 2: not visible (the limit is 500)
    gts = {f: _gt_map(GT_APPLE_BREAD) for f in ALL_FRAMES}
    gts[2] = _gt_map(tiny)
    make_cache(cache, "s1", gts, {f: _lm(LM_APPLE_BREAD) for f in ALL_FRAMES})
    c = V.scene_clicks(cache, "s1", [1, 2])
    assert c["annotated"] and c["frame"] == 3 and c["rank"] == 1 and c["tried"] == 2           # frame 3 is the second most overhead (65 degrees)


def test_a_scene_in_which_no_frame_shows_every_food_is_not_annotated_and_says_why(tmp_path):
    cache = tmp_path / "cache"
    gts = {f: _gt_map({1: (20, 60, 20, 60)}) for f in ALL_FRAMES}                            # food 2 is never in the image
    make_cache(cache, "s1", gts, {f: _lm(LM_APPLE_BREAD) for f in ALL_FRAMES})
    c = V.scene_clicks(cache, "s1", [1, 2])
    assert not c["annotated"] and "no candidate frame shows every scored food" in c["reason"] and c["tried"] == 10
    make_cache(cache, "s2", {f: _gt_map(GT_APPLE_BREAD) for f in ALL_FRAMES}, {f: _lm(LM_APPLE_BREAD) for f in ALL_FRAMES}, ids=(1,))
    c2 = V.scene_clicks(cache, "s2", [1, 2])
    assert not c2["annotated"] and "not in instances.json" in c2["reason"]


def test_the_ground_truth_map_is_scaled_to_the_image_when_its_size_differs(tmp_path):
    cache = tmp_path / "cache"
    half = np.zeros((H // 2, W // 2), np.uint8)
    half[10:30, 10:30] = 1
    half[40:60, 60:80] = 2
    make_cache(cache, "s1", {f: half for f in ALL_FRAMES}, {f: _lm(LM_APPLE_BREAD) for f in ALL_FRAMES})
    # 20 x 20 = 400 pixels at half resolution: below the 500-pixel visibility limit, which counts pixels of the map as stored
    assert not V.scene_clicks(cache, "s1", [1, 2])["annotated"]
    big = np.zeros((H // 2, W // 2), np.uint8)
    big[5:35, 5:35] = 1
    big[40:70, 60:90] = 2
    make_cache(cache, "s2", {f: big for f in ALL_FRAMES}, {f: _lm(LM_APPLE_BREAD) for f in ALL_FRAMES})
    c = V.scene_clicks(cache, "s2", [1, 2])
    assert c["annotated"] and c["points"][1] == (41.0, 41.0)                                  # the centre of map pixel (20, 20) is (20.5, 20.5): the image point (41, 41)


# ------------------------------------------------------------------------------------------------------------ statistics

def test_paired_difference_has_the_point_estimate_of_the_difference_and_a_reproducible_scene_bootstrap():
    a = [10.0, -20.0, 5.0, 8.0, -3.0, 9.0]
    b = [8.0, -10.0, 5.0, 6.0, -3.0, 7.0]
    cl = ["s1", "s1", "s2", "s2", "s3", "s3"]
    d = V.paired_diff(a, b, cl, "median_abs", B=500, seed=1)
    assert d["n"] == 6 and d["est"] == pytest.approx(np.median(np.abs(a)) - np.median(np.abs(b))) and d["lo"] <= d["est"] <= d["hi"]
    assert V.paired_diff(a, b, cl, "median_abs", B=500, seed=1) == d
    m = V.paired_diff(a, b, cl, "mean_signed", B=500, seed=1)
    assert m["est"] == pytest.approx(np.mean(a) - np.mean(b))
    assert V.paired_diff([], [], [], "mean_signed")["est"] is None
    one = V.paired_diff([1.0, 2.0], [0.0, 0.0], ["a", "a"], "mean_signed")
    assert one["lo"] is None and one["est"] == pytest.approx(1.5)


_SAME = object()


def _cell(scene, gid, g, r, z, vg=100.0, zo=None, route=None, zf=_SAME, zf_outcome=None, zf_via=None, p=None, p_top=None):
    """one cell of `val_cells.csv`; ZF (A5.2) equals Z unless `zf` is given (the item, or None); P = the projection alone (item, top count)."""
    err = lambda i: None if i is None else {1: 10.0, 2: -20.0, 3: 5.0}[i]       # noqa: E731
    out_z = zo or ("matched" if z is not None else "missing")
    zf_i = z if zf is _SAME else zf
    out_zf = out_z if zf is _SAME else (zf_outcome or ("matched" if zf_i is not None else "missing"))
    via = ("mask" if out_z != "missing" else None) if zf is _SAME else zf_via
    return {"scene": scene, "gid": gid, "true_name": "x", "V_g": vg, "G_item": g, "R_item": r, "Z_item": z, "Z_outcome": out_z, "Z_label": 1,
            "route_R_vs_G": route, "G_err": err(g), "R_err": err(r), "Z_err": err(z), "ZF_item": zf_i, "ZF_outcome": out_zf, "ZF_via": via, "ZF_err": err(zf_i),
            "P_item": p, "P_top": p_top, "P_second": 0 if p_top is not None else None}


def _rec(scene, cells, competing=False, merged=(), extra=(), z_status="ok", r_error=None, applied=False, zf_merged=(), zf_extra=()):
    return {"scene": scene, "competing": competing, "cells": cells, "merged_items": list(merged), "extra_items": list(extra), "z_status": z_status, "R_error": r_error,
            "fallback": {"applied": applied, "reason": "" if applied else "no missing food", "foods": {}}, "zf_merged_items": list(zf_merged), "zf_extra_items": list(zf_extra)}


def test_summary_counts_differences_outcomes_and_the_split_of_extra_items():
    recs = [_rec("a", [_cell("a", 1, 1, 2, 1, route="competing leftovers by volume"), _cell("a", 2, 2, 1, 2, route="competing leftovers by volume")], competing=True, extra=[{"item": 9, "volume_ml": 4.0, "G_role": "absorbed fragment"}]),
            _rec("b", [_cell("b", 1, 3, 3, None, zo="missing"), _cell("b", 2, 1, 1, 1)], merged=[7], extra=[{"item": 8, "volume_ml": 6.0, "G_role": "extra"}]),
            _rec("c", [_cell("c", 1, 2, None, None, zo="ambiguous")], z_status="no label map", r_error="math domain error")]
    s = V.summarize_population(recs, B=200, seed=1)
    assert s["scenes"] == 3 and s["items"] == 5 and s["scenes_with_competing_leftovers"] == 1
    assert s["differ"]["R_vs_G"] == {"items": 3, "scenes": 2, "swaps": 2, "one_sided": 1}                # a1, a2 swapped; c1 has no R item
    assert s["differ"]["Z_vs_G"] == {"items": 2, "scenes": 2, "swaps": 0, "one_sided": 2}                 # b1 and c1 have no Z item; Z agrees with G on a1, a2, b2
    assert s["R_vs_G_by_route"] == {"competing leftovers by volume": 2} and s["R_matcher_errors"] == {"c": "math domain error"}
    assert s["Z_outcomes"] == {"matched": 3, "missing": 1, "ambiguous": 1} and s["merged_items"] == 1 and s["extra_items"] == 2 and s["extra_volume_ml"] == 10.0
    assert s["extra_by_G_role"] == {"absorbed fragment": 1, "extra": 1} and s["Z_not_evaluated_scenes"] == ["c"]
    assert s["G"]["assigned"] == 5 and s["R"]["assigned"] == 4 and s["Z"]["assigned"] == 3 and s["Z"]["not_assigned"] == 2
    assert s["Z"]["median_abs_misses_as_100"] == pytest.approx(float(np.median([10.0, 20.0, 10.0, 100.0, 100.0])))
    assert s["Z_against_G"] == {"same item": 3 - 0, "Z missing": 1, "Z ambiguous": 1}


def test_the_summary_of_the_fallback_counts_assignments_agreement_and_changes_of_earlier_outcomes():
    recs = [_rec("a", [_cell("a", 1, 1, 1, 1, p=1, p_top=200), _cell("a", 2, 2, 2, None, zo="missing", zf=2, zf_via="projection", p=2, p_top=300)], applied=True),           # a missing food assigned to G's item
            _rec("b", [_cell("b", 1, 3, 3, None, zo="missing", zf=1, zf_via="projection", p=1, p_top=90), _cell("b", 2, 1, 1, 1, p=1, p_top=500)], applied=True),   # assigned to another item than G's
            _rec("c", [_cell("c", 1, 2, 2, None, zo="missing"), _cell("c", 2, 1, 1, 1, p=3, p_top=70)], applied=True),                                         # stays missing; projection alone disagrees with a mask claim
            _rec("d", [_cell("d", 1, None, None, None, zo="missing", zf=None, zf_via=None), _cell("d", 2, 1, 1, 1, p=None, p_top=40)], applied=False)]        # no lift file: not applied
    recs[3]["cells"][0]["G_item"] = None
    s = V.summarize_population(recs, B=100, seed=1)
    f = s["fallback"]
    assert (f["foods"], f["missing_under_A5"], f["assigned"], f["ambiguous"], f["still_missing"]) == (8, 4, 2, 0, 2)
    assert (f["assigned_agree_with_G"], f["assigned_differ_from_G"], f["assigned_G_has_no_item"], f["earlier_assignments_changed"]) == (1, 1, 0, 0)
    assert f["scenes_with_a_missing_food"] == ["a", "b", "c", "d"] and f["scenes_where_the_fallback_was_not_applied"] == ["d"]
    assert s["ZF_outcomes"] == {"matched": 6, "missing": 2, "ambiguous": 0} and s["Z_outcomes"] == {"matched": 4, "missing": 4, "ambiguous": 0}
    assert s["ZF"]["assigned"] == 6 and s["Z"]["assigned"] == 4 and s["differ"]["ZF_vs_G"] == {"items": 2, "scenes": 2, "swaps": 1, "one_sided": 1}        # b1 differs (swap); c1... G 2 vs none; d1 both none
    po = s["projection_only"]
    assert po["foods_with_a_mask_claim"] == 4 and po["agree_with_mask_claim"] == 2 and po["differ_from_mask_claim"] == 1 and po["no_assignment"] == 1 and po["no_readable_input"] == 0
    # a food that A5 matched whose item changes under A5.2 is counted as a change of an earlier assignment
    bad = [_rec("e", [_cell("e", 1, 1, 1, 1, zf=2, zf_via="projection", zf_outcome="matched")], applied=True)]
    assert V.summarize_population(bad, B=50, seed=1)["fallback"]["earlier_assignments_changed"] == 1
    mk = V.pop_table("t", s)
    text = "\n".join(mk)
    assert "ZF region identity + projection fallback (A5.2)" in text and "Fallback of amendment A5.2" in text and "the fallback assigns 2 by projection" in text


def test_ambiguous_foods_are_not_compared_with_the_projection_and_a_change_of_one_counts_as_a_change_of_an_earlier_outcome():
    amb = _cell("a", 1, 1, 1, None, zo="ambiguous", zf=None, zf_outcome="ambiguous", zf_via="mask", p=1, p_top=300)           # Z and ZF call it ambiguous: no single item to compare the projection with
    ok = _cell("a", 2, 2, 2, 2, p=2, p_top=100)
    s = V.summarize_population([_rec("a", [amb, ok], applied=True)], B=50, seed=1)
    assert s["fallback"]["earlier_assignments_changed"] == 0 and s["projection_only"]["foods_with_a_mask_claim"] == 1 and s["projection_only"]["agree_with_mask_claim"] == 1
    moved = _cell("a", 1, 1, 1, None, zo="ambiguous", zf=1, zf_outcome="matched", zf_via="projection", p=1, p_top=300)       # an ambiguous food of A5 that A5.2 turns into a matched one: a change
    s2 = V.summarize_population([_rec("a", [moved, ok], applied=True)], B=50, seed=1)
    assert s2["fallback"]["earlier_assignments_changed"] == 1 and s2["fallback"]["assigned"] == 0                      # it was not missing, so it is not an assignment of the fallback either


def test_a_flagged_item_cannot_compete_for_a_leftover_food():
    truth = [{"item_id": "1", "food_name": "apple", "vol_truth_ml": 100.0}]
    usable = {"item_id": 1, "name": "q", "volume_ml": 98.0, "mass_g": None, "kcal": None}
    flagged = {"item_id": 2, "name": "r", "volume_ml": -3.0, "mass_g": None, "kcal": None}
    other = {"item_id": 3, "name": "s", "volume_ml": 50.0, "mass_g": None, "kcal": None}
    assert V.match_detail(truth, [usable, flagged])[2] is False                                                           # one leftover food, one usable item: nothing competes
    assert V.match_detail(truth, [usable, flagged, other])[2] is True                                                      # two usable items compete for the food
    named = dict(usable, name="apple")
    assert V.match_detail(truth, [named, flagged])[2] is False


def test_the_unchanged_check_does_not_pass_vacuously_and_sees_an_extra_cell(tmp_path):
    cells = [{"order": "automatic", "scene": "s1", "gid": "1", "Z_item": "1", "Z_err": "2.5"}, {"order": "automatic", "scene": "s1", "gid": "2", "Z_item": "", "Z_err": ""}]
    old = _folder_for_unchanged(tmp_path, "old", cells, {"Z": {"assigned": 1}})
    same = _folder_for_unchanged(tmp_path, "same", cells, {"Z": {"assigned": 1}})
    assert V.unchanged_check(old, same)["pass"]
    extra = _folder_for_unchanged(tmp_path, "extra", cells + [{"order": "automatic", "scene": "s9", "gid": "1", "Z_item": "3", "Z_err": "1.0"}], {"Z": {"assigned": 1}})
    assert not V.unchanged_check(old, extra)["pass"] and not V.unchanged_check(old, extra)["keys_equal"]                    # a cell that is only in the new folder
    gone = _folder_for_unchanged(tmp_path, "gone", cells, {"Z": {"assigned": 1}})
    (gone / "val_gt_clicks.csv").unlink()
    c = V.unchanged_check(old, gone)
    assert not c["pass"] and not c["files_present"]                                                                       # a companion file that is missing is not "identical"
    empty = tmp_path / "empty"
    empty.mkdir()
    (empty / "val_cells.csv").write_text("order,scene,gid,Z_item\n")
    (empty / "val_compare.json").write_text("{}")
    (empty / "val_scene_status.csv").write_text("x\n")
    (empty / "val_gt_clicks.csv").write_text("x\n")
    assert not V.unchanged_check(empty, empty)["pass"]                                                                   # two empty folders prove nothing


def _folder_for_unchanged(tmp_path, name, cells, summary):
    d = tmp_path / name
    d.mkdir()
    with (d / "val_cells.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(cells[0]))
        w.writeheader()
        w.writerows(cells)
    (d / "val_compare.json").write_text(json.dumps(summary))
    (d / "val_scene_status.csv").write_text("scene\ns1\n")
    (d / "val_gt_clicks.csv").write_text("scan_folder\ns1\n")
    return d


def test_the_population_of_the_replay_has_the_same_tests_in_the_same_order():
    rows = [{"gid": "1", "found": "1", "row_item": "1", "V_hat": "10.0"}, {"gid": "2", "found": "1", "row_item": "2", "V_hat": "20.0"}]
    items = [{"item_id": 1, "volume_ml": 10.0}, {"item_id": 2, "volume_ml": 20.0}]
    ok = {"items": items, "error": None}
    assert V.replay_population("s", rows, ok) is None
    assert V.replay_population("s", rows, None) == "missing or failed prediction" and V.replay_population("s", rows, {"items": items, "error": "boom"}) == "missing or failed prediction"
    assert V.replay_population("s", [dict(rows[0], found="0"), rows[1]], ok) == "missing or failed prediction"
    assert V.replay_population("s", rows, {"items": items + [{"item_id": 3, "volume_ml": 1.0}], "error": None}) == "predictions and scored foods not one-to-one"
    assert V.replay_population("s", [dict(rows[0], row_item="2"), rows[1]], ok) == "predictions and scored foods not one-to-one"
    assert V.replay_population("s", [dict(rows[0], V_hat="10.5"), rows[1]], ok) == "published volume differs from single prediction"


# ------------------------------------------------------------------------------------------------------------ the whole comparison on a miniature validation set

def _rows_csv(path: Path, rows: list[dict]) -> Path:
    cols = ["arm", "scene", "gid", "true_name", "V_g", "found", "row_item", "V_hat", "ape", "signed"]
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    return path


def _run_file(runs: Path, sub: str, scene: str, items: list[dict]) -> None:
    f = runs / sub / "runs" / "FROZEN1" / "val" / f"{scene}.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"scene": scene, "status": "ok", "items": [dict({"kind": "single", "mass_g": 1.0, "kcal": 1.0, "volume_pipeline_ml": it["volume_ml"]}, **it) for it in items]}))


def test_the_comparison_on_a_miniature_validation_set(tmp_path):
    cache, runs = tmp_path / "cache", tmp_path / "runs"
    # s1: the volumes of the two items make the registered assignment swap them (150 mL on the 100 mL food, 105 mL on the 140 mL food); the label map is right
    make_cache(cache, "s1", {f: _gt_map(GT_APPLE_BREAD) for f in ALL_FRAMES}, {f: _lm(LM_APPLE_BREAD) for f in ALL_FRAMES})
    # s2: the same plate, but the pipeline's label map of the reference frame (frame 2) is empty: region identity finds both foods missing
    make_cache(cache, "s2", {f: _gt_map(GT_APPLE_BREAD) for f in ALL_FRAMES}, {f: _lm({}) for f in ALL_FRAMES})
    items = [{"id": 1, "name": "item one", "volume_ml": 150.0, "mask_ids": [1]}, {"id": 2, "name": "item two", "volume_ml": 105.0, "mask_ids": [2]}]
    for sub in ("main", "m"):
        for s in ("s1", "s2"):
            _run_file(runs, sub, s, items)
    rows = []
    for s in ("s1", "s2"):
        for gid, name, vg, item, vhat in ((1, "apple", 100.0, 1, 150.0), (2, "bread", 140.0, 2, 105.0)):
            rows.append(dict(arm="FROZEN1", scene=s, gid=gid, true_name=name, V_g=vg, found=1, row_item=item, V_hat=vhat))
    rm, rmm = _rows_csv(tmp_path / "rows_main.csv", rows), _rows_csv(tmp_path / "rows_m.csv", rows)
    out = tmp_path / "out"
    res = V.run_val(cache, runs, {"main": rm, "m": rmm}, None, out, B=200, seed=1)
    assert res["clicks"]["annotated"] == 2 and res["clicks"]["rank_used"] == {0: 2}
    for order in ("masks-first", "automatic"):
        A = res["orders"][order]["A_all_one_to_one"]
        assert A["scenes"] == 2 and A["items"] == 4 and A["scenes_with_competing_leftovers"] == 2
        assert A["differ"]["R_vs_G"] == {"items": 4, "scenes": 2, "swaps": 4, "one_sided": 0}                    # the registered matcher swaps both foods of both scenes
        assert A["differ"]["Z_vs_G"] == {"items": 2, "scenes": 1, "swaps": 0, "one_sided": 2}                    # s1: Z = G; s2: Z has no item
        assert A["Z_outcomes"] == {"matched": 2, "missing": 2, "ambiguous": 0} and A["Z_against_G"] == {"same item": 2, "Z missing": 2}
        assert A["G"]["median_abs"] == pytest.approx(np.median([50.0, 25.0, 50.0, 25.0])) and A["R"]["median_abs"] == pytest.approx(np.median([5.0, 100 * 10 / 140] * 2))
        assert A["Z"]["assigned"] == 2 and A["Z"]["median_abs_misses_as_100"] == pytest.approx(np.median([50.0, 25.0, 100.0, 100.0]))
        assert A["R_vs_G_by_route"] == {"competing leftovers by volume": 4}
        assert A["extra_items"] == 2 and A["extra_by_G_role"] == {"G's item of a food": 2}                           # s2: the empty label map leaves both items without a click, and G had given them to the two foods
        assert res["orders"][order]["B_distinct"]["items"] == 4
    for f in ("val_compare.md", "val_compare.json", "val_cells.csv", "val_scene_status.csv", "val_gt_clicks.csv"):
        assert (out / f).is_file(), f
    clicks, _ = I.read_regions(out / "val_gt_clicks.csv")
    assert len(clicks) == 4 and {c["frame"] for c in clicks} == {2} and clicks[0]["x"] == 40.5
    md = (out / "val_compare.md").read_text()
    assert "Z region identity" in md and "R registered matcher" in md and "G geometry" in md
    cells = list(csv.DictReader((out / "val_cells.csv").open()))
    assert len(cells) == 8 and {c["Z_outcome"] for c in cells} == {"matched", "missing"}


def test_the_fallback_of_a5_2_assigns_the_foods_that_the_label_map_misses_and_changes_nothing_else(tmp_path):
    from test_realsession_idmatch_fallback import blob, write_lift
    cache, runs = tmp_path / "cache", tmp_path / "runs"
    make_cache(cache, "s1", {f: _gt_map(GT_APPLE_BREAD) for f in ALL_FRAMES}, {f: _lm(LM_APPLE_BREAD) for f in ALL_FRAMES})        # s1: the label map is right (Z matches both foods)
    make_cache(cache, "s2", {f: _gt_map(GT_APPLE_BREAD) for f in ALL_FRAMES}, {f: _lm({}) for f in ALL_FRAMES})                    # s2: the label map is empty (Z finds both foods missing)
    items = [{"id": 1, "name": "item one", "volume_ml": 150.0, "mask_ids": [1]}, {"id": 2, "name": "item two", "volume_ml": 105.0, "mask_ids": [2]}]
    for sub in ("main", "m"):
        for sc in ("s1", "s2"):
            _run_file(runs, sub, sc, items)
            cam = I.read_frame_camera(cache / "scans" / "valcap" / "T2" / "scans" / sc / "frames.jsonl", 2)
            clouds = {1: blob(40.5, 40.5, 120), 2: blob(140.5, 100.5, 90, seed=1)}
            if sub == "m" and sc == "s2":
                clouds = {1: blob(40.5, 40.5, 120)}                                                                                    # the masks-first run of s2 has points near food 1 only
            write_lift(V.lift_file(cache, sub, sc), cam, clouds)
    rows = [dict(arm="FROZEN1", scene=sc, gid=gid, true_name=name, V_g=vg, found=1, row_item=item, V_hat=vhat)
            for sc in ("s1", "s2") for gid, name, vg, item, vhat in ((1, "apple", 100.0, 1, 150.0), (2, "bread", 140.0, 2, 105.0))]
    rm = _rows_csv(tmp_path / "rows.csv", rows)
    out = tmp_path / "out"
    res = V.run_val(cache, runs, {"main": rm, "m": rm}, None, out, B=100, seed=1)
    A = res["orders"]["automatic"]["A_all_one_to_one"]
    f = A["fallback"]
    assert (f["foods"], f["missing_under_A5"], f["assigned"], f["ambiguous"], f["still_missing"]) == (4, 2, 2, 0, 0)
    assert (f["assigned_agree_with_G"], f["assigned_differ_from_G"], f["assigned_G_has_no_item"], f["earlier_assignments_changed"]) == (2, 0, 0, 0)
    assert A["ZF_outcomes"] == {"matched": 4, "missing": 0, "ambiguous": 0} and A["Z_outcomes"] == {"matched": 2, "missing": 2, "ambiguous": 0} and A["ZF_against_G"] == {"same item": 4}
    assert A["ZF"]["assigned"] == 4 and A["Z"]["assigned"] == 2 and A["differ"]["ZF_vs_G"]["items"] == 0 and A["zf_extra_items"] == 0
    m = res["orders"]["masks-first"]["A_all_one_to_one"]["fallback"]                                                            # masks first: food 2 of s2 has no points near its click
    assert (m["missing_under_A5"], m["assigned"], m["still_missing"], m["assigned_agree_with_G"]) == (2, 1, 1, 1)
    po = A["projection_only"]
    assert po["foods_with_a_mask_claim"] == 2 and po["agree_with_mask_claim"] == 2 and po["differ_from_mask_claim"] == 0 and po["no_assignment"] == 0
    fb = list(csv.DictReader((out / "val_fallback.csv").open()))
    assert len(fb) == 4 and {r["order"] for r in fb} == {"masks-first", "automatic"} and list(fb[0]) == V.FALLBACK_COLUMNS
    r2 = [r for r in fb if r["order"] == "masks-first" and r["scene"] == "s2" and r["gid"] == "2"][0]
    assert r2["ZF_outcome"] == "missing" and r2["agrees_with_G"] == "" and "no point of any item" in r2["status"]
    r1 = [r for r in fb if r["order"] == "automatic" and r["scene"] == "s2" and r["gid"] == "1"][0]
    assert r1["ZF_item"] == "1" and r1["agrees_with_G"] == "1" and r1["top_points"] == "120" and r1["second_points"] == "0"
    pc = res["orders"]["automatic"]["projection_check"]
    assert pc["items"] == 4 and pc["items_with_points"] == 4 and pc["own_share_median"] == pytest.approx(0.5) and pc["own_share_min"] == 0.0 and pc["items_with_own_share_at_least_half"] == 2
    cells = list(csv.DictReader((out / "val_cells.csv").open()))
    z = [c for c in cells if c["order"] == "automatic" and c["scene"] == "s2" and c["gid"] == "1"][0]
    assert z["Z_outcome"] == "missing" and z["ZF_outcome"] == "matched" and z["ZF_via"] == "projection" and z["ZF_item"] == "1" and z["P_item"] == "1" and list(z).index("ZF_item") == list(z).index("Z_err") + 1 and {"ZF_via", "ZF_err", "P_item", "P_top", "P_second"} <= set(z)
    md = (out / "val_compare.md").read_text()
    assert "Fallback of amendment A5.2" in md and "ZF region identity + projection fallback (A5.2)" in md and "Descriptive check of the projection" in md


def test_a_scene_without_a_lift_file_keeps_its_missing_foods_and_says_so(tmp_path):
    cache, runs = tmp_path / "cache", tmp_path / "runs"
    make_cache(cache, "s2", {f: _gt_map(GT_APPLE_BREAD) for f in ALL_FRAMES}, {f: _lm({}) for f in ALL_FRAMES})
    items = [{"id": 1, "name": "item one", "volume_ml": 150.0, "mask_ids": [1]}, {"id": 2, "name": "item two", "volume_ml": 105.0, "mask_ids": [2]}]
    for sub in ("main", "m"):
        _run_file(runs, sub, "s2", items)
    rows = [dict(arm="FROZEN1", scene="s2", gid=gid, true_name=name, V_g=vg, found=1, row_item=item, V_hat=vhat) for gid, name, vg, item, vhat in ((1, "apple", 100.0, 1, 150.0), (2, "bread", 140.0, 2, 105.0))]
    rm = _rows_csv(tmp_path / "rows.csv", rows)
    res = V.run_val(cache, runs, {"main": rm, "m": rm}, None, tmp_path / "out", B=50, seed=1)
    f = res["orders"]["automatic"]["C_all_scenes_Z_only"]["fallback"]
    assert (f["missing_under_A5"], f["assigned"], f["still_missing"]) == (2, 0, 2) and f["scenes_where_the_fallback_was_not_applied"] == ["s2"]
    fb = list(csv.DictReader((tmp_path / "out" / "val_fallback.csv").open()))
    assert all("no lift file" in r["status"] for r in fb)
    assert res["orders"]["automatic"]["projection_check"]["items_with_points"] == 0


def _scene_with_a_negative_fragment(tmp_path):
    cache, runs = tmp_path / "cache", tmp_path / "runs"
    make_cache(cache, "s1", {f: _gt_map(GT_APPLE_BREAD) for f in ALL_FRAMES}, {f: _lm(LM_APPLE_BREAD) for f in ALL_FRAMES})
    items = [{"id": 1, "name": "item one", "volume_ml": 150.0, "mask_ids": [1]}, {"id": 2, "name": "item two", "volume_ml": 105.0, "mask_ids": [2]},
             {"id": 3, "name": "fragment", "volume_ml": -0.4, "mask_ids": [3]}]                        # a negative volume: before amendment A6 math.log of a negative ratio stopped the sealed assignment
    for sub in ("main", "m"):
        _run_file(runs, sub, "s1", items)
    rows = [dict(arm="FROZEN1", scene="s1", gid=1, true_name="apple", V_g=100.0, found=1, row_item=1, V_hat=150.0), dict(arm="FROZEN1", scene="s1", gid=2, true_name="bread", V_g=140.0, found=1, row_item=2, V_hat=105.0)]
    return cache, runs, _rows_csv(tmp_path / "rows.csv", rows)


def test_a_scene_with_a_negative_leftover_scores_under_the_guard_of_a6_and_the_flagged_item_is_listed(tmp_path):
    cache, runs, rm = _scene_with_a_negative_fragment(tmp_path)
    res = V.run_val(cache, runs, {"main": rm, "m": rm}, None, tmp_path / "out", B=100, seed=1)
    C = res["orders"]["automatic"]["C_all_scenes_Z_only"]
    assert C["R_matcher_errors"] == {} and C["R"]["assigned"] == 2 and C["Z"]["assigned"] == 2 and C["Z_outcomes"]["matched"] == 2          # the registered matcher pairs the two items of positive volume (a swap against G)
    assert C["differ"]["R_vs_G"]["items"] == 2 and C["extra_items"] == 1 and C["extra_by_G_role"] == {"absorbed fragment": 1}                  # item 3 claims no point; the geometry scorer had it as no row item and no listed extra
    fl = res["orders"]["automatic"]["flagged"]
    assert len(fl) == 1 and fl[0]["item"] == 3 and fl[0]["R_role"] == "extra" and fl[0]["G_role"] == "absorbed fragment" and fl[0]["Z_role"] == "extra" and fl[0]["R_status"] == "scored" and fl[0]["n_items_run"] == 3
    out = tmp_path / "out"
    assert "Items of non-positive volume (amendment A6): 1 item(s) in 1 scene(s)" in (out / "val_compare.md").read_text() and "frag" in (out / "val_flagged.csv").read_text()


def test_an_error_of_the_registered_matcher_that_is_not_the_case_of_a6_is_still_recorded_not_fatal(tmp_path, monkeypatch):
    cache, runs, rm = _scene_with_a_negative_fragment(tmp_path)

    def boom(truth, pred, how):
        raise ValueError("some other failure")
    monkeypatch.setattr(V.GD, "match_items", boom)
    res = V.run_val(cache, runs, {"main": rm, "m": rm}, None, tmp_path / "out", B=100, seed=1)
    C = res["orders"]["automatic"]["C_all_scenes_Z_only"]
    assert C["R_matcher_errors"] == {"s1": "some other failure"} and C["R"]["assigned"] == 0 and C["Z"]["assigned"] == 2
    assert res["orders"]["automatic"]["flagged"][0]["R_status"] == "matcher raised: some other failure"


def test_the_fetch_list_names_the_candidate_frames_and_the_archive_extracts_only_run_files(tmp_path):
    cache = tmp_path / "cache"
    make_cache(cache, "s1", {f: _gt_map(GT_APPLE_BREAD) for f in ALL_FRAMES}, {f: _lm(LM_APPLE_BREAD) for f in ALL_FRAMES})
    rows = _rows_csv(tmp_path / "rows.csv", [dict(arm="FROZEN1", scene="s1", gid=1, true_name="apple", V_g=100.0, found=1, row_item=1, V_hat=1.0)])
    lst = V.fetch_list(cache, ["s1"])
    assert len(lst) == 21 and "valcap/T2/scans/s1/gt/masks/instances.json" in lst and "valcap/T2/scans/s1/gt/masks/000002.png" in lst and "valdev/main/runs/FROZEN1/val/s1.masks/000002.png" in lst
    assert lst[0] == "valcap/T2/scans/s1/gt/masks/000002.png"                                  # the most overhead candidate first
    import io
    import tarfile
    tgz = tmp_path / "runs.tar.gz"
    with tarfile.open(tgz, "w:gz") as t:
        for name, data in (("main/runs/FROZEN1/val/s1.json", b"{}"), ("m/runs/FROZEN1/val/s1.json", b"{}"), ("main/runs/BASE/val/s1.json", b"{}"), ("main/runs/FROZEN1/val/s1.lift.npz", b"x"),
                           ("../evil.json", b"{}"), ("main/runs/FROZEN1/val/sub/deep.json", b"{}")):
            ti = tarfile.TarInfo(name)
            ti.size = len(data)
            t.addfile(ti, io.BytesIO(data))
    dest = V.extract_runs(tgz, tmp_path / "x")
    assert sorted(str(p.relative_to(dest)) for p in dest.rglob("*") if p.is_file()) == ["m/runs/FROZEN1/val/s1.json", "main/runs/FROZEN1/val/s1.json"] and not (tmp_path / "evil.json").exists()
    assert V.main(["fetch-list", "--cache", str(cache), "--rows", str(rows)]) == 0


# ------------------------------------------------------------------------------------------------------------ gaps found by the independent review (2026-12-05)

def test_the_bootstrap_resamples_scenes_with_the_registered_seed_and_percentiles():
    """pinned against a plain restatement of the algorithm: scenes drawn with replacement by numpy's default_rng(seed), the 2.5 and 97.5 percentiles of the statistic's difference"""
    gen = np.random.default_rng(11)
    a = [float(x) for x in gen.normal(5.0, 12.0, 30)]
    b = [float(x) for x in gen.normal(3.0, 12.0, 30)]
    cl = [f"s{i // 2}" for i in range(30)]                                                                            # 15 scenes of two foods
    d = V.paired_diff(a, b, cl, "mean_signed", B=300, seed=7)
    ids = sorted(set(cl))
    rng = np.random.default_rng(7)
    draws = rng.integers(0, len(ids), size=(300, len(ids)))
    vals = []
    for k in range(300):
        take = np.concatenate([np.flatnonzero(np.asarray(cl) == ids[j]) for j in draws[k]])
        vals.append(np.mean(np.asarray(a)[take]) - np.mean(np.asarray(b)[take]))
    assert d["lo"] == pytest.approx(np.percentile(vals, 2.5)) and d["hi"] == pytest.approx(np.percentile(vals, 97.5)) and d["est"] == pytest.approx(np.mean(a) - np.mean(b))
    assert abs(np.percentile(vals, 2.5) - np.percentile(vals, 5.0)) > 1e-6 and abs(np.percentile(vals, 97.5) - np.percentile(vals, 95.0)) > 1e-6        # the test can tell the percentiles apart
    assert V.paired_diff(a, b, cl, "mean_signed", B=300, seed=8) != d
    assert V.BOOT_B == 10000 and V.BOOT_SEED == 20261203                                                              # the repo standard of the registered bootstrap


def test_foods_without_an_item_count_as_100_percent_absolute_and_minus_100_percent_signed():
    recs = [_rec("a", [_cell("a", 1, 1, 1, 1), _cell("a", 2, 2, 2, None, zo="missing")])]
    z = V.summarize_population(recs, B=50, seed=1)["Z"]
    assert z["assigned"] == 1 and z["not_assigned"] == 1 and z["median_abs"] == pytest.approx(10.0) and z["mean_signed"] == pytest.approx(10.0)
    assert z["median_abs_misses_as_100"] == pytest.approx(55.0) and z["mean_signed_misses_as_minus100"] == pytest.approx((10.0 - 100.0) / 2)       # the miss is -100 %, not +100 %


def test_population_b_needs_distinct_normalised_names_and_g_needs_found_equal_to_1(tmp_path):
    cache, runs = tmp_path / "cache", tmp_path / "runs"
    make_cache(cache, "s1", {f: _gt_map(GT_APPLE_BREAD) for f in ALL_FRAMES}, {f: _lm(LM_APPLE_BREAD) for f in ALL_FRAMES})        # two foods with the same name once normalised
    make_cache(cache, "s2", {f: _gt_map(GT_APPLE_BREAD) for f in ALL_FRAMES}, {f: _lm(LM_APPLE_BREAD) for f in ALL_FRAMES})        # a food that the geometry scorer did not find
    items = [{"id": 1, "name": "item one", "volume_ml": 150.0, "mask_ids": [1]}, {"id": 2, "name": "item two", "volume_ml": 105.0, "mask_ids": [2]}]
    for sub in ("main", "m"):
        for s in ("s1", "s2"):
            _run_file(runs, sub, s, items)
    rows = [dict(arm="FROZEN1", scene="s1", gid=1, true_name="Apple", V_g=100.0, found=1, row_item=1, V_hat=150.0), dict(arm="FROZEN1", scene="s1", gid=2, true_name="apples", V_g=140.0, found=1, row_item=2, V_hat=105.0),
            dict(arm="FROZEN1", scene="s2", gid=1, true_name="apple", V_g=100.0, found=1, row_item=1, V_hat=150.0), dict(arm="FROZEN1", scene="s2", gid=2, true_name="bread", V_g=140.0, found=0, row_item=2, V_hat=105.0)]
    rm = _rows_csv(tmp_path / "rows.csv", rows)
    res = V.run_val(cache, runs, {"main": rm, "m": rm}, None, tmp_path / "out", B=50, seed=1)
    o = res["orders"]["automatic"]
    assert o["A_all_one_to_one"]["scenes"] == 1 and o["B_distinct"]["scenes"] == 0 and o["excluded_from_A"] == {"missing or failed prediction": 1}      # s1 is in A (names repeated), not in B; s2 has a food not found
    cells = {(c["scene"], c["gid"]): c for c in csv.DictReader((tmp_path / "out" / "val_cells.csv").open())}
    assert cells[("s2", "2")]["G_item"] == "" and cells[("s2", "2")]["Z_item"] == "2" and cells[("s1", "1")]["G_item"] == "1"      # found = 0: G has no item, whatever row_item says


def test_two_clicks_in_one_pipeline_item_are_both_ambiguous_in_the_development_comparison(tmp_path):
    cache, runs = tmp_path / "cache", tmp_path / "runs"
    one_label = _lm({1: (10, 30, 10, 30)})
    one_label[40:60, 60:80] = 1                                                                                       # one label over the places of both foods: the pipeline merged them into one item
    make_cache(cache, "s1", {f: _gt_map(GT_APPLE_BREAD) for f in ALL_FRAMES}, {f: one_label for f in ALL_FRAMES})
    merged_items = [{"id": 1, "name": "blob", "volume_ml": 240.0, "mask_ids": [1]}]
    for sub in ("main", "m"):
        _run_file(runs, sub, "s1", merged_items)
    rows = [dict(arm="FROZEN1", scene="s1", gid=1, true_name="apple", V_g=100.0, found=1, row_item=1, V_hat=240.0), dict(arm="FROZEN1", scene="s1", gid=2, true_name="bread", V_g=140.0, found=1, row_item=1, V_hat=240.0)]
    rm = _rows_csv(tmp_path / "rows.csv", rows)
    res = V.run_val(cache, runs, {"main": rm, "m": rm}, None, tmp_path / "out", B=50, seed=1)
    c = res["orders"]["automatic"]["C_all_scenes_Z_only"]
    assert c["Z_outcomes"] == {"matched": 0, "missing": 0, "ambiguous": 2} and c["merged_items"] == 1 and c["extra_items"] == 0 and c["Z"]["assigned"] == 0
    cells = list(csv.DictReader((tmp_path / "out" / "val_cells.csv").open()))
    assert {x["Z_outcome"] for x in cells} == {"ambiguous"} and {x["Z_item"] for x in cells} == {""}               # an ambiguous food is assigned no item


def test_the_replay_check_compares_every_quantity_and_flags_a_difference(tmp_path):
    cache, runs = tmp_path / "cache", tmp_path / "runs"
    make_cache(cache, "s1", {f: _gt_map(GT_APPLE_BREAD) for f in ALL_FRAMES}, {f: _lm(LM_APPLE_BREAD) for f in ALL_FRAMES})
    items = [{"id": 1, "name": "item one", "volume_ml": 150.0, "mask_ids": [1]}, {"id": 2, "name": "item two", "volume_ml": 105.0, "mask_ids": [2]}]
    for sub in ("main", "m"):
        _run_file(runs, sub, "s1", items)
    rows = [dict(arm="FROZEN1", scene="s1", gid=1, true_name="apple", V_g=100.0, found=1, row_item=1, V_hat=150.0), dict(arm="FROZEN1", scene="s1", gid=2, true_name="bread", V_g=140.0, found=1, row_item=2, V_hat=105.0)]
    rm = _rows_csv(tmp_path / "rows.csv", rows)
    first = V.run_val(cache, runs, {"main": rm, "m": rm}, None, tmp_path / "o1", B=50, seed=1)
    pop = lambda r: {"plates": r["scenes"], "items": r["items"], "plates_with_competing_leftovers": r["scenes_with_competing_leftovers"], "plates_with_changed_ids": r["differ"]["R_vs_G"]["scenes"],        # noqa: E731
                     "changed_item_ids": r["differ"]["R_vs_G"]["items"], "changed_by_route": r["R_vs_G_by_route"], "geometry_median_abs_pct": r["G"]["median_abs"], "hybrid_median_abs_pct": r["R"]["median_abs"],
                     "geometry_mean_signed_pct": r["G"]["mean_signed"], "hybrid_mean_signed_pct": r["R"]["mean_signed"]}
    replay = {k: {"all_one_to_one": pop(first["orders"][o]["A_all_one_to_one"]), "distinct": pop(first["orders"][o]["B_distinct"])} for o, k in (("masks-first", "masks_first"), ("automatic", "automatic"))}
    rj = tmp_path / "replay.json"
    rj.write_text(json.dumps(replay))
    res = V.run_val(cache, runs, {"main": rm, "m": rm}, None, tmp_path / "o2", B=50, seed=1, replay_json=rj)
    chk = res["replay_check"]
    assert len(chk) == 4 and all(v["equal"] for d in chk.values() for v in d.values()) and all(len(d) == 11 for d in chk.values())
    replay["automatic"]["distinct"]["hybrid_median_abs_pct"] += 0.001
    replay["masks_first"]["all_one_to_one"]["changed_item_ids"] += 1
    rj.write_text(json.dumps(replay))
    bad = V.run_val(cache, runs, {"main": rm, "m": rm}, None, tmp_path / "o3", B=50, seed=1, replay_json=rj)["replay_check"]
    assert [q for d in bad.values() for q, v in d.items() if not v["equal"]] == ["changed_item_ids", "hybrid_median_abs_pct"]
    assert "| NO |" in (tmp_path / "o3" / "val_compare.md").read_text()
    assert V.main(["val", "--cache", str(cache), "--runs", str(runs), "--rows-main", str(rm), "--rows-m", str(rm), "--out", str(tmp_path / "o4"), "--boot", "30", "--replay", str(rj)]) == 0
