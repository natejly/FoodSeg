#!/usr/bin/env python3
"""Audit of docs/LIDAR_SIM_V3.md, claim 'iphone_v2 / iphone_v1 / legacy ... all bit-identical' (sections 6, 8.2, 9): run the committed check.

    python3 -I results/par_claims/scripts/lidarsim_run_bitident.py        (about 1 minute, nice 10, one process)

Wraps pipeline/tools/lidarsim_bitident_check.py (it calls `git show <ref>:<file>` read-only): the working tree's synth.lidar.simulate against
the code at 0c88be30^ for iphone_v2 / iphone_v1 / legacy, and synth.lidar_v3.simulate_v3 (class defaults and the plate preset) against
d5c943af, 3 seeds each.  Audit result at commit 0ea45f16: ALL BIT-IDENTICAL (15 of 15 comparisons identical).
"""
from __future__ import annotations

import os
import runpy
import sys
from pathlib import Path

try:
    os.nice(10)
except OSError:
    pass
ROOT = Path(__file__).resolve().parents[3]
script = str(ROOT / "pipeline" / "tools" / "lidarsim_bitident_check.py")
sys.argv = [script] + sys.argv[1:]
runpy.run_path(script, run_name="__main__")
