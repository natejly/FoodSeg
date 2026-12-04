#!/usr/bin/env python3
"""Audit of docs/LIDAR_SIM_V3.md, claim 'tests ... are done': run the committed lidarsim test files at the current checkout.

    python3 -B results/par_claims/scripts/lidarsim_run_tests.py        (about 1 minute, nice 10, one process, no files written in the work tree)

Runs pipeline/tests/test_lidar_v3.py, test_lidar_profiles.py, test_lidarsim_labelfree.py with pytest (no cache provider, bytecode off, BLAS
threads 1, basetemp in the scratch directory).  Audit result at commit 0ea45f16: 40 passed, 0 skipped (the document reports 31 passed /
6 skipped on the cluster, where the git-archive deploy has no history and the bit-identity tests skip).
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

try:
    os.nice(10)
except OSError:
    pass
sys.dont_write_bytecode = True
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
for k in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(k, "1")

ROOT = Path(__file__).resolve().parents[3]
SCRATCH = Path("/home/nate/data/foodseg_par/claims/lidarsim")
os.chdir(ROOT / "pipeline")
sys.path.insert(0, str(ROOT / "pipeline"))

import pytest  # noqa: E402

rc = pytest.main(["-q", "-p", "no:cacheprovider", "-rs", f"--basetemp={SCRATCH / 'pytest_tmp'}",
                  "tests/test_lidar_v3.py", "tests/test_lidar_profiles.py", "tests/test_lidarsim_labelfree.py"])
print("pytest exit code", rc)
sys.exit(int(rc))
