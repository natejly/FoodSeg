"""Tests of eval.s3f_score_readouts (docs/S3D_FIT.md A4.2 item 2: the groups of categories, the guard against inflation, E0i on the two shape inputs; the mechanical judgement of the expectations; the scorer's own `main`
through its serialisation stand-in).  Hand-made cells and rows with known numbers; no DEV, TEST or sealed file, no real row.  The guard is tested at exactly 3 times E0's placed solid, a view without E0i, a view that the
do-no-harm flag marks but the guard does not, the E0i S_sil of a replaced view, the group split, the reconstruction of the committed rows from the cell files, the boundaries of every rule of `judge`, and a whole run on a small
synthetic world."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import s3f_testkit as TK  # noqa: E402

from eval import s3f_rows as RW  # noqa: E402
from eval import s3f_score as S  # noqa: E402
from eval import s3f_score_readouts as RO  # noqa: E402
from eval import voldial_r2a as R  # noqa: E402

PURE = S.pure_names(True)


# ------------------------------------------------------------------------------------------------------------------------------ hand-made views and cells
def diag(d: float) -> list:
    return np.diag([d, 1.0, 1.0]).tolist()                                    # |det| = d exactly


def fit(det=1.0, comp=10.0, s_sil=0.9, res=1.0, dnh=False, failed=False, comps=None):
    return {"A": diag(det), "det": det, "t": [0.0, 0.0, 0.0], "failed": failed, "dnh": dnh, "s_sil": s_sil, "res_med_mm": res, "res_p90_mm": res, "frac_out": 0.0, "objective": 1.0, "j_seen": 1.0, "j_free": 0.0, "j_sil": 0.0, "j_prior": 0.0,
            "start": "x", "nfev": 1, "time_s": 1.0, "scale_h": 1.0, "kappa": 1.0, "centroid_gap_mm": 0.0, "info": {"s_ext": 1.0}, "comps": comps if comps is not None else {c: comp for c in RW.COMPS}, "lib": {"v_mesh_ml": comp}}


def view(e0=1.0, r7=None, r8=None, e0i=None):
    v = {"E0": {"A": diag(e0), "det": e0, "t": [0.0, 0.0, 0.0], "s_sil": 0.5, "info": {"v_ext_ml": 100.0, "s_ext": 1.0}}, "mesh_key": "k"}
    for name, r in (("E0i", e0i), ("R7", r7), ("R8", r8)):
        if r is not None:
            v[name] = r
    return v


def cell(views, celltag="EASY_T0_ip_B_gt_stock", scene="s990000", sensor="ip", rung="B", masks="gt"):
    return {"celltag": celltag, "scene": scene, "sensor": sensor, "rung": rung, "masks": masks, "iid": 1, "views": {f"{2 * i:06d}": v for i, v in enumerate(views)}, "fallback": "none"}


# ------------------------------------------------------------------------------------------------------------------------------ 2b: the guard
def test_the_guard_replaces_a_view_only_above_exactly_three_times_e0s_placed_solid(monkeypatch):
    # numpy's det of diag(3, 1, 1) is exp(log(3)) = 3.0000000000000004, so the boundary itself is tested with the exact numbers of the records stood in for the determinant
    monkeypatch.setattr(RO, "det_abs", lambda r: float(r["det"]))
    dets = [1.0, 3.0, 3.0000001, 2.9, 5.0]
    views = [view(r7=fit(det=d, comp=10.0 * (i + 1)), e0i=fit(comp=float(i + 1))) for i, d in enumerate(dets)]
    assert [RO.inflates(v, "R7") for v in views] == [False, False, True, False, True]            # exactly 3 times is not above 3 times
    e, ag = RO.guarded_aggregates(cell(views), "R7", "V_close")
    assert e["n_flagged"] == 2 and e["values"].tolist() == [10.0, 20.0, 3.0, 40.0, 5.0]           # the views at 3.0000001 and 5 take E0i's values 3 and 5; the view at exactly 3 keeps its own 20
    assert ag["MED"][0] == 10.0
    assert RO.plain_aggregates(cell(views), "R7", "V_close")[1]["MED"][0] == 30.0                  # without the guard: the median of 10 .. 50
    v2 = [view(e0=2.0, r7=fit(det=d, comp=10.0), e0i=fit(comp=1.0)) for d in (6.0, 6.0000012, 5.9, 1.0)]       # the ratio is taken against E0's own placed solid, not against 1
    assert [RO.inflates(v, "R7") for v in v2] == [False, True, False, False]
    assert RO.inflates({"E0": {"A": diag(1.0), "det": 0.0}, "R7": fit(det=5.0)}, "R7") is False  # E0 with no placed solid: no ratio, no guard
    assert RO.inflates({"R7": fit(det=5.0)}, "R7") is False and RO.inflates({"E0": {"A": diag(1.0), "det": 1.0}}, "R7") is False and RO.inflates("x", "R7") is False
    assert RO.GUARD_FACTOR == 3.0 and RO.GUARD_FITS == ("R7", "R8")


def test_the_guard_with_the_real_determinant_of_the_placements():
    views = [view(r7=fit(det=d, comp=10.0 * (i + 1)), e0i=fit(comp=float(i + 1))) for i, d in enumerate([1.0, 2.9, 3.0000001, 5.0, 27.0])]
    assert [RO.inflates(v, "R7") for v in views] == [False, False, True, True, True]
    rot = np.array([[0.0, -1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]]) * 1.5                                          # a placement with a rotation: |det| = 1.5 ** 3 = 3.375 > 3
    v = view(r7=fit(), e0i=fit())
    v["R7"]["A"] = rot.tolist()
    assert RO.inflates(v, "R7") and abs(RO.det_abs(v["R7"]) - 3.375) < 1e-12
    v["R7"]["A"] = (np.eye(3) * -1.4).tolist()                                                                          # a reflection: |det| = 2.744 < 3
    assert not RO.inflates(v, "R7") and abs(RO.det_abs(v["R7"]) - 2.744) < 1e-12


def test_the_guard_is_not_the_do_no_harm_flag_and_changes_only_the_guarded_fit():
    views = [view(r7=fit(det=1.0, comp=10.0, dnh=True), r8=fit(det=4.0, comp=20.0), e0i=fit(comp=1.0)),               # flagged, not inflating: stays
             view(r7=fit(det=4.0, comp=30.0, dnh=False), r8=fit(det=1.0, comp=20.0, dnh=True), e0i=fit(comp=2.0)),     # inflating, not flagged: replaced (R7); flagged only (R8): stays
             view(r7=fit(det=1.0, comp=50.0, failed=True), r8=fit(det=1.0, comp=20.0), e0i=fit(comp=3.0)),
             view(r7=fit(det=1.0, comp=70.0), r8=fit(det=1.0, comp=20.0), e0i=fit(comp=4.0))]
    rec = cell(views)
    e7, _ = RO.guarded_aggregates(rec, "R7", "V_mesh")
    assert e7["values"].tolist() == [10.0, 2.0, 50.0, 70.0] and e7["n_flagged"] == 1                              # only the inflating view is replaced
    e8, _ = RO.guarded_aggregates(rec, "R8", "V_mesh")
    assert e8["values"].tolist() == [1.0, 20.0, 20.0, 20.0] and e8["n_flagged"] == 1                    # R8 inflates on the first view only
    assert rec["views"]["000000"]["R7"]["dnh"] is True and views[1]["R7"]["dnh"] is False                         # the cell record itself is not touched
    g = RO.with_guard_flags(rec, "R7")
    assert [g["views"][f]["R7"]["dnh"] for f in sorted(g["views"])] == [False, True, False, False] and g["views"]["000000"]["R8"] is views[0]["R8"] and rec["views"]["000000"]["R7"]["dnh"] is True


def test_the_replaced_view_takes_e0is_s_sil_and_residual_into_the_aggregate():
    # four views, k = 2 for SIL.  R7's view a inflates and has the best S_sil of R7 (0.99) but E0i's S_sil there is the worst (0.1)
    views = [view(r7=fit(det=5.0, comp=100.0, s_sil=0.99, res=0.1), e0i=fit(comp=7.0, s_sil=0.1, res=float("nan"))),
             view(r7=fit(comp=10.0, s_sil=0.5, res=2.0), e0i=fit(comp=1.0)),
             view(r7=fit(comp=20.0, s_sil=0.6, res=3.0), e0i=fit(comp=1.0)),
             view(r7=fit(comp=30.0, s_sil=0.7, res=4.0), e0i=fit(comp=1.0))]
    rec = cell(views)
    _, plain = RO.plain_aggregates(rec, "R7", "V_close")
    assert plain["SIL"][0] == 65.0 and plain["BESTSIL"] == (100.0, "000000") and plain["BESTRES"] == (100.0, "000000")      # the better half by S_sil: views a and d: median(100, 30)
    e, ag = RO.guarded_aggregates(rec, "R7", "V_close")
    assert e["ssil"].tolist() == [0.1, 0.5, 0.6, 0.7] and ag["SIL"][0] == 25.0                                    # with E0i's S_sil on a: d and c are the better half: median(30, 20)
    assert ag["BESTSIL"] == (30.0, "000006") and ag["BESTRES"][1] == "000002" and ag["BESTRES"][0] == 10.0        # E0i has no residual (NaN): the replaced view never wins the lowest residual


def test_a_guarded_view_without_an_e0i_value_leaves_the_aggregate_and_is_counted():
    views = [view(r7=fit(det=1.0, comp=10.0), e0i=fit(comp=1.0)), view(r7=fit(det=9.0, comp=20.0)),                 # inflates, no E0i at all
             view(r7=fit(det=9.0, comp=30.0), e0i={"error": "x"}),                                                 # inflates, E0i record without a placement
             view(r7=fit(det=9.0, comp=40.0), e0i=fit(comps={"V_mesh": 5.0})),                                      # inflates, E0i without V_close
             view(r7=fit(det=1.0, comp=50.0), e0i=fit(comp=1.0)), view(r7=fit(det=1.0, comp=60.0), e0i=fit(comp=1.0))]
    rec = cell(views)
    e, ag = RO.guarded_aggregates(rec, "R7", "V_close")
    assert e["n_usable"] == 6 and e["values"].tolist() == [10.0, 50.0, 60.0] and ag["MED"][0] == 50.0               # three views dropped, three left
    e, ag = RO.guarded_aggregates(rec, "R7", "V_mesh")
    assert e["values"].tolist() == [10.0, 5.0, 50.0, 60.0] and ag["MED"][0] == 30.0                                  # the V_mesh value exists on the fourth view
    cnt = RO.guard_counts({("T", "s990000"): rec}, {"s990000": "apple"})
    assert cnt["R7"]["views_replaced"] == 3 and cnt["R7"]["replaced_without_e0i"] == 2 and cnt["R7"]["by_category"] == {"apple": 3} and cnt["R8"]["usable_views"] == 0
    few = cell([view(r7=fit(det=1.0), e0i=fit()), view(r7=fit(det=9.0)), view(r7=fit(det=1.0), e0i=fit())])
    assert RO.guarded_aggregates(few, "R7", "V_close")[1] == {}                                                       # two views left: no value (the scorer would drop the item)


# ------------------------------------------------------------------------------------------------------------------------------ rows built by the rows module from hand cells
CATS = list(RO.INFLATING) + ["apple", "kiwi", "lemon", "lime", "onion", "peach", "carrot"]                              # 5 + 7 categories


def make_world(tmp_path: Path, per_cat: int = 2):
    """A small world: item rows (GT and chain masks, rung B, both sensors, 12 categories x 2 scenes) with the baselines of the test kit, and for every cell a hand-made cell file of six views that the rows module's own
    `build_rows` turns into the arms E0i / R7 / R8 x compositions x aggregates; the views of R7 and R8 inflate (a placed solid of 4 times E0's) where (scene + view) % 4 == 0."""
    s3e = pd.concat([TK.make_rows(n_cat=len(CATS), per_cat=per_cat, arms={"S_ext": lambda t, i, s: t * 1.1, "f": lambda t, i, s: t * 1.05}, masks=m) for m in ("gt", "sam")], ignore_index=True)
    s3e["category"] = s3e["category"].map({f"cat{i}": c for i, c in enumerate(CATS)})
    out = tmp_path / "fits"
    cells = []
    factor = {"V_close": 0.95, "V_tight": 0.9, "V_mesh": 1.1, "V_sil": 1.0, "V_close_unclipped": 0.96}
    for (celltag, scene), g in s3e[s3e["arm"] == "stock|stock"].groupby(["celltag", "scene"]):
        r = g.iloc[0]
        i = int(scene[3:])
        views = []
        for j in range(6):
            infl = (i + j) % 4 == 0
            k = 1.0 + 0.03 * ((j % 3) - 1) + 0.01 * (i % 5)
            r7 = fit(det=4.0 if infl else 1.0, comps={c: float(r["true_vol_ml"]) * (8.0 if infl else k) * factor[c] for c in RW.COMPS}, s_sil=0.95 - 0.01 * j - (0.2 if infl else 0.0), res=1.0 + 0.1 * j, dnh=bool(infl or j == 5))
            r8 = fit(det=4.0 if (i + j) % 6 == 0 else 1.0, comps={c: float(r["true_vol_ml"]) * (6.0 if (i + j) % 6 == 0 else k * 1.02) * factor[c] for c in RW.COMPS}, s_sil=0.9 - 0.01 * j, res=0.8 + 0.1 * j)
            e0i = fit(comps={c: float(r["true_vol_ml"]) * (0.97 + 0.01 * (j % 2)) * factor[c] for c in RW.COMPS}, s_sil=0.8 - 0.01 * j, res=float("nan"))
            views.append(view(r7=r7, r8=r8, e0i=e0i))
        rec = cell(views, celltag=celltag, scene=scene, sensor=r["sensor"], rung=r["rung"], masks=r["masks"])
        p = out / "cells" / celltag / f"{scene}.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(rec))
        cells.append({"celltag": celltag, "scene": scene, "sensor": r["sensor"], "rung": r["rung"], "masks": r["masks"]})
    rows, _, _ = RW.build_rows(out, s3e, cells, None, "none")
    return {"rows": rows, "out": out, "cells": cells, "s3e": s3e}


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    return make_world(tmp_path_factory.mktemp("world"))


def test_the_reconstruction_from_the_cell_files_reproduces_the_rows_of_the_rows_module(world):
    recs = RO.load_cells(world["out"])
    chk = RO.reconstruction_check(world["rows"], recs)
    assert chk["ok"] and chk["arms_compared"] == len(recs) * 60 and chk["mismatches"] == 0 and chk["largest_relative_difference"] < 1e-12
    bad = world["rows"].copy()
    i = bad.index[bad["arm"] == "R7|V_mesh|SIL"][3]
    bad.loc[i, "volume_ml"] *= 1.0000001                                                                              # a committed row that differs by 1e-7
    chk = RO.reconstruction_check(bad, recs)
    assert not chk["ok"] and chk["mismatches"] == 1 and chk["examples"][0]["arm"] == "R7|V_mesh|SIL"
    gone = world["rows"][~((world["rows"]["arm"] == "R8|V_close|MED") & (world["rows"]["scene"] == "s990004"))]       # a cell file whose row is missing
    assert not RO.reconstruction_check(gone, recs)["ok"]
    only = {k: v for k, v in recs.items() if k[1] != "s990003"}                                                       # a row without its cell file
    assert not RO.reconstruction_check(world["rows"], only)["ok"]


def test_the_guarded_rows_are_copies_of_the_plain_rows_with_the_guarded_value(world):
    recs = RO.load_cells(world["out"])
    g, missing, dropped = RO.guarded_rows(world["rows"], recs)
    assert not missing and not dropped and len(g) == len(recs) * 2 * len(RW.COMPS) * len(RW.AGGS)                      # R7 and R8: 5 compositions x 4 aggregates per cell
    assert set(g["arm"]) == set(RO.all_guard_arms()) and (g["note"] == RO.GUARD_LABEL).all()
    k = ("EASY_T0_ip_B_gt_stock", "s990003")                                                                          # scene 3: R7 inflates where (3 + j) % 4 == 0, i.e. view 1 and view 5
    rec = recs[k]
    r = g[(g["celltag"] == k[0]) & (g["scene"] == k[1]) & (g["arm"] == "R7|V_close|MED|guarded")].iloc[0]
    plain = world["rows"][(world["rows"]["celltag"] == k[0]) & (world["rows"]["scene"] == k[1]) & (world["rows"]["arm"] == "R7|V_close|MED")].iloc[0]
    want = np.median([rec["views"][f]["E0i" if (i == 1 or i == 5) else "R7"]["comps"]["V_close"] for i, f in enumerate(sorted(rec["views"]))])
    assert r["volume_ml"] == pytest.approx(want, rel=1e-12) and r["n_guarded"] == 2 and r["n_meshes"] == 6 and r["true_vol_ml"] == plain["true_vol_ml"] and r["category"] == plain["category"] and r["scene"] == plain["scene"]
    assert abs(r["volume_ml"] - plain["volume_ml"]) > 1.0                                                                # the guard moved the value (two inflated views of six: the median moves by about 3 mL)
    quiet = g[(g["scene"] == "s990001") & (g["arm"] == "R8|V_mesh|MED|guarded") & (g["celltag"] == k[0])].iloc[0]
    assert quiet["n_guarded"] == 1                                                                                      # scene 1: R8 inflates where (1 + j) % 6 == 0, view 5 only


def test_a_guarded_arm_that_cannot_be_formed_is_reported_not_filled_in(world):
    k = ("EASY_T0_ip_B_gt_stock", "s990003")
    recs = {k2: json.loads(json.dumps(v)) for k2, v in RO.load_cells(world["out"]).items()}
    fids = sorted(recs[k]["views"])
    recs[k]["views"][fids[1]].pop("E0i")                                                                               # R7 inflates on views 1 and 5 of this cell: view 1 loses its E0i, view 5 keeps it
    g, missing, dropped = RO.guarded_rows(world["rows"], recs)
    assert missing == [] and {(d["fit"], d["comp"]) for d in dropped} == {("R7", c) for c in RW.COMPS} and all(d["usable"] == 6 and d["left"] == 5 and d["cell"] == "/".join(k) for d in dropped)
    r = g[(g["celltag"] == k[0]) & (g["scene"] == k[1]) & (g["arm"] == "R7|V_close|MED|guarded")].iloc[0]
    assert r["n_meshes"] == 5 and r["n_guarded"] == 2                                                                  # five views left, two of them were guarded (one dropped for lack of E0i)
    recs2 = {k2: json.loads(json.dumps(v)) for k2, v in recs.items()}
    for j in range(4):                                                                                                 # four views inflate and have no E0i: two views are left
        recs2[k]["views"][fids[j]]["R7"]["A"] = diag(4.0)
        recs2[k]["views"][fids[j]].pop("E0i", None)
    g2, missing2, _ = RO.guarded_rows(world["rows"], recs2)
    mine = [m for m in missing2 if m.startswith("/".join(k) + "/R7|")]
    assert len(mine) == len(RW.COMPS) * len(RW.AGGS) and not [m for m in missing2 if "/R8|" in m]
    assert not ((g2["celltag"] == k[0]) & (g2["scene"] == k[1]) & (g2["arm"].str.startswith("R7|"))).any() and ((g2["celltag"] == k[0]) & (g2["scene"] == k[1]) & (g2["arm"].str.startswith("R8|"))).sum() == 20       # nothing is made up for the arms that cannot be formed


def test_precheck_on_the_world_and_its_refusals(world, tmp_path):
    recs = RO.load_cells(world["out"])
    pre = RO.precheck(world["rows"], recs)
    assert pre["ok"] and pre["guard_counts"]["R7"]["views_replaced"] > 0 and pre["guard_counts"]["R7"]["replaced_without_e0i"] == 0 and pre["groups"]["inflating5"]["scenes"] == 10
    ro = tmp_path / "ro.json"
    n7, n8 = pre["guard_counts"]["R7"]["views_replaced"], pre["guard_counts"]["R8"]["views_replaced"]
    ro.write_text(json.dumps({"inflation": {"R7": {"inflating_above_3": {"all_views_run2": n7}}, "R8": {"inflating_above_3": {"all_views_run2": n8}}}}))
    assert RO.precheck(world["rows"], recs, ro)["ok"]
    ro.write_text(json.dumps({"inflation": {"R7": {"inflating_above_3": {"all_views_run2": n7 + 1}}, "R8": {"inflating_above_3": {"all_views_run2": n8}}}}))
    bad = RO.precheck(world["rows"], recs, ro)
    assert not bad["ok"] and not bad["stage_2e_counts"]["R7"]["equal"] and bad["stage_2e_counts"]["R8"]["equal"]       # a count that is not the stage-2e count stops the run


def test_the_precheck_command_line_reads_no_true_volume_and_its_exit_code_follows_the_result(world, tmp_path):
    d = stage(tmp_path, world["rows"], "pc_in")
    out = tmp_path / "pre.json"
    assert RO.main(["precheck", "--rows", str(d), "--cells", str(world["out"]), "--out", str(out)]) == 0
    pre = json.loads(out.read_text())
    assert pre["ok"] and pre["reconstruction"]["arms_compared"] == len(RO.load_cells(world["out"])) * 60
    seen = []
    orig = pd.read_csv
    def spy(*a, **kw):
        seen.append(kw.get("usecols"))
        return orig(*a, **kw)
    import unittest.mock as um
    with um.patch.object(pd, "read_csv", spy):
        rows = RO.load_rows(d, truth=False)
    assert "true_vol_ml" not in rows.columns and "volume_ml" in rows.columns and seen and callable(seen[0])               # the precheck leaves the true-volume column unread
    assert "true_vol_ml" in RO.load_rows(d).columns
    bad = world["rows"].copy()
    bad.loc[bad.index[bad["arm"] == "R8|V_mesh|SIL"][0], "volume_ml"] *= 1.5
    d2 = stage(tmp_path, bad, "pc_bad")
    assert RO.main(["precheck", "--rows", str(d2), "--cells", str(world["out"])]) == 1


# ------------------------------------------------------------------------------------------------------------------------------ 2a: the groups
def test_the_group_split_is_by_the_exact_category_names_and_is_a_partition(world):
    rows = world["rows"]
    a, b = RO.split_rows(rows, "inflating5"), RO.split_rows(rows, "others")
    assert set(a["category"]) == set(RO.INFLATING) and set(b["category"]) == set(CATS) - set(RO.INFLATING)
    assert len(a) + len(b) == len(rows) and not (set(a.index) & set(b.index)) and a["scene"].nunique() == 10 and b["scene"].nunique() == 14
    assert RO.group_of("green bean") == "inflating5" and RO.group_of("Green bean") == "others" and RO.group_of("green beans") == "others" and RO.group_of("melon") == "others"
    assert RO.INFLATING == ("green bean", "yeast bread", "asparagus", "melons", "edamame")
    chk = RO.check_groups(rows)
    assert chk["inflating5"]["scenes"] == 10 and chk["others"]["scenes"] == 14 and len(chk["others"]["categories"]) == 7
    with pytest.raises(ValueError, match="not in the rows"):
        RO.check_groups(rows[rows["category"] != "edamame"])
    with pytest.raises(ValueError):
        RO.split_rows(rows, "all")


def test_the_group_tables_are_the_scorers_tables_on_the_rows_of_the_group(world):
    rows = world["rows"]
    for group in ("inflating5", "others"):
        sub = RO.split_rows(rows, group)
        res = S.analyse(sub, True, B=100, tables=True)
        out = RO.run_group((rows, group, True, 100))
        assert out["n_scenes"] == sub["scene"].nunique() and (out["plain"]["group"] == group).all() and (out["calibrated"]["group"] == group).all() and (out["procedures"]["group"] == group).all()
        assert set(out["plain"]["set"]) == {"all_in_group", "without6_in_group"} and "all46" not in set(out["plain"]["set"]) and set(out["procedures"]["set"]) <= {"all_in_group", "without6_in_group"}
        for key, t in res["tables"].items():
            masks, rung, set_, pop = RO.relabel_key(key)
            mine = out["plain"][(out["plain"]["masks"] == masks) & (out["plain"]["rung"] == rung) & (out["plain"]["set"] == set_) & (out["plain"]["pop"] == pop)]
            pd.testing.assert_frame_equal(mine[list(t.columns)].reset_index(drop=True), t.reset_index(drop=True))
        for key, t in res["tables_calibrated"].items():
            masks, rung, set_, pop = RO.relabel_key(key)
            mine = out["calibrated"][(out["calibrated"]["masks"] == masks) & (out["calibrated"]["rung"] == rung) & (out["calibrated"]["set"] == set_) & (out["calibrated"]["pop"] == pop)]
            pd.testing.assert_frame_equal(mine[list(t.columns)].reset_index(drop=True), t.reset_index(drop=True))
    whole = S.analyse(rows, True, B=100, tables=True)["tables"]["gt/B/all46/all"]
    mine = RO.run_group((rows, "inflating5", True, 100))["plain"]
    mine = mine[(mine["masks"] == "gt") & (mine["rung"] == "B") & (mine["set"] == "all_in_group") & (mine["pop"] == "all")]
    assert whole.set_index("config").loc["R7|V_close|MED", "median_ip"] != mine.set_index("config").loc["R7|V_close|MED", "median_ip"]        # the group is not the whole


# ------------------------------------------------------------------------------------------------------------------------------ 2c: E0i on the two shape inputs
def e0i_rows(err_ip_v3b, masks="gt"):
    arms = {f"E0i|{c}|{a}": (lambda true, i, s, d=err_ip_v3b: true * (1 + d[s])) for c in RW.COMPS for a in RW.AGGS}
    arms.update({n: (lambda true, i, s: true * 1.02) for n in PURE if not n.startswith("E0i")})
    return TK.make_rows(arms=arms, masks=masks)


def test_the_two_e0i_inputs_side_by_side_with_the_paired_difference():
    r2 = pd.concat([e0i_rows({"ip": 0.05, "v3b": 0.06}), e0i_rows({"ip": 0.05, "v3b": 0.06}, "sam")], ignore_index=True)
    r1 = pd.concat([e0i_rows({"ip": 0.10, "v3b": 0.09}), e0i_rows({"ip": 0.10, "v3b": 0.09}, "sam")], ignore_index=True)
    both = RO.e0i_both(r2, r1)
    assert (both["arm"].str.endswith("|run1")).sum() == (r1["arm"].str.startswith("E0i|")).sum() and len(both) == len(r2) + (r1["arm"].str.startswith("E0i|")).sum()
    assert set(both[both["arm"].str.endswith("|run1")]["arm"].str.split("|").str[0]) == {"E0i"}                          # nothing but the E0i arms of run 1 is appended
    out = RO.run_e0i_context((both, ("gt", "B", "all46", "all"), 200))
    assert out["error"] is None and len(out["rows"]) == len(RO.e0i_arms())
    r = next(x for x in out["rows"] if x["arm"] == "E0i|V_close|MED")
    assert r["run2_score"] == pytest.approx(6.0) and r["run1_score"] == pytest.approx(10.0)                              # the worse sensor of each run
    assert r["run2_median_ip"] == pytest.approx(5.0) and r["run1_median_ip"] == pytest.approx(10.0) and r["run2_median_v3b"] == pytest.approx(6.0) and r["run1_median_v3b"] == pytest.approx(9.0)
    assert r["run2_signed_ip"] == pytest.approx(5.0) and r["run1_signed_v3b"] == pytest.approx(9.0)
    assert r["d_run2_minus_run1"] == pytest.approx(-4.0) and r["d_run2_minus_run1_hi"] < 0 and r["d_run2_minus_run1_lo"] <= r["d_run2_minus_run1"] <= r["d_run2_minus_run1_hi"]       # run 2 minus run 1: negative = run 2 better
    assert r["n_rows"] == 40 and out["info"]["items_kept"] == 20
    swapped = RO.run_e0i_context((RO.e0i_both(r1, r2), ("gt", "B", "all46", "all"), 200))
    s = next(x for x in swapped["rows"] if x["arm"] == "E0i|V_close|MED")
    assert s["d_run2_minus_run1"] == pytest.approx(4.0) and s["d_run2_minus_run1_lo"] > 0


def test_the_per_cell_table_puts_the_two_errors_next_to_the_truth_free_ratios(tmp_path):
    r2, r1 = e0i_rows({"ip": 0.05, "v3b": 0.06}), e0i_rows({"ip": 0.10, "v3b": 0.09})
    cells = r2[r2["arm"] == "stock|stock"][["celltag", "scene"]].drop_duplicates().reset_index(drop=True)
    cells["category"] = "x"
    cells["E0i_V_close"] = np.arange(len(cells)) / 100.0 + 1.0
    cells["R7_V_close"] = 0.5
    cells.to_csv(tmp_path / "cells.csv", index=False)
    t = RO.e0i_per_cell(r2, r1, tmp_path / "cells.csv")
    assert len(t) == len(cells) and "R7_V_close" not in t.columns and "E0i_V_close" in t.columns
    ip = t[t["celltag"].str.contains("_ip_")]
    assert np.allclose(ip["ape_run2"], 5.0) and np.allclose(ip["ape_run1"], 10.0) and np.allclose(ip["ape_run2_minus_run1"], -5.0) and np.allclose(ip["signed_run1"], 10.0)
    assert np.allclose(t.sort_values(["celltag", "scene"])["E0i_V_close"].to_numpy()[:1], t["E0i_V_close"].to_numpy()[:1])


# ------------------------------------------------------------------------------------------------------------------------------ the judgement
def table_of(scores: dict) -> pd.DataFrame:
    return pd.DataFrame({"config": list(scores), "score": list(scores.values())})


def base_scores(c1=7.0, c2=7.5, v_mesh=20.0, v_close=7.0, blended=7.5, e0i=7.0):
    s = {S.C1: c1, S.C2: c2}
    for n in PURE:
        f, comp = n.split("|")[0], n.split("|")[1]
        s[n] = v_mesh if comp == "V_mesh" else v_close if comp == "V_close" else 12.0
        s[S.blend_name(n)] = blended
    return s


VERDICT_NULL = {"label": "NULL", "improves": False, "diff": 0.2, "diff_lo": -0.5, "diff_hi": 0.9, "chosen_on_gt": "E0i|V_close|MED", "score": 7.2}


def guard_scores(plain, gain=3.0, close=0.0):
    s = dict(plain)
    for n in PURE:
        if n.split("|")[0] in RO.GUARD_FITS:
            s[f"{n}|guarded"] = plain[n] - (gain if n.split("|")[1] == "V_mesh" else close)
            s[S.blend_name(f"{n}|guarded")] = plain[S.blend_name(n)]
    return s


def test_every_rule_of_the_judgement_at_its_boundary():
    plain = base_scores()
    group = {**base_scores(), S.C2: 6.0}
    for n in PURE:
        group[n] = 6.5
    j = RO.judge(table_of(plain), VERDICT_NULL, table_of(guard_scores(plain)), table_of(group))
    assert [j[k]["verdict"] for k in sorted(k for k in j if k[0] == "E")] == ["HELD"] * 7 and j["E5_guard_improves_v_mesh_by_more_than_2"]["gains"]["R7|V_mesh|MED"] == pytest.approx(3.0)
    v = lambda **kw: RO.judge(table_of(kw.get("plain", plain)), kw.get("verdict", VERDICT_NULL), table_of(kw["guard"]) if "guard" in kw else None, table_of(kw["group"]) if "group" in kw else None)   # noqa: E731
    # E1: the verdict
    assert v(verdict={**VERDICT_NULL, "label": "WORSE"})["E1_verdict_null_or_worse"]["verdict"] == "HELD"
    assert v(verdict={**VERDICT_NULL, "label": "CANDIDATE", "improves": True})["E1_verdict_null_or_worse"]["verdict"] == "FAILED"
    assert v(verdict={**VERDICT_NULL, "label": "NULL", "improves": True})["E1_verdict_null_or_worse"]["verdict"] == "FAILED"          # improves but a side condition failed: the expectation (no interval that excludes 0) failed
    # E2: above 15, strict, each of the four
    for name in ("R7|V_mesh|MED", "R7|V_mesh|SIL", "R8|V_mesh|MED", "R8|V_mesh|SIL"):
        assert v(plain={**plain, name: 15.0})["E2_pure_v_mesh_above_15"]["verdict"] == "FAILED" and v(plain={**plain, name: 15.01})["E2_pure_v_mesh_above_15"]["verdict"] == "HELD"
    # E3: within 1.5 of the blend, inclusive, either side, all three
    for name in ("E0i|V_close|MED", "R7|V_close|MED", "R8|V_close|MED"):
        assert v(plain={**plain, name: 8.5})["E3_pure_v_close_within_1_5_of_the_blend"]["verdict"] == "HELD" and v(plain={**plain, name: 5.5})["E3_pure_v_close_within_1_5_of_the_blend"]["verdict"] == "HELD"
        assert v(plain={**plain, name: 8.51})["E3_pure_v_close_within_1_5_of_the_blend"]["verdict"] == "FAILED" and v(plain={**plain, name: 5.49})["E3_pure_v_close_within_1_5_of_the_blend"]["verdict"] == "FAILED"
    assert v(plain={**plain, S.C2: 3.0, S.C1: 7.0})["E3_pure_v_close_within_1_5_of_the_blend"]["verdict"] == "HELD"                  # the reference is the blend C1, not plane closing
    # E4: the nine blended candidates within 1 of plane closing C2 (7.5), inclusive
    for n in PURE:
        b = S.blend_name(n)
        assert v(plain={**plain, b: 8.5})["E4_blended_within_1_of_plane_closing"]["verdict"] == "HELD" and v(plain={**plain, b: 6.5})["E4_blended_within_1_of_plane_closing"]["verdict"] == "HELD"
        assert v(plain={**plain, b: 8.51})["E4_blended_within_1_of_plane_closing"]["verdict"] == "FAILED" and v(plain={**plain, b: 6.49})["E4_blended_within_1_of_plane_closing"]["verdict"] == "FAILED"
    assert sum(1 for n in v()["E4_blended_within_1_of_plane_closing"]["scores"]) == 9 and sum(1 for n in v()["E3_pure_v_close_within_1_5_of_the_blend"]["scores"]) == 3
    # E5: the gain of the guard on the pure V_mesh arms, strictly more than 2 points, each of the four
    for name in ("R7|V_mesh|MED", "R7|V_mesh|SIL", "R8|V_mesh|MED", "R8|V_mesh|SIL"):
        g = guard_scores(plain, gain=3.0)
        g[f"{name}|guarded"] = plain[name] - 2.0
        assert v(guard=g)["E5_guard_improves_v_mesh_by_more_than_2"]["verdict"] == "FAILED"
        g[f"{name}|guarded"] = plain[name] - 2.01
        assert v(guard=g)["E5_guard_improves_v_mesh_by_more_than_2"]["verdict"] == "HELD"
        g[f"{name}|guarded"] = plain[name] + 3.0                                                                              # a guard that makes it worse is not an improvement
        assert v(guard=g)["E5_guard_improves_v_mesh_by_more_than_2"]["verdict"] == "FAILED"
    # E6: the V_close arms within 0.5 of their unguarded score, either side, inclusive
    for name in ("R7|V_close|MED", "R8|V_close|MED"):
        for d, want in ((0.5, "HELD"), (-0.5, "HELD"), (0.51, "FAILED"), (-0.51, "FAILED")):
            g = guard_scores(plain)
            g[f"{name}|guarded"] = plain[name] + d
            assert v(guard=g)["E6_guard_leaves_v_close_within_0_5"]["verdict"] == want
    # E7: every pure candidate strictly worse than plane closing in the group, all nine
    for n in PURE:
        for x, want in ((6.0, "FAILED"), (5.9, "FAILED"), (6.01, "HELD")):
            assert v(group={**group, n: x})["E7_five_categories_every_pure_arm_worse_than_plane_closing"]["verdict"] == want
    e = v(group={**group, "R7|V_mesh|MED": 5.0})["E7_five_categories_every_pure_arm_worse_than_plane_closing"]
    assert e["not_worse"] == ["R7|V_mesh|MED"] and e["r7_r8_only_all_worse"] is False
    e = v(group={**group, "E0i|V_close|MED": 5.0})["E7_five_categories_every_pure_arm_worse_than_plane_closing"]
    assert e["verdict"] == "FAILED" and e["r7_r8_only_all_worse"] is True                                                         # only E0i is not worse: the reading without E0i is shown
    # T1: R1 = R7 with the true shape, below 5 %
    assert "T1_true_x_fit_r7_v_mesh_below_5" not in v()
    assert v(plain={**plain, "TRUEfit-R7|V_mesh": 4.99})["T1_true_x_fit_r7_v_mesh_below_5"]["verdict"] == "HELD"
    assert v(plain={**plain, "TRUEfit-R7|V_mesh": 5.0})["T1_true_x_fit_r7_v_mesh_below_5"]["verdict"] == "FAILED"
    t1 = v(plain={**plain, "TRUEfit-R7|V_mesh": 4.0, "TRUEfit-R8|V_mesh": 9.0})["T1_true_x_fit_r7_v_mesh_below_5"]
    assert t1["verdict"] == "HELD" and t1["all_true_x_fit_scores"] == {"TRUEfit-R7|V_mesh": 4.0, "TRUEfit-R8|V_mesh": 9.0}


def hrow(sensor, fit_, q, med, lo, hi, masks="gt", rung="B"):
    return {"masks": masks, "rung": rung, "sensor": sensor, "fit": fit_, "quantity": q, "n": 46, "median": med, "median_lo": lo, "median_hi": hi, "p10": 0.0, "p90": 0.0}


def height_table(r8_ip=-0.9, r8_v3b=-2.0, r7_ip=-0.2, r7_v3b=-0.6, w=0.5):
    rows = []
    for fit_, vals in (("R8", {"ip": r8_ip, "v3b": r8_v3b}), ("R7", {"ip": r7_ip, "v3b": r7_v3b})):
        for s, mm in vals.items():
            rows.append(hrow(s, fit_, "diff_mm", mm, mm - w, mm + w))
            rows.append(hrow(s, fit_, "diff_pct", mm * 2.5, mm * 2.5 - 1.0, mm * 2.5 + 1.0))
    return pd.DataFrame(rows)


def test_the_height_judgement_direction_order_and_size():
    j = RO.judge_height(height_table())                                                                               # R8: -0.9 mm / -2.25 % (ip), -2.0 mm / -5.0 % (v3b); R7: -0.2 and -0.6 mm
    assert j["direction_and_order"] == "HELD" and j["size_verdict"] == "HELD" and j["verdict"] == "HELD"
    assert all(v["inside_mm"] and v["inside_pct"] for v in j["size"].values()) and j["size"]["R8_ip"]["predicted_mm"] == -0.8 and j["size"]["R8_v3b"]["predicted_pct"] == -6.0       # -6.0 is the end of [-6.0, -4.0]: inclusive
    assert RO.judge_height(height_table(r8_v3b=-2.4))["size_verdict"] == "HELD"
    assert RO.judge_height(height_table(r8_v3b=-3.5))["size"]["R8_v3b"]["inside_mm"] is False                           # [-4.0, -3.0] does not contain -2.4
    assert RO.judge_height(height_table(r8_ip=0.3))["direction_and_order"] == "FAILED"                                  # the 8-parameter fit does not lose height under iphone_v2
    assert RO.judge_height(height_table(r8_ip=-2.5, r8_v3b=-2.0))["direction_and_order"] == "FAILED"                    # lidar_v3b loses less than iphone_v2
    assert RO.judge_height(height_table(r7_ip=-1.5))["direction_and_order"] == "FAILED"                                 # the 7-parameter fit loses more than the 8-parameter fit under iphone_v2
    assert RO.judge_height(height_table(r7_v3b=-3.0))["direction_and_order"] == "FAILED"                                # and under lidar_v3b
    far = RO.judge_height(height_table(r8_ip=-0.1, r7_ip=0.0))
    assert far["direction_and_order"] == "HELD" and far["size_verdict"] == "FAILED" and far["verdict"] == "FAILED"       # the prediction -0.8 mm is outside [-0.6, 0.4]
    other = height_table()
    other["rung"] = "NP"
    assert RO.judge_height(other)["verdict"] == "NOT COMPUTABLE"                                                        # only GT masks, rung B are judged


# ------------------------------------------------------------------------------------------------------------------------------ the scorer's own main with its serialisation fixed
def test_drop_frames_removes_only_the_dicts_of_data_frames():
    d = {"a": 1, "tables_calibrated": {"k": pd.DataFrame({"x": [1]})}, "verdict": {"label": "NULL", "nested": {"t": {"k": pd.DataFrame()}}}, "empty": {}, "mixed": {"k": 1, "t": pd.DataFrame()}}
    out = RO.drop_frames(d)
    assert set(out) == {"a", "verdict", "empty", "mixed"} and out["verdict"] == {"label": "NULL", "nested": {}} and out["empty"] == {} and set(out["mixed"]) == {"k", "t"}
    assert json.dumps(RO.drop_frames({"x": {"y": pd.DataFrame()}, "z": 1.5})) == '{"z": 1.5}'


# ------------------------------------------------------------------------------------------------------------------------------ the whole run on the small world
def stage(tmp_path, rows, name, truefit=None):
    d = tmp_path / name
    d.mkdir()
    rows.to_csv(d / "fit_rows.csv", index=False)
    (d / "candidates.json").write_text(json.dumps(S.candidate_list(True)))
    if truefit is not None:
        truefit.to_csv(d / "truefit_rows.csv", index=False)
    return d


def truefit_rows_of(rows):
    """Hand-made TRUE x FIT rows (the format of truefit_rows_run1.csv, the columns the height read-out reads): the 8-parameter fit loses 3 % of a 40 mm height under iphone_v2 and 6 % under lidar_v3b, the 7-parameter fit 1 and 2 % (in the median over the scenes)."""
    out = []
    for (celltag, scene), g in rows[rows["arm"] == "stock|stock"].groupby(["celltag", "scene"]):
        r = g.iloc[0]
        for fit_, ratio in (("R8", {"ip": 0.97, "v3b": 0.94}), ("R7", {"ip": 0.99, "v3b": 0.98})):
            for seed, dr in ((0, -0.002), (1, 0.0), (2, 0.002)):
                out.append({"masks": r["masks"], "rung": r["rung"], "sensor": r["sensor"], "scene": scene, "fit": fit_, "seed": seed, "h_ratio": ratio[r["sensor"]] + 0.004 * ((int(scene[3:]) % 5) - 2) + dr, "h_true_mm": 40.0})       # a spread over the scenes with the median at the ratio: the intervals have a width
    return pd.DataFrame(out)


def test_a_whole_run_on_the_small_world_reproduces_the_scorers_tables_and_writes_every_file(world, tmp_path):
    rows = world["rows"]
    r2 = stage(tmp_path, rows, "in2", truefit=truefit_rows_of(rows))
    r1rows = rows.copy()
    m = r1rows["arm"].str.startswith("E0i|")
    r1rows.loc[m, "volume_ml"] = r1rows.loc[m, "volume_ml"] * 1.04
    r1 = stage(tmp_path, r1rows, "in1")
    scored = tmp_path / "scored"
    assert RO.main(["score", "--rows", str(r2), "--out", str(scored), "--B", "100"]) == 0
    assert (scored / "fit_verdict.json").exists() and (scored / "fit_table_gt_B_all46_all.csv").exists() and (scored / "fit_height_readout.csv").exists()
    out = tmp_path / "ro"
    a = argparse.Namespace(rows=r2, scored=scored, run1_rows=r1, cells=world["out"], out=out, B=100, workers=1, run2_readouts=None, cells_csv=None)
    assert RO.run(a) == 0
    names = {p.name for p in out.iterdir()}
    assert {"readouts_a42.json", "guarded_rows.csv", "guard_tables.csv", "guard_counts_by_category.csv", "group_tables_plain.csv", "group_tables_calibrated.csv", "group_procedures.csv", "e0i_two_inputs.csv"} <= names
    res = json.loads((out / "readouts_a42.json").read_text())
    assert res["precheck"]["ok"] and res["guard"]["reproduces_the_scorers_tables"]["ok"] and res["guard"]["reproduces_the_scorers_tables"]["rows_compared"] > 100 and res["guard"]["views_dropped_for_lack_of_e0i"] == []
    assert res["inputs"]["rows_sha256"] == RO.sha256_of(r2 / "fit_rows.csv") and res["inputs"]["guard_label"] == RO.GUARD_LABEL and res["inputs"]["module_sha256"] == RO.sha256_of(RO.__file__)
    gt = pd.read_csv(out / "guard_tables.csv")
    g = gt[gt["config"].str.contains("guarded")]
    assert (g["label"] == RO.GUARD_LABEL).all() and (gt[~gt["config"].str.contains("guarded")]["label"].fillna("") == "").all() and (g["kind"] == "readout").all()
    assert {"R7|V_mesh|MED|guarded", "R8|V_close|MED|guarded|w0.75", "R7|V_sil|MED|guarded"} <= set(g["config"])
    ref = pd.read_csv(scored / "fit_table_gt_B_all46_all.csv").set_index("config")                                         # the candidates' rows of the guard run are the scorer's rows
    mine = gt[(gt["masks"] == "gt") & (gt["rung"] == "B") & (gt["set"] == "all46") & (gt["pop"] == "all")].set_index("config")
    for cfg in PURE:
        assert mine.loc[cfg, "score"] == pytest.approx(ref.loc[cfg, "score"], abs=1e-12) and mine.loc[cfg, "d_c1"] == pytest.approx(ref.loc[cfg, "d_c1"], abs=1e-12)
    assert mine.loc["R7|V_mesh|MED|guarded", "score"] != mine.loc["R7|V_mesh|MED", "score"]
    e = pd.read_csv(out / "e0i_two_inputs.csv")
    row = e[(e["masks"] == "gt") & (e["rung"] == "B") & (e["set"] == "all46") & (e["pop"] == "all") & (e["arm"] == "E0i|V_close|MED")].iloc[0]
    assert row["run1_score"] < row["run2_score"] and row["d_run2_minus_run1"] > 0                                         # run 1's E0i was multiplied by 1.04 and so lands nearer the truth in this world
    ex = res["expectations"]
    hr = ex["height_readout"]                                                                                           # the read-out of the TRUE x FIT rows is judged from the scorer's own file
    assert hr["verdict"] in ("HELD", "FAILED") and hr["R8_ip_diff_pct"]["median"] == pytest.approx(-3.0, abs=1e-9) and hr["R8_v3b_diff_mm"]["median"] == pytest.approx(-2.4, abs=1e-9) and hr["direction_and_order"] == "HELD"
    assert hr["size"]["R8_v3b"]["inside_mm"] is True and hr["size"]["R8_v3b"]["inside_pct"] is True and hr["size"]["R8_ip"]["inside_mm"] is False                     # 6 % of 40 mm = 2.4 mm as predicted; 3 % = 1.2 mm against the predicted 0.8 mm: outside its interval
    assert hr["size_verdict"] == "FAILED" and hr["verdict"] == "FAILED"                                                 # direction and order hold, one size does not: the judgement as a whole fails
    assert {"E1_verdict_null_or_worse", "E2_pure_v_mesh_above_15", "E3_pure_v_close_within_1_5_of_the_blend", "E4_blended_within_1_of_plane_closing", "E5_guard_improves_v_mesh_by_more_than_2", "E6_guard_leaves_v_close_within_0_5",
            "E7_five_categories_every_pure_arm_worse_than_plane_closing"} <= set(ex) and all(ex[k]["verdict"] in ("HELD", "FAILED") for k in ex if k[0] == "E")
    gtab = pd.read_csv(out / "group_tables_plain.csv")
    assert set(gtab["group"]) == {"inflating5", "others"} and set(gtab["set"]) == {"all_in_group", "without6_in_group"}
    gc = pd.read_csv(out / "guard_counts_by_category.csv")
    assert set(gc["category"]) <= set(CATS) and gc["views_replaced"].sum() == sum(d["views_replaced"] for d in res["precheck"]["guard_counts"].values())


def test_the_guard_run_must_reproduce_the_scorers_own_tables(world, tmp_path):
    import shutil
    d = stage(tmp_path, world["rows"], "cmp_in")
    scored = tmp_path / "cmp_scored"
    assert RO.main(["score", "--rows", str(d), "--out", str(scored), "--B", "100"]) == 0
    only = tmp_path / "cmp_only"                                                                                       # one context's file: the comparison looks at the contexts whose file exists
    only.mkdir()
    shutil.copy(scored / "fit_table_gt_B_all46_all.csv", only)
    t = pd.read_csv(only / "fit_table_gt_B_all46_all.csv").assign(masks="gt", rung="B", set="all46", pop="all")
    ok = RO.compare_with_scored(t, only)
    assert ok["ok"] and ok["rows_compared"] == len(t) and ok["largest_absolute_difference"] == 0.0 and ok["missing_rows"] == 0
    off = t.copy()
    off.loc[off["config"] == "R7|V_mesh|MED", "score"] += 1e-4                                                        # one number that differs by 1e-4
    bad = RO.compare_with_scored(off, only)
    assert not bad["ok"] and bad["largest_absolute_difference"] == pytest.approx(1e-4, rel=1e-3) and "R7|V_mesh|MED" in bad["mismatches"][0]
    gone = RO.compare_with_scored(t[t["config"] != "plane|stock"], only)
    assert not gone["ok"] and gone["missing_rows"] == 1
    nothing = RO.compare_with_scored(t, tmp_path / "no_such_folder")
    assert nothing["rows_compared"] == 0 and not nothing["ok"]                                                          # nothing compared is not a pass
    wrong_ctx = RO.compare_with_scored(t.assign(pop="ge20"), only)
    assert not wrong_ctx["ok"]                                                                                          # rows of another context do not stand in for the context's own


def test_a_failed_precheck_computes_nothing(world, tmp_path):
    rows = world["rows"].copy()
    i = rows.index[rows["arm"] == "R7|V_close|MED"][0]
    rows.loc[i, "volume_ml"] *= 1.01                                                                                    # a row that the cell files do not reproduce
    r2 = stage(tmp_path, rows, "bad2")
    r1 = stage(tmp_path, world["rows"], "bad1")
    out = tmp_path / "ro_bad"
    a = argparse.Namespace(rows=r2, scored=tmp_path / "none", run1_rows=r1, cells=world["out"], out=out, B=100, workers=1, run2_readouts=None, cells_csv=None)
    assert RO.run(a) == 3
    assert {p.name for p in out.iterdir()} == {"readouts_a42_precheck_FAILED.json"}


def test_sealed_material_is_refused_by_path_and_by_scene(world, tmp_path):
    for bad in ("results/voldial/test_x/fit_rows.csv", "/x/results/s3deasy/test_score", "/data/mirror_test_sealed/a", "/data/seal2/rows", "results/confirm2cap/x"):
        with pytest.raises(PermissionError):
            RO.refuse_sealed(bad)
    RO.refuse_sealed("results/s3dfit/stage2/fit_rows_run2.csv", "/home/nate/data/foodseg_main/s3dfit/stage2/fits_run2")
    rows = world["rows"].copy()
    rows.loc[rows.index[0], "scene"] = "s996500"
    with pytest.raises(PermissionError, match="sealed"):
        RO.check_scenes(rows)
    d = stage(tmp_path, rows, "sealed")
    with pytest.raises(PermissionError):
        RO.load_rows(d)
    RO.check_scenes(world["rows"])
    (tmp_path / "mirror_test_sealed").mkdir()
    with pytest.raises(PermissionError):
        RO.load_rows(tmp_path / "mirror_test_sealed")
    rec = json.loads(next(Path(world["out"], "cells").glob("*/*.json")).read_text())
    rec["scene"] = "s997000"
    p = tmp_path / "cellsealed" / "cells" / rec["celltag"] / "s997000.json"
    p.parent.mkdir(parents=True)
    p.write_text(json.dumps(rec))
    with pytest.raises(PermissionError):
        RO.load_cells(tmp_path / "cellsealed")
