"""Tests of eval.s3f_fitrun and eval.s3f_rows (docs/S3D_FIT.md 0.13 (a), (e), (f), (i)) on the synthetic mirror of tests/s3f_testkit.py: what the wiring hands the fit library (units, frames, the plane's sign
convention, the grid's affine, the silhouette's pixel convention, the start), that no truth is read on a SAM x FIT path (a planted read aborts), the cell JSON, the identities, the gates, the rows (MED, SIL, the read-out views,
TRUE x FIT, the fallback modes, hand-computed) and the specification file.  The library's fits run with one start so that the test is short; the library itself is not changed.  No DEV, TEST or sealed file."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import s3deasy_synth as SY  # noqa: E402
import s3f_testkit as TK  # noqa: E402

from eval import s3deasy_fit as F  # noqa: E402
from eval import s3deasy_leak as GL  # noqa: E402
from eval import s3dfit_ceil_run as RUN  # noqa: E402
from eval import s3dfit_data as D  # noqa: E402
from eval import s3dfit_fit as FIT  # noqa: E402
from eval import s3dfit_leak as OL  # noqa: E402
from eval import s3f_core as K  # noqa: E402
from eval import s3f_fitrun as FR  # noqa: E402
from eval import s3f_rows as RW  # noqa: E402

FAST = {"version": 1, "fallback": "none",
        "fits": {"R7": {"mode": "r1", "sil": False, "prior": False, "guard": None, "extra_from": None, "scale_starts": [1.0], "turn_starts_deg": [0]},
                 "R8": {"mode": "r2", "sil": False, "prior": False, "guard": None, "extra_from": "R7", "scale_starts": [1.0], "turn_starts_deg": [0]}}}


def payload(mk, out, cells, specs, truefit=True, shape_input=None):
    """A work-group payload; `shape_input` None = the old behaviour (the raw mesh to every fit: the tests of stage 2a / 2b), else the path of the corrected shape input of docs/S3D_FIT.md A4."""
    g = cells
    pl = {"scene": g[0]["scene"], "masks": g[0]["masks"], "cells": g, "root": str(mk["mirror"]), "out": str(out), "specs": str(specs), "truefit": truefit}
    if shape_input is not None:
        pl["shape_input"] = str(shape_input)
    return pl


@pytest.fixture(scope="module")
def ran(tmp_path_factory):
    root = tmp_path_factory.mktemp("fit")
    mk = TK.make_mirror(root)
    align = TK.make_align(mk)
    specs = root / "specs.json"
    specs.write_text(json.dumps(FAST))
    cells = RUN.t0_cells(K.read_cells(mk["cells"], mk["mirror"]))
    grp = [g for g in RUN.groups_of(cells) if g[0]["masks"] == "sam"][0]
    out = root / "out"
    msg = FR.work_group(payload(mk, out, grp, specs))
    return {"mk": mk, "out": out, "cells": grp, "msg": msg, "specs": specs, "align": align, "root": root}


def jl(ran, tag):
    return json.loads((ran["out"] / "cells" / tag / f"{TK.SCENE}.json").read_text())


# ------------------------------------------------------------------------------------------------------------------------------ the cell JSON
def test_the_cells_are_written_with_every_fit_and_the_identities(ran):
    for c in ran["cells"]:
        rec = jl(ran, c["celltag"])
        assert rec["n_usable"] == 3 and rec["same_frame"]["same"] and rec["specs"] == FR.specs_hash(FAST) and rec["fallback"] == "none"
        idn = rec["identities"]
        assert abs(idn["I1_all_space_diff"]) < 1e-9 and abs(idn["I2_empty_diff"]) < 1e-9 and abs(idn["I1_tight_all_diff"]) < 1e-9 and idn["I2_tight_empty"] == 0.0
        for fid, v in rec["views"].items():
            assert {"E0", "E0i", "R7", "R8"} <= set(v) and v["conv"] in ("R", "Rt")
            for fit in ("E0i", "R7", "R8"):
                r = v[fit]
                assert "A" in r, r
                assert set(r["comps"]) >= {"V_close", "V_tight", "V_mesh", "V_sil", "V_close_unclipped"} and r["comps"]["V_sil"] is not None and r["lib"]["v_sil_ml"] > 0
                assert r["comps"]["V_mesh"] == pytest.approx(SY.V_SPHERE(SY.R_TRUE), rel=0.25)                       # a sphere mesh on a sphere scan: the right order of magnitude for every fit
            assert v["R7"]["kappa"] == pytest.approx(1.0) and v["E0i"]["dnh"] is False and v["R8"]["kappa"] > 0
            for fit in ("R7", "R8"):                                                                                  # the flag of a row is the frozen rule applied to the row's own diagnostics
                r = v[fit]
                assert r["dnh"] is bool(r["failed"] or FIT.do_no_harm(r["res_med_mm"], r["frac_out"], s_sil=r["s_sil"], max_res_mm=3.0, max_out=0.15, min_s_sil=0.95)), (fit, r["dnh"], r["res_med_mm"], r["frac_out"], r["s_sil"])
            assert v["E0i"]["dnh"] is bool(v["E0i"]["failed"])
            assert v["E0"]["info"]["v_ext_ml"] == pytest.approx(v["s_ext_ml"], rel=1e-8)                              # I1 per view: E0's unclipped mesh volume is S_ext
        assert rec["truefit"]["mesh"]["watertight"] and set(rec["truefit"]["seeds"]) == {"0", "1", "2"}
        for sd in rec["truefit"]["seeds"].values():
            assert {"E0", "E0i", "R7", "R8"} <= set(sd["fits"]) and 0.6 < sd["fits"]["R7"]["h_ratio"] < 1.6
            for fit in ("R7", "R8"):                                                                                  # the same identity on the oracle fits (the flag of TRUE x FIT is a read-out too)
                r = sd["fits"][fit]
                assert r["dnh"] is bool(r["failed"] or FIT.do_no_harm(r["res_med_mm"], r["frac_out"], s_sil=r["s_sil"], max_res_mm=3.0, max_out=0.15, min_s_sil=0.95))


def test_the_do_no_harm_flag_is_the_frozen_rule_of_the_methods_document():
    """docs/S3D_FIT_METHODS.md section 6: flag = do_no_harm(res_med_mm, frac_out, s_sil=s_sil) or failed, thresholds 3.0 mm, 0.15, 0.95; E0i has no residual of its own (only its failure flags it)."""
    from types import SimpleNamespace as NS
    assert (FIT.DNH_MAX_RES_MM, FIT.DNH_MAX_OUT, FIT.DNH_MIN_S_SIL) == (3.0, 0.15, 0.95)
    ok = dict(failed=False, res_med_mm=1.0, frac_out=0.0, s_sil=0.99)
    cases = [(ok, False), (dict(ok, s_sil=0.949), True), (dict(ok, s_sil=0.95), False), (dict(ok, s_sil=float("nan")), False), (dict(ok, s_sil=None), False),
             (dict(ok, res_med_mm=3.01), True), (dict(ok, res_med_mm=3.0), False), (dict(ok, res_med_mm=float("nan")), True), (dict(ok, frac_out=0.151), True), (dict(ok, frac_out=0.15), False),
             (dict(ok, failed=True), True), (dict(ok, failed=True, s_sil=0.1), True)]
    for kw, want in cases:
        assert FR.dnh_flag(FIT, NS(**kw)) is want, kw
    bad = dict(ok, s_sil=0.1, res_med_mm=9.0, frac_out=0.9)
    assert FR.dnh_flag(FIT, NS(**bad), rule=False) is False and FR.dnh_flag(FIT, NS(**dict(ok, failed=True)), rule=False) is True and FR.dnh_flag(FIT, NS(**bad)) is True


def test_receipts_no_truth_on_the_fit_path_and_the_oracle_scope_is_narrow(ran):
    for c in ran["cells"]:
        rec = jl(ran, c["celltag"])
        r = rec["leak_inputs"]
        assert r["masks"] == "sam" and r["violations"] == 0 and GL.audit_receipt(r, "sam")["ok"]
        assert not [f for f in r["files_read"] if "/gt/" in f or f.endswith("gt.json")]
        o = rec["leak_oracle"]
        assert o["masks"] == "oracle" and OL.audit_receipt(o)["ok"] and all(f.endswith("gt/points.npz") or f.endswith("gt.json") for f in o["files_read"] if "/gt/" in f or f.endswith("gt.json"))
    assert not (ran["out"] / "_errors").exists()


def test_a_second_run_skips_and_a_non_dev_cell_stops(ran):
    assert "skipped" in FR.work_group(payload(ran["mk"], ran["out"], ran["cells"], ran["specs"]))
    with pytest.raises(PermissionError):
        FR.work_group(payload(ran["mk"], ran["out"], [dict(c, split="TEST") for c in ran["cells"]], ran["specs"]))


# ------------------------------------------------------------------------------------------------------------------------------ the wiring: exactly what the library is handed
def test_the_library_is_handed_the_inputs_of_the_methods_document(ran, monkeypatch, tmp_path):
    calls = {"e0": [], "fit": [], "e0i": []}
    o_e0, o_fit = FIT.fit_e0, FIT.fit_r

    def e0(shape, start, scan, *a, **k):
        r = o_e0(shape, start, scan, *a, **k)
        calls["e0"].append((shape, start, scan, r))
        return r

    def fit(shape, start, scan, **k):
        calls["fit"].append((shape, start, scan, k))
        return o_fit(shape, start, scan, **k)
    monkeypatch.setattr(FIT, "fit_e0", e0)
    monkeypatch.setattr(FIT, "fit_r", fit)
    cell = [c for c in ran["cells"] if c["sensor"] == "ip"]
    FR.work_group(payload(ran["mk"], tmp_path / "w", cell, ran["specs"], truefit=False))
    assert len(calls["e0"]) == 6 and len(calls["fit"]) == 6                                                  # three meshes: E0 directly and again inside E0i; (R7, R8) each
    mk = ran["mk"]
    dcell = D.load_cell(mk["mirror"] / "s3deasy" / "stock", cell[0]["celltag"], TK.SCENE, 1)
    shape, start, scan, e0r = calls["e0"][0]
    assert np.array_equal(scan.P, dcell.item.P) and np.allclose(scan.n, dcell.item.n) and scan.d == dcell.item.d          # the item points and the plane: height = x . n + d, positive for food
    assert (scan.P @ scan.n + scan.d).min() > 0.0015 and scan.sigma is None                                       # the points lie above the plane; the synthetic run.json has no noise estimate
    Cg, M = K.capture_grid(dcell.carve["cap"])
    assert scan.C.shape == Cg.shape and np.allclose(scan.Av, M[:3, :3]) and np.allclose(scan.bv, M[:3, 3]) and scan.vox == pytest.approx(dcell.carve["cap"]["vox"] / 2)       # the grid and its affine
    assert scan.sil is not None and len(scan.sil.frames) == 24                                                    # every valid frame of the cell enters S_sil
    m0, K0, T0 = scan.sil.frames[0]
    run_poses = dcell.run1["poses"]
    assert np.allclose(T0, run_poses[sorted(run_poses)[0]]) and K0[0, 0] == pytest.approx(SY.K960[0, 0] / 4) and K0[0, 2] == pytest.approx((SY.K960[0, 2] - 0.5 - 1.5) / 4)       # camera-to-world poses; pixel centres at integers (cx - 0.5), then the library's 4-fold reduction
    f0 = F.make_frames(D.view_files(mk["mirror"] / "s3deasy" / "views", "sam", TK.SCENE, 1), mk["mirror"] / "s3deasy" / "sam3d_out", dcell.run1)[0]
    with D.solid_cache(K.LayeredCache(tmp_path / "c", mk["mirror"] / "s3dfit" / "solidcache")):
        from eval.splat_s3d.s3d_baseline import baseline_row
        row = baseline_row(f0, dcell.item, "pm")
        s = f0.sam("pm")
        st = FR.sam_start(FIT, f0, s, row["conv"])
    X = np.random.default_rng(0).normal(size=(6, 3)) * 0.1
    assert np.allclose(st.apply(X), f0.sam_to_world(X, s, row["conv"]), atol=1e-12) and np.allclose(start.A, st.A, atol=1e-12)           # the start is SAM 3D's own pose in the run frame
    assert e0r.info["s_ext"] == pytest.approx(row["ext_scale_rel"], rel=1e-10)
    r7 = [c for c in calls["fit"] if c[3]["mode"] == "r1"][0]
    r8 = [c for c in calls["fit"] if c[3]["mode"] == "r2"][0]
    assert r7[3]["scale_starts"] == (1.0,) and r7[3]["turn_starts_deg"] == (0,) and r7[3]["sigma"] is None and r7[3]["guard"] is None and not r7[3]["sil"] and "extra_starts" not in r7[3]
    assert np.allclose(r7[1].A, calls["e0"][0][3].placement.A) and np.allclose(r7[1].t, calls["e0"][0][3].placement.t)           # the fits start from E0's placement
    assert len(r8[3]["extra_starts"]) == 1 and r8[3]["extra_starts"][0].A.shape == (3, 3)                       # R8 is given R7's solution


def test_a_planted_truth_read_on_the_fit_path_aborts_the_run(ran, monkeypatch, tmp_path):
    gt = ran["mk"]["sc"]["scan"] / "gt.json"
    monkeypatch.setattr(FIT, "fit_r", lambda *a, **k: gt.read_text())
    with pytest.raises(K.LeakError):
        FR.work_group(payload(ran["mk"], tmp_path / "a", ran["cells"][:1], ran["specs"], truefit=False))
    monkeypatch.setattr(FIT, "fit_r", lambda *a, **k: D.true_shape(ran["mk"]["sc"]["scan"]))
    with pytest.raises(K.LeakError):
        FR.work_group(payload(ran["mk"], tmp_path / "b", ran["cells"][:1], ran["specs"], truefit=False))
    assert not list((tmp_path / "a").rglob("*.json")) or all("_errors" in str(p) for p in (tmp_path / "a").rglob("*.json"))             # nothing is written as a result


def test_the_specification_file_is_validated(tmp_path):
    assert FR.load_specs(None)["fits"]["R8"]["extra_from"] == "R7" and FR.load_specs(tmp_path / "nonexistent.json")["fallback"] == "none"
    p = tmp_path / "s.json"
    p.write_text(json.dumps({"fits": {"R7": {"mode": "r1"}}, "fallback": "bogus"}))
    with pytest.raises(ValueError):
        FR.load_specs(p)
    p.write_text(json.dumps({"fits": {"R7": {"mode": "r1", "extra_from": "R9"}}}))
    with pytest.raises(ValueError):
        FR.load_specs(p)
    assert FR.specs_hash(FAST) != FR.specs_hash(dict(FAST, fallback="e0i")) and FR.FALLBACKS == ("none", "e0i", "plane", "drop")


# ------------------------------------------------------------------------------------------------------------------------------ gates and rows
def synthetic_s3e(ran) -> pd.DataFrame:
    rows = []
    for c in ran["cells"]:
        rec = jl(ran, c["celltag"])
        ids = RW.usable_views(rec, "E0i")
        sext = float(np.median([rec["views"][f]["s_ext_ml"] for f in ids]))
        for arm, v in (("stock|stock", 250.0), ("plane|stock", 240.0), ("S_ext", sext), ("f", rec["f"]["f_ml"])):
            rows.append({"scene": TK.SCENE, "gt_id": 1, "item_id": 1, "category": "apple", "object": "o", "sensor": c["sensor"], "masks": c["masks"], "rung": c["rung"], "arm": arm, "kind": "S", "volume_ml": v, "true_vol_ml": SY.V_SPHERE(SY.R_TRUE),
                         "n_meshes": np.nan, "n_views": np.nan, "frames_used": np.nan, "fallback": np.nan, "note": "", "flagged": False, "gt_convexity": 0.9, "v_stock": 250.0, "v_carve": rec["identities"]["v_carve"], "v_plane": 240.0, "v_env": 300.0,
                         "hidden_ml": rec["identities"]["hidden_ml"], "celltag": c["celltag"]})
    return pd.DataFrame(rows)


def test_the_gates_hold_on_the_synthetic_cells_and_fail_on_a_defect(ran):
    s3e = synthetic_s3e(ran)
    g = RW.gates(ran["out"], ran["cells"], s3e)
    assert g["ok"] and g["i1_e0_max_abs_ml"] <= 1e-6 and g["i4_max_abs"] == 0.0 and g["i3_max_abs"] <= 1e-6 and not g["missing_cells"] and g["n_specs"] == 1
    lv = g["lib_vs_native_median_rel"]
    assert g["dnh"]["R7"]["views"] == 6 and set(lv) >= {"R7|V_mesh", "R7|V_sil", "R7|V_tight", "R7|V_close"}
    # V_mesh and V_sil are the same function of a placement in the library and in the native compositions (the shape's volume above the plane, the shape within F): 1 %.  V_tight differs by the discretisation of C (the library's
    # resampled grid with a hard inside test, the native capture with a soft membership over 27 sub-points): 10 %.  V_close is NOT the same function: the library takes the survivors farther than the reach from the ITEM points
    # P and counts a hard inside test, the native composition (the one scored, as in the oracle cells of stage 1a) measures the distance to Pall, every lift point of the item in the carve run, with the soft membership; on the
    # synthetic sphere the library gives 139.2 and the native 217.0 mL (a relative difference of 0.36): recorded in the gates, bounded here only by 1.
    assert all(lv[f"{f}|{c}"] < 0.01 for f in ("E0i", "R7", "R8") for c in ("V_mesh", "V_sil")) and all(lv[f"{f}|V_tight"] < 0.1 for f in ("E0i", "R7", "R8")) and all(lv[f"{f}|V_close"] < 1.0 for f in ("E0i", "R7", "R8"))
    bad = s3e.copy()
    bad.loc[bad["arm"] == "S_ext", "volume_ml"] += 0.01                                                          # S_ext of the earlier track differs from E0's volume by 0.01 mL
    assert not RW.gates(ran["out"], ran["cells"], bad)["ok"]
    bad = s3e.copy()
    bad.loc[bad["arm"] == "f", "volume_ml"] += 0.01
    assert not RW.gates(ran["out"], ran["cells"], bad)["ok"]
    assert not RW.gates(ran["out"], ran["cells"] + [dict(ran["cells"][0], celltag="EASY_T0_ip_B_gt_stock")], s3e)["ok"]       # a missing cell


def test_the_rows_aggregate_the_views_and_the_true_fit_over_the_seeds(ran):
    rows, mrows, trows = RW.build_rows(ran["out"], synthetic_s3e(ran), ran["cells"], ran["align"], "none")
    c = ran["cells"][0]
    rec = jl(ran, c["celltag"])
    ids = RW.usable_views(rec, "R7")
    r = rows[(rows["celltag"] == c["celltag"])]
    vm = [rec["views"][f]["R7"]["comps"]["V_mesh"] for f in ids]
    ss = [rec["views"][f]["R7"]["s_sil"] for f in ids]
    val = lambda arm: float(r[r["arm"] == arm].iloc[0]["volume_ml"])      # noqa: E731
    assert val("R7|V_mesh|MED") == pytest.approx(np.median(vm)) and val("R7|V_mesh|SIL") == pytest.approx(K.aggregate_sil(vm, ss, ids))
    assert val("R7|V_mesh|BESTSIL") == pytest.approx(K.best_view(vm, ss, ids)[0]) and r[r["arm"] == "R7|V_mesh|BESTSIL"].iloc[0]["best_frame"] == K.best_view(vm, ss, ids)[1]
    assert val("E0|v_ext|MED") == pytest.approx(np.median([rec["views"][f]["E0"]["info"]["v_ext_ml"] for f in ids])) and val("S_ext") == pytest.approx(val("E0|v_ext|MED"), abs=1e-6)
    assert {"E0i|V_close|MED", "R8|V_sil|MED", "R8|V_close_unclipped|SIL", "plane|stock", "f"} <= set(r["arm"])
    seeds = [rec["truefit"]["seeds"][s]["fits"]["R7"]["comps"]["V_mesh"] for s in ("0", "1", "2")]
    assert val("TRUEfit-R7|V_mesh") == pytest.approx(np.median(seeds)) and r[r["arm"] == "TRUEfit-R7|V_mesh"].iloc[0]["kind"] == "oracle"
    assert len(trows) == 2 * 3 * 3 and set(trows["fit"]) == {"E0i", "R7", "R8"}
    m = mrows[(mrows["celltag"] == c["celltag"]) & (mrows["fit"] == "R7")]
    assert len(m) == 3 and m["scale_ratio_7"].between(0.7, 1.4).all() and m["scale_oracle7"].between(0.079, 0.081).all() and "kappa_over_oracle8" in m and np.allclose(m["kappa"], 1.0)
    assert (rows[rows["arm"].str.startswith("TRUEfit")]["kind"] == "oracle").all() and not rows["arm"].str.endswith("|raw").any()
    rows_e, _, _ = RW.build_rows(ran["out"], synthetic_s3e(ran), ran["cells"], None, "e0i")
    assert rows_e["arm"].str.endswith("|raw").any()                                                              # with a fallback mode the unmodified arms are stored next to the modified ones


def hand_rec(flags, e0i_ok=True):
    views = {}
    for i, (v, fl) in enumerate(zip([10.0, 20.0, 30.0, 40.0, 50.0], flags)):
        fid = f"{2 * i:06d}"
        views[fid] = {"E0": {"info": {"v_ext_ml": 1.0}}, "R7": {"A": [[1]], "comps": {"V_mesh": v}, "s_sil": 0.5 + 0.1 * i, "res_med_mm": 1.0 + i, "dnh": fl},
                      "E0i": {"A": [[1]], "comps": {"V_mesh": v + 1.0}, "s_sil": 0.4, "res_med_mm": float("nan"), "dnh": False}}
        if not e0i_ok and i == 1:
            views[fid]["E0i"] = {"error": "x"}
    return {"views": views}


def test_the_fallback_modes_by_hand():
    rec = hand_rec([False, True, False, True, False])
    for mode, vals, med in (("none", [10, 20, 30, 40, 50], 30.0), ("e0i", [10, 21, 30, 41, 50], 30.0), ("plane", [10, 99, 30, 99, 50], 50.0), ("drop", [10, 30, 50], 30.0)):
        e = RW.effective(rec, "R7", "V_mesh", mode, 99.0)
        assert list(e["values"]) == vals and not e["item_fallback"] and e["n_flagged"] == 2
        assert RW.aggregates(e, 99.0)["MED"][0] == med
    e = RW.effective(hand_rec([True, True, True, False, False]), "R7", "V_mesh", "drop", 99.0)                  # fewer than 3 views left: the item takes plane closing's volume
    assert e["item_fallback"] and all(v[0] == 99.0 for v in RW.aggregates(e, 99.0).values())
    e = RW.effective(hand_rec([False, True, False, False, False], e0i_ok=False), "R7", "V_mesh", "e0i", 99.0)    # E0i missing for a flagged view: that view is dropped
    assert len(e["values"]) == 4 and RW.aggregates(RW.effective(hand_rec([False] * 5), "R7", "V_mesh", "none", None), None)["BESTRES"] == (10.0, "000000")      # the lowest residual
    assert RW.aggregates(RW.effective(hand_rec([False] * 5), "R7", "V_mesh", "none", None), None)["BESTSIL"] == (50.0, "000008")                  # the highest S_sil
    two = {"views": {k: v for k, v in list(hand_rec([False] * 5)["views"].items())[:2]}}
    assert RW.aggregates(RW.effective(two, "R7", "V_mesh", "none", None), None) == {}                                 # fewer than 3 usable views: no value
