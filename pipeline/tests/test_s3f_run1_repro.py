"""The explicit switch of the old behaviour of the fit runner (`--raw-mesh`, docs/S3D_FIT.md amendment A4 item 3: the corrected shape input is new, run 1 of stage 2b gave the library the raw mesh) reproduces a REAL cell of run 1:
EASY_T0_ip_B_sam_stock / s998003 (the asparagus scene, 9 views, the cheapest cell) is run again from the local read-only mirror with `--raw-mesh --no-truefit` and compared with run 1's cell file as fetched from the cluster.
Skipped when the mirror or run 1's fetched cells are absent (a deployed tree, the cluster).  Truth-free: no truth file is opened, no volume is compared with a truth, no error is computed.

What reproduces, and how well (observed on 2026-12-06: this machine python 3.10 / numpy 2.2 / scipy 1.15, the cluster python 3.12 / numpy 2.5 / scipy 1.18):
  * E0 (the extent placement on the raw mesh) and the identities, F and the scan diagnostics: identical, every number (relative difference 0);
  * E0i: identical to 7e-13 relative;
  * R7 and R8: the SAME winning start in every view, the same failed and do-no-harm flags; the optimiser's path differs between the two environments (the bench of stage 2c saw the same: fitted volumes 3e-7 in the median
    over scenes, 0.7 % and 4.4 % at the worst), here the placed solid's volume agrees to 2e-8 .. 0.11 over the nine views, 1.7e-5 (R7) and 5.8e-4 (R8) in the median: the bounds below are 1e-3 in the median and 0.2 at the worst."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from eval import s3f_fitrun as FR  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
MIRROR = Path("/home/nate/data/foodseg_main/mirror")
RUN1 = Path("/home/nate/data/foodseg_main/s3dfit/stage2/fits/cells")
TAG, SCENE = "EASY_T0_ip_B_sam_stock", "s998003"
CELLS = ROOT / "results" / "s3dfit" / "stage2" / "cells_dev_fit.tsv"
pytestmark = pytest.mark.skipif(not (MIRROR / "s3dfit" / "solidcache").is_dir() or not (RUN1 / TAG / f"{SCENE}.json").is_file() or not CELLS.is_file(), reason="the local mirror or run 1's fetched cells are absent")


def flat(x, pre=""):
    out = {}
    if isinstance(x, dict):
        for k, v in x.items():
            out.update(flat(v, f"{pre}/{k}"))
    elif isinstance(x, list):
        for i, v in enumerate(x):
            out.update(flat(v, f"{pre}/{i}"))
    else:
        out[pre] = x
    return out


def rel_diffs(a: dict, b: dict, skip=("time_s", "/shape_input")) -> list:
    """The relative differences of all numbers of two records (nan equal to nan); anything else must be equal."""
    fa, fb = flat(a), flat(b)
    assert set(fa) == set(fb) or set(fa) - {k for k in fa if k.endswith("shape_input")} == set(fb) - {k for k in fb if k.endswith("shape_input")}
    out = []
    for p, x in fa.items():
        if p.endswith(skip) or p not in fb:
            continue
        y = fb[p]
        if isinstance(x, (int, float)) and not isinstance(x, bool) and isinstance(y, (int, float)):
            out.append(0.0 if (x == y or (x != x and y != y)) else abs(x - y) / max(abs(x), 1e-300))
        else:
            assert x == y, (p, x, y)
    return out


def test_the_raw_mesh_switch_reproduces_a_cell_of_run_1(tmp_path):
    cells = tmp_path / "cells.tsv"
    cells.write_text("".join(ln for ln in CELLS.read_text().splitlines(True) if ln.startswith(TAG + "\t") and ln.split("\t")[2].endswith("/" + SCENE)))
    out = tmp_path / "out"
    rc = FR.main(["run", "--cells", str(cells), "--root", str(MIRROR), "--out", str(out), "--specs", str(ROOT / "results" / "s3dfit" / "stage2" / "fit_specs.json"), "--workers", "1", "--no-truefit", "--raw-mesh", "--nice", "0"])
    assert rc == 0
    new = json.loads((out / "cells" / TAG / f"{SCENE}.json").read_text())
    old = json.loads((RUN1 / TAG / f"{SCENE}.json").read_text())
    assert new["shape_input"] == {"tag": "raw", "sha256": None, "module_sha256": None} and (new["n_usable"], new["n_valid"], new["n_invalid"]) == (9, 9, 0) and "truefit" not in new
    assert set(old) - set(new) == {"truefit", "registration", "leak_oracle"} and set(new) - set(old) == {"shape_input", "truefit_run", "n_valid", "n_invalid", "written_epoch"}      # the new fields only; TRUE x FIT was not re-run
    assert set(new["views"]) == set(old["views"]) and new["specs"] == old["specs"] and new["fallback"] == old["fallback"]
    for k in ("identities", "same_frame", "f", "scan"):
        assert max(rel_diffs(old[k], new[k]), default=0.0) == 0.0, k
    vol = {}
    for f in sorted(old["views"]):
        vo, vn = old["views"][f], new["views"][f]
        assert set(vn) - set(vo) == set() and set(vo) == set(vn) and vn["mesh_key"] == vo["mesh_key"] and "shape_input" not in vn         # no view-level shape record in the old behaviour
        assert max(rel_diffs(vo["E0"], vn["E0"])) == 0.0                                                           # E0: identical
        assert max(rel_diffs(vo["E0i"], vn["E0i"])) <= 1e-9                                                        # E0i: identical to 7e-13 here
        assert all(vn[k]["shape_input"] == "raw" for k in ("E0", "E0i", "R7", "R8"))
        for k in ("R7", "R8"):
            a, b = vo[k], vn[k]
            assert (a["start"], a["failed"], a["dnh"], a["n_starts"]) == (b["start"], b["failed"], b["dnh"], b["n_starts"]), (f, k)       # the same winning start, the same flags
            vol.setdefault(k, []).append(abs(np.linalg.det(np.asarray(b["A"], float)) / np.linalg.det(np.asarray(a["A"], float)) - 1.0))      # the placed solid's volume, run again over run 1's (same cached solid)
    for k, v in vol.items():
        assert float(np.median(v)) <= 1e-3 and float(np.max(v)) <= 0.2, (k, np.round(v, 6))


def test_run_1s_base_gate_is_unchanged_in_the_default_mode_and_its_one_failure_passes_the_relative_rule():
    """The record of run 1 (`fit_gates_run1.json`, committed before any scoring) is not touched: the base gate in its default mode, run again on run 1's fetched cells, gives the same 20 fields (the identity I1 fails on the absolute
    1e-6 mL in 214 of 276 cells, 6.84e-05 mL at most); the same cells pass the RELATIVE tolerance of 1e-6 that A4 item 5 (c) sets for run 2 (4.84e-07 at most): I1 was the only failing base gate of run 1."""
    import pandas as pd
    from eval import s3dfit_ceil_run as RUN
    from eval import s3f_core as K
    from eval import s3f_rows as RW
    rec = json.loads((ROOT / "results" / "s3dfit" / "stage2" / "fit_gates_run1.json").read_text())
    cells = RUN.t0_cells(K.read_cells(CELLS, MIRROR))
    s3e = pd.read_csv(ROOT / "results" / "s3deasy" / "item_rows.csv", low_memory=False)
    g = RW.gates(RUN1.parent, cells, s3e)                                                                        # RUN1 is .../fits/cells: the gate takes the folder that holds `cells`
    new_fields = {"i1_mode", "i1_e0_max_rel", "i1_worst_rel"}
    assert len(set(g) - new_fields) == 20 and all(json.dumps(rec[k], sort_keys=True, default=float) == json.dumps(g[k], sort_keys=True, default=float) for k in set(g) - new_fields)
    assert g["ok"] is False and g["i1_mode"] == "absolute 1e-06 mL" and g["i1_e0_max_abs_ml"] > 1e-6 and 4.8e-07 < g["i1_e0_max_rel"] < 4.9e-07 and g["i1_worst"] == "EASY_T0_ip_B_sam_stock/s998030"
    g2 = RW.gates(RUN1.parent, cells, s3e, run2=True)                                                          # the relative rule on run 1's cells (no tag, no n_valid: the fallbacks of the default mode)
    assert g2["i1_e0_max_rel"] == g["i1_e0_max_rel"] and g2["i1_mode"] == "relative 1e-06" and g2["ok"] is True
