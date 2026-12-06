"""Tests of eval.s3dfit_ceil_place (docs/S3D_FIT.md 0.12.1): the decomposition of the difference between two placements into scale ratio, tilt, yaw and shifts on analytic cases, and the rows and summary on the
alignment JSONs of the synthetic scene."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from scipy.spatial.transform import Rotation

pytest.importorskip("trimesh")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import s3deasy_synth as SY  # noqa: E402
from test_s3dfit_ceil_run import TAGS, cells_file  # noqa: E402

from eval import s3dfit_ceil_place as PL  # noqa: E402
from eval import s3dfit_ceil_run as R  # noqa: E402


def rot(axis, deg):
    axis = np.asarray(axis, float)
    return Rotation.from_rotvec(axis / np.linalg.norm(axis) * np.radians(deg)).as_matrix()


N = np.array([0.0, 1.0, 0.0])
C = np.array([0.01, 0.02, -0.01])


def pair(tilt, yaw, ratio=1.2, d=(0.002, 0.003, 0.004), tilt_axis=(1, 0, 0), Rm=None):
    Rm = Rotation.random(random_state=1).as_matrix() if Rm is None else Rm
    Ro = rot(tilt_axis, tilt) @ rot(N, yaw) @ Rm
    A_m, A_o = 0.05 * Rm, 0.05 * ratio * Ro
    b_m = np.array([0.1, 0.0, 0.2])
    b_o = (A_m @ C + b_m + np.asarray(d)) - A_o @ C
    return A_m, b_m, A_o, b_o


def test_decompose_recovers_scale_tilt_yaw_and_both_shifts():
    q = PL.decompose(*pair(12.0, 35.0), N, C)
    assert q["scale_ratio"] == pytest.approx(1.2) and q["tilt_deg"] == pytest.approx(12.0, abs=1e-9) and q["yaw_deg"] == pytest.approx(35.0, abs=1e-9) and q["yaw_signed_deg"] == pytest.approx(35.0, abs=1e-9)
    assert q["shift_vertical_mm"] == pytest.approx(3.0, abs=1e-9) and q["shift_inplane_mm"] == pytest.approx(np.hypot(2.0, 4.0), abs=1e-9)
    q = PL.decompose(*pair(0.0, -20.0, ratio=0.9, d=(0.0, -0.005, 0.0)), N, C)
    assert q["tilt_deg"] == pytest.approx(0.0, abs=1e-6) and q["yaw_signed_deg"] == pytest.approx(-20.0, abs=1e-6) and q["yaw_deg"] == pytest.approx(20.0, abs=1e-6)
    assert q["scale_ratio"] == pytest.approx(0.9) and q["shift_vertical_mm"] == pytest.approx(-5.0, abs=1e-9) and q["shift_inplane_mm"] == pytest.approx(0.0, abs=1e-9)
    q = PL.decompose(*pair(30.0, 170.0, tilt_axis=(0.3, 0.0, 1.0)), N, C)                  # another tilt axis, a large yaw
    assert q["tilt_deg"] == pytest.approx(30.0, abs=1e-8) and q["yaw_deg"] == pytest.approx(170.0, abs=1e-6)
    q = PL.decompose(*pair(0.0, 0.0, ratio=1.0, d=(0.0, 0.0, 0.0)), N, C)                  # identical placements
    assert q["scale_ratio"] == pytest.approx(1.0) and q["tilt_deg"] == pytest.approx(0.0, abs=1e-6) and q["yaw_deg"] == pytest.approx(0.0, abs=1e-6) and q["shift_inplane_mm"] == pytest.approx(0.0, abs=1e-9)


def test_the_up_axis_is_the_planes_normal_not_the_frames():
    n_tilted = rot([1, 0, 0], 5.0) @ N                                                     # a plane normal tilted 5 degrees from +y
    A_m, b_m, A_o, b_o = pair(0.0, 0.0)
    A_o = 0.05 * rot(n_tilted, 25.0) @ (A_m / 0.05)                                        # the oracle is the midterm placement turned 25 degrees about the TILTED normal
    q = PL.decompose(A_m, b_m, A_o, b_m, n_tilted, C)
    assert q["tilt_deg"] == pytest.approx(0.0, abs=1e-6) and q["yaw_deg"] == pytest.approx(25.0, abs=1e-6)
    q2 = PL.decompose(A_m, b_m, A_o, b_m, N, C)                                            # the same two placements seen against +y: a tilt appears
    assert q2["tilt_deg"] > 1.0


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    root = tmp_path_factory.mktemp("place")
    sc = SY.make_scene(root, picks=range(0, 24, 4))
    for tag in TAGS:
        if tag != sc["celltag"]:
            shutil.copytree(sc["stock"] / "captures" / sc["celltag"], sc["stock"] / "captures" / tag)
    cells = cells_file(root / "cells.tsv", sc["scan"])
    out = root / "out"
    assert R.main(["ceil", "--cells", str(cells), "--stock", str(sc["stock"]), "--views", str(sc["views"]), "--sam3d", str(sc["sam"]), "--out", str(out), "--cache", str(root / "sc"), "--fast"]) == 0
    return out


def test_rows_and_summary_on_the_synthetic_alignments(run, tmp_path):
    meta = pd.DataFrame({"scene": ["sTEST1"], "category": ["fruit"]})
    rows = PL.placement_rows(run, meta)
    assert len(rows) == 6 * 1 * 2 + 6 * 2 * 2 and set(rows["sensor"]) == {"ip", "v3b"} and set(rows["placement"]) == {"e0", "e0i"} and set(rows["masks"]) == {"gt", "sam"}
    assert np.isfinite(rows[["scale_ratio", "tilt_deg", "yaw_deg", "shift_inplane_mm", "shift_vertical_mm"]].to_numpy()).all()
    assert rows[rows["placement"] == "e0"]["scale_ratio_pose"].notna().all() and rows[rows["placement"] == "e0i"]["scale_ratio_pose"].isna().all()
    e0 = rows[rows["placement"] == "e0"]
    assert (e0["scale_ratio"] > 0.5).all() and (e0["scale_ratio"] < 2.0).all() and (e0["tilt_deg"].between(0, 180)).all() and (e0["yaw_deg"].between(0, 180)).all()      # (a sphere's tilt and yaw are arbitrary: only the ranges are tested)
    sm = PL.summary(rows, B=200)
    assert {"mesh", "item", "category"} <= set(sm["level"]) and set(sm["quantity"]) >= {"scale_ratio", "tilt_deg", "yaw_deg", "shift_inplane_mm", "shift_vertical_mm"}
    g = sm[(sm["level"] == "mesh") & (sm["placement"] == "e0") & (sm["masks"] == "sam") & (sm["sensor"] == "ip") & (sm["quantity"] == "tilt_deg")].iloc[0]
    sub = rows[(rows["placement"] == "e0") & (rows["masks"] == "sam") & (rows["sensor"] == "ip")]["tilt_deg"]
    assert g["n"] == 6 and g["median"] == pytest.approx(sub.median()) and g["p90"] == pytest.approx(np.percentile(sub, 90))
    it = sm[(sm["level"] == "item") & (sm["placement"] == "e0") & (sm["masks"] == "sam") & (sm["sensor"] == "ip") & (sm["quantity"] == "tilt_deg")].iloc[0]
    assert it["n"] == 1 and it["median"] == pytest.approx(sub.median()) and it["median_lo"] <= it["median"] <= it["median_hi"]
    meta.to_csv(tmp_path / "m.csv", index=False)
    assert PL.main(["--ceil", str(run), "--s3deasy-rows", str(tmp_path / "m.csv"), "--out", str(tmp_path / "o"), "--B", "100"]) == 0
    assert {p.name for p in (tmp_path / "o").iterdir()} == {"placement_rows.csv", "placement_summary.csv"}


def test_rows_skip_a_failed_sensor_and_a_failed_icp(run, tmp_path):
    import json
    cp = tmp_path / "c"
    shutil.copytree(run, cp)
    p = cp / "align" / "sam" / "sTEST1.json"
    al = json.loads(p.read_text())
    fids = sorted(al["views"])
    al["views"][fids[0]]["placements"]["v3b"] = {"error": "IndexError"}                        # v3b failed on the first view
    al["views"][fids[1]]["placements"]["ip"]["icp_ok"] = False                                 # the ICP onto P failed on the second view (ip)
    p.write_text(json.dumps(al))
    rows = PL.placement_rows(cp)
    sam = rows[rows["masks"] == "sam"]
    assert len(sam[(sam["frame"] == fids[0]) & (sam["sensor"] == "v3b")]) == 0 and len(sam[(sam["frame"] == fids[0]) & (sam["sensor"] == "ip")]) == 2
    assert set(sam[(sam["frame"] == fids[1]) & (sam["sensor"] == "ip")]["placement"]) == {"e0"}
