"""g6_check.py RUN_WITH_F2_OUT RUN_WITHOUT_OUT OUTFILE : PAR's gate G6 re-done from outside.  F2 adds lines; the S and F1 lines and the chain's own line of the same run are those of the run
without the F2 options.  For every table of the two output folders: drop from the run with F2 every row whose `function` (or `reference`) is F2 and every column of F2 (names ending _F2, or
resolve_step_F2 / row_name_F2), then compare the rest with the run without F2 value by value (the text of every cell).  Also lists what F2 added (rows and columns)."""
import csv, os, sys

A, B, OUT = sys.argv[1:4]
lines, res = [], []
FILES = ["arm_items.csv", "item_errors.csv", "cells.csv", "paired.csv", "density_items.csv", "ranges.csv", "range_items.csv", "arms_generic.csv", "truth_generic.csv"]


def rd(p):
    with open(p, newline="") as f:
        r = csv.DictReader(f)
        rows = list(r)
        return r.fieldnames, rows


def is_f2_col(c):
    return c.endswith("_F2")


for fn in FILES:
    ha, ra = rd(os.path.join(A, fn))
    hb, rb = rd(os.path.join(B, fn))
    f2cols = [c for c in ha if is_f2_col(c)]
    keep_cols = [c for c in ha if not is_f2_col(c)]
    ra2 = [r for r in ra if r.get("function") != "F2" and r.get("reference") != "F2"]
    f2rows = len(ra) - len(ra2)
    same_cols = keep_cols == hb
    same_rows = [[r[c] for c in keep_cols] for r in ra2] == [[r[c] for c in hb] for r in rb] if same_cols else False
    same_sorted = sorted(tuple(r[c] for c in keep_cols) for r in ra2) == sorted(tuple(r[c] for c in hb) for r in rb) if same_cols else False
    ok = same_cols and same_rows
    res.append(ok)
    lines.append(f"{'PASS' if ok else 'FAIL'}  {fn:20s} rows with F2 {len(ra):4d}, F2 rows dropped {f2rows:4d}, rows left {len(ra2):4d}, rows without F2 {len(rb):4d}; F2 columns dropped {len(f2cols)} {f2cols}; same columns {same_cols}; same rows in the same order {same_rows}; same rows in any order {same_sorted}")
lines.append(f"G6 re-done: {sum(res)} of {len(res)} tables equal after dropping the F2 rows and columns")
open(OUT, "w").write("\n".join(lines) + "\n")
print(lines[-1])
sys.exit(0 if all(res) else 1)
