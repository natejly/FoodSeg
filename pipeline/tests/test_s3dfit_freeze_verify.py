"""Tests of the freeze checks of stage 1d (docs/S3D_FIT_METHODS.md sections 4 to 7): the committed tables of block A are reproduced from the committed rows by code that shares nothing with the tables module,
the check fails when a table is wrong, and the numbers of sections 4 to 7 are the cells of the files they name."""
from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "pipeline"))

ROWS = ROOT / "results/s3dfit/synth/rows_A.csv.gz"
TABLES = ROOT / "results/s3dfit/synth/tables_A"
PROV = ROOT / "results/s3dfit/synth/parts_provenance.tsv"

pytestmark = pytest.mark.skipif(not (ROWS.exists() and TABLES.exists() and PROV.exists()), reason="the committed rows and tables of block A are not in this tree")


def _run(tables: Path, out: Path) -> int:
    from tools import s3dfit_freeze_verify as V
    return V.main(["--rows", str(ROWS), "--tables", str(tables), "--provenance", str(PROV), "--out", str(out)])


def test_the_committed_tables_are_reproduced_from_the_committed_rows_by_independent_code(tmp_path):
    assert _run(TABLES, tmp_path) == 0
    res = json.loads((tmp_path / "freeze_verify.json").read_text())
    assert res["ok"] and res["n_failed"] == 0 and res["n_checks"] > 200 and res["max_abs_diff"] <= 1e-9
    d = res["decisions"]
    assert (d["max_res_mm"], d["max_out"], d["t_sil"], d["s_sil_enters"]) == (3.0, 0.15, 0.95, True) and d["fallback_e0i_named_for"] == []
    # the derived files that the document quotes are written, and they agree with what the committed ones say
    for name in ("rows_A_counts.csv", "provenance_A_counts.csv", "cost_by_source.csv", "dnh_fallback_final_rule.csv", "b_failure_rates_flat.csv"):
        assert pd.read_csv(tmp_path / name).equals(pd.read_csv(ROOT / "results/s3dfit/checks" / name)), name


def test_the_verification_fails_when_a_table_or_a_decision_is_wrong(tmp_path):
    bad = tmp_path / "tables_bad"
    shutil.copytree(TABLES, bad)
    t = pd.read_csv(bad / "paired_pose_mesh.csv")
    t.loc[(t["pair"] == "R2s - R2") & (t["pose_px"] == 1.0), "median_diff"] = -0.2        # the median that decides R8 at 1 px, flipped from positive to negative
    t.to_csv(bad / "paired_pose_mesh.csv", index=False)
    assert _run(bad, tmp_path / "out_bad") == 1
    res = json.loads((tmp_path / "out_bad" / "freeze_verify.json").read_text())
    assert not res["ok"] and any("paired_pose_mesh[R2s - R2, pose_px=1.0].median_diff" in i["name"] for i in res["checks"] if not i["ok"])
    bad2 = tmp_path / "tables_bad2"
    shutil.copytree(TABLES, bad2)
    b = pd.read_csv(bad2 / "dnh_rule_best.csv")
    b.loc[0, "max_res_mm"] = 4.0                                                           # a different pair than the grid search finds
    b.to_csv(bad2 / "dnh_rule_best.csv", index=False)
    assert _run(bad2, tmp_path / "out_bad2") == 1
    bad3 = tmp_path / "tables_bad3"
    shutil.copytree(TABLES, bad3)
    a = pd.read_csv(bad3 / "b_abs_mesh.csv")
    a.loc[0, "R1"] = a.loc[0, "R1"] + 0.01                                                 # one cell of a table that the document quotes
    a.to_csv(bad3 / "b_abs_mesh.csv", index=False)
    assert _run(bad3, tmp_path / "out_bad3") == 1


def test_the_numbers_of_sections_4_to_7_are_the_cells_of_the_files_they_name(tmp_path):
    from tools import s3dfit_numcheck as N
    rc = N.main(["--doc", str(ROOT / "docs/S3D_FIT_METHODS.md"), "--root", str(ROOT), "--base", str(ROOT / "results/s3dfit"), "--claims", str(ROOT / "results/s3dfit/checks/numcheck_claims.json"),
                 "--out", str(tmp_path / "res.json"), "--allow", "0.05", "1.3"])
    res = json.loads((tmp_path / "res.json").read_text())
    assert rc == 0 and res["ok"] and res["not_found_count"] == 0 and not res["unresolved_files"]
    assert res["integer_claims"]["failed"] == [] and res["integer_claims"]["verified"] == res["integer_claims"]["checked"] >= 30
    assert res["triples"]["found"] == res["triples"]["checked"] > 30 and res["table_rows"]["found_as_one_row"] == res["table_rows"]["checked"] > 70


def test_the_numbers_of_the_document_fail_the_check_when_one_is_changed(tmp_path):
    from tools import s3dfit_numcheck as N
    doc = (ROOT / "docs/S3D_FIT_METHODS.md").read_text()
    assert "+0.746 [0.323, 1.288]" in doc
    bad = tmp_path / "doc_bad.md"
    bad.write_text(doc.replace("+0.746 [0.323, 1.288]", "+0.746 [0.323, 1.388]", 1).replace("| R1 | 3360 | 4.82 |", "| R1 | 3360 | 4.28 |", 1))
    rc = N.main(["--doc", str(bad), "--root", str(ROOT), "--base", str(ROOT / "results/s3dfit"), "--claims", str(ROOT / "results/s3dfit/checks/numcheck_claims.json"), "--out", str(tmp_path / "res.json"), "--allow", "0.05", "1.3"])
    res = json.loads((tmp_path / "res.json").read_text())
    assert rc == 1 and not res["ok"] and res["triples"]["not_found"] and res["table_rows"]["not_found"]
