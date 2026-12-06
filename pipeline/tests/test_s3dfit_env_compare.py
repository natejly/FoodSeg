"""Tests of tools.s3dfit_env_compare (track MAIN/s3dfit, stage 1e): per column the largest absolute and relative difference and the share of differing cells between the two parts of one scene, the wall-clock columns
ignored, and NO value of a part in what is printed or written.  Synthetic part files only."""
from __future__ import annotations

import csv
import json
from pathlib import Path

from tools import s3dfit_env_compare as EC

HEAD = ["family", "seed", "fit", "v_mesh_ml", "v_close_ml", "failed", "err", "time_s", "task_s"]


def write(path: Path, rows: list[list], head=HEAD) -> Path:
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(head)
        w.writerows(rows)
    return path


def base_rows():
    return [["sphere", 3, "R1", 100.0, 11.0, 0, "", 1.5, 90.0],
            ["sphere", 3, "R2", 200.0, 22.0, 0, "", 2.5, 90.0],
            ["sphere", 3, "R3f", 300.0, 33.0, 0, "", 3.5, 90.0],
            ["sphere", 3, "R2s", 400.0, 44.0, 1, "", 4.5, 90.0]]


def test_identical_apart_from_the_wall_clock_columns(tmp_path):
    a = write(tmp_path / "a.csv", base_rows())
    rows = base_rows()
    for r in rows:
        r[7], r[8] = r[7] + 7.0, 123.0
    b = write(tmp_path / "b.csv", rows)
    rep = EC.compare_parts(a, b)
    assert rep["n_cells_differ"] == 0 and rep["identical_apart_from_time_columns"]
    assert rep["columns_compared"] == len(HEAD) - 2 and "time_s" not in rep["columns"] and "task_s" not in rep["columns"]
    assert rep["time_columns_ignored"] == ["time_s", "task_s"]


def test_numeric_differences_abs_rel_and_share(tmp_path):
    a = write(tmp_path / "a.csv", base_rows())
    rows = base_rows()
    rows[1][3] = 200.5          # abs 0.5, rel 0.5 / 200.5
    rows[3][3] = 399.0          # abs 1.0, rel 1 / 400
    b = write(tmp_path / "b.csv", rows)
    c = EC.compare_parts(a, b)["columns"]["v_mesh_ml"]
    assert c["kind"] == "numeric" and c["n_cells"] == 4 and c["n_differ"] == 2 and c["share_differ"] == 0.5
    assert abs(c["max_abs"] - 1.0) < 1e-12
    assert abs(c["max_rel"] - max(0.5 / 200.5, 1.0 / 400.0)) < 1e-12
    assert EC.compare_parts(a, b)["columns"]["v_close_ml"]["n_differ"] == 0
    assert EC.compare_parts(a, b)["n_cells_differ"] == 2


def test_text_columns_nan_empty_and_the_way_a_number_is_written(tmp_path):
    a = write(tmp_path / "a.csv", base_rows())
    rows = base_rows()
    rows[0][2] = "R1x"                 # text differs
    rows[1][4] = ""                    # empty against a number: a difference of its own
    rows[2][4] = "33.0000"             # same number, other text: no difference, counted as text-only
    rows[3][3] = "nan"                 # nan against a number
    b = write(tmp_path / "b.csv", rows)
    rep = EC.compare_parts(a, b)
    assert rep["columns"]["fit"]["kind"] == "text" and rep["columns"]["fit"]["n_differ"] == 1 and "max_abs" not in rep["columns"]["fit"]
    v = rep["columns"]["v_close_ml"]
    assert v["n_differ"] == 1 and v["n_nan_mismatch"] == 1 and v["n_text_only"] == 1 and v["max_abs"] == 0.0
    assert rep["columns"]["v_mesh_ml"]["n_nan_mismatch"] == 1 and rep["columns"]["v_mesh_ml"]["n_differ"] == 1


def test_a_different_number_of_rows_is_reported(tmp_path):
    a = write(tmp_path / "a.csv", base_rows())
    b = write(tmp_path / "b.csv", base_rows()[:3])
    rep = EC.compare_parts(a, b)
    assert rep["rows_a"] == 4 and rep["rows_b"] == 3 and rep["rows_compared"] == 3 and not rep["identical_apart_from_time_columns"]


def test_no_value_of_a_part_is_printed_or_written(tmp_path, capsys):
    secret_rows = [["sphere", 3, "SECRETFIT", 987654.321, 123456.789, 0, "SECRETERR", 1.0, 2.0],
                   ["sphere", 3, "R2", 555444.333, 222111.999, 0, "", 1.0, 2.0]]
    other = [["sphere", 3, "SECRETFIT", 987654.821, 123456.789, 0, "SECRETERR", 9.0, 8.0],
             ["sphere", 3, "R2other", 555444.333, 222111.999, 0, "", 1.0, 2.0]]
    a, b = write(tmp_path / "a.csv", secret_rows), write(tmp_path / "b.csv", other)
    out = tmp_path / "out.json"
    assert EC.main([str(a), str(b), "--json", str(out)]) == 0
    printed = capsys.readouterr().out
    written = out.read_text()
    for forbidden in ("987654", "123456", "555444", "222111", "SECRETFIT", "SECRETERR", "R2other"):
        assert forbidden not in printed and forbidden not in written, forbidden
    rep = json.loads(written)
    assert abs(rep["columns"]["v_mesh_ml"]["max_abs"] - 0.5) < 1e-9
    # the directory mode
    (tmp_path / "loc").mkdir()
    (tmp_path / "cl").mkdir()
    write(tmp_path / "loc" / "sphere_3.csv", secret_rows)
    write(tmp_path / "cl" / "sphere_3.csv", other)
    (tmp_path / "tasks.tsv").write_text("sphere\t3\n")
    out2 = tmp_path / "det" / "env.json"
    assert EC.main(["--local-dir", str(tmp_path / "loc"), "--cluster-dir", str(tmp_path / "cl"), "--tasks", str(tmp_path / "tasks.tsv"), "--json", str(out2)]) == 0
    text = capsys.readouterr().out + out2.read_text()
    for forbidden in ("987654", "123456", "555444", "222111", "SECRETFIT", "SECRETERR", "R2other"):
        assert forbidden not in text, forbidden


def test_directory_mode_skips_the_cluster_s_own_copies(tmp_path):
    loc, cl = tmp_path / "loc", tmp_path / "cl"
    loc.mkdir()
    cl.mkdir()
    rows2 = base_rows()
    rows2[0][3] = 100.25
    write(loc / "sphere_1.csv", base_rows()), write(cl / "sphere_1.csv", rows2)                    # compared
    write(loc / "sphere_2.csv", base_rows()), write(cl / "sphere_2.csv", base_rows())              # byte-identical: the cluster's own copy
    write(loc / "sphere_3.csv", base_rows()), write(cl / "sphere_3.csv", rows2)                    # the provenance says cluster
    write(cl / "sphere_4.csv", base_rows())                                                         # no local part
    write(loc / "sphere_5.csv", base_rows())                                                        # no cluster part
    (tmp_path / "tasks.tsv").write_text("".join(f"sphere\t{i}\n" for i in range(1, 6)))
    (tmp_path / "prov.tsv").write_text("scene\tblock\tsource\ttime_cst\tcluster_task_end\tnote\nsphere_3\tA\tcluster\tt\t\t\nsphere_1\tA\tlocal\tt\t\t\n")
    res = EC.compare_dirs(loc, cl, tmp_path / "tasks.tsv", tmp_path / "prov.tsv")
    assert res["scenes_compared"] == ["sphere_1"] and res["n_scenes_compared"] == 1
    assert set(res["skipped"]) == {"sphere_2", "sphere_3", "sphere_4", "sphere_5"}
    p = res["pooled"]
    assert p["n_scenes"] == 1 and p["columns"]["v_mesh_ml"]["n_scenes_differ"] == 1 and abs(p["columns"]["v_mesh_ml"]["max_abs"] - 0.25) < 1e-12
