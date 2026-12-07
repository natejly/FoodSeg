"""Tests of tools.s3f_run2_readouts (the truth-free read-outs of run 2 against run 1: the ratio of the per-cell medians over the views both runs fitted, quartiles and the planner's band, the inflation count and its
strict threshold, the do-no-harm flag recomputed from the recorded diagnostics, E0 identity and E0i's extent scale, the check of the cell files against their manifest, the reproduction of the gate record and the exit
code).  Hand-made cells, a temporary mirror and split file; no DEV, TEST or sealed file; no truth."""
from __future__ import annotations

import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import s3f_run2_readouts as RO  # noqa: E402

THR = {"res_mm": 3.0, "frac_out": 0.15, "s_sil": 0.95}


def aff(s=1.0):
    return (np.eye(3) * s).tolist()                          # det = s ** 3


def fit_rec(scale=1.0, comp=10.0, dnh=False, failed=False, res=1.0, out=0.0, s_sil=0.99, s_ext=None):
    return {"A": aff(scale), "t": [0.0, 0.0, 0.0], "failed": failed, "dnh": dnh, "res_med_mm": res, "frac_out": out, "s_sil": s_sil, "comps": {c: comp for c in RO.COMPS}, "info": ({"s_ext": s_ext} if s_ext is not None else {})}


def view(key="k1", e0=1.0, **fits):
    v = {"E0": {"A": aff(e0), "t": [0.0, 0.0, 0.0], "s_sil": 0.5, "info": {"s_ext": 1.0, "v_ext_ml": e0 ** 3}}, "mesh_key": key}
    v.update(fits)
    return v


def cell(scene, views, sensor="ip", tag="EASY_T0_ip_B_sam_stock"):
    return {"celltag": tag, "scene": scene, "sensor": sensor, "views": views}


def test_per_cell_ratio_is_the_ratio_of_the_medians_over_the_views_both_runs_fitted():
    run1 = {("T", "s1"): cell("s1", {"a": view(R7=fit_rec(comp=10)), "b": view(R7=fit_rec(comp=20)), "c": view(R7=fit_rec(comp=30)), "d": view(R7=fit_rec(comp=1000))})}
    run2 = {("T", "s1"): cell("s1", {"a": view(R7=fit_rec(comp=9)), "b": view(R7=fit_rec(comp=16)), "c": view(R7=fit_rec(comp=30)), "d": view()})}      # d: not fitted in run 2 (an invalid view)
    q = RO.per_cell_ratio(run2, run1, "R7", RO.comp_value("V_close"))
    assert q == {("T", "s1"): pytest.approx(16 / 20)}                       # the ratio of the medians (0.8), not the median of the ratios (0.9) nor of the means; run 1's 1000 on the view run 2 did not fit must not enter (25 would give 0.64)
    assert RO.per_cell_ratio(run2, {}, "R7", RO.comp_value("V_close")) == {}                  # a cell absent from run 1 has no ratio
    run2[("T", "s1")]["views"]["b"]["R7"]["failed"] = True
    assert RO.common_views(run2[("T", "s1")], run1[("T", "s1")], "R7") == ["a", "b", "c"]
    assert RO.common_views(run2[("T", "s1")], run1[("T", "s1")], "R7", exclude_failed=True) == ["a", "c"]
    run1[("T", "s1")]["views"]["c"]["R7"]["failed"] = True                                    # failed in run 1 only: also excluded
    assert RO.common_views(run2[("T", "s1")], run1[("T", "s1")], "R7", exclude_failed=True) == ["a"]


def test_quartiles_extremes_and_the_planners_band():
    d = RO.dist([1, 2, 3, 4, 5, None, float("nan")])
    assert (d["n"], d["min"], d["q1"], d["median"], d["q3"], d["max"]) == (5, 1.0, 2.0, 3.0, 4.0, 5.0)
    assert d["p5"] == pytest.approx(1.2) and d["p95"] == pytest.approx(4.8)
    assert RO.dist([])["n"] == 0
    s = RO.summarize_ratios({i: x for i, x in enumerate([0.94, 0.95, 0.96, 0.97, 0.98])})
    assert s["lower_by_pct_median"] == pytest.approx(4.0) and s["share_cells_lower"] == 1.0 and s["median_lower_in_planner_band"] is True
    assert RO.summarize_ratios({0: 0.99})["median_lower_in_planner_band"] is False               # 1 % lower: below the band
    assert RO.summarize_ratios({0: 0.93})["median_lower_in_planner_band"] is False               # 7 % lower: above the band
    assert RO.summarize_ratios({0: 1.05})["median_lower_in_planner_band"] is False               # higher, not lower
    assert RO.summarize_ratios({0: 1.05, 1: 0.9})["share_cells_lower"] == 0.5 and RO.summarize_ratios({0: 1.0, 1: 0.9})["share_cells_lower"] == 0.5     # a ratio of exactly 1 is not lower


def test_inflation_is_a_det_ratio_strictly_above_three_counted_per_category_and_paired_across_the_runs():
    def r7(s):
        return {"R7": fit_rec(scale=s), "R8": fit_rec(scale=1.0)}
    below3 = {"R7": {**fit_rec(), "A": np.diag([2.9, 1.0, 1.0]).tolist()}, "R8": fit_rec(scale=1.0)}            # det 2.9: 2.9 times E0's, not inflating (numpy's det is exp(log), so an exact 3.0 is not a stable case)
    run1 = {("T", "s1"): cell("s1", {"a": view(**r7(1.5)), "b": view(**r7(1.5)), "e": view(**below3)}), ("T", "s2"): cell("s2", {"c": view(**r7(1.4)), "d": view(**r7(1.0))})}
    run2 = {("T", "s1"): cell("s1", {"a": view(**r7(1.0)), "b": view(**r7(1.5)), "e": view(**below3)}), ("T", "s2"): cell("s2", {"c": view(**r7(1.4)), "d": view(**r7(1.5)), "x": view()})}
    t = RO.inflation_tables(run2, run1, {"s1": "bean", "s2": "bread"})
    a = t["R7"]["inflating_above_3"]                      # 1.5 ** 3 = 3.375 inflates, 1.4 ** 3 = 2.744 and 2.9 do not
    assert (a["common_run1"], a["common_run2"], a["common_both"], a["common_run1_only"], a["common_run2_only"], a["common_neither"]) == (2, 2, 1, 1, 1, 2)
    assert t["R7"]["views_common"] == 5 and t["R7"]["views_run1"] == 5 and t["R7"]["views_run2"] == 5       # view x has an E0 but no fit: not counted
    assert t["R7"]["inflating_above_2"]["common_run1"] == 4 and t["R7"]["inflating_above_2"]["common_run2"] == 4    # 1.4 ** 3 = 2.744 and 2.9 are above 2
    assert t["R7"]["inflating_above_5"]["common_run1"] == 0
    assert t["R8"]["inflating_above_3"]["common_run1"] == 0 and t["R7"]["cells_with_an_inflating_view_common"] == {"run1": 1, "run2": 2, "cells": 2}
    rows = {r["category"]: r for r in t["by_category"]}
    assert (rows["bean"]["R7_run1"], rows["bean"]["R7_run2"], rows["bean"]["common_views_R7"], rows["bean"]["n_scenes"]) == (2, 1, 3, 1)
    assert (rows["bread"]["R7_run1"], rows["bread"]["R7_run2"], rows["bread"]["common_views_R7"]) == (0, 1, 2)


def test_the_do_no_harm_flag_is_recomputed_from_the_diagnostics_with_the_frozen_rule():
    c = RO.dnh_conditions
    assert c(fit_rec(res=4.0), THR)["res_med_above"] and c(fit_rec(res=3.0), THR)["flag"] is False                # strictly above 3.0 mm
    assert c(fit_rec(out=0.2), THR)["frac_out_above"] and c(fit_rec(out=0.15), THR)["flag"] is False
    only_sil = c(fit_rec(s_sil=0.9), THR)
    assert only_sil["s_sil_below"] and only_sil["flag"] and not (only_sil["res_med_above"] or only_sil["frac_out_above"] or only_sil["failed_or_nonfinite"])
    assert c(fit_rec(s_sil=0.95), THR)["flag"] is False and c(fit_rec(s_sil=float("nan")), THR)["flag"] is False   # S_sil exactly 0.95 does not fire; a nan S_sil is no evidence
    assert c(fit_rec(res=float("nan")), THR)["failed_or_nonfinite"] and c(fit_rec(failed=True), THR)["flag"]
    recs = {("T", "s1"): cell("s1", {"a": view(R7=fit_rec(s_sil=0.9, dnh=True)), "b": view(R7=fit_rec(dnh=False)), "c": view(R7=fit_rec(res=5.0, dnh=False)), "d": view()})}   # c: stored flag wrong
    b = RO.dnh_block(recs, "R7", THR)
    assert (b["n"], b["flagged"], b["recomputed_flag_mismatches"], b["flagged_only_by_s_sil"]) == (3, 1, 1, 1)
    assert b["views_where_condition_fires"] == {"failed_or_nonfinite": 0, "res_med_above": 1, "frac_out_above": 0, "s_sil_below": 1} and b["by_sensor"]["ip"]["n"] == 3
    e = RO.dnh_block({("T", "s1"): cell("s1", {"a": view(E0i=fit_rec(failed=True, dnh=True)), "b": view(E0i=fit_rec(s_sil=0.1))})}, "E0i", THR, rule=False)
    assert e["flagged"] == 1 and "recomputed_flag_mismatches" not in e                                            # E0i: only its failure flags it
    f = RO.library_thresholds()
    assert (f["res_mm"], f["frac_out"], f["s_sil"], f["source"]) == (3.0, 0.15, 0.95, "eval.s3dfit_fit")        # the frozen library's own constants


def test_e0_identity_extent_scale_pass_check_and_the_placed_solid_convention(tmp_path):
    v = lambda s_ext_i: view(E0i=fit_rec(s_ext=s_ext_i))           # noqa: E731
    run1 = {("T", "s1"): cell("s1", {"a": v(1.0), "b": v(1.0)})}
    run2 = {("T", "s1"): cell("s1", {"a": v(1.02), "b": v(1.0)})}
    assert RO.e0_identity(run2, run1) == {"views_compared": 2, "views_with_any_difference": 0, "largest_absolute_difference": 0.0}
    run2[("T", "s1")]["views"]["b"]["E0"]["info"]["s_ext"] = 1.0 + 2 ** -10
    d = RO.e0_identity(run2, run1)
    assert d["views_with_any_difference"] == 1 and d["largest_absolute_difference"] == pytest.approx(2 ** -10)
    run2[("T", "s1")]["views"]["b"]["E0"]["info"]["s_ext"] = 1.0
    ext = RO.extent_blocks(run2, run1)
    assert ext["run2"]["ratio_per_view"]["max"] == pytest.approx(1.02) and ext["run2"]["views_identical_to_E0"] == 1 and ext["run1"]["views_identical_to_E0"] == 2
    assert ext["run2"]["largest_difference_view"]["frame"] == "a" and ext["run2"]["_per_cell"][("T", "s1")] == pytest.approx(1.01)
    assert RO.e0_convention(run2, {"k1": 1e-6})["relative_difference"]["max"] < 1e-12                       # vol * |det A| * 1e6 = v_ext_ml with E0's own scale (1 ** 3)
    p = tmp_path / "pass.csv"
    p.write_text("key,valid,branch,rescale,level,ratio\nk1,True,rescale,1.0,,1.0\n")
    pc = RO.pass_check({("T", "s1"): cell("s1", {"a": {**view(), "shape_input": {"valid": True, "ratio": 1.0000004, "branch": "rescale", "rescale": 1.0, "level": None}}})}, p)
    assert (pc["views"], pc["valid_flag_differs"], pc["branch_differs"], pc["mesh_key_not_in_the_pass"]) == (1, 0, 0, 0) and pc["largest_ratio_difference"] == pytest.approx(4e-7)
    pc = RO.pass_check({("T", "s1"): cell("s1", {"a": {**view(), "shape_input": {"valid": False, "ratio": 1.0, "branch": "level", "rescale": None, "level": 0.5}}})}, p)
    assert (pc["valid_flag_differs"], pc["branch_differs"]) == (1, 1)


def write_run(root: Path, recs: dict) -> None:
    for (tag, scene), rec in recs.items():
        p = root / "cells" / tag / f"{scene}.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(rec))


def write_manifest(root: Path, path: Path) -> None:
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["celltag", "scene", "bytes", "sha256"])
        for p in sorted(root.glob("cells/*/*.json")):
            w.writerow([p.parent.name, p.stem, p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest()])


def fake_gate(res: dict) -> dict:
    ro: dict = {"run2_over_run1_per_cell": {}, "do_no_harm_rate": {}}
    for fit in RO.FITS:
        blk = {c: {k: s[k] for k in ("n", "median", "p5", "p95", "lower_by_pct_median", "share_cells_lower")} for c, s in res["run2_over_run1_per_cell"][fit].items()}
        blk["within_expected_lower_pct"] = res["run2_over_run1_per_cell"][fit]["placed_solid"]["median_lower_in_planner_band"]
        ro["run2_over_run1_per_cell"][fit] = blk
        ro["do_no_harm_rate"][fit] = {t: {"n": res["do_no_harm"][t][fit]["n"], "flagged": res["do_no_harm"][t][fit]["flagged"]} for t in ("run2", "run1")}
        for s in ("ip", "v3b"):
            ro["do_no_harm_rate"][f"{fit}|{s}"] = {t: {"flagged": res["do_no_harm"][t][fit]["by_sensor"][s]["flagged"]} for t in ("run2", "run1")}
    ex = res["e0i_extent_scale_over_e0"]["run2"]["abs_relative_difference_per_view"]
    ro["e0i_extent_step_on_the_corrected_shape_against_e0"] = {"relative_difference_of_s_ext": {k: ex[k] for k in ("n", "median", "p5", "p95", "max")}}
    return {"run2": {"readouts": ro}}


def two_runs():
    def vw(scale, comp, key):
        return view(key=key, E0i=fit_rec(comp=comp, s_ext=1.01), R7=fit_rec(scale=scale, comp=comp), R8=fit_rec(scale=scale, comp=comp, dnh=True, s_sil=0.5))
    run1 = {("EASY_T0_ip_B_sam_stock", "s1"): cell("s1", {"a": vw(1.0, 10, "k1"), "b": vw(1.5, 20, "k2")}, sensor="ip"),
            ("EASY_T0_v3b_B_sam_stock", "s2"): cell("s2", {"a": vw(1.0, 30, "k3"), "b": vw(1.0, 40, "k4")}, sensor="v3b", tag="EASY_T0_v3b_B_sam_stock")}
    run2 = {("EASY_T0_ip_B_sam_stock", "s1"): cell("s1", {"a": vw(1.0, 9, "k1"), "b": vw(1.0, 18, "k2")}, sensor="ip"),
            ("EASY_T0_v3b_B_sam_stock", "s2"): cell("s2", {"a": vw(1.0, 27, "k3"), "b": vw(1.0, 36, "k4")}, sensor="v3b", tag="EASY_T0_v3b_B_sam_stock")}
    for rec in run1.values():
        for v in rec["views"].values():
            v["E0i"]["info"]["s_ext"] = 1.0
    run1[("EASY_T0_ip_B_sam_stock", "s1")]["views"]["b"]["R7"]["dnh"] = True          # flagged in run 1 only (and the stored flag is not what the diagnostics give)
    return run2, run1


def test_manifest_gate_record_and_exit_code_end_to_end(tmp_path, capsys):
    run2, run1 = two_runs()
    r2, r1 = tmp_path / "fits_run2", tmp_path / "fits"
    write_run(r2, run2)
    write_run(r1, run1)
    root = tmp_path / "mirror"
    (root / "s3dfit" / "solidcache").mkdir(parents=True)
    for k in ("k1", "k2", "k3", "k4"):
        np.savez(root / "s3dfit" / "solidcache" / f"{k}.npz", vol=1e-6)
    split = tmp_path / "split.tsv"
    split.write_text("scene_id\tcategory\tsplit\ns1\tbean\tDEV\ns2\tbread\tDEV\ns3\tkiwi\tTEST\n")
    m2, m1 = tmp_path / "m2.csv", tmp_path / "m1.csv"
    write_manifest(r2, m2)
    write_manifest(r1, m1)
    args = ["--run2", str(r2), "--run1", str(r1), "--root", str(root), "--split", str(split), "--pass-csv", str(tmp_path / "none.csv"), "--manifest2", str(m2), "--manifest1", str(m1),
            "--out", str(tmp_path / "out.json"), "--cells-csv", str(tmp_path / "cells.csv"), "--category-csv", str(tmp_path / "cat.csv")]
    assert RO.main(args) == 0
    out = json.loads((tmp_path / "out.json").read_text())
    assert out["checks"]["manifest_run2"]["ok"] and out["checks"]["manifest_run1"]["ok"] and out["inputs"]["nothing_scored"] is True
    assert out["checks"]["e0_run2_against_run1"]["views_with_any_difference"] == 0 and "construction_against_local_pass" not in out["checks"]
    assert out["run2_over_run1_per_cell"]["R7"]["V_close"]["median"] == pytest.approx(0.9) and out["run2_over_run1_per_cell"]["R7"]["V_close"]["n"] == 2
    assert out["do_no_harm"]["run2"]["R8"]["flagged"] == 4 and out["do_no_harm"]["run2"]["R7"]["flagged"] == 0 and out["do_no_harm"]["R8_run2_below_half"] is False
    assert out["do_no_harm"]["run1"]["R7"]["flagged"] == 1 and out["do_no_harm"]["run1"]["R7"]["recomputed_flag_mismatches"] == 1 and out["do_no_harm"]["run2"]["R7"]["recomputed_flag_mismatches"] == 0
    assert out["do_no_harm"]["paired_common_views"]["R7"] == {"flagged_both": 0, "flagged_run1_only": 1, "flagged_run2_only": 0, "flagged_neither": 3}
    assert out["do_no_harm"]["paired_common_views"]["R8"] == {"flagged_both": 4, "flagged_run1_only": 0, "flagged_run2_only": 0, "flagged_neither": 0}
    assert out["inflation"]["R7"]["inflating_above_3"]["common_run1"] == 1 and out["inflation"]["R7"]["inflating_above_3"]["common_run2"] == 0
    assert out["e0i_extent_scale_over_e0"]["run2"]["ratio_per_view"]["median"] == pytest.approx(1.01) and out["e0i_extent_scale_over_e0"]["run1"]["views_identical_to_E0"] == 4
    assert len(list(csv.DictReader(open(tmp_path / "cells.csv")))) == 2 and {r["category"] for r in csv.DictReader(open(tmp_path / "cat.csv"))} == {"bean", "bread"}
    assert RO.category_map(split) == {"s1": "bean", "s2": "bread"}                                                       # DEV rows only: the TEST row's scene is not read into the map
    assert "TEST" not in (tmp_path / "out.json").read_text() and "kiwi" not in (tmp_path / "out.json").read_text() and "kiwi" not in (tmp_path / "cells.csv").read_text()   # only DEV rows are used
    res = RO.readouts(run2, run1, {k: 1e-6 for k in ("k1", "k2", "k3", "k4")}, {"s1": "bean", "s2": "bread"}, THR)
    g = tmp_path / "gate.json"
    g.write_text(json.dumps(fake_gate(res)))
    c = RO.compare_with_gates(res, g)
    assert c["ok"] and c["numbers_compared"] > 80 and c["largest_absolute_difference"] <= 1e-12
    assert RO.main([*args, "--gates", str(g)]) == 0
    bad = fake_gate(res)
    bad["run2"]["readouts"]["run2_over_run1_per_cell"]["R7"]["V_close"]["median"] += 1e-6
    g.write_text(json.dumps(bad))
    c = RO.compare_with_gates(res, g)
    assert not c["ok"] and c["mismatches"] == [f"R7.V_close.median: {res['run2_over_run1_per_cell']['R7']['V_close']['median']} against {bad['run2']['readouts']['run2_over_run1_per_cell']['R7']['V_close']['median']}"]
    assert RO.main([*args, "--gates", str(g)]) == 1                                                                   # a number that differs from the gate record: exit code 1
    p = r2 / "cells" / "EASY_T0_ip_B_sam_stock" / "s1.json"
    p.write_text(p.read_text().replace('"s_sil": 0.5', '"s_sil": 0.6', 1))
    mc = RO.manifest_check(r2, m2)
    assert not mc["ok"] and mc["size_or_sha256_differs"] == 1 and mc["missing"] == 0
    p.unlink()
    mc = RO.manifest_check(r2, m2)
    assert not mc["ok"] and mc["missing"] == 1
    write_manifest(r2, m2)
    assert RO.manifest_check(r2, m2)["ok"]
    (r2 / "cells" / "EASY_T0_ip_B_sam_stock" / "s9.json").write_text("{}")                                                 # a cell file that the manifest does not name
    mc = RO.manifest_check(r2, m2)
    assert not mc["ok"] and mc["files_in_folder"] == mc["rows"] + 1 and mc["missing"] == 0 and mc["size_or_sha256_differs"] == 0
