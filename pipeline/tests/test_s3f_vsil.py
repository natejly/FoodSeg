"""End-to-end test of eval.s3f_vsil (docs/S3D_FIT.md 0.13 (c), (d)) on the synthetic mirror of tests/s3f_testkit.py (a sphere of known size, a toy carve capture, fake oracle alignments that place the SAM meshes exactly on the
true sphere): the oracle cells of V_sil, the rows and the identity of the recomputed F with the earlier track's `f` row, the receipts, the pruning rule (hand-computed, strict inequality) and the decision files."""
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

from eval import s3deasy_leak as GL  # noqa: E402
from eval import s3dfit_ceil_run as RUN  # noqa: E402
from eval import s3dfit_leak as OL  # noqa: E402
from eval import s3f_core as K  # noqa: E402
from eval import s3f_vsil as V  # noqa: E402

V_TRUE = SY.V_SPHERE(SY.R_TRUE)


@pytest.fixture(scope="module")
def ran(tmp_path_factory):
    root = tmp_path_factory.mktemp("vsil")
    mk = TK.make_mirror(root)
    align = TK.make_align(mk)
    out = root / "out"
    cells = RUN.t0_cells(K.read_cells(mk["cells"], mk["mirror"]))
    msgs = [V.work_group({"scene": g[0]["scene"], "masks": g[0]["masks"], "cells": g, "root": str(mk["mirror"]), "out": str(out), "align_dir": str(align)}) for g in RUN.groups_of(cells)]
    return {"mk": mk, "out": out, "cells": cells, "msgs": msgs, "align": align}


def jl(ran, tag):
    return json.loads((ran["out"] / "vsil" / tag / f"{TK.SCENE}.json").read_text())


def test_every_cell_has_its_oracle_vsil(ran):
    assert len(ran["cells"]) == 6 and not any("skipped" in m for m in ran["msgs"])
    for c in ran["cells"]:
        rec = jl(ran, c["celltag"])
        assert rec["same_frame"]["same"] and rec["f"]["f_ml"] > 0.9 * V_TRUE
        t = rec["vsil"]["TRUE"]
        assert 0.8 * V_TRUE < t["V_sil"] < 1.05 * V_TRUE and 0.97 < t["grid_share"] < 1.03                          # F is the hull x height map of 3000 sparse points: the height map under-reads the steep rim of the sphere (a loss of about 10 %); the sphere lies inside the grid
        assert len(rec["vsil"]["views"]) == 3
        for fid, v in rec["vsil"]["views"].items():
            assert v["7"]["V_sil"] == pytest.approx(t["V_sil"], rel=0.06) and v["8"]["V_sil"] == pytest.approx(v["7"]["V_sil"], rel=1e-9)     # the mesh sits on the sphere (an exact oracle placement)
        assert rec["leak_inputs"]["masks"] == c["masks"] and rec["leak_inputs"]["violations"] == 0 and GL.audit_receipt(rec["leak_inputs"], c["masks"])["ok"]
        assert rec["leak_oracle"]["masks"] == "oracle" and OL.audit_receipt(rec["leak_oracle"])["ok"]
        gt_in_inputs = [f for f in rec["leak_inputs"]["files_read"] if f.endswith("gt/points.npz") or f.endswith("gt.json")]
        assert not gt_in_inputs                                                                                      # no truth file on the input path
        gt_oracle = [f for f in rec["leak_oracle"]["files_read"] if "/gt/" in f or f.endswith("gt.json")]
        assert all(f.endswith("gt/points.npz") or f.endswith("gt.json") for f in gt_oracle)


def test_true_vsil_equals_an_independent_recomputation_at_rung_np(ran):
    """At rung NP the registration is the identity: V_sil of the true solid = (voxel volume) x the sum of the true occupancy over the voxel centres of F, with F rebuilt here from `eval.s3deasy_fusion` directly."""
    from eval import s3deasy_fusion as FU
    from eval import s3dfit_data as D
    c = [c for c in ran["cells"] if c["celltag"] == "EASY_T0_ip_NP_gt_stock"][0]
    rec = jl(ran, c["celltag"])
    cell = D.load_cell(ran["mk"]["mirror"] / "s3deasy" / "stock", c["celltag"], TK.SCENE, 1)
    views, _ = K.cell_views(cell.run1, "gt", c["scan_dir"], 1)
    grid = FU.Grid(cell.item)
    viol, seen = FU.carve_counts(grid, views)
    F_ = FU.largest_cc(FU.hull_occ(grid, viol, seen)) & FU.extrude_occ(grid, cell.item)
    true = D.true_shape(ran["mk"]["sc"]["scan"])
    expect = float(true.solid().occ(grid.world[F_.reshape(-1)]).sum()) * grid.p ** 3 * 1e6
    assert rec["vsil"]["TRUE"]["V_sil"] == pytest.approx(expect, rel=1e-9) and rec["f"]["f_ml"] == pytest.approx(grid.vol_ml(F_), abs=1e-9)
    assert rec["registration"]["frame"].startswith("ground-truth")


def test_a_second_run_skips_and_a_non_dev_cell_stops(ran):
    g = RUN.groups_of(ran["cells"])[0]
    msg = V.work_group({"scene": g[0]["scene"], "masks": g[0]["masks"], "cells": g, "root": str(ran["mk"]["mirror"]), "out": str(ran["out"]), "align_dir": str(ran["align"])})
    assert "skipped" in msg
    bad = [dict(c, split="TEST") for c in g]
    with pytest.raises(PermissionError):
        V.work_group({"scene": g[0]["scene"], "masks": g[0]["masks"], "cells": bad, "root": str(ran["mk"]["mirror"]), "out": str(ran["out"]), "align_dir": str(ran["align"])})


def synthetic_s3e(ran, f_shift=0.0) -> pd.DataFrame:
    rows = []
    for c in ran["cells"]:
        rec = jl(ran, c["celltag"])
        f = rec["f"]["f_ml"]
        for arm, v in (("stock|stock", 250.0), ("plane|stock", 240.0), ("f", f + f_shift)):
            rows.append({"scene": TK.SCENE, "gt_id": 1, "item_id": 1, "category": "apple", "object": "o", "sensor": c["sensor"], "masks": c["masks"], "rung": c["rung"], "arm": arm, "kind": "S", "volume_ml": v, "true_vol_ml": V_TRUE,
                         "n_meshes": np.nan, "n_views": np.nan, "frames_used": np.nan, "fallback": np.nan, "note": "", "flagged": False, "gt_convexity": 0.9, "v_stock": 250.0, "v_carve": 250.0, "v_plane": 240.0, "v_env": 300.0,
                         "hidden_ml": 6.0, "celltag": c["celltag"]})
    return pd.DataFrame(rows)


def test_the_rows_the_arms_and_the_identity_with_the_committed_f(ran):
    rows, chk = V.build_rows(ran["out"], synthetic_s3e(ran), ran["cells"])
    assert chk["ok"] and chk["n_cells"] == 6 and chk["n_with_f"] == 6 and chk["max_abs_f_diff_ml"] == 0.0 and not chk["dirty_receipts"] and not chk["same_frame_failures"]
    sam = rows[(rows["masks"] == "sam") & (rows["sensor"] == "ip")]
    arms = set(sam["arm"])
    assert {"TRUE|V_sil", "SAM|V_sil", "SAMbest|V_sil", "SAM8|V_sil", "plane|stock", "f"} <= arms and (sam["arm"] == "TRUE|V_sil").sum() == 1
    best = sam[sam["arm"] == "SAMbest|V_sil"].iloc[0]
    assert best["best_frame"] == "000016" and (rows[rows["arm"].isin(V.VSIL_ARMS)]["kind"] == "oracle").all()       # the view with the highest IoU (0.9 + 0.001 k), labelled oracle
    rec = jl(ran, "EASY_T0_ip_B_sam_stock")
    assert float(sam[sam["arm"] == "SAM|V_sil"].iloc[0]["volume_ml"]) == pytest.approx(float(np.median([v["7"]["V_sil"] for v in rec["vsil"]["views"].values()])))
    rows2, chk2 = V.build_rows(ran["out"], synthetic_s3e(ran, f_shift=1e-3), ran["cells"])                               # a recomputed F that differs from the committed row by 1e-3 mL fails the identity
    assert not chk2["ok"] and chk2["max_abs_f_diff_ml"] == pytest.approx(1e-3, rel=1e-3) and chk2["worst_f_cell"]


def test_the_pruning_rule_is_strict_and_hand_computed(tmp_path):
    plane = lambda true, i, s: true * (1 + 0.08 * (-1) ** i)                          # noqa: E731  (the same expression as make_rows: an exact tie)
    arms = {"TRUE|V_close": lambda true, i, s: true * 1.05, "TRUE|V_tight": lambda true, i, s: true * 0.84, "TRUE|V_mesh": lambda true, i, s: true * 1.001, "TRUE|V_sil": plane}
    rows = TK.make_rows(arms=arms)
    pr = V.pruning_rule(rows)
    assert pr["V_close"]["true_oracle_score"] == pytest.approx(5.0) and pr["V_close"]["plane_score"] == pytest.approx(8.0) and pr["V_close"]["pruned"] is False
    assert pr["V_tight"]["true_oracle_score"] == pytest.approx(16.0) and pr["V_tight"]["pruned"] is True
    assert pr["V_mesh"]["true_oracle_score"] == pytest.approx(0.1) and pr["V_mesh"]["pruned"] is False
    assert pr["V_sil"]["true_oracle_score"] == pr["V_sil"]["plane_score"] and pr["V_sil"]["pruned"] is False             # equal is not above: it stays
    assert pr["V_close"]["n_items"] == 20
    arms["TRUE|V_sil"] = lambda true, i, s: true * (1 + 0.0801 * (-1) ** i)
    assert V.pruning_rule(TK.make_rows(arms=arms))["V_sil"]["pruned"] is True
    assert V.pruning_rule(TK.make_rows(arms={}))["V_sil"]["status"] == "missing"
    # the decision files through the command line
    ceil = tmp_path / "ceil"
    ceil.mkdir()
    gt = TK.make_rows(arms={k: v for k, v in arms.items() if k != "TRUE|V_sil"})
    gt.to_csv(ceil / "item_rows.csv", index=False)
    TK.make_rows(arms={"TRUE|V_sil": arms["TRUE|V_sil"]}).to_csv(tmp_path / "vsil_rows.csv", index=False)
    assert V.main(["prune", "--rows-out", str(tmp_path), "--ceil", str(ceil)]) == 0
    pj, cj = json.loads((tmp_path / "pruning.json").read_text()), json.loads((tmp_path / "candidates.json").read_text())
    assert pj["v_sil_is_candidate"] is False and pj["compositions"]["V_tight"]["pruned"] is True and cj["n_candidates"] == 14 and not any("V_sil" in c["name"] for c in cj["candidates"])
    TK.make_rows(arms={"TRUE|V_sil": lambda true, i, s: true * 1.01}).to_csv(tmp_path / "vsil_rows.csv", index=False)
    assert V.main(["prune", "--rows-out", str(tmp_path), "--ceil", str(ceil)]) == 0
    assert json.loads((tmp_path / "candidates.json").read_text())["n_candidates"] == 18 and json.loads((tmp_path / "pruning.json").read_text())["v_sil_is_candidate"] is True


def test_the_cell_arms_need_three_aligned_views():
    rec = {"vsil": {"TRUE": {"V_sil": 10.0}, "views": {"000001": {"iou": 0.8, "7": {"V_sil": 9.0}, "8": {"V_sil": 9.5}}, "000002": {"iou": 0.8, "7": {"V_sil": 11.0}}}}}
    assert [a["arm"] for a in V.cell_arms(rec)] == ["TRUE|V_sil"]
    rec["vsil"]["views"]["000003"] = {"iou": 0.7, "7": {"V_sil": 13.0}, "8": {"V_sil": 12.0}}
    arms = {a["arm"]: a for a in V.cell_arms(rec)}
    assert arms["SAM|V_sil"]["volume_ml"] == 11.0 and arms["SAMbest|V_sil"]["best_frame"] == "000002" and arms["SAMbest|V_sil"]["volume_ml"] == 11.0 and "SAM8|V_sil" not in arms      # the tie on IoU goes to the higher frame id (as stage 1a)
    assert V.cell_arms({"vsil": {"why": "fewer than 2 valid frames"}}) == []
