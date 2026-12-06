"""tools.realsession_a11_versions: the table of the library versions of the cluster chain and of the local run, on SYNTHETIC environment records."""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import realsession_a11_versions as V  # noqa: E402

CLUSTER = {"python": "3.12.14", "numpy": {"version": "2.5.3", "file": "/x"}, "scipy": {"version": "1.18.1"}, "trimesh": {"version": "5.1.1"}, "open3d": {"version": "0.19.0"}}
VENV = {"python": "3.10.12", "numpy": "1.26.4", "scipy": "1.14.1", "trimesh": None, "open3d": "0.20.0"}
VENV_F7 = {**VENV, "trimesh": "None"}
SYSTEM = {"python": "3.10.12", "numpy": "2.2.6", "scipy": "1.15.3", "trimesh": "5.2.2", "open3d": None}


def test_the_rows_hold_the_three_environments_and_the_shim_resolves_the_trimesh_version():
    rows = {r["package"]: r for r in V.build(CLUSTER, VENV, VENV_F7, SYSTEM, "trimesh-5.2.2.dist-info")}
    assert rows["python"]["cluster"] == "3.12.14" and rows["python"]["local_venv"] == "3.10.12" and rows["python"]["cluster_mm"] == "3.12" and rows["python"]["system_mm"] == "3.10"
    assert rows["numpy"]["cluster"] == "2.5.3" and rows["numpy"]["venv_mm"] == "1.26" and rows["numpy"]["system_mm"] == "2.2"
    assert rows["trimesh"]["local_venv"] == "5.2.2" and "shim" in rows["trimesh"]["note"] and rows["trimesh"]["cluster"] == "5.1.1"
    assert rows["open3d"]["local_system"] == "" and rows["open3d"]["system_mm"] == "" and "no open3d" in rows["open3d"]["note"] and rows["open3d"]["venv_mm"] == "0.20"


def test_the_command_writes_the_csv(tmp_path):
    (tmp_path / "c.json").write_text(json.dumps(CLUSTER))
    for n, d in (("venv_cell", VENV), ("venv_f7_with_system_trimesh", VENV_F7), ("system_fits", SYSTEM)):
        (tmp_path / f"environment_{n}.json").write_text(json.dumps(d))
    assert V.main(["--cluster", str(tmp_path / "c.json"), "--local-env", str(tmp_path), "--shim-dist-info", "trimesh-5.2.2.dist-info", "--out", str(tmp_path / "v.csv")]) == 0
    r = list(csv.DictReader(open(tmp_path / "v.csv")))
    assert [x["package"] for x in r] == list(V.PACKAGES) and r[3]["local_venv"] == "5.2.2"
