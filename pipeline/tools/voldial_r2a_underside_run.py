"""voldial_r2a_underside_run: run `eval.voldial_run cells` with the underside-correction constant of the plane-closing volume scaled (family F9 of docs/VOL_DIAL.md A4).

    VD_UNDERSIDE_SCALE=2 python -u voldial_r2a_underside_run.py cells --cells FILE --knobs FILE --out DIR [the other options of eval.voldial_run cells]

The module global `foodscan.volume.UNDERSIDE_K` (0.20, read at call time by `underside_corrected_ml`) is multiplied by VD_UNDERSIDE_SCALE before any cell runs.  Nothing under
pipeline/foodscan/ is edited, no file of the deployed tree is changed (the script lives outside it; PYTHONPATH points at the deployed tree), every other setting is the stock one.  Every cell JSON gets the keys
`underside_scale`, `underside_k` and `wrapper` so that a cell of this batch can never be mistaken for a stock cell.  Use a separate output root per scale.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

for _v in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_v, "1")

SCALE = float(os.environ["VD_UNDERSIDE_SCALE"])

import foodscan.volume as V                                                                    # noqa: E402

V.UNDERSIDE_K = V.UNDERSIDE_K * SCALE

from eval import voldial_run as VR                                                             # noqa: E402

_orig = VR.run_cell


def run_cell(cell, knobs_defs, out_root, *a, **k):
    res = _orig(cell, knobs_defs, out_root, *a, **k)
    f = Path(out_root) / cell.celltag / f"{Path(cell.scan_dir).name}.json"
    j = json.loads(f.read_text())
    j.update(underside_scale=SCALE, underside_k=float(V.UNDERSIDE_K), wrapper="voldial_r2a_underside_run")
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(j))
    os.replace(tmp, f)
    res.update(underside_scale=SCALE)
    return res


VR.run_cell = run_cell

if __name__ == "__main__":
    VR.main(sys.argv[1:])
