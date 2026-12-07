"""Tests of eval.s3f_gates2b (the truth-free gates of the DEV fits of stage 2b, docs/S3D_FIT.md 0.13 (i) and the planner's extra gate for the double wall of SAM 3D's meshes): counts, the flag recomputed from the row's own
diagnostics, finiteness, run times, the ratio of the library's volume to the fill-based solid's volume, the STOP rule, the watertight flags of a double-wall mesh, and the whole chain on the synthetic cells of
tests/s3f_testkit.py.  No DEV, TEST or sealed file; no truth."""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from test_s3f_fitrun import FAST, ran, synthetic_s3e  # noqa: E402,F401

from eval import s3dfit_data as D  # noqa: E402
from eval import s3f_gates2b as G  # noqa: E402

FITS = ("E0i", "R7", "R8")


def fit(kind="R7", failed=False, res=1.0, out=0.0, s_sil=0.99, shape=94.0, vm_lib=90.0, vm_nat=95.0, gap=1.2, t=2.0, dnh=None, **over):
    flag = bool(failed) if kind == "E0i" else bool(failed or res > 3.0 or out > 0.15 or (s_sil is not None and np.isfinite(s_sil) and s_sil < 0.95))
    r = {"A": (np.eye(3) * 0.1).tolist(), "t": [0.0, 0.0, 0.0], "objective": 1.0, "res_med_mm": res, "frac_out": out, "s_sil": s_sil, "failed": failed, "dnh": flag if dnh is None else dnh, "time_s": t, "centroid_gap_mm": gap,
         "comps": {"V_close": 100.0, "V_tight": 80.0, "V_mesh": vm_nat, "V_sil": 90.0, "V_close_unclipped": 101.0},
         "lib": {"v_close_ml": 99.0, "v_tight_ml": 79.0, "v_mesh_ml": vm_lib, "v_shape_ml": shape, "v_sil_ml": 89.0, "v_close_unclipped_ml": 100.0}}
    r.update(over)
    return r


def rec(tag="EASY_T0_ip_B_gt_stock", scene="s998000", sensor="ip", rung="B", masks="gt", nviews=3, seconds=100.0, **kw):
    views = {}
    for i in range(nviews):
        v = {"E0": {"A": np.eye(3).tolist(), "t": [0.0, 0.0, 0.0], "s_sil": 0.9, "info": {"v_ext_ml": 100.0}}, "mesh_key": f"key{i}", "conv": "R", "ext_scale_rel": 1.0, "s_ext_ml": 100.0}
        for name in FITS:
            v[name] = fit(name, **kw)
        views[f"{i:06d}"] = v
    tf = {"seeds": {str(s): {"fits": {"E0": {"A": np.eye(3).tolist()}, **{name: fit(name, **{**kw, "gap": None}) for name in FITS}}} for s in range(3)}}
    return {"celltag": tag, "scene": scene, "sensor": sensor, "rung": rung, "masks": masks, "iid": 1, "seconds": seconds, "views": views, "truefit": tf}


def mesh_info(n=3, vol_local=0.1, **over):
    return {f"key{i}": {"key": f"key{i}", "stored_key": f"key{i}", "key_matches": True, "cache": True, "vol_local": vol_local, "watertight_merged": True, "watertight_unmerged": True, "signed_over_fill": 0.1, **over} for i in range(n)}


# ------------------------------------------------------------------------------------------------------------------------------ completeness
def test_completeness_counts_and_detects_a_missing_fit_and_an_error_record():
    recs = [rec(), rec(tag="EASY_T0_v3b_B_gt_stock", sensor="v3b")]
    c = G.completeness(recs, FITS, 2)
    assert c["ok"] and c["usable_views"] == 6 and c["sam_fits_expected"] == c["sam_fits_ok"] == 18 and c["true_fits_expected"] == c["true_fits_ok"] == 18 and c["usable_per_cell"] == {"3": 2}
    bad = copy.deepcopy(recs)
    del bad[0]["views"]["000001"]["R8"]
    c = G.completeness(bad, FITS, 2)
    assert not c["ok"] and c["sam_fits_missing"] == 1 and c["cells_with_fit_errors"] == ["EASY_T0_ip_B_gt_stock/s998000"]
    bad = copy.deepcopy(recs)
    bad[1]["truefit"]["seeds"]["2"]["fits"]["R7"] = {"error": "boom", "tb": ""}
    c = G.completeness(bad, FITS, 2)
    assert not c["ok"] and c["true_fits_error"] == 1
    bad = copy.deepcopy(recs)
    del bad[0]["truefit"]["seeds"]["1"]
    assert not G.completeness(bad, FITS, 2)["ok"] and G.completeness(bad, FITS, 2)["cells_with_wrong_seeds"]
    assert not G.completeness(recs[:1], FITS, 2)["ok"]                                                             # a missing cell
    bad = copy.deepcopy(recs)
    bad[0]["views"]["000002"] = {"error": "no mesh or non-finite volume"}
    c = G.completeness(bad, FITS, 2)
    assert c["views_with_error"] == 1 and c["usable_views"] == 5 and c["ok"] and c["cells_with_view_errors"]       # an unusable view is reported, not a failure of the gate (the base gate asks for at least 3 meshes)


# ------------------------------------------------------------------------------------------------------------------------------ flags
def test_the_flag_is_recomputed_from_the_rows_own_diagnostics_and_counted_by_kind_sensor_rung():
    a = rec()
    b = rec(tag="EASY_T0_v3b_B_gt_stock", sensor="v3b")
    b["views"]["000000"]["R7"] = fit("R7", s_sil=0.5)                                                              # flagged by S_sil alone
    b["views"]["000001"]["R8"] = fit("R8", res=4.0)                                                                # by the residual
    b["views"]["000002"]["R8"] = fit("R8", out=0.3, failed=False)                                                  # by the share outside
    b["views"]["000002"]["E0i"] = fit("E0i", failed=True)                                                          # E0i: failure only
    b["views"]["000001"]["E0i"] = fit("E0i", res=9.0, s_sil=0.1)                                                   # E0i is never flagged by a residual
    f = G.flags([a, b], ("R7", "R8"))
    assert f["ok"] and f["mismatches"] == 0 and f["thresholds_are_the_frozen_ones"]
    assert f["sam"]["R7|v3b"]["flagged"] == 1 and f["sam"]["R7|v3b"]["s_sil"] == 1 and f["sam"]["R7|v3b"]["res"] == 0 and f["sam"]["R7|ip"]["flagged"] == 0
    assert f["sam"]["R8|v3b|B"]["flagged"] == 2 and f["sam"]["R8|v3b|B"]["res"] == 1 and f["sam"]["R8|v3b|B"]["out"] == 1 and f["sam"]["R8|v3b|B|gt"]["n"] == 3
    assert f["sam"]["E0i|v3b"]["flagged"] == 1 and f["sam"]["E0i|v3b"]["failed"] == 1 and f["sam"]["E0i"]["n"] == 6 and f["sam"]["R7"]["rate"] == pytest.approx(1 / 6)
    assert f["true"]["R7|ip"]["n"] == 3 and f["true"]["R7"]["n"] == 6
    bad = copy.deepcopy(b)
    bad["views"]["000000"]["R7"]["dnh"] = False                                                                    # the stored flag disagrees with the rule applied to the row
    f = G.flags([a, bad], ("R7", "R8"))
    assert not f["ok"] and f["mismatches"] == 1 and "R7" in f["mismatch_examples"][0]
    bad = copy.deepcopy(a)
    bad["views"]["000000"]["R8"] = fit("R8", s_sil=0.5, dnh=False)                                                 # the two-condition rule's flag (S_sil not passed): a mismatch
    assert G.flags([bad], ("R7", "R8"))["mismatches"] == 1
    nan = rec()
    nan["views"]["000000"]["R7"] = fit("R7", s_sil=float("nan"))
    assert G.flags([nan], ("R7", "R8"))["mismatches"] == 0 and G.flags([nan], ("R7", "R8"))["sam"]["R7"]["s_sil_nan"] == 1       # a nan S_sil is no evidence and does not fire


# ------------------------------------------------------------------------------------------------------------------------------ volumes
def test_volumes_must_be_finite_and_positive_and_failed_fits_are_not_checked():
    a = rec()
    assert G.volumes([a])["ok"] and G.volumes([a])["n_bad"] == 0
    b = copy.deepcopy(a)
    b["views"]["000000"]["R7"]["comps"]["V_mesh"] = float("nan")
    b["views"]["000001"]["R7"]["lib"]["v_shape_ml"] = 0.0
    b["views"]["000002"]["R8"]["comps"]["V_tight"] = 0.0                                                           # zero is allowed where only non-negative is required
    v = G.volumes([b])
    assert not v["ok"] and v["sam"]["R7"]["comps.V_mesh"]["nonfinite"] == 1 and v["sam"]["R7"]["lib.v_shape_ml"]["nonpositive"] == 1 and v["sam"]["R8"]["comps.V_tight"]["nonpositive"] == 0 and v["n_bad"] == 2
    c = copy.deepcopy(a)
    c["views"]["000000"]["R7"] = fit("R7", failed=True, vm_nat=float("nan"))
    v = G.volumes([c])
    assert v["ok"] and v["failed_fits_not_checked"] == 1
    d = copy.deepcopy(a)
    d["views"]["000000"]["R8"]["A"][0][0] = float("nan")
    assert not G.volumes([d])["ok"] and G.volumes([d])["nonfinite_placements"] == 1
    e = copy.deepcopy(a)
    e["views"]["000000"]["R7"]["comps"]["V_sil"] = None                                                            # a cell without F has no V_sil: counted, not a failure
    assert G.volumes([e])["ok"] and G.volumes([e])["sam"]["R7"]["comps.V_sil"]["none"] == 1


def test_the_librarys_own_v_close_is_signed_by_construction_and_only_its_nonfinite_values_fail():
    """lib.v_close_ml = v_base - X can be negative (X up to half the library's survivors volume, far more than v_base on small foods): a negative value is counted, not a failure; nan / inf still fail, and the
    scored comps.V_close and the other library volumes keep their positivity rule."""
    a = rec()
    b = copy.deepcopy(a)
    for name in ("R7", "R8", "E0i"):
        b["views"]["000000"][name]["lib"]["v_close_ml"] = -30.7
        b["views"]["000000"][name]["lib"]["v_close_unclipped_ml"] = -51.0
        b["views"]["000001"][name]["lib"]["v_close_ml"] = 0.0
    v = G.volumes([b])
    assert v["ok"] and v["n_bad"] == 0 and v["offenders"] == {}
    assert v["sam"]["R7"]["lib.v_close_ml"]["negative_signed"] == 1 and v["sam"]["R7"]["lib.v_close_unclipped_ml"]["negative_signed"] == 1 and v["sam"]["R7"]["lib.v_close_ml"]["nonpositive"] == 0
    assert v["true"]["R7"]["lib.v_close_ml"]["negative_signed"] == 0 and sorted(v["signed_keys"]) == ["lib.v_close_ml", "lib.v_close_unclipped_ml"]
    c = copy.deepcopy(a)
    c["views"]["000000"]["R7"]["lib"]["v_close_ml"] = float("nan")
    w = G.volumes([c])
    assert not w["ok"] and w["sam"]["R7"]["lib.v_close_ml"]["nonfinite"] == 1 and w["n_bad"] == 1
    d = copy.deepcopy(a)
    d["views"]["000000"]["R7"]["lib"]["v_close_unclipped_ml"] = float("inf")
    assert not G.volumes([d])["ok"]
    e = copy.deepcopy(a)
    e["views"]["000000"]["R7"]["comps"]["V_close"] = -1.0                                                          # the scored V_close must stay positive
    e["views"]["000001"]["R7"]["lib"]["v_mesh_ml"] = 0.0                                                           # and so must the library's mesh volume
    x = G.volumes([e])
    assert not x["ok"] and x["sam"]["R7"]["comps.V_close"]["nonpositive"] == 1 and x["sam"]["R7"]["lib.v_mesh_ml"]["nonpositive"] == 1 and x["n_bad"] == 2


def test_run_times_by_kind():
    r = G.run_times([rec(t=2.0, seconds=100.0), rec(t=4.0, seconds=300.0)])
    assert r["cell_seconds"]["total"] == 400.0 and r["cell_seconds"]["median"] == 200.0 and r["sam"]["R7"]["n"] == 6 and r["sam"]["R7"]["total"] == 18.0 and r["true"]["R8"]["n"] == 6
    assert r["fit_cpu_seconds_total"] == pytest.approx(108.0)                                                      # per cell: 9 SAM fits and 9 TRUE fits of t seconds each: 2 x 18 x 2 + 2 x ... = (9 x 2 + 9 x 4) x 2 = 108


# ------------------------------------------------------------------------------------------------------------------------------ the double wall
def test_the_double_wall_ratios_the_references_and_the_stop_rule():
    recs = [rec(), rec(tag="EASY_T0_v3b_B_gt_stock", sensor="v3b")]
    d = G.double_wall(recs, mesh_info(), ("R7", "R8"))
    assert d["sam"]["pooled"]["ratio_full"]["median"] == pytest.approx(0.94)                                      # 94 mL against vol_local x |det A| x 1e6 = 0.1 x 1e-3 x 1e6 = 100 mL
    assert d["sam"]["pooled"]["ratio_mesh"]["median"] == pytest.approx(90.0 / 95.0) and d["sam"]["pooled"]["centroid_gap_mm"]["median"] == pytest.approx(1.2)
    assert d["sam"]["by_fit_sensor"]["R7|ip"]["ratio_full"]["n"] == 3 and d["sam"]["per_mesh_ratio_full"]["n"] == 3 and d["true"]["pooled"]["ratio_mesh"]["median"] == pytest.approx(90.0 / 95.0)
    assert "centroid_gap_mm" not in d["true"]["pooled"] and d["meshes"]["share_not_watertight_merged"] == 0.0 and d["meshes"]["n_distinct"] == 3 and d["ok"] and not d["stop"]["triggered"]
    low = G.double_wall(recs, mesh_info(vol_local=0.2), ("R7", "R8"))                                               # the library sees half of the solid: ratio 0.47
    assert low["stop"]["triggered"] and any("outside" in x for x in low["stop"]["reasons"])
    high = G.double_wall(recs, mesh_info(vol_local=0.08), ("R7", "R8"))                                             # 94 / 80 = 1.175
    assert high["stop"]["triggered"]
    assert not G.double_wall(recs, mesh_info(vol_local=94.0 / 0.86 / 1000), ("R7", "R8"))["stop"]["triggered"]        # ratio 0.86 and 1.04 are inside the limits, 0.84 and 1.06 outside
    assert not G.double_wall(recs, mesh_info(vol_local=94.0 / 1.04 / 1000), ("R7", "R8"))["stop"]["triggered"]
    assert G.double_wall(recs, mesh_info(vol_local=94.0 / 0.84 / 1000), ("R7", "R8"))["stop"]["triggered"] and G.double_wall(recs, mesh_info(vol_local=94.0 / 1.06 / 1000), ("R7", "R8"))["stop"]["triggered"]
    gap = [rec(gap=3.5), rec(gap=3.5, tag="EASY_T0_v3b_B_gt_stock", sensor="v3b")]
    g = G.double_wall(gap, mesh_info(), ("R7", "R8"))
    assert g["stop"]["triggered"] and any("centroid gap" in x for x in g["stop"]["reasons"])
    inside = [rec(gap=3.0), rec(gap=3.0, tag="EASY_T0_v3b_B_gt_stock", sensor="v3b")]
    assert not G.double_wall(inside, mesh_info(), ("R7", "R8"))["stop"]["triggered"]                                # exactly 3 mm does not exceed 3 mm
    nw = G.double_wall(recs, {**mesh_info(), "key1": {**mesh_info()["key1"], "watertight_merged": False, "watertight_unmerged": False}}, ("R7", "R8"))
    assert nw["meshes"]["not_watertight_merged"] == 1 and nw["meshes"]["share_not_watertight_merged"] == pytest.approx(1 / 3)
    assert not G.double_wall(recs, {**mesh_info(), "key2": {**mesh_info()["key2"], "cache": False}}, ("R7", "R8"))["ok"]            # a missing cached solid fails the gate
    mixed = copy.deepcopy(recs)
    mixed[0]["views"]["000000"]["R7"] = fit("R7", failed=True, shape=1.0)                                           # a failed fit is not used
    assert G.double_wall(mixed, mesh_info(), ("R7", "R8"))["sam"]["by_fit_sensor"]["R7|ip"]["ratio_full"]["n"] == 2


def test_both_definitions_of_the_median_the_share_below_half_and_the_split_by_sensor_are_recorded():
    mi = mesh_info()
    mi["key0"] = {**mi["key0"], "vol_local": 0.4}                                                                   # ratio 94 / 400 = 0.235 (the low mode); key1 and key2: 94 / 100 = 0.94
    recs = [rec(nviews=3), rec(tag="EASY_T0_v3b_B_gt_stock", sensor="v3b", nviews=1)]                              # ip: key0, key1, key2; v3b: key0 only, so key0 weighs 6 of the 12 pooled values
    d = G.double_wall(recs, mi, ("R7", "R8"))
    sam = d["sam"]
    assert sam["pooled"]["ratio_full"]["n"] == 12 and sam["pooled"]["ratio_full"]["median"] == pytest.approx((0.235 + 0.94) / 2)
    assert sam["pooled"]["share_ratio_full_below_0_5"] == {"n": 12, "below": 6, "share": 0.5, "threshold": 0.5}
    assert sam["per_mesh_ratio_full"]["n"] == 3 and sam["per_mesh_ratio_full"]["median"] == pytest.approx(0.94) and sam["per_mesh_share_below_0_5"]["below"] == 1 and sam["per_mesh_share_below_0_5"]["share"] == pytest.approx(1 / 3)
    assert sam["per_mesh_by_sensor"]["ip"]["ratio_full"]["n"] == 3 and sam["per_mesh_by_sensor"]["ip"]["share_below_0_5"]["share"] == pytest.approx(1 / 3)
    assert sam["per_mesh_by_sensor"]["v3b"]["ratio_full"]["n"] == 1 and sam["per_mesh_by_sensor"]["v3b"]["ratio_full"]["median"] == pytest.approx(0.235) and sam["per_mesh_by_sensor"]["v3b"]["share_below_0_5"]["share"] == 1.0
    assert sam["by_fit_sensor"]["R7|v3b"]["share_ratio_full_below_0_5"]["share"] == 1.0 and sam["by_fit_sensor"]["R7|ip"]["share_ratio_full_below_0_5"]["below"] == 1 and sam["by_fit"]["R8"]["share_ratio_full_below_0_5"]["n"] == 4
    assert "share_ratio_full_below_0_5" not in d["true"]["pooled"]
    st = d["stop"]
    assert st["triggered"] and any("pooled over SAM fits" in x for x in st["reasons"]) and not any("per distinct SAM mesh" in x for x in st["reasons"])      # only the pooled median is outside: either definition closes the gate
    assert st["medians"]["pooled_ratio_full"] == pytest.approx((0.235 + 0.94) / 2) and st["medians"]["per_mesh_ratio_full"] == pytest.approx(0.94) and st["medians"]["centroid_gap_mm"] == pytest.approx(1.2)
    assert st["medians"]["by_fit_sensor_ratio_full"]["R7|v3b"] == pytest.approx(0.235) and set(st["medians"]["by_fit_sensor_ratio_full"]) == {f"{f}|{s}" for f in FITS for s in ("ip", "v3b")}
    assert {"pooled", "per_mesh", "share_below_0_5"} <= set(d["definitions"])
    assert sam["pooled"]["share_ratio_full_below_0_5"]["share"] == 0.5 and G.share_below([0.4, 0.5, None, float("nan"), 0.6])["n"] == 3 and G.share_below([0.4, 0.5, 0.6])["below"] == 1        # 0.5 itself is not below


def test_survivors_of_the_library_against_the_native_ones_are_recorded_per_cell():
    a, b = rec(nviews=3), rec(tag="EASY_T0_v3b_B_gt_stock", sensor="v3b", nviews=2)
    for r, (lib, nat) in ((a, (74.5, 5.4)), (b, (10.0, 20.0))):
        for v in r["views"].values():
            for name in FITS:
                v[name]["lib"]["v_surv_ml"], v[name]["comps"]["surv_ml"] = lib, nat
    a["views"]["000000"]["R7"] = fit("R7", failed=True)                                                              # a failed fit is not used
    s = G.survivors([a, b])
    assert s["n_cells"] == 2 and s["groups"]["ALL"]["n_cells"] == 2 and s["groups"]["sensor=ip"]["ratio_lib_over_native"]["median"] == pytest.approx(74.5 / 5.4)
    assert s["groups"]["sensor=v3b"]["ratio_lib_over_native"]["median"] == pytest.approx(0.5) and s["groups"]["sensor=ip"]["lib_ml"]["median"] == pytest.approx(74.5) and s["groups"]["sensor=ip"]["native_ml"]["median"] == pytest.approx(5.4)
    assert s["groups"]["ALL"]["share_lib_above_native"] == 0.5 and s["groups"]["rung=B"]["n_cells"] == 2
    assert G.survivors([rec()])["n_cells"] == 0                                                                      # records without the two keys are skipped, not an error


def test_the_watertight_flags_and_the_signed_volume_of_a_double_wall_mesh(tmp_path):
    import trimesh
    outer, inner = trimesh.creation.box(extents=(1.0, 1.0, 1.0)), trimesh.creation.box(extents=(0.9, 0.9, 0.9))
    V = np.vstack([outer.vertices, inner.vertices]).astype(np.float32)
    Fc = np.vstack([outer.faces, inner.faces[:, ::-1] + len(outer.vertices)])                                       # the inner wall faces the other way: a cavity, 1 - 0.729 = 0.271 of signed volume
    mirror = tmp_path / "mirror"
    (mirror / "s3deasy" / "sam3d_out").mkdir(parents=True)
    (mirror / "s3dfit" / "solidcache").mkdir(parents=True)
    np.savez(mirror / "s3deasy" / "sam3d_out" / "gt__s998000__i1__f000000__pm.npz", verts=V, faces=Fc)
    key = D.SolidCache.key(V.astype(float), Fc)
    np.savez(mirror / "s3dfit" / "solidcache" / f"{key}.npz", F2=np.ones((2, 2, 2), np.uint8), c0=np.zeros(3), pitch=1.0, vol=1.0, centroid=np.array([0.0, 0.0, 0.0]))
    recs = [{"masks": "gt", "scene": "s998000", "iid": 1, "views": {"000000": {"mesh_key": key}}}]
    info = G.load_mesh_info(recs, mirror, workers=1)
    m = info[key]
    assert m["key_matches"] and m["cache"] and m["watertight_merged"] and m["watertight_unmerged"] and m["signed_over_fill"] == pytest.approx(0.271, abs=1e-6)
    recs[0]["views"]["000000"]["mesh_key"] = "0" * 32
    assert not G.load_mesh_info(recs, mirror, workers=1)["0" * 32]["key_matches"]
    open_mesh = trimesh.creation.box(extents=(1.0, 1.0, 1.0))
    np.savez(mirror / "s3deasy" / "sam3d_out" / "gt__s998000__i1__f000002__pm.npz", verts=np.asarray(open_mesh.vertices, np.float32), faces=np.asarray(open_mesh.faces)[:-1])      # a hole
    recs = [{"masks": "gt", "scene": "s998000", "iid": 1, "views": {"000002": {"mesh_key": "k"}}}]
    m = G.load_mesh_info(recs, mirror, workers=1)["k"]
    assert not m["watertight_merged"] and not m["watertight_unmerged"] and not m["cache"]


# ------------------------------------------------------------------------------------------------------------------------------ the whole chain on the synthetic cells
def test_the_extra_gates_and_the_command_on_the_synthetic_cells(ran, tmp_path, monkeypatch):
    cells, mk, out = ran["cells"], ran["mk"], ran["out"]
    x = G.extra_gates(out, cells, mk["mirror"], FAST, workers=1)
    assert x["completeness"]["ok"] and x["flags"]["ok"] and x["volumes"]["ok"], (x["completeness"]["ok"], x["flags"]["mismatch_examples"], x["volumes"]["offenders"], x["volumes"]["nonfinite_placements"], x["volumes"]["nonfinite_diagnostics"])
    assert x["completeness"]["usable_views"] == 6 and x["completeness"]["sam_fits_ok"] == 18 and x["completeness"]["true_fits_ok"] == 18
    dw = x["double_wall"]
    keys = {v["mesh_key"] for r in G.load_records(out, cells) for v in r["views"].values()}                           # the three views of the synthetic scene share one mesh: one distinct key
    assert dw["ok"] and dw["meshes"]["n_distinct"] == len(keys) >= 1 and dw["meshes"]["key_mismatch"] == 0 and dw["meshes"]["cached_solid_missing"] == 0 and dw["meshes"]["not_watertight_merged"] == 0
    assert 0.8 < dw["sam"]["pooled"]["ratio_full"]["median"] < 1.2 and 0.8 < dw["sam"]["pooled"]["ratio_mesh"]["median"] < 1.2 and 0.8 < dw["true"]["pooled"]["ratio_mesh"]["median"] < 1.2
    assert dw["sam"]["pooled"]["centroid_gap_mm"]["n"] == 18 and x["run_times"]["fit_cpu_seconds_total"] > 0 and x["environment_gate"] is None
    # the command: base gates + the extra ones in ONE fit_gates.json
    sub = tmp_path / "rows"
    lines = [ln for ln in mk["cells"].read_text().splitlines() if ln.split("\t")[0] in {c["celltag"] for c in cells}]
    cells_file = tmp_path / "cells.tsv"
    cells_file.write_text("\n".join(lines) + "\n")
    (out / "fit_specs_used.json").write_text(json.dumps(FAST))
    s3e = tmp_path / "item_rows.csv"
    synthetic_s3e(ran).to_csv(s3e, index=False)
    rc = G.main(["--out", str(out), "--cells", str(cells_file), "--root", str(mk["mirror"]), "--item-rows", str(s3e), "--rows-out", str(sub), "--workers", "1", "--gate-summary", str(tmp_path / "none.json")])
    g = json.loads((sub / "fit_gates.json").read_text())
    assert g["ok_base"] and g["stage2b_extra"]["ok"] and g["ok_all"] and g["stage2b_extra"]["stop_double_wall"] is False and rc == 0
    assert set(g["stage2b_extra"]) >= {"completeness", "flags", "volumes", "run_times", "double_wall", "survivors", "environment_gate", "ok", "stop_double_wall"}
    assert g["double_wall_gate"] == "passed" and g["label"] is None and g["stage2b_extra"]["survivors"]["n_cells"] >= 1 and "ALL" in g["stage2b_extra"]["survivors"]["groups"]
    # a second record under another name and a label does not touch the first; a tripped double-wall gate is written into the record (the file exists before the exit code 6) and makes ok_all false
    real = G.load_mesh_info

    def doubled(recs, root, out_dir=None, workers=8):                                                              # the fill-based solid twice as large: the library sees about half of it
        info = real(recs, root, out_dir, workers)
        for m in info.values():
            if m.get("cache"):
                m["vol_local"] *= 2.0
        return info

    monkeypatch.setattr(G, "load_mesh_info", doubled)
    rc2 = G.main(["--out", str(out), "--cells", str(cells_file), "--root", str(mk["mirror"]), "--item-rows", str(s3e), "--rows-out", str(sub), "--workers", "1", "--gate-summary", str(tmp_path / "none.json"),
                  "--gates-name", "fit_gates_run1.json", "--label", "RUN 1 test"])
    g2 = json.loads((sub / "fit_gates_run1.json").read_text())
    assert rc2 == 6 and g2["double_wall_gate"] == "TRIPPED" and g2["label"] == "RUN 1 test" and g2["ok_all"] is False and g2["stage2b_extra"]["stop_double_wall"] is True and g2["ok_base"] is True
    assert g2["stage2b_extra"]["double_wall"]["sam"]["pooled"]["share_ratio_full_below_0_5"]["n"] == 18
    assert json.loads((sub / "fit_gates.json").read_text()) == g                                                    # the first record is unchanged
