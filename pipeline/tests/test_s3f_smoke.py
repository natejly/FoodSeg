"""Test of tools.s3f_smoke (the input loading of the DEV fits without any fit, and the environment gate of amendment A3 item 7) on the synthetic mirror of tests/s3f_testkit.py."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import s3f_testkit as TK  # noqa: E402

from eval import s3dfit_ceil_run as RUN  # noqa: E402
from eval import s3f_core as K  # noqa: E402
from tools import s3f_smoke as SM  # noqa: E402


@pytest.fixture(scope="module")
def ran(tmp_path_factory):
    root = tmp_path_factory.mktemp("smoke")
    mk = TK.make_mirror(root)
    TK.make_align(mk)                                              # also fills the mirror's solid cache with the synthetic mesh
    out = root / "out"
    rc = SM.main(["--cells", str(mk["cells"]), "--root", str(mk["mirror"]), "--out", str(out), "--workers", "1", "--committed", str(root / "none.csv"), "--extent-rows", str(root / "none2.csv"), "--align", str(root / "none3")])
    cells = sorted(RUN.t0_cells(K.read_cells(mk["cells"], mk["mirror"])), key=lambda c: (c["celltag"], c["scene"]))
    return {"mk": mk, "out": out, "rc": rc, "root": root, "cells": cells}


def jl(ran, c):
    return json.loads((ran["out"] / "smoke" / c["celltag"] / f"{TK.SCENE}.json").read_text())


def test_every_cell_loads_without_a_fit_and_without_truth(ran):
    s = json.loads((ran["out"] / "smoke_summary.json").read_text())
    assert ran["rc"] == 0 and s["ok"] and s["loads_ok"] and s["expected"] == 6 and not s["missing"] and not s["errors"] and not s["same_frame_failures"] and not s["grid_failures"] and not s["dirty_receipts"] and s["no_sigma"] == 6
    rec = jl(ran, [c for c in ran["cells"] if c["celltag"] == "EASY_T0_ip_B_gt_stock"][0])
    assert rec["grid"]["ok"] and rec["f"]["f_ml"] > 0 and rec["views"] == {"n_view_files": 3, "n_mesh_files": 3, "n_checked": 3, "n_usable_of_checked": 3} and rec["leak"]["violations"] == 0
    assert not [f for f in rec["leak"]["files_read"] if f.endswith("gt/points.npz") or f.endswith("gt.json")]                       # no truth file


def test_the_environment_gate_records_the_versions_e0_for_every_cell_and_e0i_for_every_eighth(ran):
    import numpy
    import scipy
    import trimesh
    s = json.loads((ran["out"] / "smoke_summary.json").read_text())
    g = s["env_gate"]
    assert g["versions"]["numpy"] == numpy.__version__ and g["versions"]["scipy"] == scipy.__version__ and g["versions"]["trimesh"] == trimesh.__version__ and g["versions"]["python"].count(".") == 2
    assert g["n_cells_e0"] == 6 and g["n_cells_e0i"] == 1 and g["ok"] and g["volume_rel_limit"] == 0.005                           # six cells: index 0 of the sorted list only (0, 8, 16, ... of 276 on DEV)
    first, other = ran["cells"][0], ran["cells"][1]
    r0, r1 = jl(ran, first), jl(ran, other)
    assert r0["e0"]["S_ext_ml"] > 0 and len(r0["e0"]["views"]) == 3 and r0["e0i"] and all(v["icp_ok"] and np.isfinite(v["resid_mm"]) for v in r0["e0i"].values()) and not r1["e0i"] and r1["e0"]["S_ext_ml"] > 0
    assert r0["fill"]["fresh"] == pytest.approx(r0["fill"]["cached"], rel=1e-9) and "fill" in jl(ran, [c for c in ran["cells"] if c["masks"] == "sam"][0])       # the voxel fill recomputed without the cache: the same volume in the same environment


def committed(ran, factor=1.0):
    rows, ext, al = [], [], {}
    for c in ran["cells"]:
        r = jl(ran, c)
        for arm, key in (("S_ext", "S_ext_ml"), ("S_raw", "S_raw_ml")):
            rows.append({"celltag": c["celltag"], "scene": TK.SCENE, "arm": arm, "volume_ml": r["e0"][key] * (factor if (arm == "S_ext" and c["celltag"] == "EASY_T0_ip_B_gt_stock") else 1.0)})
        rows.append({"celltag": c["celltag"], "scene": TK.SCENE, "arm": "f", "volume_ml": r["f"]["f_ml"]})
        rows.append({"celltag": c["celltag"], "scene": TK.SCENE, "arm": "stock|stock", "volume_ml": 250.0, "v_carve": r["carve"]["v_carve"], "hidden_ml": r["carve"]["hidden_ml"]})
        ext.append({"celltag": c["celltag"], "scene": TK.SCENE, "hP": r["e0"]["hP_m"], "LP": r["e0"]["LP_m"]})
        a = al.setdefault((c["masks"], TK.SCENE), {"scene": TK.SCENE, "masks": c["masks"], "views": {}})
        for fid, v in r["e0"]["views"].items():
            pl = a["views"].setdefault(fid, {"placements": {}})["placements"].setdefault(c["sensor"], {})
            pl["ext_scale_rel"] = v["ext_scale_rel"]
            if r["e0i"] and fid in r["e0i"]:
                pl["e0i_resid_mm"], pl["icp_ok"] = r["e0i"][fid]["resid_mm"], r["e0i"][fid]["icp_ok"]
    d = ran["root"] / f"committed_{factor}"
    d.mkdir(exist_ok=True)
    pd.DataFrame(rows).to_csv(d / "rows.csv", index=False)
    pd.DataFrame(ext).to_csv(d / "extent.csv", index=False)
    for (masks, scene), a in al.items():
        K.write_json(d / "align" / masks / f"{scene}.json", a)
    return d / "rows.csv", d / "extent.csv", d / "align"


def test_the_gate_compares_with_the_committed_values_and_closes_beyond_half_a_percent(ran):
    rows, ext, al = committed(ran)
    s = SM.summarise(ran["out"], ran["cells"], rows, ext, al)
    q = s["env_gate"]["quantities"]
    assert s["ok"] and s["f_diff_max"] == 0.0 and s["carve_diff_max"] <= 1e-9
    for name in ("S_ext_ml", "S_raw_ml", "hP_m", "LP_m", "ext_scale_rel", "e0i_resid_mm", "local_volume_m3_fresh_fill"):
        assert name in q and q[name]["n"] > 0 and q[name]["max_rel"] < 1e-9, name                                    # identical inputs: the largest absolute and relative differences are 0 per quantity
    assert q["S_ext_ml"]["n"] == 6 and q["ext_scale_rel"]["n"] == 18 and q["e0i_resid_mm"]["n"] == 3 and q["e0i_icp_ok_mismatches"]["max_abs"] == 0.0
    rows4, ext4, al4 = committed(ran, factor=1.004)                                                                  # 0.4 % on one cell: inside the limit
    g4 = SM.summarise(ran["out"], ran["cells"], rows4, ext4, al4)["env_gate"]
    assert g4["ok"] and g4["quantities"]["S_ext_ml"]["max_rel"] == pytest.approx(0.004 / 1.004, rel=1e-6) and g4["quantities"]["S_ext_ml"]["worst_rel"].startswith("EASY_T0_ip_B_gt_stock")
    rows1, ext1, al1 = committed(ran, factor=1.01)                                                                   # 1 % on one cell: the gate closes and the command says STOP (exit 3)
    g1 = SM.summarise(ran["out"], ran["cells"], rows1, ext1, al1)
    assert not g1["env_gate"]["ok"] and not g1["ok"] and g1["loads_ok"] and g1["env_gate"]["quantities"]["S_ext_ml"]["max_rel"] == pytest.approx(0.01 / 1.01, rel=1e-6)
    argv = ["--cells", str(ran["mk"]["cells"]), "--root", str(ran["mk"]["mirror"]), "--out", str(ran["out"]), "--summary-only", "--extent-rows", str(ext1), "--align", str(al1)]
    assert SM.main(argv + ["--committed", str(rows1)]) == 3 and SM.main(argv + ["--committed", str(rows)]) == 0


def test_the_comparison_of_f_with_the_committed_rows(ran):
    rows, ext, al = committed(ran)
    df = pd.read_csv(rows)
    df.loc[df["arm"] == "f", "volume_ml"] += 0.01
    bad = ran["root"] / "bad_rows.csv"
    df.to_csv(bad, index=False)
    s = SM.summarise(ran["out"], ran["cells"], bad, ext, al)
    assert not s["ok"] and not s["loads_ok"] and s["f_diff_max"] == pytest.approx(0.01, rel=1e-3) and s["env_gate"]["ok"]


def test_the_fresh_fill_is_part_of_the_volume_gate(ran, tmp_path):
    import shutil
    shutil.copytree(ran["out"] / "smoke", tmp_path / "smoke")
    p = tmp_path / "smoke" / ran["cells"][0]["celltag"] / f"{TK.SCENE}.json"
    j = json.loads(p.read_text())
    j["fill"]["cached"] *= 1.02                                                                                       # the cached solid is 2 % off the fill recomputed here
    p.write_text(json.dumps(j))
    s = SM.summarise(tmp_path, ran["cells"], None)
    assert not s["env_gate"]["ok"] and s["env_gate"]["quantities"]["local_volume_m3_fresh_fill"]["max_rel"] > 0.005 and s["loads_ok"]
