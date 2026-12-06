"""realsession_a11_versions: check (b) of the planner's note of 2026-12-06 15:03 CST, the versions of python, numpy, scipy, trimesh and open3d as LOADED at run time, for the cluster chain and for the local run (track MAIN/realsession A11).

    PYTHONPATH=pipeline:. python3 -m tools.realsession_a11_versions --cluster versions_cluster.json --local-env DIR --shim-dist-info trimesh-5.2.2.dist-info --out DIR/versions.csv

--cluster: the json written by a probe job that imports the five libraries in the cluster environment of the chain (same wrapper rs_ss_cpu.sbatch, same environment); --local-env: the folder with environment_venv_cell.json,
environment_venv_f7_with_system_trimesh.json and environment_system_fits.json (`tools.realsession_a11_local env`); --shim-dist-info: the dist-info folder name of the trimesh that the PYTHONPATH shim of the local f7 replay points to (that trimesh
reports no version of its own, because its package metadata is not found through the shim: its __version__ is None).  Writes one row per package with the version in each of the three environments and `*_mm` columns with the
major.minor as a number (the form `tools.voldial_r2a_numcheck` can re-read)."""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

PACKAGES = ("python", "numpy", "scipy", "trimesh", "open3d")


def _ver(d: dict, pkg: str):
    v = d.get(pkg)
    if isinstance(v, dict):
        v = v.get("version")
    return None if v in (None, "None", "") else str(v)


def _mm(v) -> str:
    m = re.match(r"(\d+)\.(\d+)", v or "")
    return f"{int(m.group(1))}.{m.group(2)}" if m else ""


def build(cluster: dict, venv: dict, venv_f7: dict, system: dict, shim_dist_info: str) -> list[dict]:
    shim = re.match(r"trimesh-(\d+(?:\.\d+)*)\.dist-info$", shim_dist_info)
    rows = []
    for pkg in PACKAGES:
        c, v, s = _ver(cluster, pkg), _ver(venv, pkg), _ver(system, pkg)
        note = ""
        if pkg == "trimesh":
            f7 = _ver(venv_f7, pkg) or (shim.group(1) if shim else None)
            note = "local venv: the f7 replay loads the system's trimesh through the shim (its own __version__ is None; the version is that of the shim target's dist-info); the cell stage has none"
            v = f7
        if pkg == "open3d" and s is None:
            note = "the system python has no open3d (the stage cell runs in the venv)"
        rows.append({"package": pkg, "cluster": c or "", "local_venv": v or "", "local_system": s or "", "cluster_mm": _mm(c), "venv_mm": _mm(v), "system_mm": _mm(s), "note": note})
    return rows


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--cluster", type=Path, required=True)
    ap.add_argument("--local-env", type=Path, required=True)
    ap.add_argument("--shim-dist-info", required=True)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args(argv)
    load = lambda n: json.loads((a.local_env / f"environment_{n}.json").read_text())      # noqa: E731
    rows = build(json.loads(a.cluster.read_text()), load("venv_cell"), load("venv_f7_with_system_trimesh"), load("system_fits"), a.shim_dist_info)
    with open(a.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} packages -> {a.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
