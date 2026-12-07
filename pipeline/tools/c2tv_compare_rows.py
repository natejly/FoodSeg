"""c2tv_compare_rows: compare two files of replay rows (`eval.plates_threevol` / `eval.c2_threevol` rows.csv) cell by cell; no truth is read and nothing is scored.

    PYTHONPATH=pipeline:. python3 -m tools.c2tv_compare_rows A.csv B.csv [--ignore root_tag,code_commit,seconds] [--out FILE.json] [--max-print 200]

The rows are matched by (scene, chain_item_id).  Every column of every matched row is compared as text first; a pair that differs as text and parses as numbers is reported with its relative difference.  The columns
named by --ignore (default: the tag of the root, the code commit and the wall time of a cell, which differ between two runs by design) are compared and counted but do not decide the exit code.  Every differing cell
is printed (up to --max-print), then the counts.  Exit code 0 iff the two files hold the same keys under the same header and no cell outside the ignored columns differs, 1 otherwise.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

DEFAULT_IGNORE = ("root_tag", "code_commit", "seconds")


def read_rows(path) -> tuple[list[str], dict[tuple[str, str], dict]]:
    with open(path, newline="") as f:
        rd = csv.DictReader(f)
        header = list(rd.fieldnames or [])
        rows: dict[tuple[str, str], dict] = {}
        for r in rd:
            k = (r["scene"], r["chain_item_id"])
            if k in rows:
                raise ValueError(f"{path}: the key {k} is listed twice")
            rows[k] = r
    return header, rows


def _num(x):
    try:
        v = float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError):
        return None


def compare(a_path, b_path, ignore=DEFAULT_IGNORE) -> dict:
    ha, ra = read_rows(a_path)
    hb, rb = read_rows(b_path)
    out = {"header_equal": ha == hb, "rows_a": len(ra), "rows_b": len(rb), "only_in_a": sorted(set(ra) - set(rb)), "only_in_b": sorted(set(rb) - set(ra)), "cells_compared": 0, "cells_equal": 0,
           "differences": [], "ignored_differences": 0, "max_rel_diff": 0.0, "max_rel_diff_cell": None, "by_column": {}}
    cols = [c for c in ha if c in hb]
    for k in sorted(set(ra) & set(rb)):
        for c in cols:
            out["cells_compared"] += 1
            va, vb = ra[k][c], rb[k][c]
            if va == vb:
                out["cells_equal"] += 1
                continue
            na, nb = _num(va), _num(vb)
            rel = abs(na - nb) / max(abs(na), abs(nb), 1e-300) if na is not None and nb is not None else None
            if c in ignore:
                out["ignored_differences"] += 1
                continue
            out["differences"].append({"scene": k[0], "chain_item_id": k[1], "column": c, "a": va, "b": vb, "rel_diff": rel})
            out["by_column"][c] = out["by_column"].get(c, 0) + 1
            if rel is not None and rel > out["max_rel_diff"]:
                out["max_rel_diff"], out["max_rel_diff_cell"] = rel, [k[0], k[1], c]
    out["identical"] = bool(out["header_equal"] and not out["only_in_a"] and not out["only_in_b"] and not out["differences"])
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("a", type=Path)
    ap.add_argument("b", type=Path)
    ap.add_argument("--ignore", default=",".join(DEFAULT_IGNORE))
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--max-print", type=int, default=200)
    a = ap.parse_args(argv)
    res = compare(a.a, a.b, tuple(x for x in a.ignore.split(",") if x))
    for d in res["differences"][: a.max_print]:
        print(f"DIFF {d['scene']} item {d['chain_item_id']} column {d['column']}: {d['a']!r} vs {d['b']!r}" + (f" (relative {d['rel_diff']:.3g})" if d["rel_diff"] is not None else ""))
    for k in res["only_in_a"][: a.max_print]:
        print(f"ONLY IN A {k}")
    for k in res["only_in_b"][: a.max_print]:
        print(f"ONLY IN B {k}")
    print(f"rows {res['rows_a']} vs {res['rows_b']}; header equal {res['header_equal']}; cells compared {res['cells_compared']}, equal {res['cells_equal']}, differing {len(res['differences'])} "
          f"(by column {res['by_column']}), differing in the ignored columns {res['ignored_differences']}; largest relative difference {res['max_rel_diff']:.3g}; identical {res['identical']}")
    if a.out:
        a.out.write_text(json.dumps(res, indent=1))
    return 0 if res["identical"] else 1


if __name__ == "__main__":
    sys.exit(main())
