"""Compare two part files of the synthetic sweep byte for byte, except the wall-clock columns (track MAIN/s3dfit, stage 1c; docs/S3D_FIT_METHODS.md 3.6 item 7).

A part is a function of (family, seed) alone; two runs of the same scene must give the same rows.  The rows carry two measured times (`time_s` of a fit, `task_s` of the scene) that differ from run to run by nature, so the
raw files cannot be identical; this tool drops exactly those two columns and compares the REST as text (the characters of every cell, so no rounding hides a difference), cell by cell.

    PYTHONPATH=pipeline python3 -m tools.s3dfit_part_compare A.csv B.csv [--json out.json]

Exit 0 = identical apart from the two time columns, 1 = a difference (the first ones are printed), 2 = a file is missing.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

TIME_COLUMNS = ("time_s", "task_s")


def read_without_time(path: Path) -> tuple[list[str], list[list[str]]]:
    with open(path, newline="") as f:
        rows = list(csv.reader(f))
    head, body = rows[0], rows[1:]
    keep = [i for i, c in enumerate(head) if c not in TIME_COLUMNS]
    return [head[i] for i in keep], [[r[i] for i in keep] for r in body]


def compare(a: Path, b: Path) -> dict:
    ha, ra = read_without_time(a)
    hb, rb = read_without_time(b)
    res = {"a": str(a), "b": str(b), "raw_files_identical": a.read_bytes() == b.read_bytes(), "columns": len(ha), "rows_a": len(ra), "rows_b": len(rb), "time_columns_dropped": list(TIME_COLUMNS)}
    diffs = []
    if ha != hb:
        diffs.append({"header": [sorted(set(ha) - set(hb)), sorted(set(hb) - set(ha))]})
    elif len(ra) == len(rb):
        for i, (x, y) in enumerate(zip(ra, rb)):
            for j, (u, v) in enumerate(zip(x, y)):
                if u != v:
                    diffs.append({"row": i, "column": ha[j], "a": u, "b": v})
    sa = hashlib.sha256("\n".join(",".join(r) for r in ra).encode()).hexdigest()
    sb = hashlib.sha256("\n".join(",".join(r) for r in rb).encode()).hexdigest()
    res.update({"sha256_without_time_a": sa, "sha256_without_time_b": sb, "identical_without_time_columns": bool(ha == hb and ra == rb), "n_differing_cells": len(diffs), "first_differences": diffs[:10]})
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("a", type=Path)
    ap.add_argument("b", type=Path)
    ap.add_argument("--json", type=Path, default=None)
    x = ap.parse_args(argv)
    if not x.a.exists() or not x.b.exists():
        print("a file is missing", file=sys.stderr)
        return 2
    res = compare(x.a, x.b)
    if x.json:
        x.json.write_text(json.dumps(res, indent=1) + "\n")
    print(json.dumps({k: res[k] for k in ("a", "b", "raw_files_identical", "rows_a", "rows_b", "columns", "identical_without_time_columns", "n_differing_cells")}))
    return 0 if res["identical_without_time_columns"] else 1


if __name__ == "__main__":
    sys.exit(main())
