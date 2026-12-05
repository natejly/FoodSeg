"""Tests of eval.par_size_c0 (MAIN/sizepolicy's C0 rows as the C0 condition of the size supplement: the C0 cells and the paired tables RF minus C0 and G minus C0; planner's correction to stage SZ-3).  A synthetic
copy of MAIN's items csv with the REAL header (177 columns, as read on 2026-12-04), decoy rows (other celltags, a duplicate key, a celltag mismatch, an unscored row), sentinel strings in the columns the module must
never read (family, name), and checks against a plain numpy recomputation.  Also: the item table carries no food name and none of MAIN's rows; the G7 reader accepts the real header.

Run from the repo root:   PYTHONPATH=<repo>:<repo>/pipeline python -m pytest pipeline/tests/test_par_size_c0.py -q -p no:cacheprovider
"""
import csv
import json

import numpy as np
import pytest

from eval import par_size_agg as AGG
from eval import par_size_c0 as C0M
from test_par_size_agg import SIZES, _szp_world, synth_set

REAL_HEADER = ("celltag, set, capture, sensor, scene, split, recipe, item_id, name, category, kind, dish, true_vol_ml, geom_vol_ml, y, family, mesh, mesh_split, rm_kind, y_unclipped, n_gt, gt_ids, gt_names, touch, asset, "
               "container, scored, n_kept, gate, f_mask_score, f_label_margin, f_agree_fraction, f_n_points, f_crop_faces, f_crop_label_faces, f_sl_dish_dz_mm, f_volume_envelope_ml, f_volume_ml, f_envelope_ratio, "
               "f_volume_solid_est_ml, f_footprint_cm2, f_height_mm, f_height_max_mm, f_volume_carved_ml, f_mass_volume_ml, f_carve_raw_ml, f_carve_interface_cm2, f_hf_V_ml, f_hf_fU_tot, f_hf_fU_b1, f_hf_fU_b2, "
               "f_hf_fU_b3, f_hf_G_ml, f_hf_fG, f_hf_au_frac, f_hf_area_cm2, f_hf_au_side_cm2, f_hf_au_up_cm2, f_hf_au_dn_cm2, f_hf_fU_low, f_hf_elev_lo, f_hf_elev_hi, f_hf_height_cm, f_hf_footprint_cm2, "
               "f_hf_aspect, f_hf_contact_ratio, f_hf_fullness, f_hf_convexity, f_hf_size_cm, f_hf_s_over_v_cm, f_carve_model_ml, f_hidden_ml, f_fill_ratio, f_s_n_dropped, f_s_n_items, f_s_carve_used, "
               "f_s_carve_sigma_mm, f_s_carve_margin_mm, f_s_view_step_deg, f_s_view_frac_conf_ge2, f_s_view_frac_conf_ge1, f_s_plane_gravity_fallback, f_s_plane_tilt_deg, f_s_plane_level_w, f_s_plane_n_inliers, "
               "f_s_rf_hold_rms0_mm, f_s_rf_hold_rms1_mm, f_s_rf_hold_obj_rms0_mm, f_s_rf_hold_obj_rms1_mm, f_s_rf_gain_all, f_s_rf_gain_obj, f_s_rf_n_obj_hold, f_s_rf_move_mm_med, f_s_rf_move_mm_max, "
               "f_s_rf_rot_deg_max, f_s_rf_gauge_rot_deg, f_s_rf_gauge_shift_mm, f_s_rf_move_rel_mm_med, f_s_rf_move_rel_mm_max, f_s_rf_rot_rel_deg_max, f_s_rf_sigma_hat_mm, f_s_rf_accepted, f_s_ds_deg, "
               "f_s_ds_scale_mm, f_s_ds_n_kept, f_s_ds_n_band, f_s_ds_h_med_mm, f_s_ds_ok, f_s_ds_rev, f_s_ds_fallback, f_s_lift_agree_fraction, f_s_mev_support_local, f_x_lift_pts, f_x_nv_mean, f_x_nv_ge3_frac, "
               "f_x_contact_frac, f_x_n_nbr, f_x_nbr_vol_ml, f_x_nbr_height_max_mm, f_x_h_minus_nbr_mm, f_x_ctr_dist_mm, f_x_ext_mm, f_x_scene_vol_ml, f_x_vol_share, f_x_vol_rank, f_x_n_same_name, "
               "f_d_hidden_frac, f_d_carve_over_env, f_d_fill, f_d_mean_h_mm, f_d_peak_ratio, f_log_v_pipe, f_kind_pieces, f_kind_pile, f_kind_single, f_kind_solid, f_kind_puree, f_kind_liquid, f_kind_topping, "
               "f_kind_leaf, f_s_ds_rim_h_mm, f_s_ds_rim_r_mm, f_s_ds_q, f_s_ds_floor_mm, f_s_ds_n_wall, f_s_ds_n_rim, f_s_ds_circle_mad_mm, f_s_ds_food_edge_r_mm, dual_v_stock, dual_v_carve, dual_v_plane, dual_v_env, "
               "dual_path_plane, dual_gate_why, dual_sigma_mm, dual_carve_raw, dual_carve_model, dual_hidden, dual_interface_cm2, dual_hf_convexity, dual_hf_fullness, dual_hf_contact, dual_hf_aspect, "
               "dual_hf_fU_tot, dual_fill_ratio, dual_d_hidden_frac, height_med_mm, height_mean_mm, gt_convexity, entry, commit, refine_mode, refine_gain_all, refine_gain_obj, gate_used, n_frames, forced_ok").split(", ")
FAMILY_SENTINEL, NAME_SENTINEL = "ZZFAMILYSENTINEL", "zznamesentinel"
NAMES = [f"s99{k:04d}" for k in range(12)]
V1_NAMES, V2_NAMES = NAMES[:8], NAMES[8:]                                           # scenes 0-7 are recipe v1, 8-11 recipe v2


def c0_carve(v, k, cap):
    """The carve volume of the synthetic C0 rows: another law than RF and G, per scene and capture."""
    return v * (1.55 if v < 10 else 1.10) * (1.0 + 0.02 * ((k * 3 + (cap == "T2")) % 4 - 1))


def c0_plane(v, k, cap):
    return v * 1.03 * (1.0 + 0.01 * ((k + (cap == "T0")) % 3 - 1))


def _main_row(tag, scene, iid, gt, stock, carve, plane, **kw):
    s, cap, sensor = tag.split("_")
    row = {c: "" for c in REAL_HEADER}
    row.update(celltag=tag, set=s, capture=cap, sensor=sensor, scene=scene, item_id=iid, true_vol_ml=gt, geom_vol_ml=stock, scored="True", n_gt=1, dual_v_stock=stock, dual_v_carve=carve, dual_v_plane=plane,
               dual_path_plane=0, family=FAMILY_SENTINEL, name=NAME_SENTINEL, category=FAMILY_SENTINEL, gt_names=NAME_SENTINEL, recipe="")
    row.update(kw)
    return row


def _write_main(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=REAL_HEADER)
        w.writeheader()
        w.writerows(rows)


def _world(tmp_path, extra=(), edit=None):
    """RF on the 8 v1 scenes, G on all 12 (T0 and T2), the pre-flight table of strata, and MAIN's items csv (A_T0_ip, A_T2_ip for the 12 scenes; one D21 and one V95 scene without a stratum; decoys)."""
    root = tmp_path / "out"
    synth_set(root, conds=("RF",), scene_ids=V1_NAMES, carve_factor=lambda v, c, d: 1.30 if v < 10 else 1.05)
    synth_set(root, conds=("G",), scene_ids=NAMES, carve_factor=lambda v, c, d: 1.20 if v < 10 else 1.02, recipe_of=lambda k: "v2" if k >= 8 else "v1")
    pre = tmp_path / "pre"
    pre.mkdir()
    (pre / "scenes_sz.tsv").write_text("set\tscene\tstratum\n" + "".join(f"S285\t{s}\t{'v1' if s in V1_NAMES else 'v2'}\n" for s in NAMES))
    rows = []
    for cap in ("T0", "T2"):
        for k, s in enumerate(NAMES):
            for j, v in enumerate(SIZES):
                c, p = c0_carve(v, k, cap), c0_plane(v, k, cap)
                rows.append(_main_row(f"A_{cap}_ip", s, j + 1, v, c, c, p))
    rows += [_main_row("D_T0_ip", "s901000", 1, 8.0, 9.0, 9.0, 8.5), _main_row("D_T2_ip", "s901000", 1, 8.0, 9.5, 9.5, 8.6), _main_row("C_T2_ip", "s995000", 1, 8.0, 9.9, 9.9, 8.7)]
    decoys = [_main_row("A_T2_v3b", NAMES[0], 1, 3.0, 123456.5, 123456.5, 123456.5), _main_row("C_R2_ip", NAMES[0], 1, 3.0, 123456.5, 123456.5, 123456.5), _main_row("C_R3_ip", NAMES[0], 1, 3.0, 123456.5, 123456.5, 123456.5),
              _main_row("B_T0_ip", NAMES[0], 1, 3.0, 123456.5, 123456.5, 123456.5)]
    rows += decoys + list(extra)
    if edit:
        edit(rows)
    path = tmp_path / "main_items.csv"
    _write_main(path, rows)
    return root, pre, path, len(decoys)


def _strata():
    return {("S285", s): ("v1" if s in V1_NAMES else "v2") for s in NAMES}


# ------------------------------------------------------------------------------------------------------------- the reader
def test_the_item_table_has_no_food_name():
    assert "name" not in AGG.ITEM_COLS and "family" not in AGG.ITEM_COLS
    assert "name" not in AGG.item_rows_table([{"set": "S285", "capture": "T0", "cond": "RF", "scene": "s1", "id": 1, "gt": 5.0, "stock": 6.0, "carve": 6.0, "plane": 5.5, "path_plane": False, "sigma_mm": 5.0,
                                               "name": NAME_SENTINEL, "n_gt": 1.0, "scored": True}])[0]


def test_load_rows_reads_the_five_cells_only_and_never_a_name_or_a_family(tmp_path):
    dup = _main_row("A_T0_ip", NAMES[0], 1, 3.0, 77.0, 77.0, 77.0)                               # duplicate key: the first row stays
    mismatch = _main_row("A_T0_ip", NAMES[1], 1, 3.0, 55.0, 55.0, 55.0, capture="T2")           # celltag and capture disagree
    unscored = _main_row("A_T0_ip", NAMES[1], 99, 0.5, 1.0, 1.0, 1.0, scored="False", n_gt=0)
    two_owners = _main_row("A_T2_ip", NAMES[1], 98, 5.0, 6.0, 6.0, 6.0, n_gt=2)
    root, pre, path, n_decoys = _world(tmp_path, extra=[dup, mismatch, unscored, two_owners])
    rows, info = C0M.load_rows(path, _strata())
    assert set(rows) == {("S285", "T0"), ("S285", "T2"), ("D21", "T0"), ("D21", "T2"), ("V95", "T2")}
    assert len(rows[("S285", "T0")]) == len(rows[("S285", "T2")]) == 12 * len(SIZES) and len(rows[("D21", "T0")]) == len(rows[("D21", "T2")]) == len(rows[("V95", "T2")]) == 1
    assert info["n_other_celltags"] == n_decoys and info["n_duplicate_keys"] == 1 and info["n_celltag_mismatch"] == 1 and info["n_not_eligible"] == 2 and info["n_bad_rows"] == 0
    assert info["n_unknown_stratum"] == 3 and info["file"] == "main_items.csv" and len(info["sha256"]) == 64                          # the D21 and V95 scenes have no stratum in the table
    assert rows[("S285", "T0")][(NAMES[0], 1)]["stock"] == pytest.approx(c0_carve(3.0, 0, "T0"))                                       # the duplicate did not replace the first row
    assert info["n_stock_vs_geom_compared"] == 12 * len(SIZES) * 2 + 3 and info["max_abs_stock_vs_geom_ml"] == 0.0
    flat = json.dumps(info) + repr(rows)
    assert FAMILY_SENTINEL not in flat and NAME_SENTINEL not in flat and "123456" not in flat
    assert all(r["name"] == "" and r["cond"] == "C0main" for by in rows.values() for r in by.values())
    assert rows[("S285", "T2")][(NAMES[9], 4)]["recipe"] == "v2" and rows[("S285", "T2")][(NAMES[2], 4)]["recipe"] == "v1" and rows[("V95", "T2")][("s995000", 1)]["recipe"] is None
    assert set(info["columns_read"]) == set(C0M.COLUMNS) and "family" not in info["columns_read"] and "name" not in info["columns_read"]


def test_load_rows_stops_on_a_missing_column(tmp_path):
    p = tmp_path / "bad.csv"
    cols = [c for c in REAL_HEADER if c != "dual_v_plane"]
    with open(p, "w", newline="") as f:
        csv.DictWriter(f, fieldnames=cols).writeheader()
    with pytest.raises(ValueError, match="dual_v_plane"):
        C0M.load_rows(p)


def test_strata_come_from_the_table_and_from_our_cells_and_conflicts_are_counted(tmp_path):
    root, pre, path, _ = _world(tmp_path)
    _, rows_all = AGG.build_tables(root, ["S285"], 20)
    strata, info = C0M.load_strata(pre, rows_all)
    assert strata == _strata() and info == {"from_tsv": 12, "from_cells": 0, "conflicts": 0}
    s2, i2 = C0M.load_strata(None, rows_all)                                                    # without the table: from our sidecars (G holds every scene)
    assert s2 == _strata() and i2["from_cells"] == 12 and i2["conflicts"] == 0
    (pre / "scenes_sz.tsv").write_text("set\tscene\tstratum\nS285\t" + NAMES[0] + "\tv2\n")     # the table disagrees with the sidecars of scene 0
    s3, i3 = C0M.load_strata(pre, rows_all)
    assert s3[("S285", NAMES[0])] == "v2" and i3["conflicts"] == 1


# ------------------------------------------------------------------------------------------------------------- the tables
def _signed(v, x):
    return 100.0 * (x - v) / v


def test_cells_and_paired_tables_equal_a_numpy_recomputation(tmp_path):
    root, pre, path, _ = _world(tmp_path)
    _, rows_all = AGG.build_tables(root, ["S285"], 20)
    res = C0M.build(path, rows_all, _strata(), boot=30)
    # (c) the C0 cells: v1, v2 and all; counts and medians against numpy on the generating law
    for cap in ("T0", "T2"):
        cells = res["cells"]["S285"][cap]
        assert set(cells) == {"v1", "v2", "all"}
        assert cells["v1"]["all"]["n"] == 8 * len(SIZES) and cells["v2"]["all"]["n"] == 4 * len(SIZES) and cells["all"]["all"]["n"] == 12 * len(SIZES)
        ks = [k for k, s in enumerate(NAMES) if s in V1_NAMES]
        sg = np.array([_signed(v, c0_carve(v, k, cap)) for k in ks for v in SIZES if v < 10.0])
        b = cells["v1"]["bins"]["below 10 mL"]
        assert b["n"] == len(sg) == len(ks) * 3 and b["carve"]["signed"][0] == pytest.approx(np.median(sg)) and b["carve"]["ape"][0] == pytest.approx(np.median(np.abs(sg)))
        pl = np.array([abs(_signed(v, c0_plane(v, k, cap))) for k in ks for v in SIZES if v < 10.0])
        assert b["plane_minus_carve"]["item_median_delta"][0] == pytest.approx(np.median(pl - np.abs(sg))) and b["share_carve"]["share"][0] == 1.0
    assert set(res["cells"]["D21"]["T0"]) == {"all"} and set(res["cells"]["V95"]) == {"T2"} and set(res["cells"]["V95"]["T2"]) == {"all"}      # no stratum recorded: the "all" view only; V95 has capture T2 only
    # (b) paired tables: RF on v1 only, G on v1, v2 and all
    for cap in ("T0", "T2"):
        by_view = res["paired"]["S285"][cap]
        assert set(by_view["v1"]) == {"RF", "G"} and set(by_view["v2"]) == {"G"} and set(by_view["all"]) == {"G"}
        for view, cond, scenes in (("v1", "RF", V1_NAMES), ("v1", "G", V1_NAMES), ("v2", "G", V2_NAMES), ("all", "G", NAMES)):
            rec = by_view[view][cond]
            ours = {(r["scene"], r["id"]): r for r in rows_all[("S285", cap, cond)] if r["scene"] in scenes}
            for lab, lo, hi in (("below 10 mL", 0.0, 10.0), ("10 to 20 mL", 10.0, 20.0), ("20 to 80 mL", 20.0, 80.0), ("80 mL and above", 80.0, 1e9), ("all", 0.0, 1e9)):
                ks = [k for k, r in ours.items() if lo <= r["gt"] < hi]
                d_s = np.array([_signed(ours[k]["gt"], ours[k]["carve"]) - _signed(ours[k]["gt"], c0_carve(ours[k]["gt"], NAMES.index(k[0]), cap)) for k in ks])
                d_a = np.array([abs(_signed(ours[k]["gt"], ours[k]["carve"])) - abs(_signed(ours[k]["gt"], c0_carve(ours[k]["gt"], NAMES.index(k[0]), cap))) for k in ks])
                a_rf = np.array([abs(_signed(ours[k]["gt"], ours[k]["carve"])) for k in ks])
                a_c0 = np.array([abs(_signed(ours[k]["gt"], c0_carve(ours[k]["gt"], NAMES.index(k[0]), cap))) for k in ks])
                b = rec["bins"][lab]
                assert b["n"] == len(ks) and b["n_scenes"] == len({k[0] for k in ks})
                assert b["signed"]["item_median"][0] == pytest.approx(np.median(d_s)) and b["ape"]["item_median"][0] == pytest.approx(np.median(d_a))
                assert b["ape"]["delta"][0] == pytest.approx(np.median(a_rf) - np.median(a_c0)) and b["ape"]["arm"][0] == pytest.approx(np.median(a_rf)) and b["ape"]["base"][0] == pytest.approx(np.median(a_c0))
                assert b["signed"]["delta"][0] == pytest.approx(np.median([_signed(ours[k]["gt"], ours[k]["carve"]) for k in ks]) - np.median([_signed(ours[k]["gt"], c0_carve(ours[k]["gt"], NAMES.index(k[0]), cap)) for k in ks]))
            assert rec["n_both"] == len(ours) and rec["n_gt_mismatch"] == 0
    # the RF contrast is labelled by the C0 law of the stratum
    assert AGG.cond_label("C0", "v1") == "C0 (stock law)" and AGG.cond_label("C0", "v2") == "C0 (recipe-v2 law)"


def test_a_different_true_volume_is_left_out_of_the_pairing_and_counted(tmp_path):
    def edit(rows):
        for r in rows:
            if (r["celltag"], r["scene"], r["item_id"]) == ("A_T2_ip", NAMES[1], 2):
                r["true_vol_ml"] = 6.5                                                          # ours is 6.0
    root, pre, path, _ = _world(tmp_path, edit=edit)
    _, rows_all = AGG.build_tables(root, ["S285"], 20)
    res = C0M.build(path, rows_all, _strata(), boot=20)
    rec = res["paired"]["S285"]["T2"]["v1"]["RF"]
    assert rec["n_gt_mismatch"] == 1 and rec["n_both"] == 8 * len(SIZES) and rec["bins"]["all"]["n"] == 8 * len(SIZES) - 1
    assert res["paired"]["S285"]["T0"]["v1"]["RF"]["n_gt_mismatch"] == 0


def test_agg_with_szp_rows_writes_the_c0_sections_and_no_row_of_mains_file_and_no_name_or_family(tmp_path):
    root, pre, path, _ = _world(tmp_path)
    outd = tmp_path / "rep"
    assert AGG.main(["agg", "--root", str(root), "--out", str(outd), "--sets", "S285", "--boot", "20", "--pre", str(pre), "--szp-rows", str(path)]) == 0
    md = (outd / "tables.md").read_text()
    for needle in ("## C0 cells from MAIN's rows (sizepolicy items csv), per capture and recipe stratum", "### S285 T2 C0 (stock law) [MAIN rows], recipe-v1 scenes: 72 items in 8 scenes",
                   "### S285 T0 C0 (recipe-v2 law) [MAIN rows], recipe-v2 scenes: 36 items in 4 scenes", "### S285 T2 C0 (stock law on v1, recipe-v2 law on v2) [MAIN rows], all scenes: 108 items in 12 scenes",
                   "## RF minus C0 and G minus C0 on the items both hold (C0 from MAIN's rows), forced carve, points of percent", "| RF - C0 (stock law) | signed error: median of differences |",
                   "| G - C0 (recipe-v2 law) | APE: difference of medians |", "| G - C0 (stock law on v1, recipe-v2 law on v2) | signed error: median of differences |", "Columns read: celltag, set"):
        assert needle in md, needle
    assert "RF - C0 (recipe-v2 law)" not in md and "RF - C0 (stock law on v1" not in md                                    # RF exists on v1 scenes only
    assert "### D21" not in md and "### V95" not in md and "D21" not in json.loads((outd / "tables.json").read_text())["c0_main"]["cells"]     # only the sets asked for (--sets S285), although MAIN's file holds D and C cells
    tj = json.loads((outd / "tables.json").read_text())
    assert set(tj["c0_main"]) >= {"source", "cells", "paired", "strata_info"} and tj["c0_main"]["strata_info"]["conflicts"] == 0 and tj["c0_main"]["source"]["max_abs_stock_vs_geom_ml"] == 0.0
    # the item table: our rows only, in the declared columns, no name; MAIN's rows are in no output file
    with open(outd / "items_S285.csv", newline="") as f:
        items = list(csv.DictReader(f))
    assert list(items[0]) == list(AGG.ITEM_COLS) and {r["condition"] for r in items} == {"RF", "G"} and len(items) == 2 * (8 + 12) * len(SIZES)
    for f in outd.iterdir():
        txt = f.read_text()
        assert FAMILY_SENTINEL not in txt and NAME_SENTINEL not in txt and "123456" not in txt, f.name
    assert "main_items.csv" in md and "sha256" in md                                                                          # the source is named by its base name and its hash only
    assert str(path.parent) not in md and str(path.parent) not in (outd / "tables.json").read_text()


def test_g7_reader_accepts_the_real_177_column_header(tmp_path):
    szp, pub = _szp_world(tmp_path)
    with open(szp, newline="") as f:
        short = list(csv.DictReader(f))
    real = tmp_path / "szp_real_header.csv"
    _write_main(real, [{**{c: "" for c in REAL_HEADER}, **{k: v for k, v in r.items() if k in REAL_HEADER}} for r in short])
    g = AGG.grade_g7(tmp_path, pub, szp_rows=real)
    sz = g["sizepolicy"]
    assert len(REAL_HEADER) == 177 and sz["status"] == "PASS" and sz["max_abs_diff_ml"] == 0.0 and all(rec["item_sets_equal"] for rec in sz["per_cap"].values())
