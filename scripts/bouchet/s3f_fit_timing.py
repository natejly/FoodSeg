"""Timing of the stage-2 fit wiring on the SYNTHETIC mirror of tests/s3f_testkit.py (a sphere, three meshes per cell, no food, no DEV file): one (scene, mask source) group of the synthetic mirror with the code's default fit
specification (R7 = R1, R8 = R2 started from R7's solution, library defaults for the starts, no silhouette term) through `eval.s3f_fitrun.work_group`, TRUE x FIT included.  Prints, as one JSON line, the wall time of the cells and the
`time_s` of every fit the library recorded (E0i, R7, R8; per mesh and per TRUE x FIT seed), with the process CPU time of the whole run.  The numbers are those of a toy scene: they bound nothing about the real cells.
    cd $CODE && PYTHONPATH=pipeline:. python3 scripts/bouchet/s3f_fit_timing.py"""
import json
import platform
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, "pipeline")
sys.path.insert(0, "pipeline/tests")
import s3f_testkit as TK  # noqa: E402

from eval import s3dfit_ceil_run as RUN  # noqa: E402
from eval import s3f_core as K  # noqa: E402
from eval import s3f_fitrun as FR  # noqa: E402

root = Path(tempfile.mkdtemp(prefix="s3f_timing_"))
mk = TK.make_mirror(root)
TK.make_align(mk)
cells = RUN.t0_cells(K.read_cells(mk["cells"], mk["mirror"]))
grp = [g for g in RUN.groups_of(cells) if g[0]["masks"] == "sam"][0]
out = root / "out"
t0, c0 = time.time(), time.process_time()
msg = FR.work_group({"scene": grp[0]["scene"], "masks": "sam", "cells": grp, "root": str(mk["mirror"]), "out": str(out), "specs": str(root / "none.json"), "truefit": True})
wall, cpu = time.time() - t0, time.process_time() - c0
res = {"python": sys.version.split()[0], "numpy": np.__version__, "host": platform.node(), "n_cells": len(grp), "wall_s": round(wall, 1), "cpu_s": round(cpu, 1), "cells": {}, "per_fit": {}}
for c in grp:
    j = json.loads((out / "cells" / c["celltag"] / f"{c['scene']}.json").read_text())
    res["cells"][c["celltag"]] = {"seconds": j["seconds"], "n_usable": j["n_usable"]}
    for fid, v in j["views"].items():
        for fit in ("E0i", "R7", "R8"):
            if "time_s" in v.get(fit, {}):
                res["per_fit"].setdefault(f"views|{fit}", []).append(round(v[fit]["time_s"], 2))
    for sd in j["truefit"]["seeds"].values():
        for fit, r in sd["fits"].items():
            if "time_s" in r:
                res["per_fit"].setdefault(f"truefit|{fit}", []).append(round(r["time_s"], 2))
res["median_s"] = {k: round(float(np.median(v)), 2) for k, v in res["per_fit"].items()}
print(json.dumps(res))
