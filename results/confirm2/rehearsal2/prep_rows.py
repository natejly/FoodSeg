#!/usr/bin/env python3
"""Rehearsal 2 workaround for a defect of `c2_recompute.py compare-rows`: its report writer fails (ValueError: NaN not JSON compliant) as soon as one example of a differing cell holds NaN.
Copies of the two joined files with the empty cells of the mapped text columns and of row_item written as '<none>' / -1.  usage: prep_rows.py MINE THEIRS OUT_MINE OUT_THEIRS"""
import sys, pandas as pd
a, b = pd.read_csv(sys.argv[1]), pd.read_csv(sys.argv[2])
for df, cols in ((a, ("name", "gate", "fb_reason", "row_item")), (b, ("item_name", "gate_path", "row_item"))):
    for c in cols:
        if c in df:
            df[c] = df[c].fillna(-1) if c == "row_item" else df[c].fillna("<none>")
a.to_csv(sys.argv[3], index=False); b.to_csv(sys.argv[4], index=False)
