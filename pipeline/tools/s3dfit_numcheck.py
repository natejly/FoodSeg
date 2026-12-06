"""s3dfit_numcheck: check sections 4 to 7 of docs/S3D_FIT_METHODS.md against the committed files they name (track MAIN/s3dfit, stage 1d: the number check of the freeze).

    PYTHONPATH=pipeline:. python3 -m tools.s3dfit_numcheck [--doc docs/S3D_FIT_METHODS.md] [--from '^## 4'] [--to '^## 8'] [--claims results/s3dfit/checks/numcheck_claims.json]
                                                           [--out results/s3dfit/checks/numcheck_freeze.json] [--allow 0.05 ...]

The engine is the model tool of stage 1a, `tools.voldial_r2a_numcheck`, reached through `tools.s3deasy_numcheck.check` (unchanged).  Its rules decide how sections 4 to 7 are written: every decimal number of a
paragraph, list item or table row must be a cell of a file NAMED in that paragraph (or in the caption paragraph of its table, or on a `Sources:` line of its section), equal to the cell rounded to the number of decimals
written, with the sign of the cell; an interval `x [lo, hi]` must be the point and the two ends of ONE row; every row of a markdown table must be found as ONE row of a named file; the integer claims of `--claims`
(counts, computed from the files) must be stated in the text.  Numbers inside fenced code blocks are not checked (the frozen calls of section 6 and the versions of the two environments are there).
This module only sets the defaults of this track and adds the interval-column triples of the tables here, (median_diff, lo, hi) and (median, lo, hi); the folder `results/s3dfit` is the base of the file names
(`tables_A/b_abs_mesh.csv`, `checks/cost_by_source.csv`, `determinism/env_compare.json` resolve by their path below it).  Prints what could not be found (exit 1) and writes the result with `--out`.
"""
from __future__ import annotations

import sys

from tools import s3deasy_numcheck as N
from tools import voldial_r2a_numcheck as R

_previous = R.interval_triples


def _triples(cols):
    out = list(_previous(cols))
    for t in (("median_diff", "lo", "hi"), ("median", "lo", "hi")):
        if set(t) <= set(cols) and t not in out:
            out.append(t)
    return out


R.interval_triples = _triples

DEFAULTS = {"--doc": "docs/S3D_FIT_METHODS.md", "--from": "^## 4", "--to": "^## 8", "--base": "results/s3dfit", "--claims": "results/s3dfit/checks/numcheck_claims.json",
            "--out": "results/s3dfit/checks/numcheck_freeze.json"}


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    for k, v in DEFAULTS.items():
        if k not in argv:
            argv += [k, v]
    return N.main(argv)


if __name__ == "__main__":
    raise SystemExit(main())
