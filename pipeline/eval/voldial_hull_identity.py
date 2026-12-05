"""voldial_hull_identity: the identity check of the F7 hook (docs/VOL_DIAL.md section 3.6): the items file of a batch run with `--hull` (or of the new code without it) against a reference items file, on every column the two share
except the F7 columns (`h_*`): per (celltag, scene, item) the values must be EXACTLY equal (NaN equals NaN; the stage-A gate showed that the same cell run twice on different nodes agrees to 0.0).

    python -m eval.voldial_hull_identity compare --a NEW_items.csv --b REFERENCE_items.csv [--out FILE.json] [--label TEXT]

PASS = every shared (cell, item) row exists on both sides and every shared non-F7 column is exactly equal, except the wall-clock readings of the pose-refinement solver (`WALL_CLOCK`: x_s_rf_timing_*, x_s_rf_total_s; listed as `ignored_columns`).  Rows or columns that exist on one side only are listed (a column the reference does not have is not a failure
when it is an F7 column; any other missing column is reported as `columns_only_a` / `columns_only_b`: the verdict is then PASS only if the shared columns are identical AND the caller accepts the listed difference).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

KEY = ["celltag", "scene", "item_id"]
WALL_CLOCK = r"timing|_total_s$"                 # the seconds the pose-refinement solver spent (x_s_rf_timing_*, x_s_rf_total_s): wall-clock readings, different at every run; listed in the result as `ignored_columns`


def compare(a: pd.DataFrame, b: pd.DataFrame, label: str = "", ignore: str = WALL_CLOCK) -> dict:
    import re
    a = a.copy()
    b = b.copy()
    ka, kb = a.set_index(KEY).sort_index(), b.set_index(KEY).sort_index()
    out: dict = {"label": label, "rows_a": int(len(ka)), "rows_b": int(len(kb)), "duplicate_keys_a": int(ka.index.duplicated().sum()), "duplicate_keys_b": int(kb.index.duplicated().sum())}
    only_a, only_b = ka.index.difference(kb.index), kb.index.difference(ka.index)
    out["rows_only_a"], out["rows_only_b"] = [list(map(str, k)) for k in only_a[:20]], [list(map(str, k)) for k in only_b[:20]]
    out["n_rows_only_a"], out["n_rows_only_b"] = int(len(only_a)), int(len(only_b))
    common = ka.index.intersection(kb.index)
    ka, kb = ka.loc[common], kb.loc[common]
    cols_a = [c for c in ka.columns if not c.startswith("h_")]
    cols_b = [c for c in kb.columns if not c.startswith("h_")]
    shared_all = [c for c in cols_a if c in set(cols_b)]
    shared = [c for c in shared_all if not re.search(ignore, c)]
    out["ignored_columns"] = [c for c in shared_all if re.search(ignore, c)]
    out["columns_only_a"] = [c for c in cols_a if c not in set(cols_b)]
    out["columns_only_b"] = [c for c in cols_b if c not in set(cols_a)]
    out["n_shared_columns"], out["n_rows_compared"] = len(shared), int(len(common))
    bad: dict = {}
    for c in shared:
        x, y = ka[c], kb[c]
        if pd.api.types.is_numeric_dtype(x) and pd.api.types.is_numeric_dtype(y):
            xv, yv = x.to_numpy(float), y.to_numpy(float)
            eq = (xv == yv) | (np.isnan(xv) & np.isnan(yv))
            if not eq.all():
                d = np.abs(xv - yv)
                bad[c] = {"n_different": int((~eq).sum()), "max_abs_diff": float(np.nanmax(d[~eq])) if np.isfinite(d[~eq]).any() else None}
        else:
            eq = (x.astype(str).to_numpy() == y.astype(str).to_numpy())
            if not eq.all():
                bad[c] = {"n_different": int((~eq).sum()), "example": [str(x[~eq].iloc[0]), str(y[~eq].iloc[0])]}
    out["different_columns"] = bad
    out["n_f7_columns_a"] = int(sum(c.startswith("h_") for c in ka.columns))
    out["pass"] = bool(not bad and not out["n_rows_only_a"] and not out["n_rows_only_b"] and out["n_rows_compared"] > 0 and not out["duplicate_keys_a"] and not out["duplicate_keys_b"])
    return out


def wiring(roots) -> dict:
    """What the cell JSONs of batches run with --hull say about the F7 part: cells, rows, rows with an `f7` entry, error entries, budget errors, mismatches of the rebuilt candidate set / survivor count against the pipeline's own,
    the seconds of the F7 part per carve run and of the extra budget rows (cells of an older commit have no budget seconds)."""
    import glob
    out = {"roots": [str(r) for r in roots], "cells": 0, "cell_errors": 0, "rows": 0, "rows_with_f7": 0, "f7_error_rows": 0, "hull_run_errors": 0, "budget_errors": 0, "mismatch_rows": 0, "no_f7_rows": 0}
    secs, bsecs, outside = [], [], []
    by_rung: dict = {}
    for r in roots:
        for f in sorted(glob.glob(str(Path(r) / "*" / "s*.json"))):
            j = json.loads(Path(f).read_text())
            if "error" in j:
                out["cell_errors"] += 1
                continue
            out["cells"] += 1
            hi = j.get("hull_info") or {}
            out["hull_run_errors"] += sum(1 for k in ("error_run1", "error_run2") if hi.get(k))
            out["budget_errors"] += sum(1 for k in ("budget_error_run1", "budget_error_run2") if hi.get(k))
            secs += [hi[k] for k in ("seconds_run1", "seconds_run2") if hi.get(k) is not None]
            bsecs += [hi[f"budget_seconds_run{i}"] for i in (1, 2) if hi.get(f"seconds_run{i}") is not None and hi.get(f"budget_seconds_run{i}") is not None]       # only for runs that exist
            for row in j["rows"]:
                out["rows"] += 1
                f7 = row.get("f7")
                if f7 is None:
                    out["no_f7_rows"] += 1
                    continue
                out["rows_with_f7"] += 1
                if f7.get("error"):
                    out["f7_error_rows"] += 1
                elif not (f7.get("cand_count_matches_pipeline") and f7.get("carve_count_matches_pipeline") and f7.get("cand_grid_matches_pipeline", True)):
                    out["mismatch_rows"] += 1
                elif f7.get("pts_outside_frac") is not None:
                    outside.append(f7["pts_outside_frac"])
                    by_rung.setdefault(f"{j.get('masks')}|{j.get('rung')}", []).append(f7["pts_outside_frac"])
    q = lambda v: None if not v else {"n": len(v), "median": float(np.median(v)), "p90": float(np.percentile(v, 90)), "max": float(max(v))}      # noqa: E731
    out["f7_seconds_per_carve_run"], out["budget_seconds_per_carve_run"], out["pts_outside_frac"] = q(secs), q(bsecs), q(outside)
    out["pts_outside_frac_by_masks_and_rung"] = {k: q(v) for k, v in sorted(by_rung.items())}
    return out


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    c = sp.add_parser("compare")
    c.add_argument("--a", type=Path, required=True)
    c.add_argument("--b", type=Path, required=True)
    c.add_argument("--out", type=Path, default=None)
    c.add_argument("--label", default="")
    w = sp.add_parser("wiring")
    w.add_argument("--roots", nargs="+", type=Path, required=True)
    w.add_argument("--out", type=Path, default=None)
    a = ap.parse_args(argv)
    if a.cmd == "wiring":
        res = wiring(a.roots)
        if a.out:
            a.out.write_text(json.dumps(res, indent=1))
        print(json.dumps(res))
        return
    res = compare(pd.read_csv(a.a, low_memory=False), pd.read_csv(a.b, low_memory=False), a.label)
    if a.out:
        a.out.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: v for k, v in res.items() if k not in ("rows_only_a", "rows_only_b")}, default=str)[:1500])
    raise SystemExit(0 if res["pass"] else 1)


if __name__ == "__main__":
    main()
