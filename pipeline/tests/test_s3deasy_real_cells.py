"""tools.s3deasy_real_cells: the four real item-scan cells through the arms, on a SYNTHETIC two-item scan in the midterm's data layout (tests/s3deasy_real_synth.py).

* the two-item hull of the port (other item unknown in the carving, `OTHER_TOL`, voxels under its LiDAR top excluded) gives the SAME numbers as the archived midterm code (`git show archive/pre-cleanup-2026-12-01:...fusion.py`);
* the midterm's thresholds (1 mesh for a median, 2 for the fusion), the valid-frame rule with its 1500 px floor, the tracking filter;
* the report's identity check against the midterm's table.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("trimesh")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import s3deasy_real_synth as RS  # noqa: E402
import s3deasy_synth as SY  # noqa: E402
import test_s3deasy_fusion as TF  # noqa: E402

from eval import s3deasy_fusion as FU  # noqa: E402
from eval.splat_c_fit import item_points  # noqa: E402
from eval.splat_s3d.s3d_common import Item  # noqa: E402
from tools import s3deasy_real_cells as RC  # noqa: E402


@pytest.fixture(scope="module")
def real(tmp_path_factory):
    return RS.make_real(tmp_path_factory.mktemp("real"), picks=range(0, 24, 4))


def test_scan_frames_keep_tracked_frames_with_a_mask_and_scale_k_to_960(tmp_path):
    r = RS.make_real(tmp_path, n_frames=6, picks=[0, 2, 4], tracking_limited=(1,))
    fr = RC.scan_frames(r["scan_dir"])
    assert [f[0] for f in fr] == [0, 2, 3, 4, 5]                                                          # frame 1 is not tracking normal
    idx, T, K, lab, D = fr[0]
    assert np.allclose(K, SY.K960) and lab.shape == (720, 960) and set(np.unique(lab)) <= {0, 1, 2} and D.shape == (72, 96) and np.allclose(T, r["T"][0], atol=1e-9)


def test_the_two_item_hull_equals_the_archived_midterm_code_and_the_other_item_rule_matters(real):
    mid = TF.midterm_module()
    if mid is None:
        pytest.skip("tag archive/pre-cleanup-2026-12-01 not available")
    assert mid.OTHER_TOL == FU.OTHER_TOL == 0.01
    scan_dir = real["scan_dir"]
    z = np.load(scan_dir / "lift.npz")
    xyz, lab = z["xyz"].astype(float), z["lift_label"]
    n, d = np.array([0.0, 1.0, 0.0]), 0.0
    item = Item("s", "kiwi", 0.0, None, n, d, item_points(xyz, lab, 1, n, d))
    g1, g2 = FU.Grid(item), mid.Grid(item)
    frames = RC.scan_frames(scan_dir)
    # the archived code, run as it is: frames (index, T, K, label map, depth), valid = every frame, items 1 and 2
    viol, seen = mid.carve_counts(g2, frames, 1, {f[0] for f in frames})
    excl_m = mid.other_items_occ(g2, xyz[(lab > 0) & (lab != 1)])
    hull_m = mid.largest_cc(mid.hull_occ(g2, viol, seen, 2, frac=mid.FRAC) & ~excl_m)
    f_mid = g2.vol_ml(hull_m & mid.extrude_occ(g2, item))
    # the port
    views = [(T, K, lb == 1, np.isin(lb, [2]), D) for _, T, K, lb, D in frames]
    v1, s1 = FU.carve_counts(g1, views, other_tol=FU.OTHER_TOL)
    assert np.array_equal(viol[2], v1) and np.array_equal(seen, s1)
    excl = FU.other_items_occ(g1, xyz[(lab > 0) & (lab != 1)])
    assert np.array_equal(excl, excl_m) and excl.any()
    f_port, _ = FU.hull_x_heightmap(g1, item, views, excl=excl, other_tol=FU.OTHER_TOL)
    assert f_port == f_mid
    # the other item's pixels as plain background would carve the item where the other one hides it: a different (smaller) hull
    f_single, _ = FU.hull_x_heightmap(g1, item, [(T, K, lb == 1) for _, T, K, lb, D in frames])
    assert f_single < f_port


def test_fit_real_cell_arms_follow_the_known_geometry_and_use_the_midterms_thresholds(real):
    r = RC.fit_real_cell(real["scan_dir"], real["views"], real["sam"], "kiwi")
    a = {k: v["volume_ml"] for k, v in r["arms"].items()}
    assert r["item_id"] == 1 and r["n_valid_frames"] == 24 and all(a[k] is not None and np.isfinite(a[k]) for k in ("S_raw", "S_ext", "S_fuse", "f", "S_mid"))
    V = SY.V_SPHERE(0.035)
    assert a["S_ext"] == pytest.approx(V * (1.98 / 2) ** 1.5, rel=0.05)                                    # the LiDAR extent of the visible sphere
    assert a["S_raw"] == pytest.approx(SY.V_SPHERE(0.85 * 0.035), rel=0.05)                                # the mesh at SAM 3D's own scale
    assert a["S_mid"] == pytest.approx((a["S_fuse"] + a["f"]) / 2.0, rel=1e-12) and 0.9 <= a["f"] / V <= 1.25
    # the midterm takes a median of any number of meshes and fuses two or more: one view gives S_ext but no S_fuse
    one = RC.fit_real_cell(real["scan_dir"], _only(real, [0]), real["sam"], "kiwi")
    assert one["arms"]["S_ext"]["volume_ml"] is not None and one["arms"]["S_fuse"]["volume_ml"] is None and one["arms"]["S_mid"]["volume_ml"] is None and one["arms"]["f"]["volume_ml"] == a["f"]
    two = RC.fit_real_cell(real["scan_dir"], _only(real, [0, 8]), real["sam"], "kiwi")
    assert two["arms"]["S_fuse"]["volume_ml"] is not None


def _only(real, frames):
    d = real["root"] / ("views_only_" + "_".join(map(str, frames)))
    d.mkdir(exist_ok=True)
    for f in frames:
        for stem in (f"{RS.SCAN}__kiwi__f{f:06d}.npz",):
            (d / stem).write_bytes((real["views"] / stem).read_bytes())
    return d


def test_the_valid_frame_rule_keeps_the_floor_of_1500_px_and_the_relative_part():
    """max(1500 px, 0.2 x the median area): a frame of 1400 px passes the relative part (the median is 3000: 600) but not the floor; a frame of 1600 px passes both; with large items the relative part decides."""
    area = {i: 3000 for i in range(20)} | {20: 1400, 21: 1600, 22: 0}
    assert RC.valid_frame_ids(area) == set(range(20)) | {21}
    big = {i: 20000 for i in range(10)} | {10: 3900, 11: 4100}
    assert RC.valid_frame_ids(big) == set(range(10)) | {11}                                              # 0.2 x 20000 = 4000
    assert RC.valid_frame_ids({}) == set()


def test_the_leak_guard_wraps_the_fit_and_the_report_checks_the_identity_with_the_midterm_table(real, tmp_path):
    out = tmp_path / "cells.json"
    assert RC.main(["fit", "--dataset", "more", "--views", str(real["views"]), "--sam3d", str(real["sam"]), "--scans", str(real["root"] / "scans"), "--scan", RS.SCAN, "--out", str(out)]) == 0
    j = json.loads(out.read_text())
    assert set(j["cells"]) == {f"{RS.SCAN}/kiwi", f"{RS.SCAN}/sweet_potato"} and all(c["leak"]["violations"] == 0 for c in j["cells"].values())
    # report on fabricated cells: signed errors of exactly the midterm's integers must pass, one point off must fail
    import pandas as pd
    truth = tmp_path / "truth.csv"
    rows = [{"scan": s.replace("_scan", ""), "item": i.replace("_", " "), "truth_ml": 100.0} for s, i in RC.ORDER]
    pd.DataFrame(rows).to_csv(truth, index=False)

    def cells(off=0.0):
        c = {}
        for (s, i), k in zip(RC.ORDER, range(4)):
            c[f"{s}/{i}"] = {"arms": {arm: {"volume_ml": 100.0 + RC.MIDTERM["more"][arm][k] + off} for arm in RC.MIDTERM["more"]}}
        return {"cells": c}
    (tmp_path / "more.json").write_text(json.dumps(cells()))
    assert RC.main(["report", "--more", str(tmp_path / "more.json"), "--truth", str(truth), "--out", str(tmp_path / "rep")]) == 0
    assert json.loads((tmp_path / "rep" / "real_cells.json").read_text())["ok"] is True
    (tmp_path / "more.json").write_text(json.dumps(cells(0.9)))
    RC.main(["report", "--more", str(tmp_path / "more.json"), "--truth", str(truth), "--out", str(tmp_path / "rep2")])
    assert json.loads((tmp_path / "rep2" / "real_cells.json").read_text())["ok"] is False
