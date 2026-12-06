"""Tests of eval.s3dfit_ceil_rows (docs/S3D_FIT.md 0.12 (f)): the gates, the oracle arms of a cell (median over views, best view by IoU, at least 3 views), the rows, the identity checks against the earlier track's
rows, the alignment and extent rows; on the JSONs that eval.s3dfit_ceil_run writes for the synthetic scene."""
from __future__ import annotations

import copy
import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("trimesh")
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import s3deasy_synth as SY  # noqa: E402
from test_s3dfit_ceil_run import TAGS, cells_file  # noqa: E402

from eval import s3dfit_ceil_rows as RW  # noqa: E402
from eval import s3dfit_ceil_run as R  # noqa: E402


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    root = tmp_path_factory.mktemp("rows")
    sc = SY.make_scene(root, picks=range(0, 24, 4))                                           # 6 views
    for tag in TAGS:
        if tag != sc["celltag"]:
            shutil.copytree(sc["stock"] / "captures" / sc["celltag"], sc["stock"] / "captures" / tag)
    cells = cells_file(root / "cells.tsv", sc["scan"])
    out = root / "out"
    assert R.main(["ceil", "--cells", str(cells), "--stock", str(sc["stock"]), "--views", str(sc["views"]), "--sam3d", str(sc["sam"]), "--out", str(out), "--cache", str(root / "sc"), "--fast"]) == 0
    return {"out": out, "cells": cells, "root": root}


def s3e_rows(run, o_ext_factor=1.0):
    """Rows in the format of the earlier track's item_rows.csv for the four cells (the synthetic scene's v_carve = 250, hidden_ml = 6, true volume of the sphere)."""
    rows = []
    for tag, (sensor, rung, masks) in TAGS.items():
        cell = json.loads((run["out"] / "cells" / tag / "sTEST1.json").read_text())
        vt = SY.V_SPHERE(SY.R_TRUE)
        base = dict(scene="sTEST1", gt_id=1, item_id=1, category="fruit", object="apple", sensor=sensor, masks=masks, rung=rung, true_vol_ml=vt, flagged=False, gt_convexity=1.0, v_stock=250.0, v_carve=250.0, v_plane=240.0,
                    v_env=245.0, hidden_ml=6.0, celltag=tag, n_meshes=np.nan, n_views=np.nan, frames_used="", fallback="", note="")
        for arm, kind, v in (("stock|stock", "baseline", 250.0), ("plane|stock", "baseline", 240.0), ("blend|w0.75", "baseline", 243.0), ("carve|stock", "baseline", 250.0), ("S_hid", "S", 260.0), ("S_ext", "S", 270.0),
                             ("O_ext", "oracle", vt * cell["extent"]["s_ext_cubed"] * o_ext_factor), ("O_hid1", "oracle", 265.0), ("O_hid2", "oracle", 267.0), ("f", "ref", 280.0)):
            rows.append({**base, "arm": arm, "kind": kind, "volume_ml": v})
    return pd.DataFrame(rows)


def test_gates_pass_and_detect_a_missing_cell_a_dirty_receipt_an_error_file_and_a_broken_identity(run, tmp_path):
    g = RW.gates(run["out"], run["cells"])
    assert g["ok"] and g["expected_cells"] == 4 and not g["missing_cells"] and not g["missing_groups"] and g["aligned"] == {"gt/sTEST1": [6, 6], "sam/sTEST1": [6, 6]} and not g["few_meshes"]
    cp = tmp_path / "copy"
    shutil.copytree(run["out"], cp)
    (cp / "cells" / "EASY_T0_ip_NP_gt_stock" / "sTEST1.json").unlink()
    g = RW.gates(cp, run["cells"])
    assert not g["ok"] and g["missing_cells"] == ["EASY_T0_ip_NP_gt_stock/sTEST1"]
    shutil.copytree(run["out"], tmp_path / "c2")
    p = tmp_path / "c2" / "cells" / "EASY_T0_ip_B_gt_stock" / "sTEST1.json"
    j = json.loads(p.read_text())
    j["leak"]["files_read"].append("/x/mf3d/gen/scans/s998001/gt/underside.npz")
    p.write_text(json.dumps(j))
    g = RW.gates(tmp_path / "c2", run["cells"])
    assert not g["ok"] and any("listed file is forbidden" in d for d in g["dirty_receipts"])
    shutil.copytree(run["out"], tmp_path / "c3")
    (tmp_path / "c3" / "_errors").mkdir()
    (tmp_path / "c3" / "_errors" / "x__sTEST1.json").write_text("{}")
    assert not RW.gates(tmp_path / "c3", run["cells"])["ok"]
    shutil.copytree(run["out"], tmp_path / "c4")
    p = tmp_path / "c4" / "cells" / "EASY_T0_ip_B_gt_stock" / "sTEST1.json"
    j = json.loads(p.read_text())
    j["comps"]["identities"]["I2_empty_diff"] = 1e-6
    p.write_text(json.dumps(j))
    g = RW.gates(tmp_path / "c4", run["cells"])
    assert not g["ok"] and g["identity_violations"][0]["cell"] == "EASY_T0_ip_B_gt_stock/sTEST1"


def test_the_arms_of_a_cell_are_the_median_over_views_and_the_best_view(run):
    rec = json.loads((run["out"] / "cells" / "EASY_T0_ip_B_gt_stock" / "sTEST1.json").read_text())
    al = json.loads((run["out"] / "align" / "gt" / "sTEST1.json").read_text())
    arms = {a["arm"]: a for a in RW.cell_arms(rec, al)}
    assert {f"TRUE|{q}" for q in RW.COMPS} | {"SAM|aligned", "SAMbest|aligned", "SAM|V_close", "SAMbest|V_tight"} <= set(arms) and not any(k.startswith("SAM8") for k in arms)     # the fast run has no 8-parameter read-out
    for q, key in (("V_close", "V_close"), ("V_tight", "V_tight"), ("aligned", "aligned_ml")):
        vals = [v["7"][key] for v in rec["comps"]["views"].values()]
        assert arms[f"SAM|{q}"]["volume_ml"] == pytest.approx(np.median(vals), rel=1e-12) and arms[f"SAM|{q}"]["n_meshes"] == 6
    ious = {fid: v["iou"] for fid, v in al["views"].items()}
    best = max(ious, key=lambda f: (ious[f], f))
    assert arms["SAMbest|V_close"]["best_frame"] == best and arms["SAMbest|V_close"]["volume_ml"] == rec["comps"]["views"][best]["7"]["V_close"]
    assert arms["SAM|aligned"]["iou"] == pytest.approx(np.median(list(ious.values()))) and arms["SAMbest|aligned"]["iou"] == ious[best]
    vc = [v["7"]["V_close"] for v in rec["comps"]["views"].values()]
    assert arms["SAM|V_close"]["spread_pct"] == pytest.approx(100 * (max(vc) - min(vc)) / np.median(vc)) and arms["SAM|V_close"]["spread_pct"] >= 0.0
    few = copy.deepcopy(al)
    for fid in list(few["views"])[2:]:
        few["views"][fid] = {"error": "x"}
    assert not any(k.startswith("SAM") for k in {a["arm"] for a in RW.cell_arms(rec, few)}) and "TRUE|V_close" in {a["arm"] for a in RW.cell_arms(rec, few)}        # fewer than 3 aligned meshes: no SAM arm
    assert RW.cell_arms({"comps": {"why": "no carve capture of the item"}}, al) == []


def test_rows_checks_and_the_other_tables(run, tmp_path):
    s3e = s3e_rows(run)
    rows, arows, chk = RW.build_rows(run["out"], s3e, run["cells"])
    assert chk["n_cells"] == 4 and chk["max_abs_v_carve_diff"] == 0.0 and chk["max_abs_hidden_diff"] == 0.0 and chk["max_o_ext_rel_diff"] < 1e-12 and not chk["no_reference_row"]
    got = rows[(rows["celltag"] == "EASY_T0_ip_NP_gt_stock")]
    assert {"stock|stock", "plane|stock", "blend|w0.75", "S_hid", "S_ext", "O_ext", "O_hid1", "O_hid2", "TRUE|V_close", "SAM|V_tight"} <= set(got["arm"]) and "f" not in set(got["arm"])
    assert set(got[got["arm"].str.startswith(("TRUE", "SAM"))]["kind"]) == {"oracle"} and (got["category"] == "fruit").all()
    iou_row = got[got["arm"] == "SAM|aligned"].iloc[0]
    assert 0.85 < iou_row["iou"] <= 1.0 and iou_row["chamfer_mm"] < 3.0 and 0.9 < iou_row["vol_ratio"] < 1.1
    assert len(arows) == 12 and set(arows["masks"]) == {"gt", "sam"} and (arows["iou"] > 0.85).all() and {"iou_e0", "iou_e0i", "iou_icp_best", "n_polished"} <= set(arows.columns)
    bad = RW.build_rows(run["out"], s3e_rows(run, o_ext_factor=1.001), run["cells"])[2]
    assert bad["max_o_ext_rel_diff"] == pytest.approx(1e-3, rel=0.01)                          # the O_ext identity is a real comparison
    ext = RW.extent_rows(run["out"], None, s3e, run["cells"])
    assert len(ext) == 4 and set(ext["capture"]) == {"T0"} and {"r_h", "r_L", "r_W", "s_ext_cubed", "cover_2mm", "az_gap_deg", "category"} <= set(ext.columns) and ext["s_ext_cubed"].notna().all()
    s3e.to_csv(tmp_path / "s3e.csv", index=False)
    assert RW.main(["rows", "--ceil", str(run["out"]), "--cells", str(run["cells"]), "--s3deasy-rows", str(tmp_path / "s3e.csv"), "--out", str(tmp_path / "rows")]) == 0
    assert {p.name for p in (tmp_path / "rows").iterdir()} == {"item_rows.csv", "align_rows.csv", "extent_rows.csv", "rows_checks.json"}
    assert RW.main(["gates", "--ceil", str(run["out"]), "--cells", str(run["cells"]), "--out", str(tmp_path / "g.json")]) == 0 and json.loads((tmp_path / "g.json").read_text())["ok"]
